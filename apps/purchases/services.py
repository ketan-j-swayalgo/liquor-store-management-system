from decimal import Decimal
import uuid
from django.db import transaction
from django.utils import timezone
from apps.audit.models import log
from apps.inventory.services import receive_stock
from apps.inventory.models import StockMovement
from .models import GoodsReceipt, GoodsReceiptItem, PurchaseOrder, SupplierPayment


class PurchaseError(Exception):
    pass


@transaction.atomic
def process_goods_receipt(*, purchase_order, supplier_invoice_number, supplier_invoice_date=None,
                           items_data, user=None, notes=""):
    """
    items_data: list of dicts:
        {"po_item_id": int, "quantity": int, "batch_number": str, "expiry_date": date|None, "unit_cost": Decimal}
    """
    if purchase_order.status in [PurchaseOrder.Status.RECEIVED, PurchaseOrder.Status.CANCELLED]:
        raise PurchaseError(f"Cannot receive goods for purchase order with status '{purchase_order.get_status_display()}'.")

    now = timezone.now()
    grn_number = f"GRN-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    receipt = GoodsReceipt.objects.create(
        grn_number=grn_number,
        purchase_order=purchase_order,
        supplier_invoice_number=supplier_invoice_number,
        supplier_invoice_date=supplier_invoice_date,
        notes=notes,
        received_by=user,
    )

    total_received_value = Decimal("0.00")

    for item in items_data:
        qty = int(item["quantity"])
        if qty <= 0:
            continue

        po_item = purchase_order.items.select_for_update().get(pk=item["po_item_id"])
        if po_item.quantity_received + qty > po_item.quantity_ordered:
            raise PurchaseError(
                f"Cannot receive {qty} units for {po_item.product.name}. "
                f"Only {po_item.remaining_quantity} remaining out of {po_item.quantity_ordered} ordered."
            )

        unit_cost = Decimal(str(item.get("unit_cost", po_item.unit_cost)))
        batch_number = item["batch_number"].strip()
        expiry_date = item.get("expiry_date")

        # 1. Add stock batch & movement via atomic inventory service
        receive_stock(
            product=po_item.product,
            quantity=qty,
            batch_number=batch_number,
            unit_cost=unit_cost,
            expiry_date=expiry_date,
            user=user,
            kind=StockMovement.Kind.RECEIPT,
            reference=grn_number,
        )

        # 2. Record goods receipt item
        GoodsReceiptItem.objects.create(
            goods_receipt=receipt,
            po_item=po_item,
            product=po_item.product,
            batch_number=batch_number,
            expiry_date=expiry_date,
            quantity=qty,
            unit_cost=unit_cost,
        )

        # 3. Update PO item received quantity
        po_item.quantity_received += qty
        po_item.save(update_fields=["quantity_received"])

        total_received_value += Decimal(qty) * unit_cost

    # Update PO status
    all_items = purchase_order.items.all()
    all_received = all(i.quantity_received >= i.quantity_ordered for i in all_items)
    any_received = any(i.quantity_received > 0 for i in all_items)

    if all_received:
        purchase_order.status = PurchaseOrder.Status.RECEIVED
    elif any_received:
        purchase_order.status = PurchaseOrder.Status.PARTIAL
    purchase_order.save(update_fields=["status", "updated_at"])

    # Update supplier balance
    supplier = purchase_order.supplier
    supplier.balance += total_received_value
    supplier.save(update_fields=["balance", "updated_at"])

    log(user, "purchase.receive", receipt, f"PO={purchase_order.po_number}, GRN={grn_number}, Value={total_received_value}")
    return receipt


@transaction.atomic
def record_supplier_payment(*, supplier, amount, payment_date, payment_method,
                            purchase_order=None, reference_number="", notes="", user=None):
    if amount <= Decimal("0.00"):
        raise PurchaseError("Payment amount must be greater than zero.")

    now = timezone.now()
    payment_number = f"PAY-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    payment = SupplierPayment.objects.create(
        payment_number=payment_number,
        supplier=supplier,
        purchase_order=purchase_order,
        payment_date=payment_date,
        amount=amount,
        payment_method=payment_method,
        reference_number=reference_number,
        notes=notes,
        created_by=user,
    )

    supplier.balance -= amount
    supplier.save(update_fields=["balance", "updated_at"])

    log(user, "supplier.payment", payment, f"Supplier={supplier.name}, Amount={amount}")
    return payment
