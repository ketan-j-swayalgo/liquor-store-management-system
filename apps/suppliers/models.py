from decimal import Decimal
from django.db import models


class Supplier(models.Model):
    name = models.CharField(max_length=150, unique=True)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    license_or_gstin = models.CharField("License / GSTIN", max_length=50, blank=True)
    payment_terms = models.CharField(max_length=100, default="Net 30", blank=True,
                                     help_text="e.g. Net 15, Net 30, Immediate")
    balance = models.DecimalField("Outstanding Balance", max_digits=12, decimal_places=2, default=Decimal("0.00"))
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
