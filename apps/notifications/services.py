import datetime
from django.db.models import Sum
from django.utils import timezone
from apps.inventory.models import StockBatch
from apps.products.models import Product
from apps.purchases.models import PurchaseOrder
from apps.settings_app.models import StoreSettings
from apps.suppliers.models import Supplier
from .models import Notification


def sync_system_notifications():
    """
    Scans the system and creates fresh notifications for alerts that need attention.
    Uses dedup_key formatted with current date/reference to avoid generating duplicate entries.
    """
    settings = StoreSettings.load()
    today = timezone.localdate()
    today_str = today.strftime("%Y-%m-%d")

    # 1. Low stock alerts
    active_products = Product.objects.filter(is_active=True).select_related("category")
    for p in active_products:
        sellable = StockBatch.objects.filter(product=p, quantity__gt=0).exclude(expiry_date__lt=today).aggregate(
            t=Sum("quantity")
        )["t"] or 0
        if sellable <= p.reorder_level:
            dedup = f"low_stock_{p.id}_{today_str}"
            if not Notification.objects.filter(dedup_key=dedup).exists():
                Notification.objects.create(
                    dedup_key=dedup,
                    notification_type=Notification.Type.LOW_STOCK,
                    title=f"Low Stock: {p.name}",
                    message=f"Only {sellable} units remaining in stock (Reorder level is {p.reorder_level}).",
                    link=f"/products/{p.id}/",
                )

    # 2. Expired stock alerts
    expired_batches = StockBatch.objects.filter(expiry_date__lt=today, quantity__gt=0).select_related("product")
    for b in expired_batches:
        dedup = f"expired_{b.id}_{today_str}"
        if not Notification.objects.filter(dedup_key=dedup).exists():
            Notification.objects.create(
                dedup_key=dedup,
                notification_type=Notification.Type.EXPIRED,
                title=f"Expired Stock: {b.product.name}",
                message=f"Batch {b.batch_number} with {b.quantity} units expired on {b.expiry_date}. Must be removed from sale.",
                link=f"/inventory/levels/",
            )

    # 3. Near-expiry stock alerts
    near_window = today + datetime.timedelta(days=settings.near_expiry_days)
    near_batches = StockBatch.objects.filter(expiry_date__gte=today, expiry_date__lte=near_window, quantity__gt=0).select_related("product")
    for b in near_batches:
        dedup = f"near_exp_{b.id}_{today_str}"
        if not Notification.objects.filter(dedup_key=dedup).exists():
            days_left = (b.expiry_date - today).days
            Notification.objects.create(
                dedup_key=dedup,
                notification_type=Notification.Type.NEAR_EXPIRY,
                title=f"Near Expiry: {b.product.name}",
                message=f"Batch {b.batch_number} ({b.quantity} units) expires in {days_left} days on {b.expiry_date}.",
                link=f"/inventory/levels/",
            )

    # 4. Pending purchase orders
    pending_pos = PurchaseOrder.objects.filter(status__in=[PurchaseOrder.Status.ORDERED, PurchaseOrder.Status.PARTIAL])
    for po in pending_pos:
        dedup = f"po_pending_{po.id}_{today_str}"
        if not Notification.objects.filter(dedup_key=dedup).exists():
            Notification.objects.create(
                dedup_key=dedup,
                notification_type=Notification.Type.PENDING_PO,
                title=f"Pending Delivery: {po.po_number}",
                message=f"PO from {po.supplier.name} for ₹{po.total_amount} is awaiting goods receipt.",
                link=f"/purchases/{po.id}/",
            )

    # 5. Outstanding supplier balances
    suppliers_due = Supplier.objects.filter(is_active=True, balance__gt=0)
    for sup in suppliers_due:
        dedup = f"sup_due_{sup.id}_{today_str}"
        if not Notification.objects.filter(dedup_key=dedup).exists():
            Notification.objects.create(
                dedup_key=dedup,
                notification_type=Notification.Type.SUPPLIER_DUE,
                title=f"Payment Due: {sup.name}",
                message=f"Outstanding balance of ₹{sup.balance} pending payment ({sup.payment_terms}).",
                link=f"/suppliers/{sup.id}/",
            )
