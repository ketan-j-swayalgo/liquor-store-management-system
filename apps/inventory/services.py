"""All stock changes go through here: atomic, row-locked, audited."""
from django.db import transaction
from django.utils import timezone
from apps.audit.models import log
from apps.settings_app.models import StoreSettings
from .models import StockBatch, StockMovement


class StockError(Exception):
    pass


@transaction.atomic
def receive_stock(*, product, quantity, batch_number, unit_cost, expiry_date=None, user=None,
                  kind=StockMovement.Kind.RECEIPT, reference=""):
    if quantity <= 0:
        raise StockError("Quantity must be positive.")
    if product.tracks_expiry and not expiry_date:
        raise StockError("Expiry date is required for this product.")
    if not product.is_active:
        raise StockError("Product is archived.")
    batch, created = StockBatch.objects.select_for_update().get_or_create(
        product=product, batch_number=batch_number,
        defaults={"unit_cost": unit_cost, "expiry_date": expiry_date, "quantity": 0})
    if not created and batch.expiry_date != expiry_date:
        raise StockError("Batch already exists with a different expiry date.")
    batch.quantity += quantity
    batch.save(update_fields=["quantity"])
    mv = StockMovement.objects.create(product=product, batch=batch, kind=kind, quantity=quantity,
                                      reference=reference, user=user)
    return mv


@transaction.atomic
def adjust_stock(*, batch, delta, reason, user, kind=StockMovement.Kind.ADJUSTMENT):
    if not reason or not reason.strip():
        raise StockError("A reason is required for stock adjustments.")
    if delta == 0:
        raise StockError("Adjustment cannot be zero.")
    batch = StockBatch.objects.select_for_update().get(pk=batch.pk)
    if batch.quantity + delta < 0 and not StoreSettings.load().allow_negative_stock:
        raise StockError("Adjustment would result in negative stock.")
    batch.quantity += delta
    batch.save(update_fields=["quantity"])
    mv = StockMovement.objects.create(product=batch.product, batch=batch, kind=kind, quantity=delta,
                                      reason=reason.strip(), user=user)
    log(user, f"stock.{kind}", batch, f"delta={delta}; {reason}")
    return mv


@transaction.atomic
def deduct_stock(*, product, quantity, reference, user=None):
    """Sell `quantity` units FEFO from non-expired batches. Locks rows so concurrent
    sales on PostgreSQL cannot oversell; refuses duplicate deduction per reference."""
    if quantity <= 0:
        raise StockError("Quantity must be positive.")
    if StockMovement.objects.filter(product=product, kind=StockMovement.Kind.SALE, reference=reference).exists():
        raise StockError("Stock already deducted for this reference.")
    today = timezone.localdate()
    batches = list(StockBatch.objects.select_for_update().filter(product=product, quantity__gt=0)
                   .exclude(expiry_date__lt=today).order_by("expiry_date", "received_at"))
    if sum(b.quantity for b in batches) < quantity:
        raise StockError(f"Insufficient non-expired stock for {product.name}.")
    remaining = quantity
    for b in batches:
        take = min(b.quantity, remaining)
        b.quantity -= take
        b.save(update_fields=["quantity"])
        StockMovement.objects.create(product=product, batch=b, kind=StockMovement.Kind.SALE,
                                     quantity=-take, reference=reference, user=user)
        remaining -= take
        if remaining == 0:
            break
