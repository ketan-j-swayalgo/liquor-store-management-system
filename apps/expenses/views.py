from decimal import Decimal
from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, UpdateView, View
from apps.accounts.permissions import CapabilityRequiredMixin, can
from apps.audit.models import log
from .forms import ExpenseCategoryForm, ExpenseForm
from .models import Expense, ExpenseCategory


class ExpenseList(CapabilityRequiredMixin, ListView):
    capability = "expense.view"
    model = Expense
    paginate_by = 25
    template_name = "expenses/list.html"
    context_object_name = "expenses"

    def get_queryset(self):
        qs = Expense.objects.select_related("category", "created_by")
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(reference_number__icontains=q) | Q(description__icontains=q))

        cat = self.request.GET.get("category")
        if cat:
            qs = qs.filter(category_id=cat)

        start_date = self.request.GET.get("start_date")
        end_date = self.request.GET.get("end_date")
        if start_date:
            qs = qs.filter(expense_date__gte=start_date)
        if end_date:
            qs = qs.filter(expense_date__lte=end_date)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        ctx["total_amount"] = qs.aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
        ctx["categories"] = ExpenseCategory.objects.all()
        ctx["can_manage"] = can(self.request.user, "expense.manage")
        return ctx


class ExpenseCreate(CapabilityRequiredMixin, CreateView):
    capability = "expense.manage"
    model = Expense
    form_class = ExpenseForm
    template_name = "expenses/form.html"
    success_url = reverse_lazy("expenses:list")

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        resp = super().form_valid(form)
        log(self.request.user, "expense.create", self.object, f"Amount={self.object.amount}")
        messages.success(self.request, f"Expense '{self.object.title}' of ₹{self.object.amount} recorded.")
        return resp


class ExpenseUpdate(CapabilityRequiredMixin, UpdateView):
    capability = "expense.manage"
    model = Expense
    form_class = ExpenseForm
    template_name = "expenses/form.html"
    success_url = reverse_lazy("expenses:list")

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "expense.update", self.object)
        messages.success(self.request, f"Expense '{self.object.title}' updated.")
        return resp


class ExpenseDelete(CapabilityRequiredMixin, View):
    capability = "expense.manage"

    def post(self, request, pk):
        exp = get_object_or_404(Expense, pk=pk)
        title = exp.title
        exp.delete()
        log(request.user, "expense.delete", detail=f"Deleted expense {title}")
        messages.success(request, f"Expense '{title}' deleted.")
        return redirect("expenses:list")


class ExpenseCategoryList(CapabilityRequiredMixin, View):
    capability = "expense.manage"

    def get(self, request):
        categories = ExpenseCategory.objects.annotate(total_spent=Sum("expenses__amount"))
        form = ExpenseCategoryForm()
        return render(request, "expenses/categories.html", {"categories": categories, "form": form})

    def post(self, request):
        form = ExpenseCategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            log(request.user, "expense_category.create", cat)
            messages.success(request, f"Category '{cat.name}' created.")
        else:
            messages.error(request, "Error creating category.")
        return redirect("expenses:categories")
