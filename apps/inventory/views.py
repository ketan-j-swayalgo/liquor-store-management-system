from django.contrib import messages
from django.db.models import F, Sum
from django.shortcuts import redirect, render
from django.utils import timezone
from datetime import timedelta
from apps.accounts.permissions import capability_required
from apps.products.models import Product
from apps.settings_app.models import StoreSettings
from .forms import AdjustForm, ReceiveForm
from .models import StockBatch, StockMovement
from .services import StockError, adjust_stock, receive_stock


@capability_required("stock.view")
def stock_levels(request):
    products = Product.objects.filter(is_active=True).annotate(stock=Sum("batches__quantity"))
    cfg = StoreSettings.load()
    today = timezone.localdate()
    near = today + timedelta(days=cfg.near_expiry_days)
    low = [p for p in products if (p.stock or 0) <= p.reorder_level]
    expired = StockBatch.objects.filter(quantity__gt=0, expiry_date__lt=today).select_related("product")
    near_exp = StockBatch.objects.filter(quantity__gt=0, expiry_date__gte=today, expiry_date__lte=near).select_related("product")
    value = sum((b.quantity * b.unit_cost for b in StockBatch.objects.filter(quantity__gt=0)), 0)
    return render(request, "inventory/levels.html", dict(
        products=products, low=low, expired=expired, near_expiry=near_exp, value=value))


@capability_required("stock.receive")
def receive(request):
    form = ReceiveForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            receive_stock(user=request.user, **form.cleaned_data)
            messages.success(request, "Stock received.")
            return redirect("inventory:levels")
        except StockError as e:
            form.add_error(None, str(e))
    return render(request, "inventory/form.html", {"form": form, "title": "Receive stock"})


@capability_required("stock.adjust")
def adjust(request):
    form = AdjustForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            adjust_stock(batch=d["batch"], delta=d["delta"], reason=d["reason"], user=request.user, kind=d["kind"])
            messages.success(request, "Stock adjusted.")
            return redirect("inventory:levels")
        except StockError as e:
            form.add_error(None, str(e))
    return render(request, "inventory/form.html", {"form": form, "title": "Adjust stock"})


@capability_required("stock.view")
def ledger(request):
    qs = StockMovement.objects.select_related("product", "batch", "user")
    if pid := request.GET.get("product"):
        qs = qs.filter(product_id=pid)
    return render(request, "inventory/ledger.html", {"movements": qs[:200]})
