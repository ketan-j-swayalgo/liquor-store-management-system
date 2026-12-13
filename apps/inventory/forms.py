from django import forms
from apps.products.models import Product
from .models import StockBatch


class ReceiveForm(forms.Form):
    product = forms.ModelChoiceField(Product.objects.filter(is_active=True))
    batch_number = forms.CharField(max_length=60)
    quantity = forms.IntegerField(min_value=1)
    unit_cost = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2)
    expiry_date = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))


class AdjustForm(forms.Form):
    batch = forms.ModelChoiceField(StockBatch.objects.select_related("product"))
    kind = forms.ChoiceField(choices=[("adjustment", "Adjustment"), ("damage", "Damaged / lost")])
    delta = forms.IntegerField(help_text="Negative to remove stock")
    reason = forms.CharField(max_length=255)
