from django.urls import path
from . import views

app_name = "purchases"

urlpatterns = [
    path("", views.PurchaseOrderList.as_view(), name="list"),
    path("create/", views.PurchaseOrderCreate.as_view(), name="create"),
    path("<int:pk>/", views.PurchaseOrderDetail.as_view(), name="detail"),
    path("<int:pk>/receive/", views.PurchaseOrderReceive.as_view(), name="receive"),
    path("<int:pk>/cancel/", views.PurchaseOrderCancel.as_view(), name="cancel"),
    path("payments/", views.SupplierPaymentList.as_view(), name="payment_list"),
    path("payments/create/", views.SupplierPaymentCreate.as_view(), name="payment_create"),
]
