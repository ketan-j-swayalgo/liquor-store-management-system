from django.db.models import Q
from django.views.generic import ListView
from apps.accounts.permissions import CapabilityRequiredMixin
from .models import AuditLog


class AuditLogList(CapabilityRequiredMixin, ListView):
    capability = "audit.view"
    model = AuditLog
    paginate_by = 50
    template_name = "audit/log_list.html"
    context_object_name = "logs"

    def get_queryset(self):
        qs = AuditLog.objects.select_related("user")
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(Q(action__icontains=q) | Q(object_type__icontains=q) | Q(detail__icontains=q) | Q(user__username__icontains=q))

        action = self.request.GET.get("action")
        if action:
            qs = qs.filter(action=action)

        start_date = self.request.GET.get("start_date")
        end_date = self.request.GET.get("end_date")
        if start_date:
            qs = qs.filter(created_at__date__gte=start_date)
        if end_date:
            qs = qs.filter(created_at__date__lte=end_date)

        return qs
