from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView, View
from apps.accounts.permissions import CapabilityRequiredMixin, can
from apps.audit.models import log
from .forms import SupplierForm
from .models import Supplier


class SupplierList(CapabilityRequiredMixin, ListView):
    capability = "supplier.view"
    model = Supplier
    paginate_by = 20
    template_name = "suppliers/list.html"
    context_object_name = "suppliers"

    def get_queryset(self):
        qs = Supplier.objects.all()
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(contact_person__icontains=q) | Q(phone__icontains=q))
        status = self.request.GET.get("status")
        if status == "active":
            qs = qs.filter(is_active=True)
        elif status == "inactive":
            qs = qs.filter(is_active=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["can_manage"] = can(self.request.user, "supplier.manage")
        return ctx


class SupplierDetail(CapabilityRequiredMixin, DetailView):
    capability = "supplier.view"
    model = Supplier
    template_name = "suppliers/detail.html"
    context_object_name = "supplier"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["can_manage"] = can(self.request.user, "supplier.manage")
        ctx["purchase_orders"] = self.object.purchase_orders.all()[:15] if hasattr(self.object, "purchase_orders") else []
        ctx["payments"] = self.object.payments.all()[:15] if hasattr(self.object, "payments") else []
        return ctx


class SupplierCreate(CapabilityRequiredMixin, CreateView):
    capability = "supplier.manage"
    model = Supplier
    form_class = SupplierForm
    template_name = "suppliers/form.html"
    success_url = reverse_lazy("suppliers:list")

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "supplier.create", self.object)
        messages.success(self.request, f"Supplier '{self.object.name}' created.")
        return resp


class SupplierUpdate(CapabilityRequiredMixin, UpdateView):
    capability = "supplier.manage"
    model = Supplier
    form_class = SupplierForm
    template_name = "suppliers/form.html"

    def get_success_url(self):
        return reverse_lazy("suppliers:detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "supplier.update", self.object)
        messages.success(self.request, f"Supplier '{self.object.name}' updated.")
        return resp


class SupplierToggleStatus(CapabilityRequiredMixin, View):
    capability = "supplier.manage"

    def post(self, request, pk):
        supplier = get_object_or_404(Supplier, pk=pk)
        supplier.is_active = not supplier.is_active
        supplier.save(update_fields=["is_active", "updated_at"])
        action = "activated" if supplier.is_active else "deactivated"
        log(request.user, f"supplier.{action}", supplier)
        messages.success(request, f"Supplier '{supplier.name}' {action}.")
        return redirect("suppliers:list")
