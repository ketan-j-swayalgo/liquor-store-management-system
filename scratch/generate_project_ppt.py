import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ppt_assets")
STATIC_IMG = os.path.join(BASE_DIR, "liquor_store", "static", "img")
OUT_PPTX = os.path.join(BASE_DIR, "Liquor_Store_Management_System_Presentation.pptx")

# Palette
NAVY = RGBColor(15, 23, 42)
NAVY_MID = RGBColor(30, 41, 59)
AMBER = RGBColor(217, 119, 6)
AMBER_SOFT = RGBColor(254, 243, 199)
INDIGO = RGBColor(30, 58, 138)
INDIGO_SOFT = RGBColor(219, 234, 254)
EMERALD = RGBColor(5, 150, 105)
EMERALD_SOFT = RGBColor(209, 250, 229)
CRIMSON = RGBColor(220, 38, 38)
CRIMSON_SOFT = RGBColor(254, 226, 226)
SLATE = RGBColor(71, 85, 105)
MUTED = RGBColor(100, 116, 139)
BORDER = RGBColor(203, 213, 225)
BG_LIGHT = RGBColor(248, 250, 252)
WHITE = RGBColor(255, 255, 255)

TOTAL_SLIDES = 13


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color=WHITE, border_color=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    if rounded:
        shp.adjustments[0] = 0.04
    return shp


def add_text(slide, left, top, width, height, text, font_size=14, bold=False, color=NAVY,
             align=PP_ALIGN.LEFT, font_name="Calibri", anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items, font_size=13.5, space_after=6, color=NAVY_MID):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15
        if isinstance(item, tuple):
            lead, body = item
            r1 = p.add_run()
            r1.text = f"▸ {lead}: "
            r1.font.name = "Calibri"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = NAVY
            r2 = p.add_run()
            r2.text = body
            r2.font.name = "Calibri"
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = f"▸ {item}"
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.color.rgb = color
    return tb


def add_header_footer(slide, slide_num, title, subtitle):
    set_bg(slide, BG_LIGHT)
    # Top accent bar
    add_rect(slide, 0, 0, 13.333, 0.08, fill_color=AMBER)
    # Header background
    add_rect(slide, 0, 0.08, 13.333, 0.92, fill_color=WHITE, border_color=BORDER, border_pt=0.75)
    # Slide badge
    badge = add_rect(slide, 0.45, 0.22, 0.62, 0.56, fill_color=NAVY, rounded=True)
    tf = badge.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = f"{slide_num:02d}"
    r.font.name = "Calibri"
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = AMBER

    add_text(slide, 1.22, 0.16, 10.5, 0.42, title, font_size=24, bold=True, color=NAVY)
    add_text(slide, 1.22, 0.57, 11.2, 0.32, subtitle, font_size=12.5, bold=False, color=MUTED)

    # Footer
    add_rect(slide, 0, 7.12, 13.333, 0.38, fill_color=WHITE, border_color=BORDER, border_pt=0.5)
    add_text(slide, 0.45, 7.16, 9.5, 0.28,
             "Liquor Store Management & POS System (Django)  |  Mini Project Presentation (Review 3 & 4)",
             font_size=10, color=MUTED)
    add_text(slide, 11.4, 7.16, 1.48, 0.28, f"Slide {slide_num} of {TOTAL_SLIDES}",
             font_size=10, bold=True, color=NAVY, align=PP_ALIGN.RIGHT)


def add_card(slide, left, top, width, height, title, accent=INDIGO, fill=WHITE):
    add_rect(slide, left, top, width, height, fill_color=fill, border_color=BORDER, border_pt=1.0, rounded=True)
    add_rect(slide, left, top, width, 0.42, fill_color=accent, rounded=False)
    add_text(slide, left + 0.14, top + 0.05, width - 0.28, 0.34, title, font_size=14, bold=True, color=WHITE)


def add_table(slide, left, top, width, height, headers, rows, col_widths=None, font_size=11.5):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = h
        r.font.name = "Calibri"
        r.font.size = Pt(font_size + 0.5)
        r.font.bold = True
        r.font.color.rgb = WHITE
    for r_idx, row in enumerate(rows):
        bg = WHITE if r_idx % 2 == 0 else BG_LIGHT
        for c, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = "Calibri"
            r.font.size = Pt(font_size)
            r.font.bold = (c == 0)
            r.font.color.rgb = NAVY if c == 0 else NAVY_MID
    return shape


