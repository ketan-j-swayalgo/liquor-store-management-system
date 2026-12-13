from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("", views.ReportsIndexView.as_view(), name="index"),
    path("sales/", views.SalesReportView.as_view(), name="sales"),
    path("products/", views.ProductSalesReportView.as_view(), name="products"),
    path("profit-loss/", views.ProfitLossReportView.as_view(), name="profit_loss"),
    path("inventory-valuation/", views.InventoryValuationReportView.as_view(), name="inventory_valuation"),
    path("low-stock-expiry/", views.LowStockExpiryReportView.as_view(), name="low_stock_expiry"),
    path("cashier-performance/", views.CashierPerformanceReportView.as_view(), name="cashier_performance"),
    path("tax-summary/", views.TaxSummaryReportView.as_view(), name="tax_summary"),
]
