from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("users/", views.UserList.as_view(), name="user_list"),
    path("users/create/", views.UserCreate.as_view(), name="user_create"),
    path("users/<int:pk>/edit/", views.UserUpdate.as_view(), name="user_update"),
    path("users/<int:pk>/toggle-active/", views.UserToggleActive.as_view(), name="user_toggle_active"),
]
