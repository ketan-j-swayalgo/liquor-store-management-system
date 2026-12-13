from django.urls import path
from . import views

app_name = "expenses"

urlpatterns = [
    path("", views.ExpenseList.as_view(), name="list"),
    path("create/", views.ExpenseCreate.as_view(), name="create"),
    path("<int:pk>/edit/", views.ExpenseUpdate.as_view(), name="update"),
    path("<int:pk>/delete/", views.ExpenseDelete.as_view(), name="delete"),
    path("categories/", views.ExpenseCategoryList.as_view(), name="categories"),
]
