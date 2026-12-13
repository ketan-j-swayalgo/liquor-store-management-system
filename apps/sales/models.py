from decimal import Decimal
from django.conf import settings
from django.db import models


class Sale(models.Model):
    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        RETURNED = "returned", "Fully Returned"
        PARTIAL_RETURN = "partial_return", "Partially Returned"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        CARD = "card", "Card / POS Terminal"
        UPI = "upi", "UPI / QR Code"
        SPLIT = "split", "Split Payment"

    invoice_number = models.CharField(max_length=60, unique=True, db_index=True)
    cashier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales")
    customer = models.ForeignKey("customers.Customer", null=True, blank=True, on_delete=models.SET_NULL, related_name="sales")
    customer_name = models.CharField(max_length=120, blank=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    payment_reference = models.CharField(max_length=100, blank=True, help_text="Card / UPI reference or transaction ID")
    amount_tendered = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    change_due = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.COMPLETED, db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.invoice_number} - ₹{self.grand_total}"

    @property
    def total_cost(self):
        return sum(item.total_cost for item in self.items.all())

    @property
    def gross_profit(self):
        return (self.grand_total - self.tax_amount) - self.total_cost


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("products.Product", on_delete=models.PROTECT, related_name="sale_items")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"),
                                     help_text="Historical purchase unit cost for profit calculation")
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def total_cost(self):
        return Decimal(self.quantity) * self.cost_price

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"


class SaleReturn(models.Model):
    class RefundMethod(models.TextChoices):
        CASH = "cash", "Cash"
        ORIGINAL = "original", "Original Payment Method"
        STORE_CREDIT = "store_credit", "Store Credit"

    return_number = models.CharField(max_length=60, unique=True, db_index=True)
    original_sale = models.ForeignKey(Sale, on_delete=models.PROTECT, related_name="returns")
    return_date = models.DateTimeField(auto_now_add=True)
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.CharField(max_length=255)
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2)
    refund_payment_method = models.CharField(max_length=20, choices=RefundMethod.choices, default=RefundMethod.CASH)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-return_date"]

    def __str__(self):
        return f"{self.return_number} - Ref {self.original_sale.invoice_number}"


class SaleReturnItem(models.Model):
    sale_return = models.ForeignKey(SaleReturn, on_delete=models.CASCADE, related_name="items")
    sale_item = models.ForeignKey(SaleItem, on_delete=models.PROTECT)
    product = models.ForeignKey("products.Product", on_delete=models.PROTECT)
    quantity_returned = models.PositiveIntegerField()
    refund_price = models.DecimalField(max_digits=10, decimal_places=2)
    restocked = models.BooleanField(default=True, help_text="Restore quantity to active inventory if eligible for resale")

    def __str__(self):
        return f"Return {self.product.name} x {self.quantity_returned}"
