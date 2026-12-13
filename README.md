# Liquor Store Management System (Django) — Full System

A complete, production-ready Liquor Store Management System built with Python 3.12+, Django, Bootstrap 5, Chart.js, ReportLab, and OpenPyXL.

---

## 1. Features & Implemented Modules

1. **User Roles and Role-Based Permissions (RBAC):**
   - **Administrator:** Full system access, User Management, Store Settings, Audit Logs, Financial Reports.
   - **Store Manager:** Catalog, Inventory, Purchase Orders, Suppliers, Sales, Returns & Refunds, Business Reports.
   - **Cashier:** Dedicated POS Billing screen, scan barcodes, checkout (Cash/Card/UPI), print receipts, generate PDF invoices, view own sales.
   - **Inventory Staff:** View stock levels, record goods receipts against POs, stock adjustments, low stock & expiry tracking.

2. **Point of Sale (POS) & Billing:**
   - Real-time product search by barcode scanner, SKU, or name.
   - Category filtering & stock availability badges.
   - Live cart with quantity steppers, automatic subtotal, dynamic tax rates, and discount calculations.
   - Payment methods: Cash (auto change calculator), Card, and UPI.
   - **Legal Compliance:** Mandatory Minimum Purchase Age verification checkbox & Permitted Operating Hours check.
   - Thermal-printer-ready instant receipt popup (80mm / 58mm).
   - Instant downloadable PDF invoice generated with ReportLab.

3. **Sales Management & Returns:**
   - Complete sales history with search by invoice #, customer name, cashier, and date range.
   - Daily Closing Reconciliation Report (breakdown by payment methods and cashiers).
   - Controlled sales return and refund workflow with optional inventory restocking.

4. **Catalog & Product Management:**
   - Products, Categories, and Brands management.
   - Bottle volumes (180ml, 375ml, 750ml, 1000ml, etc.), product types (whisky, rum, vodka, gin, beer, wine).
   - Duplicate barcode & SKU prevention, price validations, product archival.

5. **Inventory Management & Audit Ledger:**
   - Batch-wise inventory tracking (`StockBatch`) with FEFO (First-Expired, First-Out) stock deduction.
   - Immutable stock movement audit ledger (`StockMovement`).
   - Quick stock intake, manual adjustments with mandatory audit reason, damaged/lost stock recording.
   - Automatic prevention of selling expired stock batches or overselling into negative quantities.

6. **Procurement & Supplier Management:**
   - Supplier directory with license/GSTIN, contact info, payment terms, and running balance ledger.
   - Purchase Orders creation with product and quantity lines.
   - Goods Receipt (GRN) workflow confirming deliveries, recording batch numbers and expiry dates, and updating stock atomically.
   - Supplier payment recording against balance.

7. **Customers & Walk-ins:**
   - Anonymous walk-in sales supported without registration.
   - Optional customer directory, phone search in POS, purchase & invoice history.

8. **Expense Management:**
   - Expense categories, amount, payment method, reference vouchers, and receipt attachments.

9. **Reports, Analytics & Exports:**
   - Sales Analytical Report (date filtered).
   - Product-wise sales ranking.
   - **Profit & Loss (P&L) Statement:** Distinguishes Gross Revenue, Taxes, Cost of Goods Sold (COGS), Gross Profit, Operating Expenses, and Net Profit.
   - Inventory Valuation Report (Cost Worth vs Retail Worth).
   - Low-Stock and Expiry Audits.
   - Tax & Duty Summary by configured slabs.
   - Cashier Performance Summary.
   - **One-click Export to Excel (.xlsx via OpenPyXL) and PDF (via ReportLab)**.

10. **Notifications & Alerts:**
    - Live alert banner & dropdown in top navbar for Low Stock, Near-Expiry, Expired stock, Pending deliveries, and Supplier payments due.
    - Automatic deduplication prevents notification spam.

11. **System Administration & Audit:**
    - Store Profile & Licensing configuration (License #, operating hours, legal age).
    - Dynamic Tax Rates configuration.
    - System Audit Logs viewer.

---

## 2. Setup & Execution

### Windows
```powershell
cd liquor_store
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo --password password123
python manage.py runserver
```

### Linux / macOS
```bash
cd liquor_store
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo --password password123
python manage.py runserver
```

---

## 3. Demo Credentials (Local Development)

After running `python manage.py seed_demo --password password123`:

| Role | Username | Password | Permitted Modules |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin1` | `password123` | Full access (Dashboard, POS, Reports, Users, Settings, Audit) |
| **Store Manager** | `manager1` | `password123` | Dashboard, POS, Sales, Inventory, Purchases, Suppliers, Reports |
| **Cashier** | `cashier1` | `password123` | POS Billing Terminal, Invoices, Receipts, Walk-in checkout |
| **Inventory Staff**| `stock1` | `password123` | Stock levels, Goods Receipt (GRN), Adjustments, Alerts |

---

## 4. Running Automated Tests

Run the full suite of 25 comprehensive automated tests:
```bash
python manage.py test tests
```
All tests verify role-based permissions, POS atomic checkout, FEFO inventory deductions, duplicate deduction prevention, expired stock blocking, goods receipt, sales returns, and ReportLab / OpenPyXL exports.
