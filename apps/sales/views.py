import io
from decimal import Decimal
from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import DetailView, ListView, View
from apps.accounts.permissions import CapabilityRequiredMixin, can
from apps.audit.models import log
from apps.settings_app.models import StoreSettings
from .models import Sale, SaleItem, SaleReturn, SaleReturnItem
from .services import SaleError, process_sale_return


class SaleList(CapabilityRequiredMixin, ListView):
    capability = "sale.view"
    model = Sale
    paginate_by = 25
    template_name = "sales/list.html"
    context_object_name = "sales"

    def get_queryset(self):
        qs = Sale.objects.select_related("cashier", "customer").prefetch_related("items")
        user = self.request.user
        # If cashier without view_all_sales permission, only see own sales
        if user.effective_role == "cashier":
            qs = qs.filter(cashier=user)

        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(invoice_number__icontains=q) | Q(customer_name__icontains=q) | Q(payment_reference__icontains=q))

        start_date = self.request.GET.get("start_date")
        end_date = self.request.GET.get("end_date")
        if start_date:
            qs = qs.filter(created_at__date__gte=start_date)
        if end_date:
            qs = qs.filter(created_at__date__lte=end_date)

        method = self.request.GET.get("payment_method")
        if method:
            qs = qs.filter(payment_method=method)

        status = self.request.GET.get("status")
        if status:
            qs = qs.filter(status=status)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["payment_methods"] = Sale.PaymentMethod.choices
        ctx["statuses"] = Sale.Status.choices
        ctx["can_refund"] = can(self.request.user, "sale.refund")
        return ctx


class SaleDetail(CapabilityRequiredMixin, DetailView):
    capability = "sale.view"
    model = Sale
    template_name = "sales/detail.html"
    context_object_name = "sale"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["items"] = self.object.items.select_related("product").all()
        ctx["returns"] = self.object.returns.prefetch_related("items__product").all()
        ctx["can_refund"] = can(self.request.user, "sale.refund")
        ctx["settings"] = StoreSettings.load()
        return ctx


class SaleReturnView(CapabilityRequiredMixin, View):
    capability = "sale.refund"

    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        if sale.status in [Sale.Status.RETURNED, Sale.Status.CANCELLED]:
            messages.warning(request, "This invoice is already fully returned or cancelled.")
            return redirect("sales:detail", pk=pk)

        items_with_balance = []
        for item in sale.items.select_related("product").all():
            returned_qty = SaleReturnItem.objects.filter(sale_item=item).aggregate(
                t=Sum("quantity_returned")
            )["t"] or 0
            remaining = item.quantity - returned_qty
            if remaining > 0:
                items_with_balance.append({
                    "item": item,
                    "remaining": remaining,
                    "returned": returned_qty,
                })

        return render(request, "sales/return_form.html", {
            "sale": sale,
            "items": items_with_balance,
            "refund_methods": SaleReturn.RefundMethod.choices,
        })

    def post(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        reason = request.POST.get("reason", "").strip()
        refund_method = request.POST.get("refund_payment_method", "cash")
        notes = request.POST.get("notes", "").strip()

        item_ids = request.POST.getlist("sale_item_id[]")
        quantities = request.POST.getlist("return_qty[]")
        restock_flags = request.POST.getlist("restock[]")

        items_to_return = []
        for i_id, q_str in zip(item_ids, quantities):
            try:
                qty = int(q_str)
            except (ValueError, TypeError):
                continue
            if qty <= 0:
                continue

            restock = (i_id in restock_flags)
            items_to_return.append({
                "sale_item_id": int(i_id),
                "quantity": qty,
                "restock": restock,
            })

        if not items_to_return:
            messages.error(request, "Please enter at least one item quantity to return.")
            return redirect("sales:return", pk=pk)

        if not reason:
            messages.error(request, "Please specify a return reason.")
            return redirect("sales:return", pk=pk)

        try:
            sale_return = process_sale_return(
                original_sale=sale,
                items_to_return=items_to_return,
                processed_by=request.user,
                reason=reason,
                refund_method=refund_method,
                notes=notes,
            )
            messages.success(request, f"Return {sale_return.return_number} processed. Refund: ₹{sale_return.refund_amount}")
            return redirect("sales:detail", pk=pk)
        except SaleError as e:
            messages.error(request, f"Return error: {e}")
            return redirect("sales:return", pk=pk)


class DailyClosingReport(CapabilityRequiredMixin, View):
    capability = "report.view"

    def get(self, request):
        target_date_str = request.GET.get("date")
        if target_date_str:
            try:
                target_date = timezone.datetime.strptime(target_date_str, "%Y-%m-%d").date()
            except ValueError:
                target_date = timezone.localdate()
        else:
            target_date = timezone.localdate()

        sales = Sale.objects.filter(created_at__date=target_date, status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN])
        total_sales = sales.aggregate(t=Sum("grand_total"))["t"] or Decimal("0.00")
        total_tax = sales.aggregate(t=Sum("tax_amount"))["t"] or Decimal("0.00")
        total_discount = sales.aggregate(t=Sum("discount_amount"))["t"] or Decimal("0.00")
        count = sales.count()

        # By payment method
        by_method = sales.values("payment_method").annotate(total=Sum("grand_total"), count=Count("id")).order_by("-total")

        # Cashiers
        by_cashier = sales.values("cashier__username").annotate(total=Sum("grand_total"), count=Count("id")).order_by("-total")

        # Returns on this date
        returns = SaleReturn.objects.filter(return_date__date=target_date)
        total_returns = returns.aggregate(t=Sum("refund_amount"))["t"] or Decimal("0.00")

        net_sales = total_sales - total_returns

        return render(request, "sales/daily_closing.html", {
            "target_date": target_date,
            "total_sales": total_sales,
            "total_tax": total_tax,
            "total_discount": total_discount,
            "count": count,
            "by_method": by_method,
            "by_cashier": by_cashier,
            "total_returns": total_returns,
            "net_sales": net_sales,
            "settings": StoreSettings.load(),
        })


