import os
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(os.path.dirname(__file__), "ppt_assets")
os.makedirs(OUT_DIR, exist_ok=True)

NAVY = (15, 23, 42)
AMBER = (217, 119, 6)
AMBER_LIGHT = (254, 243, 199)
INDIGO = (30, 58, 138)
INDIGO_LIGHT = (219, 234, 254)
EMERALD = (5, 150, 105)
EMERALD_LIGHT = (209, 250, 229)
CRIMSON = (220, 38, 38)
CRIMSON_LIGHT = (254, 226, 226)
SLATE = (71, 85, 105)
BORDER = (203, 213, 225)
BG = (255, 255, 255)
HEADER_BG = (241, 245, 249)


def load_font(size, bold=False, mono=False):
    candidates = []
    if mono:
        candidates = ["consola.ttf", "cour.ttf"]
    elif bold:
        candidates = ["calibrib.ttf", "arialbd.ttf", "segoeuib.ttf"]
    else:
        candidates = ["calibri.ttf", "arial.ttf", "segoeui.ttf"]
    for name in candidates:
        path = os.path.join("C:\\Windows\\Fonts", name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


F_TITLE = load_font(30, bold=True)
F_SUB = load_font(20, bold=True)
F_BODY = load_font(19, bold=False)
F_SMALL = load_font(17, bold=False)
F_MONO = load_font(17, mono=True)


def new_card(title, badge_text, accent=INDIGO, w=915, h=864):
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    # Outer border
    d.rounded_rectangle([2, 2, w - 3, h - 3], radius=16, outline=BORDER, width=3)
    # Header bar
    d.rounded_rectangle([2, 2, w - 3, 74], radius=16, fill=HEADER_BG)
    d.rectangle([2, 54, w - 3, 74], fill=HEADER_BG)
    d.line([2, 74, w - 3, 74], fill=BORDER, width=2)
    # Accent pill
    d.rounded_rectangle([18, 16, 118, 58], radius=10, fill=accent)
    tb = d.textbbox((0, 0), badge_text, font=F_SUB)
    tw = tb[2] - tb[0]
    d.text((68 - tw // 2, 24), badge_text, font=F_SUB, fill=(255, 255, 255))
    d.text((134, 21), title, font=F_TITLE, fill=NAVY)
    return img, d


def box(d, x1, y1, x2, y2, text, fill=(255, 255, 255), outline=NAVY, text_color=NAVY, font=F_BODY, radius=10):
    d.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=3)
    lines = text.split("\n")
    total_h = len(lines) * 24
    cy = (y1 + y2) // 2 - total_h // 2
    for line in lines:
        bb = d.textbbox((0, 0), line, font=font)
        lw = bb[2] - bb[0]
        d.text(((x1 + x2) // 2 - lw // 2, cy), line, font=font, fill=text_color)
        cy += 24


def arrow(d, x1, y1, x2, y2, color=SLATE, label="", label_offset=(0, -22)):
    d.line([x1, y1, x2, y2], fill=color, width=3)
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    ah = 12
    p1 = (x2 - ah * math.cos(angle - 0.45), y2 - ah * math.sin(angle - 0.45))
    p2 = (x2 - ah * math.cos(angle + 0.45), y2 - ah * math.sin(angle + 0.45))
    d.polygon([(x2, y2), p1, p2], fill=color)
    if label:
        mx = (x1 + x2) // 2 + label_offset[0]
        my = (y1 + y2) // 2 + label_offset[1]
        bb = d.textbbox((0, 0), label, font=F_SMALL)
        lw = bb[2] - bb[0]
        d.rectangle([mx - lw // 2 - 4, my - 2, mx + lw // 2 + 4, my + 20], fill=BG)
        d.text((mx - lw // 2, my), label, font=F_SMALL, fill=color)


def make_dfd():
    img, d = new_card("Data Flow Diagram (Level 0 & 1)", "1. DFD", INDIGO)
    # External entities
    box(d, 35, 130, 245, 220, "Cashier /\nPOS User", fill=INDIGO_LIGHT, outline=INDIGO)
    box(d, 35, 390, 245, 480, "Store\nManager", fill=INDIGO_LIGHT, outline=INDIGO)
    box(d, 35, 650, 245, 740, "Liquor\nSupplier", fill=INDIGO_LIGHT, outline=INDIGO)

    # Central Processes (circles/rounded)
    box(d, 340, 120, 580, 230, "1.0 POS Billing\n& Age Check", fill=AMBER_LIGHT, outline=AMBER, radius=30)
    box(d, 340, 380, 580, 490, "2.0 FEFO Stock\n& Audit Ledger", fill=AMBER_LIGHT, outline=AMBER, radius=30)
    box(d, 340, 640, 580, 750, "3.0 Purchase\n& GRN Intake", fill=AMBER_LIGHT, outline=AMBER, radius=30)

    # Data Stores
    box(d, 665, 130, 880, 220, "D1: Sales &\nSaleItem DB", fill=EMERALD_LIGHT, outline=EMERALD, radius=4)
    box(d, 665, 390, 880, 480, "D2: StockBatch\n& Movement", fill=EMERALD_LIGHT, outline=EMERALD, radius=4)
    box(d, 665, 650, 880, 740, "D3: PurchaseOrder\n& Supplier", fill=EMERALD_LIGHT, outline=EMERALD, radius=4)

    arrow(d, 245, 175, 340, 175, INDIGO, "Scan/Pay", (0, -26))
    arrow(d, 245, 435, 340, 435, INDIGO, "Adjust", (0, -26))
    arrow(d, 245, 695, 340, 695, INDIGO, "Invoice", (0, -26))

    arrow(d, 580, 175, 665, 175, EMERALD, "Commit", (0, -26))
    arrow(d, 580, 435, 665, 435, EMERALD, "Log", (0, -26))
    arrow(d, 580, 695, 665, 695, EMERALD, "GRN", (0, -26))

    arrow(d, 460, 230, 460, 380, AMBER, "Deduct FEFO", (56, -12))
    arrow(d, 460, 640, 460, 490, AMBER, "Add Batch", (54, -12))
    img.save(os.path.join(OUT_DIR, "diag_dfd.png"))


def make_erd():
    img, d = new_card("Entity Relationship Diagram", "2. ERD", EMERALD)
    entities = [
        (35, 110, 275, 290, "User (RBAC)\n─────────\nPK id\nusername\nrole (4 types)"),
        (335, 110, 585, 290, "Sale\n─────────\nPK id | FK cashier\ninvoice_number\ngrand_total, tax"),
        (640, 110, 880, 290, "SaleItem\n─────────\nPK id | FK sale\nFK product\nqty, unit_price"),
        (35, 360, 275, 540, "Supplier\n─────────\nPK id\nname, gstin\nbalance"),
        (335, 360, 585, 540, "Product\n─────────\nPK id | FK cat\nsku, barcode\nvolume_ml, price"),
        (640, 360, 880, 540, "StockBatch\n─────────\nPK id | FK product\nbatch_number\nexpiry_date, qty"),
        (175, 610, 445, 790, "PurchaseOrder\n─────────\nPK id | FK supplier\nstatus (Draft/Rcvd)"),
        (515, 610, 815, 790, "StockMovement\n─────────\nPK id | FK batch\nkind, qty (Immutable)"),
    ]
    for x1, y1, x2, y2, txt in entities:
        box(d, x1, y1, x2, y2, txt, fill=(255, 255, 255), outline=NAVY, font=F_SMALL)
    arrow(d, 275, 200, 335, 200, INDIGO, "1:N", (0, -24))
    arrow(d, 585, 200, 640, 200, INDIGO, "1:N", (0, -24))
    arrow(d, 760, 290, 585, 360, INDIGO, "M:1", (-28, -14))
    arrow(d, 585, 450, 640, 450, EMERALD, "1:N", (0, -24))
    arrow(d, 155, 540, 235, 610, AMBER, "1:N", (-32, -8))
    arrow(d, 760, 540, 690, 610, CRIMSON, "1:N", (32, -8))
    img.save(os.path.join(OUT_DIR, "diag_erd.png"))


def make_flowchart():
    img, d = new_card("Flow Chart (POS Checkout)", "3. FLOW", AMBER)
    box(d, 315, 100, 600, 165, "Start: Scan Barcode / SKU", fill=EMERALD_LIGHT, outline=EMERALD, radius=30)
    box(d, 285, 205, 630, 280, "Verify Permitted Hours &\nCustomer Age >= Min Age?", fill=AMBER_LIGHT, outline=AMBER)
    box(d, 680, 210, 885, 275, "Block Sale &\nShow Alert", fill=CRIMSON_LIGHT, outline=CRIMSON)
    box(d, 285, 325, 630, 405, "Check Non-Expired Stock\n(FEFO Order by Expiry)", fill=INDIGO_LIGHT, outline=INDIGO)
    box(d, 285, 450, 630, 530, "Atomic DB Transaction:\nLock Batch & Deduct Qty", fill=INDIGO_LIGHT, outline=INDIGO)
    box(d, 285, 575, 630, 655, "Create Sale, SaleItem &\nImmutable StockMovement", fill=INDIGO_LIGHT, outline=INDIGO)
    box(d, 265, 700, 650, 775, "Print 80mm Receipt / PDF &\nPlay Web Audio Chime", fill=EMERALD_LIGHT, outline=EMERALD, radius=30)

    arrow(d, 457, 165, 457, 205, SLATE)
    arrow(d, 630, 242, 680, 242, CRIMSON, "No", (0, -24))
    arrow(d, 457, 280, 457, 325, EMERALD, "Yes", (28, -10))
    arrow(d, 457, 405, 457, 450, SLATE)
    arrow(d, 457, 530, 457, 575, SLATE)
    arrow(d, 457, 655, 457, 700, EMERALD)
    img.save(os.path.join(OUT_DIR, "diag_flow.png"))


def make_class():
    img, d = new_card("Class Diagram (Core Domain)", "4. CLASS", INDIGO)
    box(d, 35, 110, 295, 340, "User (AbstractUser)\n──────────────\n+ role: RoleChoices\n+ effective_role()\n+ has_role(*roles)", fill=INDIGO_LIGHT, outline=INDIGO, font=F_SMALL)
    box(d, 325, 110, 595, 340, "Product\n──────────────\n+ sku, barcode\n+ volume_ml, price\n+ tracks_expiry\n+ sellable_stock()", fill=(255, 255, 255), outline=NAVY, font=F_SMALL)
    box(d, 625, 110, 880, 340, "StockBatch\n──────────────\n+ batch_number\n+ expiry_date\n+ quantity\n+ unit_cost", fill=(255, 255, 255), outline=NAVY, font=F_SMALL)

    box(d, 35, 420, 430, 640, "SaleService (services.py)\n──────────────────────\n+ verify_sales_compliance()\n+ process_sale_checkout()\n+ process_sale_return()", fill=AMBER_LIGHT, outline=AMBER, font=F_SMALL)
    box(d, 480, 420, 880, 640, "InventoryService (services.py)\n──────────────────────\n+ receive_stock()\n+ adjust_stock()\n+ deduct_stock() [FEFO]", fill=EMERALD_LIGHT, outline=EMERALD, font=F_SMALL)

    box(d, 180, 695, 735, 810, "POSBillingView (CapabilityRequiredMixin)\n+ capability = 'pos.access'  |  get() / post()", fill=HEADER_BG, outline=NAVY, font=F_SMALL)

    arrow(d, 430, 530, 480, 530, AMBER, "calls", (0, -24))
    arrow(d, 457, 695, 250, 640, INDIGO)
    arrow(d, 595, 225, 625, 225, SLATE, "1..*", (0, -24))
    arrow(d, 680, 420, 740, 340, EMERALD, "locks", (32, -8))
    img.save(os.path.join(OUT_DIR, "diag_class.png"))


def make_component():
    img, d = new_card("Component Diagram", "5. COMP", EMERALD)
    box(d, 50, 115, 865, 235, "Presentation Components\nBootstrap 5.3 Templates  |  Chart.js Telemetry  |  POS JS & Web Audio API", fill=INDIGO_LIGHT, outline=INDIGO)
    box(d, 50, 290, 425, 490, "Core Django Apps (14)\naccounts, products, inventory,\nsales, pos, purchases, suppliers,\ncustomers, expenses, reports,\naudit, notifications, settings_app", fill=(255, 255, 255), outline=NAVY, font=F_SMALL)
    box(d, 490, 290, 865, 490, "Business Service & Auth\nCapabilityRequiredMixin (RBAC)\ninventory.services (FEFO)\nsales.services (Atomic Checkout)\nnotifications.services (Alerts)", fill=AMBER_LIGHT, outline=AMBER, font=F_SMALL)
    box(d, 50, 550, 425, 710, "Document & Export Engine\nReportLab (PDF Invoices/Reports)\nOpenPyXL (.xlsx Exports)\n80mm Thermal Print CSS", fill=EMERALD_LIGHT, outline=EMERALD, font=F_SMALL)
    box(d, 490, 550, 865, 710, "Persistence & Media\nDjango ORM (22+ Models)\nSQLite3 (Dev) / PostgreSQL (Prod)\nLocal Media & Static Assets", fill=HEADER_BG, outline=NAVY, font=F_SMALL)

    arrow(d, 240, 235, 240, 290, INDIGO)
    arrow(d, 675, 235, 675, 290, INDIGO)
    arrow(d, 425, 390, 490, 390, AMBER)
    arrow(d, 240, 490, 240, 550, EMERALD)
    arrow(d, 675, 490, 675, 550, NAVY)
    img.save(os.path.join(OUT_DIR, "diag_component.png"))


def make_deployment():
    img, d = new_card("Deployment Diagram", "6. DEPLOY", CRIMSON)
    box(d, 45, 115, 385, 360, "<<Client Node>>\nPOS Terminal / Browser\n──────────────────\n• Chrome / Edge UI\n• USB Barcode Scanner\n• 80mm ESC/POS Printer\n• Cash Drawer", fill=INDIGO_LIGHT, outline=INDIGO, font=F_SMALL)
    box(d, 480, 115, 870, 360, "<<Application Server>>\nPython 3.12+ / Django 5.2\n──────────────────\n• WSGI / Gunicorn\n• RBAC & CSRF Middleware\n• ReportLab & OpenPyXL\n• StaticFiles / WhiteNoise", fill=AMBER_LIGHT, outline=AMBER, font=F_SMALL)
    box(d, 175, 470, 740, 730, "<<Database & Storage Node>>\nPostgreSQL 15+ (Production) / SQLite3 (Dev)\n──────────────────────────────────\n• Transactional Row Locking (select_for_update)\n• Product Images & Expense Vouchers (media/)\n• Automated Daily Backups & Audit Logs", fill=EMERALD_LIGHT, outline=EMERALD, font=F_SMALL)

    arrow(d, 385, 235, 480, 235, INDIGO, "HTTPS/LAN", (0, -26))
    arrow(d, 675, 360, 560, 470, EMERALD, "TCP/ORM", (45, -10))
    img.save(os.path.join(OUT_DIR, "diag_deployment.png"))


def make_sequence():
    img, d = new_card("Sequence Diagram (Checkout)", "7. SEQ", AMBER)
    actors = [
        (95, "Cashier"),
        (285, "POS UI"),
        (485, "SalesSvc"),
        (675, "InvSvc"),
        (835, "DB"),
    ]
    for x, name in actors:
        box(d, x - 62, 105, x + 62, 160, name, fill=INDIGO_LIGHT, outline=INDIGO, font=F_SMALL)
        d.line([x, 160, x, 790], fill=BORDER, width=3)

    steps = [
        (210, 95, 285, "1. Scan Barcode & Age OK", INDIGO),
        (280, 285, 485, "2. POST /pos/checkout/", INDIGO),
        (350, 485, 675, "3. deduct_stock(FEFO)", AMBER),
        (420, 675, 835, "4. SELECT FOR UPDATE", CRIMSON),
        (490, 835, 675, "5. Commit StockMovement", EMERALD),
        (560, 485, 835, "6. Save Sale & SaleItems", EMERALD),
        (640, 485, 285, "7. JSON Invoice + Status", INDIGO),
        (720, 285, 95, "8. 80mm Receipt + Chime", EMERALD),
    ]
    for y, x1, x2, lbl, col in steps:
        arrow(d, x1, y, x2, y, col, lbl, (0, -24))
    img.save(os.path.join(OUT_DIR, "diag_sequence.png"))


def make_block():
    img, d = new_card("System Block Diagram (4-Tier)", "8. BLOCK", NAVY)
    box(d, 75, 115, 840, 225, "TIER 1: Presentation & Hardware\nBarcode Scanner  |  POS Terminal  |  Dashboard  |  80mm Printer", fill=INDIGO_LIGHT, outline=INDIGO)
    box(d, 75, 280, 840, 390, "TIER 2: Security & Routing Gate\nDjango URL Resolver  |  RBAC (4 Roles)  |  CSRF & Session Guard", fill=CRIMSON_LIGHT, outline=CRIMSON)
    box(d, 75, 445, 840, 565, "TIER 3: Atomic Business Services\nAge/Hours Gate  |  FEFO Stock Engine  |  P&L / Tax Analytics", fill=AMBER_LIGHT, outline=AMBER)
    box(d, 75, 620, 840, 740, "TIER 4: Persistence & Reporting\nSQLite3 / PostgreSQL  |  Immutable Audit Log  |  ReportLab / OpenPyXL", fill=EMERALD_LIGHT, outline=EMERALD)

    arrow(d, 457, 225, 457, 280, SLATE)
    arrow(d, 457, 390, 457, 445, SLATE)
    arrow(d, 457, 565, 457, 620, SLATE)
    img.save(os.path.join(OUT_DIR, "diag_block.png"))


def make_test_chart():
    w, h = 900, 520
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([2, 2, w - 3, h - 3], radius=16, outline=BORDER, width=3)
    d.text((28, 20), "Automated Django Test Suite Coverage (25 / 25 Passed — 100%)", font=F_TITLE, fill=NAVY)
    d.text((28, 58), "Verified via: python manage.py test tests  (Duration: 103.612s | 0 Failures)", font=F_SMALL, fill=EMERALD)

    bars = [
        ("RBAC & Permissions (4 Roles)", 5, 5, INDIGO),
        ("POS Atomic Checkout & Age Gate", 5, 5, EMERALD),
        ("FEFO Deduction & Expiry Block", 5, 5, AMBER),
        ("Purchase Orders & GRN Intake", 4, 4, INDIGO),
        ("Sales Returns & Restocking", 3, 3, EMERALD),
        ("ReportLab PDF & OpenPyXL XLSX", 3, 3, AMBER),
    ]
    y = 115
    for label, passed, total, col in bars:
        d.text((28, y + 8), label, font=F_BODY, fill=NAVY)
        bar_x = 400
        max_w = 380
        bw = int(max_w * (passed / 5.0))
        d.rounded_rectangle([bar_x, y + 4, bar_x + max_w, y + 36], radius=8, fill=HEADER_BG)
        d.rounded_rectangle([bar_x, y + 4, bar_x + bw, y + 36], radius=8, fill=col)
        d.text((bar_x + max_w + 18, y + 8), f"{passed}/{total} PASS", font=F_SUB, fill=EMERALD)
        y += 62
    img.save(os.path.join(OUT_DIR, "test_chart.png"))


if __name__ == "__main__":
    make_dfd()
    make_erd()
    make_flowchart()
    make_class()
    make_component()
    make_deployment()
    make_sequence()
    make_block()
    make_test_chart()
    print("Generated all diagrams in:", OUT_DIR)
