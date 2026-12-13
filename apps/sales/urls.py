from django.urls import path
from . import views

app_name = "sales"

urlpatterns = [
    path("", views.SaleList.as_view(), name="list"),
    path("<int:pk>/", views.SaleDetail.as_view(), name="detail"),
    path("<int:pk>/return/", views.SaleReturnView.as_view(), name="return"),
    path("<int:pk>/receipt/", views.SaleThermalReceipt.as_view(), name="thermal_receipt"),
    path("<int:pk>/pdf/", views.SalePDFInvoice.as_view(), name="pdf_invoice"),
    path("daily-closing/", views.DailyClosingReport.as_view(), name="daily_closing"),
]
