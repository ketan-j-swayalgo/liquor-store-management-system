from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, View
from apps.accounts.permissions import CapabilityRequiredMixin
from apps.audit.models import log
from .forms import UserCreateForm, UserUpdateForm
from .models import User


class UserList(CapabilityRequiredMixin, ListView):
    capability = "user.manage"
    model = User
    template_name = "accounts/user_list.html"
    context_object_name = "users"
    paginate_by = 25

    def get_queryset(self):
        return User.objects.all().order_by("-date_joined")


class UserCreate(CapabilityRequiredMixin, CreateView):
    capability = "user.manage"
    model = User
    form_class = UserCreateForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "user.create", self.object, f"Role={self.object.role}")
        messages.success(self.request, f"User '{self.object.username}' created successfully.")
        return resp


class UserUpdate(CapabilityRequiredMixin, UpdateView):
    capability = "user.manage"
    model = User
    form_class = UserUpdateForm
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("accounts:user_list")

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "user.update", self.object, f"Role={self.object.role}")
        messages.success(self.request, f"User '{self.object.username}' updated.")
        return resp


class UserToggleActive(CapabilityRequiredMixin, View):
    capability = "user.manage"

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user == request.user:
            messages.error(request, "You cannot deactivate your own account.")
            return redirect("accounts:user_list")
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        status = "activated" if user.is_active else "deactivated"
        log(request.user, f"user.{status}", user)
        messages.success(request, f"User '{user.username}' {status}.")
        return redirect("accounts:user_list")
