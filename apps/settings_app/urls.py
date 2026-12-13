from django.urls import path
from . import views

app_name = "settings_app"

urlpatterns = [
    path("", views.SettingsView.as_view(), name="settings"),
    path("tax-rates/create/", views.TaxRateCreateView.as_view(), name="tax_create"),
    path("tax-rates/<int:pk>/toggle/", views.TaxRateToggleView.as_view(), name="tax_toggle"),
]
