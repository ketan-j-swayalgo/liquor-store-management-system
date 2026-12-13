from django.urls import path
from . import views

app_name = "customers"

urlpatterns = [
    path("", views.CustomerList.as_view(), name="list"),
    path("create/", views.CustomerCreate.as_view(), name="create"),
    path("<int:pk>/", views.CustomerDetail.as_view(), name="detail"),
    path("<int:pk>/edit/", views.CustomerUpdate.as_view(), name="update"),
    path("api/search/", views.customer_search_api, name="search_api"),
]
