import json
import uuid
from decimal import Decimal
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, View
from apps.accounts.permissions import CapabilityRequiredMixin, can
from apps.audit.models import log
from apps.products.models import Product
from .forms import PurchaseOrderForm, SupplierPaymentForm
from .models import GoodsReceipt, PurchaseOrder, PurchaseOrderItem, SupplierPayment
from .services import PurchaseError, process_goods_receipt, record_supplier_payment


class PurchaseOrderList(CapabilityRequiredMixin, ListView):
    capability = "purchase.view"
    model = PurchaseOrder
    paginate_by = 20
    template_name = "purchases/list.html"
    context_object_name = "orders"

    def get_queryset(self):
        qs = PurchaseOrder.objects.select_related("supplier", "created_by")
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(po_number__icontains=q) | Q(supplier__name__icontains=q))
        status = self.request.GET.get("status")
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["can_manage"] = can(self.request.user, "purchase.manage")
        ctx["statuses"] = PurchaseOrder.Status.choices
        return ctx


class PurchaseOrderDetail(CapabilityRequiredMixin, DetailView):
    capability = "purchase.view"
    model = PurchaseOrder
    template_name = "purchases/detail.html"
    context_object_name = "order"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["items"] = self.object.items.select_related("product").all()
        ctx["receipts"] = self.object.receipts.prefetch_related("items__product").all()
        ctx["can_manage"] = can(self.request.user, "purchase.manage")
        ctx["can_receive"] = can(self.request.user, "stock.receive") and self.object.status in [
            PurchaseOrder.Status.ORDERED, PurchaseOrder.Status.PARTIAL
        ]
        return ctx


class PurchaseOrderCreate(CapabilityRequiredMixin, View):
    capability = "purchase.manage"

    def get(self, request):
        form = PurchaseOrderForm()
        products = Product.objects.filter(is_active=True).select_related("category", "tax_rate")
        return render(request, "purchases/create.html", {"form": form, "products": products})

    def post(self, request):
        form = PurchaseOrderForm(request.POST)
        if not form.is_valid():
            products = Product.objects.filter(is_active=True).select_related("category", "tax_rate")
            return render(request, "purchases/create.html", {"form": form, "products": products})

        product_ids = request.POST.getlist("product_id[]")
        quantities = request.POST.getlist("quantity[]")
        unit_costs = request.POST.getlist("unit_cost[]")

        if not product_ids:
            messages.error(request, "Please add at least one product item.")
            products = Product.objects.filter(is_active=True)
            return render(request, "purchases/create.html", {"form": form, "products": products})

        po = form.save(commit=False)
        now = timezone.now()
        po.po_number = f"PO-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        po.status = PurchaseOrder.Status.ORDERED
        po.created_by = request.user
        po.save()

        for pid, qty_str, cost_str in zip(product_ids, quantities, unit_costs):
            try:
                qty = int(qty_str)
                cost = Decimal(cost_str)
            except (ValueError, TypeError):
                continue
            if qty <= 0:
                continue

            product = Product.objects.get(pk=pid)
            tax_rate_val = product.tax_rate.rate_percent if product.tax_rate else Decimal("0.00")
            PurchaseOrderItem.objects.create(
                purchase_order=po,
                product=product,
                quantity_ordered=qty,
                unit_cost=cost,
                tax_rate=tax_rate_val,
            )

        po.recalculate_totals()
        log(request.user, "purchase.create", po, f"Total={po.total_amount}")
        messages.success(request, f"Purchase Order {po.po_number} created successfully.")
        return redirect("purchases:detail", pk=po.pk)