class SaleThermalReceipt(CapabilityRequiredMixin, View):
    capability = "sale.view"

    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        return render(request, "sales/receipt_thermal.html", {
            "sale": sale,
            "items": sale.items.select_related("product").all(),
            "settings": StoreSettings.load(),
        })


class SalePDFInvoice(CapabilityRequiredMixin, View):
    capability = "sale.view"

    def get(self, request, pk):
        sale = get_object_or_404(Sale, pk=pk)
        settings = StoreSettings.load()

        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        elements = []
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "TitleStyle",
            parent=styles["Heading1"],
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#1e293b"),
            alignment=1, # Center
        )
        subtitle_style = ParagraphStyle(
            "SubTitleStyle",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#64748b"),
            alignment=1,
        )
        normal_style = styles["Normal"]
        bold_style = ParagraphStyle("Bold", parent=styles["Normal"], fontName="Helvetica-Bold")

        # Header
        elements.append(Paragraph(f"<b>{settings.store_name}</b>", title_style))
        if settings.address:
            elements.append(Paragraph(settings.address, subtitle_style))
        if settings.license_number:
            elements.append(Paragraph(f"License / GSTIN: {settings.license_number} | Ph: {settings.phone}", subtitle_style))
        elements.append(Spacer(1, 15))

        # Invoice metadata table
        meta_data = [
            [
                Paragraph(f"<b>Invoice #:</b> {sale.invoice_number}<br/><b>Date:</b> {sale.created_at.strftime('%d-%b-%Y %I:%M %p')}<br/><b>Cashier:</b> {sale.cashier.username}", normal_style),
                Paragraph(f"<b>Customer:</b> {sale.customer_name}<br/><b>Payment Method:</b> {sale.get_payment_method_display()}<br/><b>Status:</b> {sale.get_status_display()}", normal_style)
            ]
        ]
        meta_table = Table(meta_data, colWidths=[260, 260])
        meta_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        elements.append(meta_table)
        elements.append(Spacer(1, 15))

        # Items Table
        items_data = [["Item Description", "Qty", "Rate (₹)", "Tax %", "Total (₹)"]]
        for item in sale.items.select_related("product").all():
            items_data.append([
                Paragraph(f"{item.product.name} ({item.product.volume_ml}ml)", normal_style),
                str(item.quantity),
                f"₹{item.unit_price:.2f}",
                f"{item.tax_rate}%",
                f"₹{item.total_price:.2f}",
            ])

        # Summary Rows
        items_data.append(["", "", "", "Subtotal:", f"₹{sale.subtotal:.2f}"])
        if sale.discount_amount > Decimal("0.00"):
            items_data.append(["", "", "", "Discount:", f"-₹{sale.discount_amount:.2f}"])
        items_data.append(["", "", "", "Total Tax:", f"₹{sale.tax_amount:.2f}"])
        items_data.append(["", "", "", "Grand Total:", f"₹{sale.grand_total:.2f}"])

        items_table = Table(items_data, colWidths=[240, 50, 70, 70, 90])
        items_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -5), 0.5, colors.HexColor("#e2e8f0")),
            ("FONTNAME", (3, -4), (-1, -1), "Helvetica-Bold"),
            ("LINEABOVE", (3, -1), (4, -1), 1, colors.HexColor("#1e293b")),
        ]))
        elements.append(items_table)
        elements.append(Spacer(1, 20))

        # Statutory Warning & Footer
        warning = Paragraph("<b>STATUTORY WARNING: ALCOHOL CONSUMPTION IS INJURIOUS TO HEALTH. BE SAFE - DON'T DRINK AND DRIVE.</b>", subtitle_style)
        elements.append(warning)
        elements.append(Spacer(1, 10))
        footer = Paragraph("Thank you for your visit. Please retain this bill for any authorized inquiries.", subtitle_style)
        elements.append(footer)

        doc.build(elements)
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="{sale.invoice_number}.pdf"'
        return response
