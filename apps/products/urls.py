from django.urls import path
from . import views

app_name = "products"

urlpatterns = [
    path("", views.ProductList.as_view(), name="list"),
    path("new/", views.ProductCreate.as_view(), name="create"),
    path("categories/", views.CategoryManageView.as_view(), name="categories"),
    path("brands/", views.BrandManageView.as_view(), name="brands"),
    path("<int:pk>/", views.ProductDetail.as_view(), name="detail"),
    path("<int:pk>/edit/", views.ProductUpdate.as_view(), name="update"),
    path("<int:pk>/archive/", views.ProductArchive.as_view(), name="archive"),
]
