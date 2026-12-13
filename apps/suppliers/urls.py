from django.urls import path
from . import views

app_name = "suppliers"

urlpatterns = [
    path("", views.SupplierList.as_view(), name="list"),
    path("create/", views.SupplierCreate.as_view(), name="create"),
    path("<int:pk>/", views.SupplierDetail.as_view(), name="detail"),
    path("<int:pk>/edit/", views.SupplierUpdate.as_view(), name="update"),
    path("<int:pk>/toggle-status/", views.SupplierToggleStatus.as_view(), name="toggle_status"),
]
