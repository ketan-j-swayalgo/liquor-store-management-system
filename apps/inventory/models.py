from django.conf import settings
from django.db import models


class StockBatch(models.Model):
    product = models.ForeignKey("products.Product", on_delete=models.PROTECT, related_name="batches")
    batch_number = models.CharField(max_length=60)
    expiry_date = models.DateField(null=True, blank=True)
    quantity = models.IntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["product", "batch_number"], name="uniq_product_batch")]
        ordering = ["expiry_date", "received_at"]  # FEFO

    def __str__(self):
        return f"{self.product.sku}/{self.batch_number}"


class StockMovement(models.Model):
    class Kind(models.TextChoices):
        OPENING = "opening", "Opening stock"
        RECEIPT = "receipt", "Purchase receipt"
        SALE = "sale", "Sale"
        RETURN = "return", "Customer return"
        ADJUSTMENT = "adjustment", "Adjustment"
        DAMAGE = "damage", "Damaged / lost"

    product = models.ForeignKey("products.Product", on_delete=models.PROTECT, related_name="movements")
    batch = models.ForeignKey(StockBatch, null=True, on_delete=models.PROTECT, related_name="movements")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    quantity = models.IntegerField(help_text="Signed: positive adds stock, negative removes")
    reason = models.CharField(max_length=255, blank=True)
    reference = models.CharField(max_length=60, blank=True, db_index=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [models.CheckConstraint(condition=~models.Q(quantity=0), name="movement_nonzero")]
        indexes = [models.Index(fields=["product", "-created_at"])]

    def save(self, *a, **kw):
        if self.pk:
            raise ValueError("Stock movements are immutable.")
        super().save(*a, **kw)
