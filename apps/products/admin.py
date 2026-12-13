from django.contrib import admin
from .models import Brand, Product, ProductCategory
admin.site.register(ProductCategory)
admin.site.register(Brand)
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "barcode", "volume_ml", "selling_price", "is_active")
    search_fields = ("name", "sku", "barcode")
