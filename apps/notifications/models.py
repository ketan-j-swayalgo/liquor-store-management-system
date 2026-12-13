from django.db import models


class Notification(models.Model):
    class Type(models.TextChoices):
        LOW_STOCK = "low_stock", "Low Stock"
        NEAR_EXPIRY = "near_expiry", "Near Expiry"
        EXPIRED = "expired", "Expired Stock"
        PENDING_PO = "pending_po", "Pending Purchase Order"
        SUPPLIER_DUE = "supplier_due", "Supplier Payment Due"
        SYSTEM = "system", "System Notice"

    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=30, choices=Type.choices, default=Type.SYSTEM)
    link = models.CharField(max_length=255, blank=True)
    dedup_key = models.CharField(max_length=150, unique=True, db_index=True,
                                 help_text="Key to prevent duplicate repeated notifications")
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.notification_type}] {self.title}"
