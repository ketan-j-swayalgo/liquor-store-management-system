from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView, View
from apps.accounts.permissions import CapabilityRequiredMixin, can
from apps.audit.models import log
from .forms import CustomerForm
from .models import Customer


class CustomerList(CapabilityRequiredMixin, ListView):
    capability = "customer.view"
    model = Customer
    paginate_by = 25
    template_name = "customers/list.html"
    context_object_name = "customers"

    def get_queryset(self):
        qs = Customer.objects.all()
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["can_manage"] = can(self.request.user, "customer.manage")
        return ctx


class CustomerDetail(CapabilityRequiredMixin, DetailView):
    capability = "customer.view"
    model = Customer
    template_name = "customers/detail.html"
    context_object_name = "customer"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["can_manage"] = can(self.request.user, "customer.manage")
        ctx["sales"] = self.object.sales.all()[:20] if hasattr(self.object, "sales") else []
        return ctx


class CustomerCreate(CapabilityRequiredMixin, CreateView):
    capability = "customer.manage"
    model = Customer
    form_class = CustomerForm
    template_name = "customers/form.html"
    success_url = reverse_lazy("customers:list")

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "customer.create", self.object)
        messages.success(self.request, f"Customer '{self.object.name}' added.")
        return resp


class CustomerUpdate(CapabilityRequiredMixin, UpdateView):
    capability = "customer.manage"
    model = Customer
    form_class = CustomerForm
    template_name = "customers/form.html"

    def get_success_url(self):
        return reverse_lazy("customers:detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "customer.update", self.object)
        messages.success(self.request, f"Customer '{self.object.name}' updated.")
        return resp


def customer_search_api(request):
    """Used in POS screen for quick search or add."""
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)
    q = request.GET.get("q", "").strip()
    qs = Customer.objects.filter(is_active=True)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q))[:10]
    data = [{"id": c.pk, "name": c.name, "phone": c.phone} for c in qs]
    return JsonResponse({"results": data})
