import datetime
from decimal import Decimal
from django.db.models import Avg, Count, Sum
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.generic import View
from apps.accounts.permissions import CapabilityRequiredMixin
from apps.expenses.models import Expense
from apps.inventory.models import StockBatch
from apps.products.models import Product
from apps.sales.models import Sale, SaleItem, SaleReturn
from apps.settings_app.models import StoreSettings
from .services import (
    export_to_excel,
    get_inventory_valuation_data,
    get_product_sales_data,
    get_profit_loss_data,
    get_sales_report_data,
)


def parse_date_range(request):
    today = timezone.localdate()
    start_str = request.GET.get("start_date")
    end_str = request.GET.get("end_date")

    if start_str:
        try:
            start_date = datetime.datetime.strptime(start_str, "%Y-%m-%d").date()
        except ValueError:
            start_date = today.replace(day=1)
    else:
        start_date = today.replace(day=1)  # Default: start of current month

    if end_str:
        try:
            end_date = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
        except ValueError:
            end_date = today
    else:
        end_date = today

    return start_date, end_date


class ReportsIndexView(CapabilityRequiredMixin, View):
    capability = "report.view"

    def get(self, request):
        return render(request, "reports/index.html")


class SalesReportView(CapabilityRequiredMixin, View):
    capability = "report.view"

    def get(self, request):
        start_date, end_date = parse_date_range(request)
        data = get_sales_report_data(start_date, end_date)

        if request.GET.get("export") == "excel":
            headers = ["Invoice #", "Date & Time", "Cashier", "Customer", "Subtotal (₹)", "Tax (₹)", "Discount (₹)", "Total (₹)", "Payment Method", "Status"]
            rows = []
            for s in data["sales"]:
                rows.append([
                    s.invoice_number,
                    s.created_at.strftime("%Y-%m-%d %H:%M"),
                    s.cashier.username,
                    s.customer_name,
                    float(s.subtotal),
                    float(s.tax_amount),
                    float(s.discount_amount),
                    float(s.grand_total),
                    s.get_payment_method_display(),
                    s.get_status_display(),
                ])
            xlsx = export_to_excel(f"Sales Report ({start_date} to {end_date})", headers, rows)
            resp = HttpResponse(xlsx, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = f'attachment; filename="sales_report_{start_date}_{end_date}.xlsx"'
            return resp

        return render(request, "reports/sales_report.html", {
            "start_date": start_date,
            "end_date": end_date,
            "data": data,
            "settings": StoreSettings.load(),
        })


class ProductSalesReportView(CapabilityRequiredMixin, View):
    capability = "report.view"

    def get(self, request):
        start_date, end_date = parse_date_range(request)
        items = get_product_sales_data(start_date, end_date)

        if request.GET.get("export") == "excel":
            headers = ["Product Name", "SKU", "Category", "Quantity Sold", "Revenue (₹)", "Tax Collected (₹)"]
            rows = []
            for i in items:
                rows.append([
                    i["product__name"],
                    i["product__sku"],
                    i["product__category__name"] or "N/A",
                    i["total_quantity"],
                    float(i["total_revenue"]),
                    float(i["total_tax"]),
                ])
            xlsx = export_to_excel(f"Product Sales Report ({start_date} to {end_date})", headers, rows)
            resp = HttpResponse(xlsx, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = f'attachment; filename="product_sales_{start_date}_{end_date}.xlsx"'
            return resp

        return render(request, "reports/product_sales.html", {
            "start_date": start_date,
            "end_date": end_date,
            "items": items,
            "total_qty": sum(i["total_quantity"] for i in items),
            "total_rev": sum(i["total_revenue"] for i in items),
        })


class ProfitLossReportView(CapabilityRequiredMixin, View):
    capability = "report.financial"

    def get(self, request):
        start_date, end_date = parse_date_range(request)
        data = get_profit_loss_data(start_date, end_date)

        if request.GET.get("export") == "excel":
            headers = ["Financial Metric", "Amount (₹)"]
            rows = [
                ["Gross Sales Revenue", float(data["total_revenue"])],
                ["Less: Taxes Collected", float(data["tax_collected"])],
                ["Net Revenue (Excl. Taxes)", float(data["net_revenue_ex_tax"])],
                ["Less: Cost of Goods Sold (COGS)", float(data["cogs"])],
                ["Gross Profit", float(data["gross_profit"])],
                ["Gross Margin %", f"{data['gross_margin_pct']:.2f}%"],
                ["Operating Expenses", float(data["total_expenses"])],
                ["Net Profit", float(data["net_profit"])],
                ["Net Profit Margin %", f"{data['net_margin_pct']:.2f}%"],
            ]
            xlsx = export_to_excel(f"Profit and Loss ({start_date} to {end_date})", headers, rows)
            resp = HttpResponse(xlsx, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = f'attachment; filename="profit_loss_{start_date}_{end_date}.xlsx"'
            return resp

        return render(request, "reports/profit_loss.html", {
            "start_date": start_date,
            "end_date": end_date,
            "data": data,
        })


class InventoryValuationReportView(CapabilityRequiredMixin, View):
    capability = "report.view"

    def get(self, request):
        data = get_inventory_valuation_data()

        if request.GET.get("export") == "excel":
            headers = ["Product Name", "SKU", "Category", "Batch #", "Expiry Date", "Qty", "Unit Cost (₹)", "Selling Price (₹)", "Cost Value (₹)", "Retail Value (₹)", "Expired"]
            rows = []
            for b in data["batches"]:
                rows.append([
                    b["product_name"],
                    b["sku"],
                    b["category"],
                    b["batch_number"],
                    str(b["expiry_date"]) if b["expiry_date"] else "N/A",
                    b["quantity"],
                    float(b["unit_cost"]),
                    float(b["selling_price"]),
                    float(b["cost_valuation"]),
                    float(b["retail_valuation"]),
                    "YES" if b["is_expired"] else "No",
                ])
            xlsx = export_to_excel("Inventory Valuation Report", headers, rows)
            resp = HttpResponse(xlsx, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = 'attachment; filename="inventory_valuation.xlsx"'
            return resp

        return render(request, "reports/inventory_valuation.html", {"data": data})


class LowStockExpiryReportView(CapabilityRequiredMixin, View):
    capability = "report.view"

    def get(self, request):
        today = timezone.localdate()
        settings = StoreSettings.load()
        near_window = today + datetime.timedelta(days=settings.near_expiry_days)

        active_products = Product.objects.filter(is_active=True).select_related("category")
        low_stock_list = []
        for p in active_products:
            sellable = StockBatch.objects.filter(product=p, quantity__gt=0).exclude(expiry_date__lt=today).aggregate(
                t=Sum("quantity")
            )["t"] or 0
            if sellable <= p.reorder_level:
                low_stock_list.append({
                    "product": p,
                    "current_stock": sellable,
                    "reorder_level": p.reorder_level,
                })

        expired_batches = StockBatch.objects.filter(expiry_date__lt=today, quantity__gt=0).select_related("product")
        near_expiry_batches = StockBatch.objects.filter(expiry_date__gte=today, expiry_date__lte=near_window, quantity__gt=0).select_related("product")

        return render(request, "reports/low_stock_expiry.html", {
            "low_stock_list": low_stock_list,
            "expired_batches": expired_batches,
            "near_expiry_batches": near_expiry_batches,
            "today": today,
            "near_days": settings.near_expiry_days,
        })


class CashierPerformanceReportView(CapabilityRequiredMixin, View):
    capability = "report.view"

    def get(self, request):
        start_date, end_date = parse_date_range(request)
        perf = Sale.objects.filter(
            created_at__date__gte=start_date,
            created_at__date__lte=end_date,
            status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
        ).values("cashier__username").annotate(
            total_sales=Sum("grand_total"),
            total_transactions=Count("id"),
            avg_ticket=Avg("grand_total")
        ).order_by("-total_sales")

        return render(request, "reports/cashier_performance.html", {
            "start_date": start_date,
            "end_date": end_date,
            "performance": perf,
        })


class TaxSummaryReportView(CapabilityRequiredMixin, View):
    capability = "report.financial"

    def get(self, request):
        start_date, end_date = parse_date_range(request)
        items = SaleItem.objects.filter(
            sale__created_at__date__gte=start_date,
            sale__created_at__date__lte=end_date,
            sale__status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
        ).values("tax_rate").annotate(
            taxable_amount=Sum("total_price") - Sum("tax_amount"),
            tax_amount=Sum("tax_amount"),
            item_count=Sum("quantity")
        ).order_by("tax_rate")

        total_taxable = sum(i["taxable_amount"] for i in items)
        total_tax = sum(i["tax_amount"] for i in items)

        return render(request, "reports/tax_summary.html", {
            "start_date": start_date,
            "end_date": end_date,
            "items": items,
            "total_taxable": total_taxable,
            "total_tax": total_tax,
        })
