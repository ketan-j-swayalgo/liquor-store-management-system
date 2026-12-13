from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum


class ProductCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        verbose_name_plural = "product categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Brand(models.Model):
    name = models.CharField(max_length=80, unique=True)
    manufacturer = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    class Type(models.TextChoices):
        WHISKY = "whisky", "Whisky"
        RUM = "rum", "Rum"
        VODKA = "vodka", "Vodka"
        GIN = "gin", "Gin"
        BRANDY = "brandy", "Brandy"
        BEER = "beer", "Beer"
        WINE = "wine", "Wine"
        OTHER = "other", "Other"

    name = models.CharField(max_length=150, db_index=True)
    sku = models.CharField(max_length=50, unique=True)
    barcode = models.CharField(max_length=64, unique=True)
    category = models.ForeignKey(ProductCategory, on_delete=models.PROTECT, related_name="products")
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.PROTECT, related_name="products")
    product_type = models.CharField(max_length=20, choices=Type.choices, default=Type.OTHER)
    volume_ml = models.PositiveIntegerField(help_text="Bottle size in millilitres (e.g. 180, 375, 750, 1000)")
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    tax_rate = models.ForeignKey("settings_app.TaxRate", null=True, blank=True, on_delete=models.PROTECT)
    supplier = models.ForeignKey("suppliers.Supplier", null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    reorder_level = models.PositiveIntegerField(default=10)
    tracks_expiry = models.BooleanField(default=False)
    image = models.ImageField(upload_to="products/", blank=True)
    is_active = models.BooleanField(default=True, help_text="Untick to archive")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [models.Index(fields=["is_active", "name"])]

    def __str__(self):
        return f"{self.name} {self.volume_ml}ml"

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("products:detail", args=[self.pk])

    @property
    def current_stock(self):
        return self.batches.aggregate(t=Sum("quantity"))["t"] or 0

    @property
    def is_low_stock(self):
        return self.current_stock <= self.reorder_level

    def delete(self, *a, **kw):
        raise models.ProtectedError("Products cannot be deleted; archive them instead.", {self})
