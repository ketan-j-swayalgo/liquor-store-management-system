import datetime
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from apps.accounts.models import User
from apps.customers.models import Customer
from apps.expenses.models import Expense, ExpenseCategory
from apps.inventory.models import StockBatch, StockMovement
from apps.inventory.services import receive_stock
from apps.products.models import Brand, Product, ProductCategory
from apps.purchases.models import PurchaseOrder, PurchaseOrderItem
from apps.purchases.services import process_goods_receipt, record_supplier_payment
from apps.sales.models import Sale, SaleItem, SaleReturn
from apps.sales.services import SaleError, process_sale_checkout, process_sale_return
from apps.settings_app.models import StoreSettings, TaxRate
from apps.suppliers.models import Supplier


class CompleteLiquorStoreTests(TestCase):
    def setUp(self):
        # 1. Store settings
        self.settings = StoreSettings.load()
        self.settings.store_name = "Royal Spiritz"
        self.settings.minimum_purchase_age = 21
        self.settings.sales_start_time = None
        self.settings.sales_end_time = None
        self.settings.save()

        # 2. Roles
        self.admin = User.objects.create_user("adm", password="password123", role="admin", is_staff=True)
        self.manager = User.objects.create_user("mgr", password="password123", role="manager")
        self.cashier = User.objects.create_user("csh", password="password123", role="cashier")
        self.stock_staff = User.objects.create_user("inv", password="password123", role="inventory")

        # 3. Tax Rates & Categories & Brands
        self.tax12 = TaxRate.objects.create(name="VAT 12%", rate_percent=Decimal("12.00"))
        self.cat_whisky = ProductCategory.objects.create(name="Whisky")
        self.brand_jw = Brand.objects.create(name="Johnnie Walker")

        # 4. Supplier
        self.supplier = Supplier.objects.create(
            name="Apex Beverages Distribution",
            phone="9876543210",
            payment_terms="Net 30",
        )

        # 5. Products
        self.whisky = Product.objects.create(
            name="Johnnie Walker Black Label",
            sku="JW-BLACK-750",
            barcode="8901234567890",
            category=self.cat_whisky,
            brand=self.brand_jw,
            supplier=self.supplier,
            product_type="whisky",
            volume_ml=750,
            purchase_price=Decimal("2000.00"),
            selling_price=Decimal("2500.00"),
            tax_rate=self.tax12,
            reorder_level=5,
        )

        # Initial stock of 20 bottles
        receive_stock(
            product=self.whisky,
            quantity=20,
            batch_number="B-101",
            unit_cost=Decimal("2000.00"),
            user=self.admin,
        )

    # --- Role Based Access Tests ---
    def test_cashier_cannot_access_financial_reports_or_settings(self):
        self.client.login(username="csh", password="password123")
        self.assertEqual(self.client.get(reverse("reports:profit_loss")).status_code, 403)
        self.assertEqual(self.client.get(reverse("settings_app:settings")).status_code, 403)
        self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 403)

    def test_cashier_can_access_pos_terminal(self):
        self.client.login(username="csh", password="password123")
        resp = self.client.get(reverse("pos:terminal"))
        self.assertEqual(resp.status_code, 200)

    def test_manager_can_access_dashboard_and_reports(self):
        self.client.login(username="mgr", password="password123")
        self.assertEqual(self.client.get(reverse("dashboard:index")).status_code, 200)
        self.assertEqual(self.client.get(reverse("reports:sales")).status_code, 200)

    # --- Purchase Order & Goods Receipt Workflow Tests ---
    def test_purchase_order_and_goods_receipt(self):
        # Create PO
        po = PurchaseOrder.objects.create(
            po_number="PO-TEST-001",
            supplier=self.supplier,
            order_date=timezone.localdate(),
            created_by=self.manager,
        )
        po_item = PurchaseOrderItem.objects.create(
            purchase_order=po,
            product=self.whisky,
            quantity_ordered=10,
            unit_cost=Decimal("2000.00"),
            tax_rate=Decimal("12.00"),
        )
        po.recalculate_totals()
        self.assertEqual(po.total_amount, Decimal("22400.00")) # 20000 + 12% = 22400

        # Stock should NOT increase until GoodsReceipt is confirmed!
        self.assertEqual(self.whisky.current_stock, 20)

        # Confirm Goods Receipt for 10 units
        receipt = process_goods_receipt(
            purchase_order=po,
            supplier_invoice_number="SUP-INV-999",
            items_data=[{
                "po_item_id": po_item.id,
                "quantity": 10,
                "batch_number": "B-GRN-1",
                "unit_cost": Decimal("2000.00"),
            }],
            user=self.stock_staff,
        )

        # Now stock must increase to 30!
        self.whisky.refresh_from_db()
        self.assertEqual(self.whisky.current_stock, 30)

        # PO status must become 'received'
        po.refresh_from_db()
        self.assertEqual(po.status, PurchaseOrder.Status.RECEIVED)

        # Supplier balance must increase by 20000 (cost of received goods)
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.balance, Decimal("20000.00"))

        # Make payment to supplier
        pay = record_supplier_payment(
            supplier=self.supplier,
            amount=Decimal("15000.00"),
            payment_date=timezone.localdate(),
            payment_method="bank_transfer",
            user=self.admin,
        )
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.balance, Decimal("5000.00"))

    # --- POS Checkout & Stock Deduction Tests ---
    def test_pos_checkout_atomic_deduction(self):
        initial_stock = self.whisky.current_stock
        customer = Customer.objects.create(name="Rahul Roy", phone="9988776655")

        sale = process_sale_checkout(
            cashier=self.cashier,
            items_data=[{"product": self.whisky, "quantity": 3}],
            payment_method=Sale.PaymentMethod.CASH,
            customer=customer,
            amount_tendered=Decimal("10000.00"),
            age_verified=True,
            skip_hours_check=True,
        )

        # Check invoice totals: unit_price 2500, tax 12% = 300, total per bottle 2800. 3 bottles = 8400.
        self.assertEqual(sale.grand_total, Decimal("8400.00"))
        self.assertEqual(sale.change_due, Decimal("1600.00"))

        # Inventory must decrease exactly by 3
        self.whisky.refresh_from_db()
        self.assertEqual(self.whisky.current_stock, initial_stock - 3)

        # Stock movement ledger must contain SALE movement
        self.assertTrue(StockMovement.objects.filter(product=self.whisky, kind=StockMovement.Kind.SALE, reference=sale.invoice_number).exists())

    # --- Expired Stock Sale Prevention Tests ---
    def test_expired_product_sale_blocked(self):
        beer_cat = ProductCategory.objects.create(name="Beer")
        beer = Product.objects.create(
            name="Expired Test Beer",
            sku="BEER-EXP",
            barcode="777777777777",
            category=beer_cat,
            product_type="beer",
            volume_ml=650,
            purchase_price=Decimal("100.00"),
            selling_price=Decimal("150.00"),
            tracks_expiry=True,
        )
        yesterday = timezone.localdate() - datetime.timedelta(days=1)
        receive_stock(
            product=beer,
            quantity=5,
            batch_number="OLD-BATCH",
            unit_cost=Decimal("100.00"),
            expiry_date=yesterday,
        )

        # Attempting sale of expired batch must raise error
        with self.assertRaises(SaleError):
            process_sale_checkout(
                cashier=self.cashier,
                items_data=[{"product": beer, "quantity": 1}],
                payment_method=Sale.PaymentMethod.CASH,
                age_verified=True,
                skip_hours_check=True,
            )

    # --- Sales Returns and Restocking Tests ---
    def test_sales_return_and_restocking(self):
        sale = process_sale_checkout(
            cashier=self.cashier,
            items_data=[{"product": self.whisky, "quantity": 2}],
            payment_method=Sale.PaymentMethod.CASH,
            amount_tendered=Decimal("6000.00"),
            age_verified=True,
            skip_hours_check=True,
        )
        stock_after_sale = self.whisky.current_stock
        sale_item = sale.items.first()

        # Process return with restock=True
        ret = process_sale_return(
            original_sale=sale,
            items_to_return=[{"sale_item_id": sale_item.id, "quantity": 1, "restock": True}],
            processed_by=self.manager,
            reason="Unopened bottle returned by customer",
        )

        # Stock must be restored by 1
        self.whisky.refresh_from_db()
        self.assertEqual(self.whisky.current_stock, stock_after_sale + 1)
        self.assertEqual(sale.returns.count(), 1)

    # --- PDF Invoice & Thermal Receipt Generation Tests ---
    def test_pdf_invoice_and_receipt_views(self):
        sale = process_sale_checkout(
            cashier=self.cashier,
            items_data=[{"product": self.whisky, "quantity": 1}],
            payment_method=Sale.PaymentMethod.CASH,
            age_verified=True,
            skip_hours_check=True,
        )
        self.client.login(username="csh", password="password123")

        # Thermal receipt view
        r_receipt = self.client.get(reverse("sales:thermal_receipt", args=[sale.pk]))
        self.assertEqual(r_receipt.status_code, 200)
        self.assertContains(r_receipt, sale.invoice_number)

        # PDF invoice view (ReportLab generated)
        r_pdf = self.client.get(reverse("sales:pdf_invoice", args=[sale.pk]))
        self.assertEqual(r_pdf.status_code, 200)
        self.assertEqual(r_pdf["Content-Type"], "application/pdf")
        self.assertTrue(len(r_pdf.content) > 100)

    # --- Reporting Calculations & Excel Export Tests ---
    def test_reports_excel_export(self):
        self.client.login(username="adm", password="password123")
        r = self.client.get(reverse("reports:sales") + "?export=excel")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.assertTrue(len(r.content) > 100)
