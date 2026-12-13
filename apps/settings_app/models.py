from decimal import Decimal
from django.db import models


class StoreSettings(models.Model):
    """Singleton. Jurisdiction rules are data, never hardcoded."""
    store_name = models.CharField(max_length=150, default="My Liquor Store")
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    license_number = models.CharField(max_length=80, blank=True)
    currency_symbol = models.CharField(max_length=5, default="₹")
    invoice_prefix = models.CharField(max_length=10, default="INV")
    default_low_stock_threshold = models.PositiveIntegerField(default=10)
    near_expiry_days = models.PositiveIntegerField(default=30)
    allow_negative_stock = models.BooleanField(default=False)
    minimum_purchase_age = models.PositiveIntegerField(default=25, help_text="Set per state regulation")
    sales_start_time = models.TimeField(null=True, blank=True)
    sales_end_time = models.TimeField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "Store settings"

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *a, **kw):
        self.pk = 1
        super().save(*a, **kw)

    def __str__(self):
        return self.store_name


class TaxRate(models.Model):
    name = models.CharField(max_length=60, unique=True)
    rate_percent = models.DecimalField(max_digits=5, decimal_places=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.rate_percent}%)"
