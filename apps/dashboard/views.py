import datetime
from decimal import Decimal
import json
from django.db.models import F, Q, Sum
from django.shortcuts import render
from django.utils import timezone
from django.views.generic import View
from apps.accounts.permissions import CapabilityRequiredMixin
from apps.inventory.models import StockBatch
from apps.products.models import Product
from apps.purchases.models import PurchaseOrder
from apps.sales.models import Sale, SaleItem
from apps.settings_app.models import StoreSettings
from apps.suppliers.models import Supplier


class DashboardView(CapabilityRequiredMixin, View):
    capability = "dashboard.view"

    def get(self, request):
        today = timezone.localdate()
        month_start = today.replace(day=1)
        store_settings = StoreSettings.load()

        # Sales KPIs
        today_sales_qs = Sale.objects.filter(
            created_at__date=today,
            status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
        )
        today_sales_total = today_sales_qs.aggregate(t=Sum("grand_total"))["t"] or Decimal("0.00")
        today_transactions = today_sales_qs.count()

        month_sales_qs = Sale.objects.filter(
            created_at__date__gte=month_start,
            created_at__date__lte=today,
            status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
        )
        month_sales_total = month_sales_qs.aggregate(t=Sum("grand_total"))["t"] or Decimal("0.00")
        month_transactions = month_sales_qs.count()

        # Inventory Valuation (database-level calculation using F expression)
        inventory_value = StockBatch.objects.filter(quantity__gt=0).aggregate(
            v=Sum(F("quantity") * F("unit_cost"))
        )["v"] or Decimal("0.00")
        total_products_count = Product.objects.filter(is_active=True).count()

        # Low stock and expiry counts
        near_window = today + datetime.timedelta(days=store_settings.near_expiry_days)
        expired_count = StockBatch.objects.filter(expiry_date__lt=today, quantity__gt=0).count()
        near_expiry_count = StockBatch.objects.filter(
            expiry_date__gte=today, expiry_date__lte=near_window, quantity__gt=0
        ).count()

        # Stock availability with NULL-safe expiry date checking
        active_products = Product.objects.filter(is_active=True)
        low_stock_count = 0
        in_stock_products_count = 0
        for p in active_products:
            sellable = StockBatch.objects.filter(
                product=p,
                quantity__gt=0
            ).filter(Q(expiry_date__isnull=True) | Q(expiry_date__gte=today)).aggregate(
                t=Sum("quantity")
            )["t"] or 0

            if sellable > 0:
                in_stock_products_count += 1
            if sellable <= p.reorder_level:
                low_stock_count += 1

        # Purchasing KPIs
        today_purchases_qs = PurchaseOrder.objects.filter(order_date=today)
        today_purchases_total = today_purchases_qs.aggregate(t=Sum("total_amount"))["t"] or Decimal("0.00")
        supplier_outstanding = Supplier.objects.filter(is_active=True, balance__gt=0).aggregate(
            t=Sum("balance")
        )["t"] or Decimal("0.00")

        # Top 5 selling products (this month)
        top_products = SaleItem.objects.filter(
            sale__created_at__date__gte=month_start,
            sale__status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
        ).values("product__name", "product__volume_ml").annotate(
            total_qty=Sum("quantity"),
            total_rev=Sum("total_price")
        ).order_by("-total_qty")[:5]

        # Recent 8 sales transactions with prefetch for items count
        recent_sales = Sale.objects.select_related("cashier").prefetch_related("items").order_by("-created_at")[:8]

        # Chart: Last 14 days sales trend
        chart_labels = []
        chart_data = []
        for i in range(13, -1, -1):
            day = today - datetime.timedelta(days=i)
            day_total = Sale.objects.filter(
                created_at__date=day,
                status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
            ).aggregate(t=Sum("grand_total"))["t"] or Decimal("0.00")
            chart_labels.append(day.strftime("%d %b"))
            chart_data.append(float(day_total))

        # Chart: Category distribution
        cat_data = SaleItem.objects.filter(
            sale__created_at__date__gte=month_start,
            sale__status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
        ).values("product__category__name").annotate(total=Sum("total_price")).order_by("-total")[:6]

        category_labels = [c["product__category__name"] or "Other" for c in cat_data]
        category_values = [float(c["total"]) for c in cat_data]

        context = {
            "today_sales_total": today_sales_total,
            "today_transactions": today_transactions,
            "month_sales_total": month_sales_total,
            "month_transactions": month_transactions,
            "inventory_value": inventory_value,
            "total_products_count": total_products_count,
            "in_stock_products_count": in_stock_products_count,
            "low_stock_count": low_stock_count,
            "expired_count": expired_count,
            "near_expiry_count": near_expiry_count,
            "today_purchases_total": today_purchases_total,
            "supplier_outstanding": supplier_outstanding,
            "top_products": top_products,
            "recent_sales": recent_sales,
            "chart_labels_json": json.dumps(chart_labels),
            "chart_data_json": json.dumps(chart_data),
            "cat_labels_json": json.dumps(category_labels),
            "cat_values_json": json.dumps(category_values),
            "settings": store_settings,
        }
        return render(request, "dashboard/index.html", context)
