import json
from decimal import Decimal
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.generic import View
from apps.accounts.permissions import CapabilityRequiredMixin
from apps.customers.models import Customer
from apps.inventory.models import StockBatch
from apps.products.models import Product, ProductCategory
from apps.sales.models import Sale
from apps.sales.services import SaleError, process_sale_checkout, verify_sales_compliance
from apps.settings_app.models import StoreSettings


class POSBillingView(CapabilityRequiredMixin, View):
    capability = "pos.access"

    def get(self, request):
        settings = StoreSettings.load()
        categories = ProductCategory.objects.all()
        products = Product.objects.filter(is_active=True).select_related("category", "tax_rate")[:30]
        
        # Calculate sellable non-expired stock for products
        today = timezone.localdate()
        product_list = []
        for p in products:
            sellable = StockBatch.objects.filter(product=p, quantity__gt=0).exclude(expiry_date__lt=today).aggregate(
                t=Sum("quantity")
            )["t"] or 0
            product_list.append({
                "id": p.id,
                "name": p.name,
                "sku": p.sku,
                "barcode": p.barcode,
                "volume_ml": p.volume_ml,
                "selling_price": float(p.selling_price),
                "tax_rate": float(p.tax_rate.rate_percent) if p.tax_rate else 0.0,
                "stock": sellable,
                "category_id": p.category_id,
            })

        return render(request, "pos/terminal.html", {
            "settings": settings,
            "categories": categories,
            "products_json": json.dumps(product_list),
            "payment_methods": Sale.PaymentMethod.choices,
        })


def pos_search_product(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    q = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    today = timezone.localdate()

    qs = Product.objects.filter(is_active=True).select_related("category", "tax_rate")
    if q:
        qs = qs.filter(Q(barcode__iexact=q) | Q(sku__icontains=q) | Q(name__icontains=q))
    if category_id:
        qs = qs.filter(category_id=category_id)

    results = []
    for p in qs[:25]:
        sellable = StockBatch.objects.filter(product=p, quantity__gt=0).exclude(expiry_date__lt=today).aggregate(
            t=Sum("quantity")
        )["t"] or 0
        results.append({
            "id": p.id,
            "name": p.name,
            "sku": p.sku,
            "barcode": p.barcode,
            "volume_ml": p.volume_ml,
            "selling_price": float(p.selling_price),
            "tax_rate": float(p.tax_rate.rate_percent) if p.tax_rate else 0.0,
            "stock": sellable,
            "category_name": p.category.name,
        })

    return JsonResponse({"products": results})


def pos_checkout(request):
    if not request.user.is_authenticated:
        return JsonResponse({"success": False, "error": "Unauthorized"}, status=401)

    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"}, status=405)

    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"success": False, "error": "Invalid JSON payload"}, status=400)

    cart = data.get("cart", [])
    if not cart:
        return JsonResponse({"success": False, "error": "Cart is empty"}, status=400)

    payment_method = data.get("payment_method", "cash")
    payment_reference = data.get("payment_reference", "").strip()

    raw_tendered = data.get("amount_tendered")
    try:
        amount_tendered = Decimal(str(raw_tendered).strip()) if raw_tendered not in (None, "") else Decimal("0.00")
    except Exception:
        amount_tendered = Decimal("0.00")

    raw_discount = data.get("discount_amount")
    try:
        discount_amount = Decimal(str(raw_discount).strip()) if raw_discount not in (None, "") else Decimal("0.00")
    except Exception:
        discount_amount = Decimal("0.00")

    customer_id = data.get("customer_id")
    customer_name = data.get("customer_name", "").strip()
    notes = data.get("notes", "").strip()
    age_verified = bool(data.get("age_verified", False))

    customer = None
    if customer_id:
        try:
            customer = Customer.objects.get(pk=customer_id)
        except Customer.DoesNotExist:
            pass

    items_data = []
    for item in cart:
        try:
            p = Product.objects.get(pk=item.get("product_id"))
            qty = int(item.get("quantity", 1))
            if qty <= 0:
                return JsonResponse({"success": False, "error": f"Quantity for {p.name} must be at least 1"}, status=400)

            raw_up = item.get("unit_price")
            unit_price = Decimal(str(raw_up).strip()) if raw_up not in (None, "") else p.selling_price

            raw_disc = item.get("discount")
            item_discount = Decimal(str(raw_disc).strip()) if raw_disc not in (None, "") else Decimal("0.00")

            items_data.append({
                "product": p,
                "quantity": qty,
                "unit_price": unit_price,
                "discount": item_discount,
            })
        except Product.DoesNotExist:
            return JsonResponse({"success": False, "error": f"Product with ID {item.get('product_id')} not found"}, status=400)
        except Exception as e:
            return JsonResponse({"success": False, "error": f"Invalid cart item data: {str(e)}"}, status=400)

    try:
        sale = process_sale_checkout(
            cashier=request.user,
            items_data=items_data,
            payment_method=payment_method,
            customer=customer,
            customer_name=customer_name,
            discount_amount=discount_amount,
            amount_tendered=amount_tendered,
            payment_reference=payment_reference,
            notes=notes,
            age_verified=age_verified,
        )

        return JsonResponse({
            "success": True,
            "sale_id": sale.id,
            "invoice_number": sale.invoice_number,
            "grand_total": float(sale.grand_total),
            "amount_tendered": float(sale.amount_tendered),
            "change_due": float(sale.change_due),
            "receipt_url": f"/sales/{sale.id}/receipt/",
            "pdf_url": f"/sales/{sale.id}/pdf/",
            "detail_url": f"/sales/{sale.id}/",
        })
    except SaleError as se:
        return JsonResponse({"success": False, "error": str(se)}, status=400)
    except Exception as e:
        return JsonResponse({"success": False, "error": f"Internal error: {str(e)}"}, status=500)
