from django.contrib import admin
from .models import GoodsReceipt, GoodsReceiptItem, PurchaseOrder, PurchaseOrderItem, SupplierPayment


class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 1


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ["po_number", "supplier", "status", "order_date", "total_amount", "created_by"]
    list_filter = ["status", "order_date"]
    search_fields = ["po_number", "supplier__name"]
    inlines = [PurchaseOrderItemInline]


@admin.register(GoodsReceipt)
class GoodsReceiptAdmin(admin.ModelAdmin):
    list_display = ["grn_number", "purchase_order", "received_date", "received_by"]
    search_fields = ["grn_number", "purchase_order__po_number"]


@admin.register(SupplierPayment)
class SupplierPaymentAdmin(admin.ModelAdmin):
    list_display = ["payment_number", "supplier", "amount", "payment_method", "payment_date"]
    list_filter = ["payment_method", "payment_date"]
