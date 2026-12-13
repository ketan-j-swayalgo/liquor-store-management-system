import os
import sys
import json
import django

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import Client
from apps.accounts.models import User
from apps.products.models import Product
from apps.customers.models import Customer
from apps.inventory.models import StockBatch
from apps.sales.models import Sale

def test_apis():
    client = Client()
    print("=== TESTING API ENDPOINTS ===")

    # 1. Test unauthenticated access to APIs
    res = client.get("/pos/api/search/")
    print(f"1. Unauthenticated /pos/api/search/ -> Status: {res.status_code} (Expected 401)")
    assert res.status_code == 401, f"Expected 401, got {res.status_code}"

    res = client.post("/pos/api/checkout/", data="{}", content_type="application/json")
    print(f"2. Unauthenticated /pos/api/checkout/ -> Status: {res.status_code} (Expected 401)")
    assert res.status_code == 401, f"Expected 401, got {res.status_code}"

    res = client.get("/customers/api/search/")
    print(f"3. Unauthenticated /customers/api/search/ -> Status: {res.status_code} (Expected 401)")
    assert res.status_code == 401, f"Expected 401, got {res.status_code}"

    # 2. Login as admin
    user = User.objects.filter(is_superuser=True).first()
    if not user:
        user = User.objects.create_superuser("testadmin", "admin@test.com", "admin123")
    client.force_login(user)
    print(f"\nLogged in as: {user.username} (Role: {user.role})")

    # 3. Test /pos/api/search/ with empty query
    res = client.get("/pos/api/search/")
    print(f"4. Authenticated /pos/api/search/ -> Status: {res.status_code}")
    assert res.status_code == 200
    data = res.json()
    print(f"   Products returned: {len(data.get('products', []))}")

    # 4. Test /pos/api/search/ with query
    product = Product.objects.filter(is_active=True).first()
    if product:
        res = client.get(f"/pos/api/search/?q={product.name[:4]}")
        print(f"5. Authenticated /pos/api/search/?q={product.name[:4]} -> Status: {res.status_code}")
        assert res.status_code == 200
        data = res.json()
        print(f"   Products returned: {len(data.get('products', []))}")

        # Test with barcode
        res = client.get(f"/pos/api/search/?q={product.barcode}")
        print(f"6. Authenticated /pos/api/search/?q={product.barcode} (barcode) -> Status: {res.status_code}")
        assert res.status_code == 200

    # 5. Test /customers/api/search/
    res = client.get("/customers/api/search/")
    print(f"7. Authenticated /customers/api/search/ -> Status: {res.status_code}")
    assert res.status_code == 200
    print(f"   Customers returned: {len(res.json().get('results', []))}")

    # 6. Test /pos/api/checkout/ error handling
    # Empty cart
    res = client.post("/pos/api/checkout/", data=json.dumps({"cart": []}), content_type="application/json")
    print(f"8. /pos/api/checkout/ (Empty cart) -> Status: {res.status_code}, Error: {res.json().get('error')}")
    assert res.status_code == 400

    # Invalid JSON
    res = client.post("/pos/api/checkout/", data="not a json", content_type="application/json")
    print(f"9. /pos/api/checkout/ (Invalid JSON) -> Status: {res.status_code}, Error: {res.json().get('error')}")
    assert res.status_code == 400

    # Non-existent product
    res = client.post("/pos/api/checkout/", data=json.dumps({
        "cart": [{"product_id": 999999, "quantity": 1}],
        "age_verified": True
    }), content_type="application/json")
    print(f"10. /pos/api/checkout/ (Product 999999) -> Status: {res.status_code}, Error: {res.json().get('error')}")
    assert res.status_code == 400

    # 7. Test /pos/api/checkout/ with real stock
    # Find a product with active stock
    p_with_stock = None
    for p in Product.objects.filter(is_active=True):
        if StockBatch.objects.filter(product=p, quantity__gt=0).exists():
            p_with_stock = p
            break

    if p_with_stock:
        payload = {
            "cart": [{"product_id": p_with_stock.id, "quantity": 1, "unit_price": float(p_with_stock.selling_price)}],
            "payment_method": "cash",
            "amount_tendered": float(p_with_stock.selling_price) + 100,
            "discount_amount": 0,
            "customer_name": "API Test Customer",
            "age_verified": True
        }
        res = client.post("/pos/api/checkout/", data=json.dumps(payload), content_type="application/json")
        print(f"11. /pos/api/checkout/ (Valid Purchase) -> Status: {res.status_code}")
        data = res.json()
        print(f"    Success: {data.get('success')}, Invoice: {data.get('invoice_number')}, Grand Total: {data.get('grand_total')}, Change: {data.get('change_due')}")
        assert res.status_code == 200
        assert data.get("success") is True

        # Check receipt and pdf urls
        r_url = data.get("receipt_url")
        p_url = data.get("pdf_url")
        res_r = client.get(r_url)
        print(f"    Receipt view ({r_url}) -> Status: {res_r.status_code}")
        assert res_r.status_code == 200

        res_p = client.get(p_url)
        print(f"    PDF view ({p_url}) -> Status: {res_p.status_code}, Content-Type: {res_p.get('Content-Type')}")
        assert res_p.status_code == 200
    else:
        print("11. [SKIP] No product with active stock to test valid purchase.")

    # 8. Test cashier role access to POS APIs
    cashier = User.objects.filter(role=User.Role.CASHIER).first()
    if cashier:
        client.force_login(cashier)
        print(f"\nLogged in as Cashier: {cashier.username}")
        res = client.get("/pos/api/search/")
        print(f"12. Cashier /pos/api/search/ -> Status: {res.status_code}")
        assert res.status_code == 200

        res = client.get("/customers/api/search/")
        print(f"13. Cashier /customers/api/search/ -> Status: {res.status_code}")
        assert res.status_code == 200
    else:
        print("\n[NOTE] No cashier user found in DB.")

    print("\nALL API TESTS COMPLETED!")

if __name__ == "__main__":
    test_apis()
