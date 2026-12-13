from django import forms
from django.core.exceptions import ValidationError
from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "sku", "barcode", "category", "brand", "supplier", "product_type", "volume_ml",
                  "purchase_price", "selling_price", "tax_rate", "reorder_level", "tracks_expiry",
                  "image", "is_active"]

    def clean(self):
        d = super().clean()
        pp, sp = d.get("purchase_price"), d.get("selling_price")
        if pp is not None and sp is not None and sp < pp:
            self.add_error("selling_price", "Selling price is below purchase price.")
        if d.get("volume_ml") == 0:
            self.add_error("volume_ml", "Volume must be greater than zero.")
        return d

    def clean_sku(self):
        return self.cleaned_data["sku"].strip().upper()

    def clean_barcode(self):
        return self.cleaned_data["barcode"].strip()
