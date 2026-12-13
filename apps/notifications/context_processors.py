from .models import Notification


def notifications_context(request):
    if not request.user.is_authenticated:
        return {}
    unread_count = Notification.objects.filter(is_read=False).count()
    recent_unread = Notification.objects.filter(is_read=False)[:5]
    return {
        "unread_notifications_count": unread_count,
        "recent_notifications": recent_unread,
    }
