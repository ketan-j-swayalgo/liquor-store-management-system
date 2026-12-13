from django import forms
from .models import StoreSettings, TaxRate


class StoreSettingsForm(forms.ModelForm):
    class Meta:
        model = StoreSettings
        fields = [
            "store_name", "license_number", "phone", "address",
            "currency_symbol", "invoice_prefix", "minimum_purchase_age",
            "default_low_stock_threshold", "near_expiry_days", "allow_negative_stock",
            "sales_start_time", "sales_end_time",
        ]
        widgets = {
            "store_name": forms.TextInput(attrs={"class": "form-control"}),
            "license_number": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "currency_symbol": forms.TextInput(attrs={"class": "form-control"}),
            "invoice_prefix": forms.TextInput(attrs={"class": "form-control"}),
            "minimum_purchase_age": forms.NumberInput(attrs={"class": "form-control"}),
            "default_low_stock_threshold": forms.NumberInput(attrs={"class": "form-control"}),
            "near_expiry_days": forms.NumberInput(attrs={"class": "form-control"}),
            "allow_negative_stock": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "sales_start_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "sales_end_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
        }


class TaxRateForm(forms.ModelForm):
    class Meta:
        model = TaxRate
        fields = ["name", "rate_percent", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "rate_percent": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