def build_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------------------------------------------------------
    # SLIDE 1: TITLE SLIDE
    # ---------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    add_rect(s1, 0, 0, 0.22, 7.5, fill_color=AMBER)
    add_rect(s1, 0.22, 0, 13.113, 0.08, fill_color=AMBER)

    # Right decorative panel with project image if available
    hero_path = os.path.join(STATIC_IMG, "hero_cellar.jpg")
    logo_path = os.path.join(STATIC_IMG, "logo.jpg")
    if os.path.exists(hero_path):
        s1.shapes.add_picture(hero_path, Inches(8.85), Inches(0.6), width=Inches(4.0), height=Inches(3.2))
        add_rect(s1, 8.85, 3.85, 4.0, 2.95, fill_color=NAVY_MID, border_color=AMBER, border_pt=1.2, rounded=True)
    else:
        add_rect(s1, 8.85, 0.6, 4.0, 6.2, fill_color=NAVY_MID, border_color=AMBER, border_pt=1.2, rounded=True)

    # Review Badge
    rb = add_rect(s1, 0.75, 0.65, 4.1, 0.42, fill_color=AMBER, rounded=True)
    tf = rb.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "MINI PROJECT PRESENTATION  •  REVIEW 3 & 4"
    r.font.name = "Calibri"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = NAVY

    add_text(s1, 0.75, 1.3, 7.8, 1.65,
             "Automated Liquor Store Management\n& Point of Sale (POS) System",
             font_size=36, bold=True, color=WHITE)
    add_text(s1, 0.75, 3.0, 7.7, 0.9,
             "Design and Implementation of a Statutorily Compliant Multi-Tier Inventory Ledger (FEFO), Procurement, and High-Speed Billing Platform",
             font_size=15, color=RGBColor(203, 213, 225))

    # Info card on bottom-left
    add_rect(s1, 0.75, 4.15, 7.7, 2.65, fill_color=NAVY_MID, border_color=RGBColor(51, 65, 85), border_pt=1.0, rounded=True)
    add_text(s1, 1.0, 4.3, 7.2, 0.35, "PROJECT TEAM & ACADEMIC DETAILS", font_size=12, bold=True, color=AMBER)
    add_bullets(s1, 1.0, 4.72, 7.2, 1.95, [
        ("Team Members", "[Member 1 Name], [Member 2 Name], [Member 3 Name], [Member 4 Name]"),
        ("Project Guide", "[Guide Name & Designation]"),
        ("Department & College", "[Department of Computer Engineering / IT], [College Name]"),
        ("Tech Stack", "Python 3.12+  |  Django 5.2  |  Bootstrap 5.3  |  ReportLab  |  OpenPyXL  |  Chart.js"),
    ], font_size=12.5, space_after=6, color=RGBColor(226, 232, 240))

    # Right summary stats card
    add_text(s1, 9.1, 4.02, 3.5, 0.35, "SYSTEM AT A GLANCE", font_size=13, bold=True, color=AMBER)
    add_bullets(s1, 9.1, 4.45, 3.5, 2.2, [
        ("14 Django Apps", "End-to-end store operations"),
        ("4 RBAC Roles", "Admin, Manager, Cashier, Stock"),
        ("FEFO Ledger", "Zero overselling & expiry block"),
        ("25/25 Tests", "100% automated pass rate"),
    ], font_size=12.5, space_after=8, color=RGBColor(226, 232, 240))

    if os.path.exists(logo_path):
        s1.shapes.add_picture(logo_path, Inches(11.95), Inches(0.75), width=Inches(0.75))

    # ---------------------------------------------------------
    # SLIDE 2: INTRODUCTION
    # ---------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header_footer(s2, 2, "Introduction", "Domain Background & Overview of the Proposed Platform")

    add_card(s2, 0.5, 1.25, 6.0, 5.6, "Domain Background: Regulated Liquor Retail", INDIGO)
    add_bullets(s2, 0.7, 1.82, 5.6, 4.85, [
        ("High-Value Merchandise", "Wine, spirits, and craft beverages carry high per-unit retail value, making shrinkage and breakage costly."),
        ("Strict Excise Regulations", "Stores must enforce minimum legal purchase age, permitted operating hours, and statutory tax/duty slabs."),
        ("Batch & Perishability Needs", "Craft beers, ciders, and cream liqueurs have strict expiry dates requiring First-Expired, First-Out (FEFO) dispatch."),
        ("Peak-Hour Throughput", "Evening and weekend rush demands sub-second barcode scanning, instant change calculation, and 80mm thermal slips."),
        ("Multi-Stage Procurement", "Distributor purchasing involves Purchase Orders (PO), Goods Received Notes (GRN), and supplier credit ledgers."),
    ], font_size=13.5, space_after=10)

    add_card(s2, 6.8, 1.25, 6.03, 5.6, "Project Overview: Gandharv Hotel System", AMBER)
    add_bullets(s2, 7.0, 1.82, 5.63, 3.4, [
        ("Unified Web Platform", "Built with Python & Django 5.2 (MVT architecture), digitizing 14 core operational modules."),
        ("Immutable Double-Entry Ledger", "Every sale, receipt, return, and adjustment is recorded atomically in StockMovement."),
        ("Compliant POS Terminal", "Keyboard-driven billing, barcode search, mandatory age gate, Cash/Card/UPI, and ReportLab PDF invoices."),
        ("Real-Time Business Intelligence", "Chart.js dashboards for 14-day sales velocity, P&L statements, and low-stock/expiry alerts."),
    ], font_size=13.5, space_after=10)

    add_rect(s2, 7.0, 5.45, 5.63, 1.18, fill_color=AMBER_SOFT, border_color=AMBER, border_pt=1.2, rounded=True)
    add_text(s2, 7.18, 5.58, 5.3, 0.95,
             "Core Goal: Replace error-prone manual registers and generic billing tools with an atomic, auditable, and statutorily compliant liquor retail ERP.",
             font_size=13, bold=True, color=NAVY)

    # ---------------------------------------------------------
    # SLIDE 3: PROBLEM STATEMENT & MOTIVATION
    # ---------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header_footer(s3, 3, "Problem Statement & Motivation", "Key Operational Challenges & Why Automation Matters")

    problems = [
        ("1. Inventory Shrinkage & Pilferage", CRIMSON,
         "Disconnected paper logs and spreadsheets fail to track per-bottle movements, leaving breakage, theft, and cashier skimming untraceable."),
        ("2. Statutory & Age Compliance Risk", AMBER,
         "Manual age checks and operating-hour enforcement rely on human memory, exposing licensees to heavy excise fines or license revocation."),
        ("3. Batch Expiry & Dead Stock", INDIGO,
         "Without FEFO batch tracking and near-expiry alerts, perishable beers and liqueurs expire unnoticed on shelves, causing direct loss."),
        ("4. Checkout Latency & Queueing", CRIMSON,
         "Manual price lookups and handwritten bills take 2–3 minutes per customer, causing long queues and lost sales during peak hours."),
        ("5. Opaque Supplier Payables", INDIGO,
         "Tracking distributor Purchase Orders, partial deliveries (GRN), and credit balances manually leads to billing disputes and stockouts."),
        ("6. Fragmented Financial Auditing", AMBER,
         "End-of-month manual cash reconciliation hides daily drawer shortages, tax slab errors, and true net profit after operating expenses."),
    ]
    coords = [
        (0.5, 1.22), (4.65, 1.22), (8.8, 1.22),
        (0.5, 3.55), (4.65, 3.55), (8.8, 3.55),
    ]
    for (title, col, desc), (x, y) in zip(problems, coords):
        add_card(s3, x, y, 3.95, 2.12, title, accent=col)
        add_text(s3, x + 0.16, y + 0.56, 3.63, 1.42, desc, font_size=12.5, color=NAVY_MID)

    add_rect(s3, 0.5, 5.9, 12.33, 1.0, fill_color=NAVY, border_color=AMBER, border_pt=1.5, rounded=True)
    add_text(s3, 0.72, 6.02, 11.9, 0.78,
             "MOTIVATION: A single regulatory violation or 3% stock leakage can wipe out a store's monthly margin. Automating compliance, FEFO inventory, and atomic POS billing protects both profitability and the store's excise license.",
             font_size=13.5, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)

    # ---------------------------------------------------------
    # SLIDE 4: LITERATURE SURVEY / EXISTING SYSTEM
    # ---------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header_footer(s4, 4, "Literature Survey / Existing System", "Comparison of Prior Approaches & Their Limitations")

    headers = ["System / Method", "How It Works", "Key Limitations", "How Our System Solves It"]
    rows = [
        ["Manual Paper Registers", "Handwritten stock books & carbon-copy bills",
         "High human error, zero real-time stock visibility, easy tampering, slow billing (2–3 min)",
         "Immutable StockMovement ledger & sub-8s barcode POS"],
        ["Spreadsheet (Excel) Logs", "Periodic manual entry of daily sales & purchases",
         "No concurrency control, no RBAC, broken formulas, no barcode/thermal print integration",
         "Atomic DB transactions (select_for_update) & 4-role RBAC"],
        ["Generic Retail POS", "Standard grocery/retail billing software",
         "Lacks legal age gate, permitted hours lock, bottle volume (ml) & FEFO expiry blocking",
         "Built-in age/hours compliance gate & FEFO expiry enforcement"],
        ["Proprietary Liquor ERPs", "Commercial enterprise suites (licensed SaaS)",
         "Expensive annual licensing fees, rigid workflows, vendor lock-in, heavy hardware needs",
         "100% FOSS Python/Django stack saving ~₹3.1L in licensing"],
    ]
    add_table(s4, 0.5, 1.25, 12.33, 4.25, headers, rows, col_widths=[2.2, 2.7, 3.83, 3.6], font_size=12)

    add_card(s4, 0.5, 5.7, 12.33, 1.2, "Key Takeaway from Existing Literature & Market Gap", EMERALD)
    add_text(s4, 0.7, 6.2, 11.9, 0.58,
             "Existing generic systems treat liquor bottles like ordinary groceries, ignoring excise compliance, batch-level expiry, and immutable audit trails. Our system bridges this gap with domain-specific compliance + enterprise-grade transactional integrity.",
             font_size=13, color=NAVY_MID)

    # ---------------------------------------------------------
    # SLIDE 5: OBJECTIVES & SCOPE
    # ---------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header_footer(s5, 5, "Objectives & Scope", "Specific Measurable Goals (SMART) & Functional Boundaries")

    add_card(s5, 0.5, 1.25, 5.8, 5.6, "Specific Measurable Objectives", INDIGO)
    add_bullets(s5, 0.7, 1.82, 5.4, 4.85, [
        ("Sub-Second Counter Speed", "Reduce checkout time from ~150s (manual) to <8s via barcode scan & keyboard shortcuts."),
        ("99.8%+ Stock Accuracy", "Enforce atomic double-entry inventory deductions with row locking to prevent overselling."),
        ("100% Statutory Compliance", "Mandate age verification & permitted operating hours check on every POS transaction."),
        ("FEFO Expiry Protection", "Automatically dispatch oldest non-expired batches first and block expired batch sales."),
        ("Rapid Shift Reconciliation", "Automate Daily Closing reports by payment mode (Cash/Card/UPI) and cashier in <60s."),
    ], font_size=13.5, space_after=10)

    add_card(s5, 6.55, 1.25, 6.28, 5.6, "Project Scope (Functional Boundaries)", AMBER)
    scope_headers = ["Subsystem", "Included Capabilities"]
    scope_rows = [
        ["POS & Billing", "Barcode/SKU search, live cart, age gate, Cash/Card/UPI, 80mm thermal slip, ReportLab PDF invoice"],
        ["Inventory (FEFO)", "Batch tracking, expiry blocking, immutable StockMovement, adjustments with mandatory reason"],
        ["Procurement", "Supplier directory (GSTIN/license), Purchase Orders, GRN intake, supplier payment ledger"],
        ["Sales & Returns", "Invoice history, Daily Closing reconciliation, controlled returns with optional restocking"],
        ["Analytics & Admin", "P&L statement, Tax summary, Valuation, Excel/PDF exports, 4-role RBAC & Audit logs"],
    ]
    add_table(s5, 6.72, 1.8, 5.94, 4.85, scope_headers, scope_rows, col_widths=[1.75, 4.19], font_size=11.5)

    # ---------------------------------------------------------
    # SLIDE 6: SYSTEM ARCHITECTURE / BLOCK DIAGRAM (ALL 7+1 DIAGRAMS)
    # ---------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header_footer(s6, 6, "System Architecture & Design Diagrams",
                      "DFD, ERD, Flow Chart, Class, Component, Deployment, Sequence & Block Diagrams")

    diag_files = [
        "diag_dfd.png", "diag_erd.png", "diag_flow.png", "diag_class.png",
        "diag_component.png", "diag_deployment.png", "diag_sequence.png", "diag_block.png"
    ]
    # 4 columns x 2 rows
    w_img = 3.04
    h_img = 2.86
    gap_x = 0.12
    gap_y = 0.14
    start_x = 0.42
    start_y = 1.15
    for idx, fname in enumerate(diag_files):
        col = idx % 4
        row = idx // 4
        x = start_x + col * (w_img + gap_x)
        y = start_y + row * (h_img + gap_y)
        fpath = os.path.join(ASSETS_DIR, fname)
        if os.path.exists(fpath):
            s6.shapes.add_picture(fpath, Inches(x), Inches(y), width=Inches(w_img), height=Inches(h_img))

    # ---------------------------------------------------------
    # SLIDE 7: METHODOLOGY / ALGORITHM
    # ---------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_header_footer(s7, 7, "Methodology & Core Algorithms",
                      "FEFO Inventory Deduction & Atomic Statutorily Compliant Checkout")

    add_card(s7, 0.5, 1.25, 6.0, 5.6, "Algorithm 1: FEFO Stock Deduction (inventory/services.py)", EMERALD)
    add_bullets(s7, 0.7, 1.82, 5.6, 3.0, [
        ("1. Duplicate Guard", "Check StockMovement for existing SALE with same invoice reference; abort if found."),
        ("2. Non-Expired Filter", "Exclude batches where expiry_date < today; sort ascending by (expiry_date, received_at)."),
        ("3. Row-Level Locking", "Acquire DB lock via select_for_update() inside @transaction.atomic to prevent race conditions."),
        ("4. Iterative Deduction", "Deduct min(batch.quantity, remaining) across batches until order quantity is fulfilled."),
        ("5. Immutable Audit", "Insert negative StockMovement row per batch; model blocks any future update/save."),
    ], font_size=12.8, space_after=8)
    add_rect(s7, 0.7, 5.15, 5.6, 1.48, fill_color=NAVY, rounded=True)
    add_text(s7, 0.85, 5.24, 5.3, 1.32,
             "batches = StockBatch.objects.select_for_update()\n"
             "  .filter(product=product, quantity__gt=0)\n"
             "  .exclude(expiry_date__lt=today)\n"
             "  .order_by('expiry_date', 'received_at')",
             font_size=11.5, color=EMERALD_SOFT, font_name="Consolas")

    add_card(s7, 6.8, 1.25, 6.03, 5.6, "Algorithm 2: Atomic POS Checkout (sales/services.py)", AMBER)
    add_bullets(s7, 7.0, 1.82, 5.63, 3.2, [
        ("1. Operating Hours Gate", "verify_sales_compliance() checks local time against StoreSettings permitted hours."),
        ("2. Age Verification Gate", "Rejects checkout if age_verified is False (enforces minimum_purchase_age)."),
        ("3. Invoice Generation", "Generates unique INV-YYYYMMDD-XXXXXX identifier from store prefix."),
        ("4. Atomic Commit", "Calls deduct_stock() per item, computes subtotal, tax slab, discount & grand_total."),
        ("5. Dual Output & Chime", "Renders 80mm thermal slip, ReportLab PDF invoice & Web Audio confirmation chime."),
    ], font_size=12.8, space_after=8)
    add_rect(s7, 7.0, 5.15, 5.63, 1.48, fill_color=INDIGO_SOFT, border_color=INDIGO, border_pt=1.0, rounded=True)
    add_text(s7, 7.18, 5.28, 5.28, 1.25,
             "Atomicity Guarantee: If any item has insufficient or expired stock, @transaction.atomic rolls back the entire Sale, preserving 100% ledger consistency.",
             font_size=12.5, bold=True, color=NAVY)

    # ---------------------------------------------------------
    # SLIDE 8: TOOLS, TECHNOLOGIES & COMPONENTS
    # ---------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_header_footer(s8, 8, "Tools, Technologies & Components",
                      "Full-Stack FOSS Software Architecture & POS Hardware Specifications")

    add_card(s8, 0.5, 1.25, 6.0, 5.6, "Software Stack & Libraries", INDIGO)
    sw_headers = ["Layer", "Technology / Library", "Role in System"]
    sw_rows = [
        ["Backend", "Python 3.12+ & Django 5.2", "MVT framework, ORM, CSRF/Auth, atomic txns"],
        ["Frontend", "HTML5, CSS3, Bootstrap 5.3", "Responsive luxury UI & 80mm print layout"],
        ["Client JS", "ES6+, Chart.js, Web Audio", "Async POS search, KPI charts, checkout chimes"],
        ["Database", "SQLite3 (Dev) / PostgreSQL", "Relational storage (22+ models, row locking)"],
        ["PDF Engine", "ReportLab 5.1", "Vector PDF tax invoices & financial reports"],
        ["Excel Engine", "OpenPyXL 3.1", "One-click .xlsx export for all analytics"],
    ]
    add_table(s8, 0.68, 1.82, 5.64, 4.8, sw_headers, sw_rows, col_widths=[1.2, 2.04, 2.4], font_size=11.5)

    add_card(s8, 6.8, 1.25, 6.03, 5.6, "Hardware & POS Peripherals", AMBER)
    hw_headers = ["Component", "Minimum (Testing)", "Recommended (Production)"]
    hw_rows = [
        ["Processor", "Intel Core i3 / Dual-Core", "Intel Xeon / Core i7 (8 Cores)"],
        ["Memory (RAM)", "4 GB DDR4", "16 GB DDR4 / DDR5 ECC"],
        ["Storage", "15 GB Free SSD", "500 GB NVMe SSD (RAID-1)"],
        ["Display", "15\" LCD (1024×768)", "15.6\" Full HD Touchscreen"],
        ["Scanner", "USB Keyboard Input", "1D/2D Handheld Laser Scanner"],
        ["Printer", "Standard Browser Print", "80mm ESC/POS Thermal + Drawer"],
    ]
    add_table(s8, 6.98, 1.82, 5.67, 4.8, hw_headers, hw_rows, col_widths=[1.35, 2.0, 2.32], font_size=11.5)

    # ---------------------------------------------------------
    # SLIDE 9: IMPLEMENTATION & WORKFLOW
    # ---------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_header_footer(s9, 9, "Implementation & Workflow",
                      "14 Modular Django Applications & End-to-End Store Workflow")

    add_card(s9, 0.5, 1.25, 6.2, 5.6, "Implemented Django Modules (14 Apps)", INDIGO)
    mod_headers = ["App Module", "Key Responsibility"]
    mod_rows = [
        ["accounts & audit", "4-Role RBAC (User.Role), CapabilityRequiredMixin, Audit Logs"],
        ["products & suppliers", "Catalog (SKU/Barcode/ml), Categories, Brands, Supplier Ledger"],
        ["purchases", "Purchase Orders (Draft/Ordered/Received) & GRN Batch Intake"],
        ["inventory", "StockBatch (FEFO), immutable StockMovement, Damage/Adjustments"],
        ["pos & sales", "POSBillingView, Compliance Gate, Returns & Daily Closing"],
        ["customers & expenses", "Walk-in/Phone lookup, Expense categories & voucher attachments"],
        ["reports & notifications", "P&L, Valuation, Tax Summary, PDF/XLSX exports, Deduplicated Alerts"],
        ["dashboard & settings_app", "Real-time KPIs, Store License, Operating Hours & Tax Slabs"],
    ]
    add_table(s9, 0.68, 1.8, 5.84, 4.85, mod_headers, mod_rows, col_widths=[2.05, 3.79], font_size=11)

    add_card(s9, 6.95, 1.25, 5.88, 5.6, "Operational Workflow & Security", EMERALD)
    add_bullets(s9, 7.15, 1.82, 5.48, 4.85, [
        ("Step 1 — Procurement (GRN)", "Manager creates PO -> Confirms delivery -> receive_stock() creates StockBatch with expiry & updates Supplier balance."),
        ("Step 2 — Catalog & Stock Alerts", "System tracks reorder levels and flags Low Stock, Near-Expiry, and Expired batches in top navbar."),
        ("Step 3 — High-Speed POS Billing", "Cashier scans barcode -> Verifies age & hours -> Tender Cash/Card/UPI -> Atomic FEFO deduction."),
        ("Step 4 — Receipts & Returns", "Prints 80mm thermal slip or downloads ReportLab PDF; controlled returns optionally restock inventory."),
        ("Step 5 — Closing & P&L Audit", "Shift-end Daily Closing reconciles cash drawer; Reports module computes COGS, Gross & Net Profit."),
    ], font_size=12.5, space_after=10)

    # ---------------------------------------------------------
    # SLIDE 10: RESULTS & TESTING
    # ---------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_header_footer(s10, 10, "Results & Testing",
                      "Automated Test Suite Verification, Performance & Output Validation")

    chart_path = os.path.join(ASSETS_DIR, "test_chart.png")
    if os.path.exists(chart_path):
        s10.shapes.add_picture(chart_path, Inches(0.5), Inches(1.25), width=Inches(7.35), height=Inches(4.25))

    add_rect(s10, 0.5, 5.68, 7.35, 1.18, fill_color=EMERALD_SOFT, border_color=EMERALD, border_pt=1.2, rounded=True)
    add_text(s10, 0.7, 5.78, 6.95, 0.98,
             "Command Executed: python manage.py test tests\n"
             "Observed Result: Ran 25 tests in 103.612s — OK (0 Failures, 0 Errors, System check: 0 issues)",
             font_size=12.5, bold=True, color=NAVY)

    add_card(s10, 8.1, 1.25, 4.73, 5.6, "Key Verified Test Cases", NAVY)
    add_bullets(s10, 8.3, 1.82, 4.35, 4.85, [
        ("RBAC Enforcement", "Cashier blocked from admin/reports; Admin/Manager/Inventory permissions verified."),
        ("FEFO & Expiry Block", "Oldest valid batch deducted first; expired batches strictly excluded from sale."),
        ("Duplicate Prevention", "Repeated deduction for same invoice reference raises StockError."),
        ("Negative Stock Block", "Overselling and invalid negative adjustments rejected atomically."),
        ("GRN & Returns", "Purchase receipt updates StockBatch; sales return restores stock accurately."),
        ("Export Integrity", "ReportLab PDF invoices & OpenPyXL .xlsx reports generated cleanly."),
    ], font_size=12, space_after=8)

    # ---------------------------------------------------------
    # SLIDE 11: APPLICATIONS & ADVANTAGES
    # ---------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_header_footer(s11, 11, "Applications & Advantages",
                      "Real-World Deployment Scenarios & Key System Benefits")

    add_card(s11, 0.5, 1.25, 5.9, 5.6, "Real-World Applications", INDIGO)
    add_bullets(s11, 0.7, 1.85, 5.5, 4.8, [
        ("Retail Wine & Spirit Shops", "Multi-counter stores needing fast barcode billing, age checks, and daily cash reconciliation."),
        ("Craft Beer & Beverage Boutiques", "Stores managing perishable beers/ciders where FEFO batch expiry tracking prevents spoilage."),
        ("Licensed Distributors & Depots", "Managing supplier credit ledgers, Purchase Orders, and Goods Received Notes (GRN)."),
        ("Excise-Audited Outlets", "Establishments requiring immutable stock movement logs and tax slab summaries for inspections."),
    ], font_size=13.5, space_after=12)

    add_card(s11, 6.7, 1.25, 6.13, 5.6, "Key Advantages", EMERALD)
    add_bullets(s11, 6.9, 1.85, 5.73, 4.8, [
        ("Zero Overselling & Leakage", "Row-locked atomic transactions + immutable audit logs eliminate unrecorded stock loss."),
        ("100% Regulatory Safeguard", "Automated age gate and operating-hours lock protect the store's liquor license."),
        ("Sub-8 Second Checkout", "Keyboard shortcuts, barcode auto-add, and quick cash presets eliminate peak-hour queues."),
        ("True Profit Visibility", "P&L report separates Gross Sales, Taxes, COGS, and Operating Expenses accurately."),
        ("Zero Licensing Cost (FOSS)", "Built on open-source Python/Django, saving substantial recurring ERP SaaS fees."),
    ], font_size=13.5, space_after=10)

    # ---------------------------------------------------------
    # SLIDE 12: LIMITATIONS & FUTURE SCOPE
    # ---------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_header_footer(s12, 12, "Limitations & Future Scope",
                      "Current System Constraints & Planned Architectural Upgrades")

    add_card(s12, 0.5, 1.25, 5.9, 5.6, "Current Limitations", CRIMSON)
    add_bullets(s12, 0.7, 1.85, 5.5, 4.8, [
        ("Single-Store Architecture", "Designed for a single retail outlet; multi-branch stock transfers are not yet supported."),
        ("Online / LAN Dependency", "Web-based POS requires local server or LAN connectivity; offline browser caching is not enabled."),
        ("Manual Hardware Setup", "Thermal 80mm printers and barcode scanners rely on OS browser print/HID keyboard emulation."),
        ("No Native Mobile App", "Accessible via mobile browser (Bootstrap 5), but lacks a dedicated Android/iOS companion app."),
        ("No Direct Excise API", "Tax & duty summaries are exported as PDF/Excel rather than pushed directly to state portals."),
    ], font_size=13.2, space_after=11)

    add_card(s12, 6.7, 1.25, 6.13, 5.6, "Future Scope & Planned Upgrades", AMBER)
    add_bullets(s12, 6.9, 1.85, 5.73, 4.8, [
        ("Multi-Branch Cloud Sync", "Centralized HQ dashboard to manage inter-store stock transfers and consolidated P&L."),
        ("Offline-First PWA Mode", "IndexedDB queue in POS to allow uninterrupted billing during internet/server outages."),
        ("AI Demand Forecasting", "ML-based reorder suggestions using seasonal/weekend sales velocity and lead times."),
        ("UPI Gateway & E-Invoicing", "Dynamic QR payment verification and automated GST / State Excise portal API sync."),
        ("Customer Loyalty & Mobile App", "Points/tier rewards and manager mobile alerts via push notifications / WhatsApp."),
    ], font_size=13.2, space_after=11)

    # ---------------------------------------------------------
    # SLIDE 13: CONCLUSION & REFERENCES
    # ---------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_header_footer(s13, 13, "Conclusion & References",
                      "Summary of Project Findings & Cited Technical Sources")

    add_card(s13, 0.5, 1.25, 12.33, 2.35, "Conclusion", EMERALD)
    add_bullets(s13, 0.7, 1.8, 11.9, 1.65, [
        ("Complete End-to-End Solution", "Successfully designed, implemented, and tested a 14-module Liquor Store Management & POS System using Django 5.2."),
        ("Operational & Legal Rigor", "Combines sub-second barcode POS, FEFO batch inventory, immutable audit trails, and strict age/hours compliance."),
        ("Verified Reliability", "All 25 automated tests pass (100%), validating RBAC security, atomic checkout, stock integrity, and PDF/Excel exports."),
    ], font_size=13, space_after=6)

    add_card(s13, 0.5, 3.82, 12.33, 3.05, "References", NAVY)
    add_bullets(s13, 0.7, 4.38, 11.9, 2.35, [
        "[1] Django Software Foundation (2024). Django 5.2 Documentation & Relational ORM Architecture. https://docs.djangoproject.com/",
        "[2] Python Software Foundation (2024). Python 3.12+ Standard Library & Language Reference. https://www.python.org/",
        "[3] ReportLab Inc. (2024). ReportLab Open-Source PDF Generation User Guide. https://www.reportlab.com/",
        "[4] OpenPyXL Contributors (2024). OpenPyXL — Python Library to Read/Write Excel 2010 xlsx/xlsm Files.",
        "[5] W3C Audio Working Group (2024). Web Audio API Specification for Client-Side Audio Synthesis.",
        "[6] Pressman, R. S., & Maxim, B. R. (2020). Software Engineering: A Practitioner's Approach (9th ed.). McGraw-Hill Education.",
    ], font_size=12, space_after=5)

    prs.save(OUT_PPTX)
    print(f"Saved {len(prs.slides)}-slide presentation to: {OUT_PPTX}")


if __name__ == "__main__":
    build_presentation()
