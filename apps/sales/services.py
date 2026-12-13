from decimal import Decimal
import uuid
from django.db import models, transaction
from django.utils import timezone
from apps.audit.models import log
from apps.inventory.models import StockMovement
from apps.inventory.services import StockError, deduct_stock, receive_stock
from apps.settings_app.models import StoreSettings
from .models import Sale, SaleItem, SaleReturn, SaleReturnItem


class SaleError(Exception):
    pass


def verify_sales_compliance():
    """Verify state liquor store compliance rules (e.g., permitted operating hours)."""
    settings = StoreSettings.load()
    now_time = timezone.localtime().time()

    if settings.sales_start_time and settings.sales_end_time:
        if settings.sales_start_time == settings.sales_end_time:
            return  # Configured for 24-hour open operation
        if settings.sales_start_time <= settings.sales_end_time:
            if not (settings.sales_start_time <= now_time <= settings.sales_end_time):
                raise SaleError(
                    f"Sales blocked: Outside permitted liquor sales hours "
                    f"({settings.sales_start_time.strftime('%I:%M %p')} to {settings.sales_end_time.strftime('%I:%M %p')})."
                )
        else:
            # Over midnight window
            if not (now_time >= settings.sales_start_time or now_time <= settings.sales_end_time):
                raise SaleError(
                    f"Sales blocked: Outside permitted liquor sales hours "
                    f"({settings.sales_start_time.strftime('%I:%M %p')} to {settings.sales_end_time.strftime('%I:%M %p')})."
                )


@transaction.atomic
def process_sale_checkout(*, cashier, items_data, payment_method, customer=None,
                          customer_name="", discount_amount=Decimal("0.00"),
                          amount_tendered=Decimal("0.00"), payment_reference="",
                          notes="", age_verified=True, skip_hours_check=False):
    """
    Atomic checkout:
    1. Validates legal compliance (hours & age confirmation).
    2. Generates unique invoice number.
    3. Deducts stock per product via FEFO (locks rows, prevents overselling & expired items).
    4. Creates Sale and SaleItem records.
    """
    if not skip_hours_check:
        verify_sales_compliance()

    if not age_verified:
        settings = StoreSettings.load()
        raise SaleError(f"Customer age verification required (Minimum legal drinking age: {settings.minimum_purchase_age}).")

    if not items_data:
        raise SaleError("Cart is empty.")

    settings = StoreSettings.load()
    prefix = settings.invoice_prefix or "INV"
    today_str = timezone.localdate().strftime("%Y%m%d")
    invoice_number = f"{prefix}-{today_str}-{uuid.uuid4().hex[:6].upper()}"

    subtotal = Decimal("0.00")
    total_tax = Decimal("0.00")
    sale_items_to_create = []

    # First pass: validate items and deduct stock atomically
    for item in items_data:
        product = item["product"]
        qty = int(item["quantity"])
        if qty <= 0:
            raise SaleError(f"Invalid quantity for {product.name}.")

        if not product.is_active:
            raise SaleError(f"Product '{product.name}' is archived.")

        # Unit selling price
        unit_price = Decimal(str(item.get("unit_price", product.selling_price)))
        tax_rate = product.tax_rate.rate_percent if product.tax_rate else Decimal("0.00")
        line_item_subtotal = unit_price * Decimal(qty)
        line_tax = (line_item_subtotal * tax_rate) / Decimal("100")
        line_discount = Decimal(str(item.get("discount", "0.00")))
        line_total = line_item_subtotal + line_tax - line_discount

        subtotal += line_item_subtotal
        total_tax += line_tax

        # Deduct stock atomically via FEFO
        try:
            deduct_stock(product=product, quantity=qty, reference=invoice_number, user=cashier)
        except StockError as se:
            raise SaleError(str(se))

        # Capture latest/current purchase price for COGS
        cost_price = product.purchase_price

        sale_items_to_create.append({
            "product": product,
            "quantity": qty,
            "unit_price": unit_price,
            "cost_price": cost_price,
            "tax_rate": tax_rate,
            "tax_amount": line_tax,
            "discount_amount": line_discount,
            "total_price": line_total,
        })

    grand_total = subtotal + total_tax - discount_amount
    if grand_total < Decimal("0.00"):
        grand_total = Decimal("0.00")

    # If amount_tendered was not entered or zero, assume exact payment
    if amount_tendered <= Decimal("0.00"):
        amount_tendered = grand_total

    change_due = Decimal("0.00")
    if payment_method == Sale.PaymentMethod.CASH and amount_tendered >= grand_total:
        change_due = amount_tendered - grand_total

    sale = Sale.objects.create(
        invoice_number=invoice_number,
        cashier=cashier,
        customer=customer,
        customer_name=customer_name or (customer.name if customer else "Walk-in Customer"),
        subtotal=subtotal,
        discount_amount=discount_amount,
        tax_amount=total_tax,
        grand_total=grand_total,
        payment_method=payment_method,
        payment_reference=payment_reference,
        amount_tendered=amount_tendered,
        change_due=change_due,
        status=Sale.Status.COMPLETED,
        notes=notes,
    )

    for item_data in sale_items_to_create:
        SaleItem.objects.create(sale=sale, **item_data)

    log(cashier, "sale.create", sale, f"Inv={invoice_number}, Total={grand_total}, Method={payment_method}")
    return sale


