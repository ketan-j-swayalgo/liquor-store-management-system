from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        MANAGER = "manager", "Store Manager"
        CASHIER = "cashier", "Cashier"
        INVENTORY = "inventory", "Inventory Staff"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CASHIER)

    @property
    def effective_role(self):
        return self.Role.ADMIN if self.is_superuser else self.role

    def has_role(self, *roles):
        return self.is_active and self.effective_role in roles
