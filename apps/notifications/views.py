from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import ListView, View
from apps.accounts.permissions import CapabilityRequiredMixin
from .models import Notification
from .services import sync_system_notifications


class NotificationList(CapabilityRequiredMixin, ListView):
    capability = "stock.view"
    model = Notification
    paginate_by = 30
    template_name = "notifications/list.html"
    context_object_name = "notifications"

    def get_queryset(self):
        # Sync latest alerts
        try:
            sync_system_notifications()
        except Exception:
            pass
        qs = Notification.objects.all()
        t = self.request.GET.get("type")
        if t:
            qs = qs.filter(notification_type=t)
        unread = self.request.GET.get("unread")
        if unread == "1":
            qs = qs.filter(is_read=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["types"] = Notification.Type.choices
        ctx["unread_count"] = Notification.objects.filter(is_read=False).count()
        return ctx


class MarkNotificationRead(CapabilityRequiredMixin, View):
    capability = "stock.view"

    def post(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk)
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"success": True})
        if notif.link:
            return redirect(notif.link)
        return redirect("notifications:list")


class MarkAllNotificationsRead(CapabilityRequiredMixin, View):
    capability = "stock.view"

    def post(self, request):
        Notification.objects.filter(is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
        return redirect("notifications:list")
