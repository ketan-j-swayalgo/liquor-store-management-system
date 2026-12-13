"""DEV ONLY: creates rich demo users, suppliers, products, stock, sales, and expenses."""
import datetime
from decimal import Decimal
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from apps.accounts.models import User
from apps.customers.models import Customer
from apps.expenses.models import Expense, ExpenseCategory
from apps.inventory.models import StockBatch
from apps.inventory.services import receive_stock
from apps.notifications.services import sync_system_notifications
from apps.products.models import Brand, Product, ProductCategory
from apps.purchases.models import PurchaseOrder, PurchaseOrderItem
from apps.purchases.services import process_goods_receipt
from apps.sales.models import Sale
from apps.sales.services import process_sale_checkout
from apps.settings_app.models import StoreSettings, TaxRate
from apps.suppliers.models import Supplier


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument("--password", required=True, help="Password for demo users")

    def handle(self, *a, password, **o):
        if not settings.DEBUG:
            raise CommandError("seed_demo refuses to run with DEBUG=False")

        # 1. Store settings
        st = StoreSettings.load()
        st.store_name = "Gandharv Hotel"
        st.address = "Shop 12, High Street Galleria, M.G. Road, Pune 411001"
        st.phone = "+91 98220 12345"
        st.license_number = "FL-II/PUN/2024/7891"
        st.currency_symbol = "₹"
        st.minimum_purchase_age = 21
        st.sales_start_time = datetime.time(9, 0)
        st.sales_end_time = datetime.time(23, 0)
        st.save()

        # 2. Roles / Users
        users = {}
        for name, role in [("admin1", "admin"), ("manager1", "manager"), ("cashier1", "cashier"), ("stock1", "inventory")]:
            u, _ = User.objects.get_or_create(username=name, defaults={"role": role, "is_staff": role == "admin"})
            u.role = role
            u.set_password(password)
            u.save()
            users[name] = u

        # 3. Tax Rates
        tax0, _ = TaxRate.objects.get_or_create(name="Exempt (0%)", defaults={"rate_percent": Decimal("0.00")})
        tax5, _ = TaxRate.objects.get_or_create(name="Standard VAT (5%)", defaults={"rate_percent": Decimal("5.00")})
        tax12, _ = TaxRate.objects.get_or_create(name="Liquor Excise (12%)", defaults={"rate_percent": Decimal("12.00")})

        # 4. Categories
        whisky_cat, _ = ProductCategory.objects.get_or_create(name="Whisky")
        rum_cat, _ = ProductCategory.objects.get_or_create(name="Rum")
        vodka_cat, _ = ProductCategory.objects.get_or_create(name="Vodka")
        beer_cat, _ = ProductCategory.objects.get_or_create(name="Beer")
        wine_cat, _ = ProductCategory.objects.get_or_create(name="Wine")

        # 5. Brands
        b_jw, _ = Brand.objects.get_or_create(name="Johnnie Walker", defaults={"manufacturer": "Diageo"})
        b_om, _ = Brand.objects.get_or_create(name="Old Monk", defaults={"manufacturer": "Mohan Meakin"})
        b_sm, _ = Brand.objects.get_or_create(name="Smirnoff", defaults={"manufacturer": "Diageo"})
        b_kf, _ = Brand.objects.get_or_create(name="Kingfisher", defaults={"manufacturer": "United Breweries"})
        b_sula, _ = Brand.objects.get_or_create(name="Sula Vineyards", defaults={"manufacturer": "Sula Vineyards Ltd"})

        # 6. Suppliers
        s_usl, _ = Supplier.objects.get_or_create(name="United Spirits Distribution Ltd", defaults={
            "contact_person": "Vikram Malhotra", "phone": "9823011111", "email": "orders@usl.com",
            "payment_terms": "Net 30", "license_or_gstin": "27AAACU1234A1Z5"
        })
        s_pernod, _ = Supplier.objects.get_or_create(name="Pernod Ricard India Dist", defaults={
            "contact_person": "Rajesh Khanna", "phone": "9823022222", "email": "orders@pernod.com",
            "payment_terms": "Net 15", "license_or_gstin": "27AAACP5678B1Z2"
        })

        # 7. Products Catalog
        p_list = [
            dict(sku="JW-BLACK-750", barcode="890100010001", name="Johnnie Walker Black Label",
                 category=whisky_cat, brand=b_jw, supplier=s_usl, product_type="whisky", volume_ml=750,
                 purchase_price=Decimal("2400.00"), selling_price=Decimal("3100.00"), tax_rate=tax12, reorder_level=6),
            dict(sku="JW-RED-750", barcode="890100010002", name="Johnnie Walker Red Label",
                 category=whisky_cat, brand=b_jw, supplier=s_usl, product_type="whisky", volume_ml=750,
                 purchase_price=Decimal("1350.00"), selling_price=Decimal("1800.00"), tax_rate=tax12, reorder_level=8),
            dict(sku="OM-RUM-750", barcode="890100020001", name="Old Monk XXX Rum",
                 category=rum_cat, brand=b_om, supplier=s_usl, product_type="rum", volume_ml=750,
                 purchase_price=Decimal("420.00"), selling_price=Decimal("560.00"), tax_rate=tax12, reorder_level=12),
            dict(sku="OM-RUM-375", barcode="890100020002", name="Old Monk XXX Rum (Half)",
                 category=rum_cat, brand=b_om, supplier=s_usl, product_type="rum", volume_ml=375,
                 purchase_price=Decimal("230.00"), selling_price=Decimal("300.00"), tax_rate=tax12, reorder_level=10),
            dict(sku="SMIRNOFF-750", barcode="890100030001", name="Smirnoff Triple Distilled Vodka",
                 category=vodka_cat, brand=b_sm, supplier=s_pernod, product_type="vodka", volume_ml=750,
                 purchase_price=Decimal("780.00"), selling_price=Decimal("1050.00"), tax_rate=tax12, reorder_level=8),
            dict(sku="KF-PREM-650", barcode="890100040001", name="Kingfisher Premium Lager Beer",
                 category=beer_cat, brand=b_kf, supplier=s_usl, product_type="beer", volume_ml=650,
                 purchase_price=Decimal("130.00"), selling_price=Decimal("180.00"), tax_rate=tax5, reorder_level=24,
                 tracks_expiry=True),
            dict(sku="SULA-SHIRAZ-750", barcode="890100050001", name="Sula Dindori Reserve Shiraz",
                 category=wine_cat, brand=b_sula, supplier=s_pernod, product_type="wine", volume_ml=750,
                 purchase_price=Decimal("850.00"), selling_price=Decimal("1200.00"), tax_rate=tax5, reorder_level=6,
                 tracks_expiry=True),
        ]

        today = timezone.localdate()
        for pdata in p_list:
            sku = pdata.pop("sku")
            prod, _ = Product.objects.get_or_create(sku=sku, defaults=pdata)
            if not prod.batches.exists():
                exp = (today + datetime.timedelta(days=180)) if prod.tracks_expiry else None
                receive_stock(
                    product=prod, quantity=30, batch_number=f"INIT-{sku[:6]}",
                    unit_cost=prod.purchase_price, expiry_date=exp, user=users["admin1"]
                )

        # 8. Sample Customers
        c1, _ = Customer.objects.get_or_create(phone="9822100001", defaults={"name": "Amit Sharma", "email": "amit@example.com"})
        c2, _ = Customer.objects.get_or_create(phone="9822100002", defaults={"name": "Rohit Verma", "email": "rohit@example.com"})

        # 9. Sample Sales
        jw_prod = Product.objects.get(sku="JW-BLACK-750")
        om_prod = Product.objects.get(sku="OM-RUM-750")
        kf_prod = Product.objects.get(sku="KF-PREM-650")

        if Sale.objects.count() == 0:
            # Sale 1 (Cash)
            process_sale_checkout(
                cashier=users["cashier1"],
                items_data=[
                    {"product": jw_prod, "quantity": 1},
                    {"product": kf_prod, "quantity": 4},
                ],
                payment_method=Sale.PaymentMethod.CASH,
                customer=c1,
                amount_tendered=Decimal("4000.00"),
                age_verified=True,
                skip_hours_check=True,
            )
            # Sale 2 (UPI)
            process_sale_checkout(
                cashier=users["cashier1"],
                items_data=[
                    {"product": om_prod, "quantity": 2},
                ],
                payment_method=Sale.PaymentMethod.UPI,
                customer=c2,
                payment_reference="UPI/1234567890",
                age_verified=True,
                skip_hours_check=True,
            )

        # 10. Sample Expenses
        exp_cat_rent, _ = ExpenseCategory.objects.get_or_create(name="Store Rent & Rates")
        exp_cat_elec, _ = ExpenseCategory.objects.get_or_create(name="Electricity & Cooling")
        exp_cat_misc, _ = ExpenseCategory.objects.get_or_create(name="Store Consumables & Packaging")

        if Expense.objects.count() == 0:
            Expense.objects.create(
                category=exp_cat_rent, title="Monthly Store Rent for Premises",
                amount=Decimal("25000.00"), expense_date=today, payment_method="bank",
                reference_number="NEFT-RENT-001", created_by=users["manager1"]
            )
            Expense.objects.create(
                category=exp_cat_elec, title="Commercial Power Bill (Cooling chillers)",
                amount=Decimal("4850.00"), expense_date=today, payment_method="upi",
                reference_number="UPI-EBILL-881", created_by=users["manager1"]
            )
            Expense.objects.create(
                category=exp_cat_misc, title="Thermal POS paper rolls and carry bags",
                amount=Decimal("1200.00"), expense_date=today, payment_method="cash",
                created_by=users["manager1"]
            )

        # 11. Notifications Sync
        sync_system_notifications()

        self.stdout.write(self.style.SUCCESS(
            "Demo data successfully seeded!\n"
            "Users: admin1 (Admin), manager1 (Store Manager), cashier1 (Cashier), stock1 (Inventory Staff)\n"
            "Ready for testing in local environment."
        ))