@transaction.atomic
def process_sale_return(*, original_sale, items_to_return, processed_by,
                        reason, refund_method=SaleReturn.RefundMethod.CASH, notes=""):
    """
    items_to_return: list of dicts:
        {"sale_item_id": int, "quantity": int, "restock": bool}
    """
    if original_sale.status in [Sale.Status.RETURNED, Sale.Status.CANCELLED]:
        raise SaleError("This sale is already returned or cancelled.")

    now = timezone.now()
    return_number = f"RET-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    total_refund = Decimal("0.00")
    return_records = []

    for item in items_to_return:
        qty = int(item["quantity"])
        if qty <= 0:
            continue

        sale_item = original_sale.items.select_for_update().get(pk=item["sale_item_id"])
        
        # Calculate already returned qty
        prev_returned = SaleReturnItem.objects.filter(sale_item=sale_item).aggregate(
            t=models.Sum("quantity_returned")
        )["t"] or 0

        if prev_returned + qty > sale_item.quantity:
            raise SaleError(
                f"Cannot return {qty} of {sale_item.product.name}. "
                f"Already returned {prev_returned} of {sale_item.quantity} purchased."
            )

        unit_refund = (sale_item.total_price / Decimal(sale_item.quantity)) * Decimal(qty)
        total_refund += unit_refund
        restock = bool(item.get("restock", True))

        # If restock is True, put items back into inventory
        if restock:
            receive_stock(
                product=sale_item.product,
                quantity=qty,
                batch_number=f"RET-{uuid.uuid4().hex[:6].upper()}",
                unit_cost=sale_item.cost_price,
                user=processed_by,
                kind=StockMovement.Kind.RETURN,
                reference=return_number,
            )

        return_records.append({
            "sale_item": sale_item,
            "product": sale_item.product,
            "quantity_returned": qty,
            "refund_price": unit_refund,
            "restocked": restock,
        })

    if not return_records:
        raise SaleError("No items selected for return.")

    sale_return = SaleReturn.objects.create(
        return_number=return_number,
        original_sale=original_sale,
        processed_by=processed_by,
        reason=reason,
        refund_amount=total_refund,
        refund_payment_method=refund_method,
        notes=notes,
    )

    for rec in return_records:
        SaleReturnItem.objects.create(sale_return=sale_return, **rec)

    # Check if fully or partially returned
    total_sale_qty = sum(i.quantity for i in original_sale.items.all())
    all_returned_qty = (
        SaleReturnItem.objects.filter(sale_return__original_sale=original_sale)
        .aggregate(t=models.Sum("quantity_returned"))["t"] or 0
    )

    if all_returned_qty >= total_sale_qty:
        original_sale.status = Sale.Status.RETURNED
    else:
        original_sale.status = Sale.Status.PARTIAL_RETURN
    original_sale.save(update_fields=["status", "updated_at"])

    log(processed_by, "sale.return", sale_return, f"Sale={original_sale.invoice_number}, Refund={total_refund}")
    return sale_return
