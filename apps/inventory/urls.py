from django.urls import path
from . import views

app_name = "inventory"
urlpatterns = [
    path("", views.stock_levels, name="levels"),
    path("receive/", views.receive, name="receive"),
    path("adjust/", views.adjust, name="adjust"),
    path("ledger/", views.ledger, name="ledger"),
]
