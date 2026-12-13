from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import View
from apps.accounts.permissions import CapabilityRequiredMixin
from apps.audit.models import log
from .forms import StoreSettingsForm, TaxRateForm
from .models import StoreSettings, TaxRate


class SettingsView(CapabilityRequiredMixin, View):
    capability = "settings.manage"

    def get(self, request):
        settings_obj = StoreSettings.load()
        settings_form = StoreSettingsForm(instance=settings_obj)
        tax_rates = TaxRate.objects.all()
        tax_form = TaxRateForm()
        return render(request, "settings_app/settings.html", {
            "settings_form": settings_form,
            "tax_rates": tax_rates,
            "tax_form": tax_form,
        })

    def post(self, request):
        settings_obj = StoreSettings.load()
        settings_form = StoreSettingsForm(request.POST, instance=settings_obj)
        if settings_form.is_valid():
            settings_form.save()
            log(request.user, "settings.update", settings_obj)
            messages.success(request, "Store settings updated successfully.")
            return redirect("settings_app:settings")

        tax_rates = TaxRate.objects.all()
        tax_form = TaxRateForm()
        return render(request, "settings_app/settings.html", {
            "settings_form": settings_form,
            "tax_rates": tax_rates,
            "tax_form": tax_form,
        })


class TaxRateCreateView(CapabilityRequiredMixin, View):
    capability = "settings.manage"

    def post(self, request):
        form = TaxRateForm(request.POST)
        if form.is_valid():
            tax = form.save()
            log(request.user, "tax_rate.create", tax)
            messages.success(request, f"Tax rate '{tax.name}' ({tax.rate_percent}%) created.")
        else:
            messages.error(request, "Failed to create tax rate.")
        return redirect("settings_app:settings")


class TaxRateToggleView(CapabilityRequiredMixin, View):
    capability = "settings.manage"

    def post(self, request, pk):
        tax = get_object_or_404(TaxRate, pk=pk)
        tax.is_active = not tax.is_active
        tax.save(update_fields=["is_active"])
        messages.success(request, f"Tax rate '{tax.name}' status changed.")
        return redirect("settings_app:settings")
