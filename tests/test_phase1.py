import datetime
from decimal import Decimal
from threading import Thread
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.inventory.models import StockBatch, StockMovement
from apps.inventory.services import StockError, adjust_stock, deduct_stock, receive_stock
from apps.products.models import Product, ProductCategory


def make_product(**kw):
    cat, _ = ProductCategory.objects.get_or_create(name="Whisky")
    d = dict(name="Test Whisky", sku="W-750", barcode="111", category=cat, volume_ml=750,
             purchase_price=Decimal("800"), selling_price=Decimal("1000"))
    d.update(kw)
    return Product.objects.create(**d)


class AuthAndRoles(TestCase):
    def setUp(self):
        for n, r in [("adm", "admin"), ("mgr", "manager"), ("csh", "cashier"), ("inv", "inventory")]:
            User.objects.create_user(n, password="pw-Test-123", role=r)

    def login(self, n):
        self.assertTrue(self.client.login(username=n, password="pw-Test-123"))

    def test_login_logout(self):
        r = self.client.post(reverse("login"), {"username": "adm", "password": "pw-Test-123"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse("products:list")).status_code, 200)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("products:list")).status_code, 302)

    def test_bad_login(self):
        r = self.client.post(reverse("login"), {"username": "adm", "password": "wrong"})
        self.assertEqual(r.status_code, 200)

    def test_anonymous_redirected(self):
        for name in ["products:list", "inventory:levels", "inventory:receive"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_cashier_blocked_from_inventory_and_product_management(self):
        self.login("csh")
        self.assertEqual(self.client.get(reverse("products:list")).status_code, 200)
        for name in ["inventory:levels", "inventory:receive", "inventory:adjust", "inventory:ledger", "products:create"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_cashier_cannot_see_cost(self):
        make_product()
        self.login("csh")
        self.assertNotContains(self.client.get(reverse("products:list")), "<th>Cost</th>")

    def test_inventory_staff_cannot_manage_products(self):
        self.login("inv")
        self.assertEqual(self.client.get(reverse("inventory:receive")).status_code, 200)
        self.assertEqual(self.client.get(reverse("products:create")).status_code, 403)

    def test_manager_can_create_product_and_audit_logged(self):
        self.login("mgr")
        cat = ProductCategory.objects.create(name="Rum")
        r = self.client.post(reverse("products:create"), dict(
            name="Rum", sku="r-1", barcode="222", category=cat.pk, product_type="rum", volume_ml=375,
            purchase_price="300", selling_price="400", reorder_level=5))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Product.objects.get().sku, "R-1")
        self.assertTrue(AuditLog.objects.filter(action="product.create").exists())


class ProductRules(TestCase):
    def setUp(self):
        User.objects.create_user("mgr", password="pw-Test-123", role="manager")
        self.client.login(username="mgr", password="pw-Test-123")
        self.p = make_product()

    def post(self, **over):
        d = dict(name="X", sku="NEW", barcode="999", category=self.p.category.pk, product_type="rum",
                 volume_ml=750, purchase_price="10", selling_price="20", reorder_level=1)
        d.update(over)
        return self.client.post(reverse("products:create"), d)

    def test_duplicate_barcode_and_sku_rejected(self):
        self.assertEqual(self.post(barcode="111").status_code, 200)
        self.assertEqual(self.post(sku="w-750").status_code, 200)
        self.assertEqual(Product.objects.count(), 1)

    def test_negative_price_and_low_selling_price_rejected(self):
        self.assertEqual(self.post(purchase_price="-1").status_code, 200)
        self.assertEqual(self.post(selling_price="5").status_code, 200)
        self.assertEqual(Product.objects.count(), 1)

    def test_archive_not_delete(self):
        self.client.post(reverse("products:archive", args=[self.p.pk]))
        self.p.refresh_from_db()
        self.assertFalse(self.p.is_active)
        with self.assertRaises(Exception):
            self.p.delete()


class InventoryRules(TestCase):
    def setUp(self):
        self.u = User.objects.create_user("inv", password="x", role="inventory")
        self.p = make_product()

    def test_receive_and_ledger(self):
        receive_stock(product=self.p, quantity=10, batch_number="B1", unit_cost=800, user=self.u)
        self.assertEqual(self.p.current_stock, 10)
        self.assertEqual(StockMovement.objects.get().quantity, 10)

    def test_expiry_required_when_tracked(self):
        p = make_product(sku="T", barcode="t", tracks_expiry=True)
        with self.assertRaises(StockError):
            receive_stock(product=p, quantity=1, batch_number="B", unit_cost=1)

    def test_adjustment_requires_reason_and_no_negative(self):
        receive_stock(product=self.p, quantity=5, batch_number="B1", unit_cost=800)
        b = StockBatch.objects.get()
        with self.assertRaises(StockError):
            adjust_stock(batch=b, delta=-1, reason=" ", user=self.u)
        with self.assertRaises(StockError):
            adjust_stock(batch=b, delta=-6, reason="oops", user=self.u)
        adjust_stock(batch=b, delta=-2, reason="breakage", user=self.u, kind="damage")
        self.assertEqual(self.p.current_stock, 3)
        self.assertTrue(AuditLog.objects.filter(action="stock.damage").exists())

    def test_deduct_fefo_blocks_expired_and_oversell(self):
        today = timezone.localdate()
        receive_stock(product=self.p, quantity=5, batch_number="OLD", unit_cost=1, expiry_date=today - datetime.timedelta(days=1))
        receive_stock(product=self.p, quantity=3, batch_number="B2", unit_cost=1, expiry_date=today + datetime.timedelta(days=90))
        receive_stock(product=self.p, quantity=3, batch_number="B1", unit_cost=1, expiry_date=today + datetime.timedelta(days=30))
        with self.assertRaises(StockError):  # only 6 sellable; expired 5 excluded
            deduct_stock(product=self.p, quantity=7, reference="S1")
        deduct_stock(product=self.p, quantity=4, reference="S2")
        self.assertEqual(StockBatch.objects.get(batch_number="B1").quantity, 0)  # earliest expiry first
        self.assertEqual(StockBatch.objects.get(batch_number="B2").quantity, 2)
        self.assertEqual(StockBatch.objects.get(batch_number="OLD").quantity, 5)

    def test_duplicate_deduction_blocked(self):
        receive_stock(product=self.p, quantity=5, batch_number="B1", unit_cost=1)
        deduct_stock(product=self.p, quantity=1, reference="INV-1")
        with self.assertRaises(StockError):
            deduct_stock(product=self.p, quantity=1, reference="INV-1")
        self.assertEqual(self.p.current_stock, 4)

    def test_movements_immutable(self):
        mv = receive_stock(product=self.p, quantity=1, batch_number="B1", unit_cost=1)
        mv.reason = "tamper"
        with self.assertRaises(ValueError):
            mv.save()
