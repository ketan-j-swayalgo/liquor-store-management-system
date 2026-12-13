from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ["name", "contact_person", "phone", "balance", "is_active", "created_at"]
    search_fields = ["name", "contact_person", "phone"]
    list_filter = ["is_active"]
