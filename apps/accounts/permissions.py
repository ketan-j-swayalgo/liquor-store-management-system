"""Backend role enforcement (never rely on hidden UI links alone)."""
from functools import wraps
from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import PermissionDenied
from django.contrib.auth.views import redirect_to_login
from .models import User

R = User.Role
# Capability -> roles allowed
CAPABILITIES = {
    "dashboard.view": (R.ADMIN, R.MANAGER, R.CASHIER, R.INVENTORY),
    "product.view": (R.ADMIN, R.MANAGER, R.CASHIER, R.INVENTORY),
    "product.manage": (R.ADMIN, R.MANAGER),
    "product.view_cost": (R.ADMIN, R.MANAGER, R.INVENTORY),
    "stock.view": (R.ADMIN, R.MANAGER, R.INVENTORY),
    "stock.receive": (R.ADMIN, R.MANAGER, R.INVENTORY),
    "stock.adjust": (R.ADMIN, R.MANAGER),
    "supplier.view": (R.ADMIN, R.MANAGER, R.INVENTORY),
    "supplier.manage": (R.ADMIN, R.MANAGER),
    "purchase.view": (R.ADMIN, R.MANAGER, R.INVENTORY),
    "purchase.manage": (R.ADMIN, R.MANAGER),
    "pos.access": (R.ADMIN, R.MANAGER, R.CASHIER),
    "sale.view": (R.ADMIN, R.MANAGER, R.CASHIER),
    "sale.refund": (R.ADMIN, R.MANAGER),
    "customer.view": (R.ADMIN, R.MANAGER, R.CASHIER),
    "customer.manage": (R.ADMIN, R.MANAGER, R.CASHIER),
    "expense.view": (R.ADMIN, R.MANAGER),
    "expense.manage": (R.ADMIN, R.MANAGER),
    "report.view": (R.ADMIN, R.MANAGER),
    "report.financial": (R.ADMIN,),
    "settings.manage": (R.ADMIN,),
    "user.manage": (R.ADMIN,),
    "audit.view": (R.ADMIN,),
}


def can(user, capability):
    return user.is_authenticated and user.has_role(*CAPABILITIES[capability])


def capability_required(capability):
    def deco(view):
        @wraps(view)
        def wrapper(request, *a, **kw):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not can(request.user, capability):
                raise PermissionDenied
            return view(request, *a, **kw)
        return wrapper
    return deco


class CapabilityRequiredMixin(AccessMixin):
    capability = None

    def dispatch(self, request, *a, **kw):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not can(request.user, self.capability):
            raise PermissionDenied
        return super().dispatch(request, *a, **kw)