class PurchaseOrderReceive(CapabilityRequiredMixin, View):
    capability = "stock.receive"

    def get(self, request, pk):
        po = get_object_or_404(PurchaseOrder, pk=pk)
        if po.status not in [PurchaseOrder.Status.ORDERED, PurchaseOrder.Status.PARTIAL]:
            messages.warning(request, "This purchase order cannot be received.")
            return redirect("purchases:detail", pk=pk)

        items = po.items.select_related("product").filter(quantity_received__lt=models.F("quantity_ordered")) if False else po.items.select_related("product").all()
        # filter items that have remaining qty
        pending_items = [i for i in po.items.select_related("product").all() if i.remaining_quantity > 0]
        return render(request, "purchases/receive.html", {
            "order": po,
            "pending_items": pending_items,
            "today": timezone.localdate(),
        })

    def post(self, request, pk):
        po = get_object_or_404(PurchaseOrder, pk=pk)
        supplier_invoice = request.POST.get("supplier_invoice_number", "").strip()
        invoice_date_str = request.POST.get("supplier_invoice_date")
        invoice_date = invoice_date_str if invoice_date_str else None
        notes = request.POST.get("notes", "").strip()

        item_ids = request.POST.getlist("item_id[]")
        quantities = request.POST.getlist("receive_qty[]")
        batch_numbers = request.POST.getlist("batch_number[]")
        expiries = request.POST.getlist("expiry_date[]")
        costs = request.POST.getlist("unit_cost[]")

        items_data = []
        for i_id, q_str, b_num, exp_str, c_str in zip(item_ids, quantities, batch_numbers, expiries, costs):
            try:
                qty = int(q_str)
            except (ValueError, TypeError):
                continue
            if qty <= 0:
                continue

            items_data.append({
                "po_item_id": int(i_id),
                "quantity": qty,
                "batch_number": b_num.strip() or f"BAT-{uuid.uuid4().hex[:6].upper()}",
                "expiry_date": exp_str if exp_str else None,
                "unit_cost": Decimal(c_str),
            })

        if not items_data:
            messages.error(request, "No items or zero quantities were entered for receiving.")
            return redirect("purchases:receive", pk=pk)

        try:
            receipt = process_goods_receipt(
                purchase_order=po,
                supplier_invoice_number=supplier_invoice,
                supplier_invoice_date=invoice_date,
                items_data=items_data,
                user=request.user,
                notes=notes,
            )
            messages.success(request, f"Goods Receipt {receipt.grn_number} created and inventory updated.")
            return redirect("purchases:detail", pk=pk)
        except PurchaseError as e:
            messages.error(request, f"Error receiving goods: {e}")
            return redirect("purchases:receive", pk=pk)


class PurchaseOrderCancel(CapabilityRequiredMixin, View):
    capability = "purchase.manage"

    def post(self, request, pk):
        po = get_object_or_404(PurchaseOrder, pk=pk)
        if po.status in [PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED]:
            messages.error(request, "Cannot cancel a completed or already cancelled order.")
            return redirect("purchases:detail", pk=pk)

        if po.status == PurchaseOrder.Status.PARTIAL:
            messages.error(request, "Cannot cancel an order with received goods.")
            return redirect("purchases:detail", pk=pk)

        po.status = PurchaseOrder.Status.CANCELLED
        po.save(update_fields=["status", "updated_at"])
        log(request.user, "purchase.cancel", po)
        messages.success(request, f"Purchase Order {po.po_number} cancelled.")
        return redirect("purchases:detail", pk=pk)


class SupplierPaymentList(CapabilityRequiredMixin, ListView):
    capability = "supplier.view"
    model = SupplierPayment
    paginate_by = 25
    template_name = "purchases/payment_list.html"
    context_object_name = "payments"

    def get_queryset(self):
        qs = SupplierPayment.objects.select_related("supplier", "purchase_order", "created_by")
        supplier_id = self.request.GET.get("supplier")
        if supplier_id:
            qs = qs.filter(supplier_id=supplier_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["can_manage"] = can(self.request.user, "supplier.manage")
        return ctx


class SupplierPaymentCreate(CapabilityRequiredMixin, CreateView):
    capability = "supplier.manage"
    model = SupplierPayment
    form_class = SupplierPaymentForm
    template_name = "purchases/payment_form.html"
    success_url = reverse_lazy("purchases:payment_list")

    def form_valid(self, form):
        data = form.cleaned_data
        try:
            record_supplier_payment(
                supplier=data["supplier"],
                amount=data["amount"],
                payment_date=data["payment_date"],
                payment_method=data["payment_method"],
                purchase_order=data.get("purchase_order"),
                reference_number=data.get("reference_number", ""),
                notes=data.get("notes", ""),
                user=self.request.user,
            )
            messages.success(self.request, f"Payment of ₹{data['amount']} to {data['supplier'].name} recorded.")
            return redirect(self.success_url)
        except PurchaseError as e:
            form.add_error(None, str(e))
            return self.form_invalid(form)
