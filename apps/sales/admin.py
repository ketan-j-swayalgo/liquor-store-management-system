from django.contrib import admin
from .models import Sale, SaleItem, SaleReturn, SaleReturnItem


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ["invoice_number", "cashier", "customer_name", "grand_total", "payment_method", "status", "created_at"]
    list_filter = ["status", "payment_method", "created_at"]
    search_fields = ["invoice_number", "customer_name", "payment_reference"]
    inlines = [SaleItemInline]


class SaleReturnItemInline(admin.TabularInline):
    model = SaleReturnItem
    extra = 0


@admin.register(SaleReturn)
class SaleReturnAdmin(admin.ModelAdmin):
    list_display = ["return_number", "original_sale", "processed_by", "refund_amount", "return_date"]
    search_fields = ["return_number", "original_sale__invoice_number"]
    inlines = [SaleReturnItemInline]
