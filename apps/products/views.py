from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import CreateView, DetailView, ListView, UpdateView, View
from apps.accounts.permissions import CapabilityRequiredMixin, can
from apps.audit.models import log
from .forms import ProductForm
from .models import Brand, Product, ProductCategory


class ProductList(CapabilityRequiredMixin, ListView):
    capability = "product.view"
    model = Product
    paginate_by = 25
    template_name = "products/list.html"

    def get_queryset(self):
        qs = Product.objects.select_related("category", "brand")
        g = self.request.GET
        if q := g.get("q"):
            qs = qs.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(barcode__iexact=q))
        if g.get("category"):
            qs = qs.filter(category_id=g["category"])
        if g.get("brand"):
            qs = qs.filter(brand_id=g["brand"])
        status = g.get("status", "active")
        if status == "active":
            qs = qs.filter(is_active=True)
        elif status == "archived":
            qs = qs.filter(is_active=False)
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(categories=ProductCategory.objects.all(), brands=Brand.objects.all(),
                   can_manage=can(self.request.user, "product.manage"),
                   show_cost=can(self.request.user, "product.view_cost"))
        return ctx


class ProductDetail(CapabilityRequiredMixin, DetailView):
    capability = "product.view"
    model = Product
    template_name = "products/detail.html"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        u = self.request.user
        ctx["can_manage"] = can(u, "product.manage")
        ctx["show_cost"] = can(u, "product.view_cost")
        if can(u, "stock.view"):
            ctx["movements"] = self.object.movements.select_related("user", "batch")[:50]
            ctx["batches"] = self.object.batches.filter(quantity__gt=0)
        return ctx


class ProductCreate(CapabilityRequiredMixin, CreateView):
    capability = "product.manage"
    model = Product
    form_class = ProductForm
    template_name = "products/form.html"

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "product.create", self.object)
        messages.success(self.request, "Product created.")
        return resp


class ProductUpdate(CapabilityRequiredMixin, UpdateView):
    capability = "product.manage"
    model = Product
    form_class = ProductForm
    template_name = "products/form.html"

    def form_valid(self, form):
        resp = super().form_valid(form)
        log(self.request.user, "product.update", self.object, str(form.changed_data))
        messages.success(self.request, "Product updated.")
        return resp


class ProductArchive(CapabilityRequiredMixin, View):
    capability = "product.manage"

    def post(self, request, pk):
        p = get_object_or_404(Product, pk=pk)
        p.is_active = not p.is_active
        p.save(update_fields=["is_active", "updated_at"])
        log(request.user, "product.archive" if not p.is_active else "product.restore", p)
        messages.success(request, f"Product {'archived' if not p.is_active else 'restored'}.")
        return redirect("products:list")


class CategoryManageView(CapabilityRequiredMixin, View):
    capability = "product.manage"

    def get(self, request):
        categories = ProductCategory.objects.annotate(product_count=Count("products"))
        return render(request, "products/categories.html", {"categories": categories})

    def post(self, request):
        name = request.POST.get("name", "").strip()
        if name:
            cat, created = ProductCategory.objects.get_or_create(name=name)
            if created:
                log(request.user, "category.create", cat)
                messages.success(request, f"Category '{name}' created.")
            else:
                messages.warning(request, f"Category '{name}' already exists.")
        return redirect("products:categories")


class BrandManageView(CapabilityRequiredMixin, View):
    capability = "product.manage"

    def get(self, request):
        brands = Brand.objects.annotate(product_count=Count("products"))
        return render(request, "products/brands.html", {"brands": brands})

    def post(self, request):
        name = request.POST.get("name", "").strip()
        manufacturer = request.POST.get("manufacturer", "").strip()
        if name:
            brand, created = Brand.objects.get_or_create(name=name, defaults={"manufacturer": manufacturer})
            if created:
                log(request.user, "brand.create", brand)
                messages.success(request, f"Brand '{name}' created.")
            else:
                messages.warning(request, f"Brand '{name}' already exists.")
        return redirect("products:brands")

