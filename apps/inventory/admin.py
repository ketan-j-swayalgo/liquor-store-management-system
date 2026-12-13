from django.contrib import admin
from .models import StockBatch, StockMovement
admin.site.register(StockBatch)
@admin.register(StockMovement)
class MovementAdmin(admin.ModelAdmin):
    list_display = ("created_at", "product", "kind", "quantity", "user")
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
