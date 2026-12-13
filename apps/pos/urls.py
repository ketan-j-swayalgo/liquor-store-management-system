from django.urls import path
from . import views

app_name = "pos"

urlpatterns = [
    path("", views.POSBillingView.as_view(), name="terminal"),
    path("api/search/", views.pos_search_product, name="search"),
    path("api/checkout/", views.pos_checkout, name="checkout"),
]
