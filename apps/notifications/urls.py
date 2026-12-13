from django.urls import path
from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.NotificationList.as_view(), name="list"),
    path("<int:pk>/read/", views.MarkNotificationRead.as_view(), name="mark_read"),
    path("mark-all-read/", views.MarkAllNotificationsRead.as_view(), name="mark_all_read"),
]
