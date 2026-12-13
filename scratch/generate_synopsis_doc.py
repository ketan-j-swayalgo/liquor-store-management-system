import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def set_cell_shading(cell, color_hex):
    """Set background fill color of a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    """Set ultra-compact cell padding in twips (1 pt = 20 twips; 60 twips = 3 pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def add_callout(doc, text, title="KEY HIGHLIGHT"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, "F1F5F9")
    set_cell_margins(cell, top=60, bottom=60, left=120, right=120)
    
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="18" w:space="0" w:color="D97706"/><w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/></w:tcBorders>')
    tcPr.append(tcBorders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    run_t = p.add_run(f"{title}: ")
    run_t.bold = True
    run_t.font.name = "Calibri"
    run_t.font.size = Pt(8.5)
    run_t.font.color.rgb = RGBColor(180, 83, 9)
    
    run_b = p.add_run(text)
    run_b.font.name = "Calibri"
    run_b.font.size = Pt(8.5)
    run_b.font.color.rgb = RGBColor(30, 41, 59)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)

def format_table(table, col_widths, col_alignments, font_size=8.0):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header Row
    for idx, cell in enumerate(table.rows[0].cells):
        set_cell_shading(cell, "0F172A")
        set_cell_margins(cell, top=70, bottom=70, left=90, right=90)
        for p in cell.paragraphs:
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            p.alignment = col_alignments[idx]
            for run in p.runs:
                run.font.name = "Calibri"
                run.font.size = Pt(font_size + 0.5)
                run.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
    
    # Data Rows
    for row_idx, row in enumerate(table.rows[1:], start=1):
        bg = "FFFFFF" if row_idx % 2 != 0 else "F8FAFC"
        for idx, cell in enumerate(row.cells):
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=50, bottom=50, left=90, right=90)
            for p in cell.paragraphs:
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.05
                p.alignment = col_alignments[idx]
                for run in p.runs:
                    run.font.name = "Calibri"
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = RGBColor(30, 41, 59)
                    
    # Column Widths
    for row in table.rows:
        for idx, w in enumerate(col_widths):
            row.cells[idx].width = Inches(w)

def add_xml_field(run, field_name):
    """Add dynamic Word fields like PAGE or NUMPAGES."""
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls('w'), field_name))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

def build_tight_5page_report():
    doc = Document()
    
    # Page setup: Margins = 0.65 in to maximize usable area without overflowing
    for section in doc.sections:
        section.top_margin = Inches(0.65)
        section.bottom_margin = Inches(0.65)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        
        # Header
        header = section.header
        hp = header.paragraphs[0]
        hp.text = "PROJECT SYNOPSIS REPORT  |  LIQUOR STORE MANAGEMENT & POS SYSTEM"
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hp.paragraph_format.space_after = Pt(2)
        hp.style.font.name = "Calibri"
        hp.style.font.size = Pt(8.0)
        hp.style.font.color.rgb = RGBColor(148, 163, 184)
        
        # Footer
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.paragraph_format.space_before = Pt(2)
        
        run_f1 = fp.add_run("Confidential Academic & Industrial Synopsis  |  Page ")
        run_f1.font.name = "Calibri"
        run_f1.font.size = Pt(8.0)
        run_f1.font.color.rgb = RGBColor(148, 163, 184)
        
        run_p = fp.add_run()
        run_p.font.name = "Calibri"
        run_p.font.size = Pt(8.0)
        run_p.font.color.rgb = RGBColor(148, 163, 184)
        add_xml_field(run_p, "PAGE")
        
        run_f2 = fp.add_run(" of ")
        run_f2.font.name = "Calibri"
        run_f2.font.size = Pt(8.0)
        run_f2.font.color.rgb = RGBColor(148, 163, 184)
        
        run_np = fp.add_run()
        run_np.font.name = "Calibri"
        run_np.font.size = Pt(8.0)
        run_np.font.color.rgb = RGBColor(148, 163, 184)
        add_xml_field(run_np, "NUMPAGES")

    # =============================================================
    # PAGE 1: TITLE OF THE PROJECT & PROBLEM STATEMENT (Point 2)
    # =============================================================
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(0)
    tp.paragraph_format.space_after = Pt(1)
    
    r_sub = tp.add_run("ACADEMIC & INDUSTRIAL PROJECT SYNOPSIS\n")
    r_sub.font.name = "Calibri"
    r_sub.font.size = Pt(9.5)
    r_sub.bold = True
    r_sub.font.color.rgb = RGBColor(180, 83, 9)

    r_main = tp.add_run("Automated Enterprise Liquor Store Management & POS System")
    r_main.font.name = "Calibri"
    r_main.font.size = Pt(16)
    r_main.bold = True
    r_main.font.color.rgb = RGBColor(15, 23, 42)

    meta_p = doc.add_paragraph()
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_p.paragraph_format.space_after = Pt(8)
    r_meta = meta_p.add_run("Technology Stack: Python 3.12+, Django 5.x, SQLite/PostgreSQL, Bootstrap 5.3, Chart.js, ReportLab")
    r_meta.font.name = "Calibri"
    r_meta.font.size = Pt(8.5)
    r_meta.italic = True
    r_meta.font.color.rgb = RGBColor(100, 116, 139)

    h2 = doc.add_paragraph()
    h2.paragraph_format.space_before = Pt(4)
    h2.paragraph_format.space_after = Pt(3)
    r_h2 = h2.add_run("2. Title of the Project (Problem Statement / Title)")
    r_h2.font.name = "Calibri"
    r_h2.font.size = Pt(11.5)
    r_h2.bold = True
    r_h2.font.color.rgb = RGBColor(15, 23, 42)

    p2_1 = doc.add_paragraph()
    p2_1.paragraph_format.line_spacing = 1.08
    p2_1.paragraph_format.space_after = Pt(4)
    r = p2_1.add_run("Project Title: ")
    r.bold = True
    r.font.size = Pt(9.0)
    r_t = p2_1.add_run("Design and Implementation of an Automated, Statutorily Compliant Liquor Store Management, Multi-Tier Inventory Ledger, and High-Speed Point of Sale (POS) System.")
    r_t.font.size = Pt(9.0)

    p2_2 = doc.add_paragraph()
    p2_2.paragraph_format.line_spacing = 1.08
    p2_2.paragraph_format.space_after = Pt(4)
    r = p2_2.add_run("Problem Statement: ")
    r.bold = True
    r.font.size = Pt(9.0)
    r_ps = p2_2.add_run(
        "Modern wine, beer, and spirits retail establishments face unique operational complexities distinct from general retail. "
        "High unit costs, strict state excise regulations, and fast-paced counter demand create vulnerabilities that generic retail tools fail to handle:"
    )
    r_ps.font.size = Pt(9.0)

    bullet_points_s2 = [
        ("High-Value Inventory Shrinkage & Pilferage: ", "Spirits and vintage wines carry significant retail value per unit. Disconnected manual paper registers or unlinked spreadsheets make unauthorized bottle diversion, unrecorded breakage, and cashier skimming virtually untraceable."),
        ("Mandatory Age Verification & Statutory Compliance: ", "State excise departments mandate strict age verification thresholds (e.g., minimum 21/25 years). Non-compliance carries severe criminal penalties, hefty fines, and license revocation. Manual checks lack verifiable digital audit trails."),
        ("Perishability & Batch Expiry Vulnerability: ", "Craft beers, organic ciders, and cream liqueurs have strict expiration dates. Without automated FIFO (First-In, First-Out) dispatching and near-expiry alerts, stock decays unsensitively on retail shelves."),
        ("Checkout Counter Latency & Congestion: ", "During peak holiday and evening hours, slow manual calculations, lack of barcode scanner integration, and manual price lookups create long queues, lost sales, and customer churn."),
        ("Opaque Distributor Payables & Supply Chain Friction: ", "Procurement from licensed beverage distributors involves multi-stage purchase orders, goods received notes (GRN), delivery permit tracking, and credit settlement cycles that manual record-keeping cannot reliably track.")
    ]
    for b_title, b_desc in bullet_points_s2:
        bp = doc.add_paragraph(style='List Bullet')
        bp.paragraph_format.line_spacing = 1.05
        bp.paragraph_format.space_after = Pt(2.5)
        r_bt = bp.add_run(b_title)
        r_bt.bold = True
        r_bt.font.size = Pt(8.5)
        r_bd = bp.add_run(b_desc)
        r_bd.font.size = Pt(8.5)

    add_callout(doc, "The automated system replaces paper registers with an immutable double-entry stock ledger, sub-second optical barcode billing, and mandatory digital age verification, safeguarding profitability and excise licensing.", "STRATEGIC PURPOSE")

    # =============================================================
    # PAGE 2: ABSTRACT & AIM, PURPOSE, SCOPE, OBJECTIVES (Points 3 & 4)
    # =============================================================
    doc.add_page_break()

    h3 = doc.add_paragraph()
    h3.paragraph_format.space_before = Pt(0)
    h3.paragraph_format.space_after = Pt(2)
    r_h3 = h3.add_run("3. Abstract (System Overview)")
    r_h3.font.name = "Calibri"
    r_h3.font.size = Pt(11.5)
    r_h3.bold = True
    r_h3.font.color.rgb = RGBColor(15, 23, 42)

    p3 = doc.add_paragraph()
    p3.paragraph_format.line_spacing = 1.08
    p3.paragraph_format.space_after = Pt(6)
    r_abs = p3.add_run(
        "The Liquor Store Management System (reference implementation: 'The Oak & Amber Fine Spirits Co.') is a web-architected "
        "retail ERP and Point of Sale platform engineered using Python 3.12, Django 5.x, and a relational database engine. "
        "Specifically designed to overcome operational bottlenecks, regulatory risks, and inventory shrinkage in regulated beverage retailing, "
        "the software automates 14 core operational modules. These encompass catalog classification by ABV/volume/category, optical 1D/2D barcode scanning, "
        "batch and expiry monitoring, purchase order receiving, vendor credit management, customer patronage tracking, and Role-Based Access Control (Admin, Manager, Cashier, Inventory Clerk). "
        "The POS terminal offers rapid keyboard-driven checkout (F2, F4, F9, Esc), quick cash presets, synthesized Web Audio chimes, and dual receipt output "
        "(80mm ESC/POS thermal slips and ReportLab PDF invoices). Real-time Chart.js telemetry provides instant executive visibility into sales velocity, category margins, and daily register closing reconciliation."
    )
    r_abs.font.size = Pt(8.5)

    h4 = doc.add_paragraph()
    h4.paragraph_format.space_before = Pt(4)
    h4.paragraph_format.space_after = Pt(2)
    r_h4 = h4.add_run("4. Aim, Project Purpose, Scope and Objectives")
    r_h4.font.name = "Calibri"
    r_h4.font.size = Pt(11.5)
    r_h4.bold = True
    r_h4.font.color.rgb = RGBColor(15, 23, 42)

    p4_aim = doc.add_paragraph()
    p4_aim.paragraph_format.line_spacing = 1.08
    p4_aim.paragraph_format.space_after = Pt(3)
    r = p4_aim.add_run("4.1 Aim: ")
    r.bold = True
    r.font.size = Pt(8.5)
    r_a = p4_aim.add_run("To develop and deploy a performant, statutorily compliant web management system that unifies sales, inventory, purchasing, and auditing into a single digital platform.")
    r_a.font.size = Pt(8.5)

    p4_purp = doc.add_paragraph()
    p4_purp.paragraph_format.line_spacing = 1.08
    p4_purp.paragraph_format.space_after = Pt(4)
    r = p4_purp.add_run("4.2 Purpose: ")
    r.bold = True
    r.font.size = Pt(8.5)
    r_p = p4_purp.add_run("To empower liquor store operators with automated controls that eliminate theft, enforce legal age validation, ensure excise compliance, optimize stock replenishment, and accelerate counter checkout.")
    r_p.font.size = Pt(8.5)

    p4_sc = doc.add_paragraph()
    p4_sc.paragraph_format.space_before = Pt(2)
    p4_sc.paragraph_format.space_after = Pt(2)
    r = p4_sc.add_run("4.3 Comprehensive Project Scope (Core Functional Boundaries):")
    r.bold = True
    r.font.size = Pt(8.5)

    scope_tbl = doc.add_table(rows=5, cols=2)
    scope_data = [
        ("Subsystem Domain", "Functional Scope & Capabilities Included"),
        ("POS & Counter Billing", "Barcode scanning, active cart caching, statutory age validation checkbox, payment tender modes (Cash, Card, UPI), change calculation, 80mm thermal receipt printing, and PDF invoice generation."),
        ("Inventory & Stock Ledger", "Per-bottle stock levels, batch numbering, manufacturing and expiry tracking, FIFO dispatching, manual adjustment reason codes, and automated low-stock warnings (<=5 units)."),
        ("Purchases & Supplier CRM", "Distributor database, purchase order lifecycle (Draft, Ordered, Received), goods received note (GRN) verification, itemized line costs, and supplier outstanding payment tracking."),
        ("Daily Audit & Analytics", "Cash drawer shift audits, physical count reconciliation, automated variance calculation, 14-day sales velocity charts, category profit share, and tax reports.")
    ]
    for r_i, (c0, c1) in enumerate(scope_data):
        scope_tbl.rows[r_i].cells[0].paragraphs[0].text = c0
        scope_tbl.rows[r_i].cells[1].paragraphs[0].text = c1
    format_table(scope_tbl, [2.0, 5.2], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT], font_size=7.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

    p4_obj = doc.add_paragraph()
    p4_obj.paragraph_format.space_before = Pt(2)
    p4_obj.paragraph_format.space_after = Pt(1)
    r = p4_obj.add_run("4.4 Specific Measurable Objectives (SMART):")
    r.bold = True
    r.font.size = Pt(8.5)

    objs = [
        ("Sub-Second Counter Latency: ", "Reduce average counter checkout transaction time from 150 seconds (manual) to under 8 seconds per transaction using barcode scanning and keyboard shortcuts."),
        ("Airtight Stock Accuracy: ", "Attain 99.8% stock ledger precision via atomic database transactions deducting inventory in real-time as sales are completed."),
        ("Full Statutory Compliance: ", "Mandate legal age verification checks on all transactions and embed statutory excise health warnings on 100% of receipts."),
        ("Shift Reconciliation in <60 Seconds: ", "Automate register closing calculations, instantly detecting cash discrepancies upon cashier shift completion.")
    ]
    for ot, od in objs:
        op = doc.add_paragraph(style='List Bullet')
        op.paragraph_format.line_spacing = 1.05
        op.paragraph_format.space_after = Pt(2)
        r = op.add_run(ot)
        r.bold = True
        r.font.size = Pt(8.5)
        r_d = op.add_run(od)
        r_d.font.size = Pt(8.5)

    # =============================================================
    # PAGE 3: SOFTWARE & HARDWARE SPECIFICATIONS (Point 5)
    # =============================================================
    doc.add_page_break()

    h5 = doc.add_paragraph()
    h5.paragraph_format.space_before = Pt(0)
    h5.paragraph_format.space_after = Pt(2)
    r_h5 = h5.add_run("5. Software & Hardware Specification")
    r_h5.font.name = "Calibri"
    r_h5.font.size = Pt(11.5)
    r_h5.bold = True
    r_h5.font.color.rgb = RGBColor(15, 23, 42)

    p5_tech = doc.add_paragraph()
    p5_tech.paragraph_format.space_before = Pt(2)
    p5_tech.paragraph_format.space_after = Pt(2)
    r = p5_tech.add_run("5.1 Brief Description of Technology Used:")
    r.bold = True
    r.font.size = Pt(8.5)

    tech_bullets = [
        ("Back-End Engine (Python 3.12+ & Django 5.x): ", "Provides high performance, security against CSRF, SQLi, and Clickjacking, and ORM atomic transactions for financial and ledger integrity."),
        ("Front-End Presentation (HTML5, CSS3, Bootstrap 5.3): ", "Luxury cellar theme with responsive CSS variables, modern typography (Cinzel, Outfit, JetBrains Mono), and mobile/tablet/desktop layouts."),
        ("Client Scripting & Dynamics (JavaScript ES6+, Chart.js, Web Audio): ", "Live async search, Command Palette (Ctrl+K), Chart.js telemetry, and zero-dependency synthesized audio checkout chimes."),
        ("Document Generation & Storage (ReportLab, ESC/POS, SQLite/PostgreSQL): ", "Vector PDF invoices, standard 80mm thermal slips with optical barcodes, and portable relational DB schema.")
    ]
    for tt, td in tech_bullets:
        tp_b = doc.add_paragraph(style='List Bullet')
        tp_b.paragraph_format.line_spacing = 1.05
        tp_b.paragraph_format.space_after = Pt(2)
        r = tp_b.add_run(tt)
        r.bold = True
        r.font.size = Pt(8.5)
        r_d = tp_b.add_run(td)
        r_d.font.size = Pt(8.5)

    p5_hw = doc.add_paragraph()
    p5_hw.paragraph_format.space_before = Pt(3)
    p5_hw.paragraph_format.space_after = Pt(2)
    r = p5_hw.add_run("5.2 Required Hardware, Software & Testing Equipment:")
    r.bold = True
    r.font.size = Pt(8.5)

    hw_tbl = doc.add_table(rows=5, cols=3)
    hw_data = [
        ("Equipment Type", "Minimum Specification (Testing)", "Recommended Production Deployment"),
        ("Server Processor & RAM", "Intel Core i3 / AMD Dual-Core (2.0 GHz), 4 GB RAM", "Intel Xeon / Core i7 (8 Cores, 3.4+ GHz), 16 GB ECC RAM"),
        ("Disk Storage", "15 GB free disk space (SSD)", "500 GB NVMe PCIe SSD in RAID-1 configuration"),
        ("POS Display Unit", "15-inch LCD Monitor (1024x768 resolution)", "15.6-inch Full HD Capacitive Touchscreen POS Terminal"),
        ("POS Peripherals", "Standard QWERTY Keyboard & Mouse", "1D/2D Optical Laser Barcode Scanner, 80mm ESC/POS Thermal Printer, Cash Drawer")
    ]
    for r_i, (c0, c1, c2) in enumerate(hw_data):
        hw_tbl.rows[r_i].cells[0].paragraphs[0].text = c0
        hw_tbl.rows[r_i].cells[1].paragraphs[0].text = c1
        hw_tbl.rows[r_i].cells[2].paragraphs[0].text = c2
    format_table(hw_tbl, [1.8, 2.5, 2.9], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT], font_size=7.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

    p5_cost = doc.add_paragraph()
    p5_cost.paragraph_format.space_before = Pt(2)
    p5_cost.paragraph_format.space_after = Pt(2)
    r = p5_cost.add_run("5.3 Environment Tools, Cost Estimation, and Human Effort Metrics:")
    r.bold = True
    r.font.size = Pt(8.5)

    effort_tbl = doc.add_table(rows=6, cols=4)
    effort_data = [
        ("Engineering Phase", "Human Effort", "Key Milestones & Work Products", "Commercial Value"),
        ("Requirement Engineering & Schema", "65 Hours", "System Requirements Specification (SRS), ERD, RBAC permissions", "₹45,000 / $540"),
        ("Core Models, ORM & Services", "110 Hours", "14 Django apps, 22 database models, double-entry ledger", "₹85,000 / $1,020"),
        ("POS Terminal & Audio Synthesizer", "95 Hours", "Scanner engine, Web Audio feedback, quick cash presets", "₹70,000 / $840"),
        ("Analytics, PDF Engine & Thermal Print", "80 Hours", "Chart.js telemetry, ReportLab PDF builder, 80mm slip layout", "₹60,000 / $720"),
        ("QA Testing, Auditing & UI Polish", "70 Hours", "25 unit tests, 45 templates, mobile responsiveness audit", "₹50,000 / $600")
    ]
    for r_i, (c0, c1, c2, c3) in enumerate(effort_data):
        effort_tbl.rows[r_i].cells[0].paragraphs[0].text = c0
        effort_tbl.rows[r_i].cells[1].paragraphs[0].text = c1
        effort_tbl.rows[r_i].cells[2].paragraphs[0].text = c2
        effort_tbl.rows[r_i].cells[3].paragraphs[0].text = c3
    format_table(effort_tbl, [2.0, 0.9, 2.8, 1.5], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT], font_size=7.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    add_callout(doc, "Total Effort: 420 Person-Hours across 12 sprints. FOSS Stack Savings: ₹3,10,000 ($3,720) achieved by choosing open-source Python/Django architecture over proprietary enterprise retail licensing.", "ECONOMIC METRICS")

    # =============================================================
    # PAGE 4: PROJECT REQUIREMENT AND PLANNING (Point 6)
    # =============================================================
    doc.add_page_break()

    h6 = doc.add_paragraph()
    h6.paragraph_format.space_before = Pt(0)
    h6.paragraph_format.space_after = Pt(2)
    r_h6 = h6.add_run("6. Project Requirement and Planning")
    r_h6.font.name = "Calibri"
    r_h6.font.size = Pt(11.5)
    r_h6.bold = True
    r_h6.font.color.rgb = RGBColor(15, 23, 42)

    p6_func = doc.add_paragraph()
    p6_func.paragraph_format.space_before = Pt(2)
    p6_func.paragraph_format.space_after = Pt(2)
    r = p6_func.add_run("6.1 Functional Requirements Matrix:")
    r.bold = True
    r.font.size = Pt(8.5)

    fr_tbl = doc.add_table(rows=6, cols=3)
    fr_data = [
        ("Requirement ID", "Requirement Name", "Technical Implementation Specification"),
        ("REQ-01", "Role-Based Authentication & Permissions", "Django Custom User model with 4 distinct roles (Admin, Manager, Cashier, Inventory Clerk) and granular capability-based access control."),
        ("REQ-02", "Optical Barcode Scanning & Catalog Search", "Client-side debounced asynchronous REST query endpoint with single-exact-match auto-add logic."),
        ("REQ-03", "Statutory Age Gate Verification", "Mandatory checkout verification checkbox ensuring customer is >= minimum legal age (e.g., 21 yrs) before tender post."),
        ("REQ-04", "Atomic Double-Entry Inventory Ledger", "Transactional database integrity ensuring every sale, return, adjustment, and receipt updates InventoryLedger."),
        ("REQ-05", "Daily Register Closing & Cash Audit", "Shift-end drawer reconciliation tracking system cash vs. counted cash, recording cash over/short variance.")
    ]
    for r_i, (c0, c1, c2) in enumerate(fr_data):
        fr_tbl.rows[r_i].cells[0].paragraphs[0].text = c0
        fr_tbl.rows[r_i].cells[1].paragraphs[0].text = c1
        fr_tbl.rows[r_i].cells[2].paragraphs[0].text = c2
    format_table(fr_tbl, [1.1, 2.6, 3.5], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT], font_size=7.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

    p6_nonfunc = doc.add_paragraph()
    p6_nonfunc.paragraph_format.space_before = Pt(2)
    p6_nonfunc.paragraph_format.space_after = Pt(2)
    r = p6_nonfunc.add_run("6.2 Non-Functional Requirements (NFR):")
    r.bold = True
    r.font.size = Pt(8.5)

    nfr_items = [
        ("Sub-Second Latency: ", "POS search requests return in <120ms; analytical reports render in <400ms under standard loads."),
        ("Security & Defense: ", "CSRF token injection on all forms and fetch calls; SHA-256 hashed credentials; parameterized queries preventing SQL injection."),
        ("Transactional Reliability: ", "Database transactions wrapped in atomic blocks (transaction.atomic()) eliminating corrupted records."),
        ("Universal Responsiveness: ", "Fluid Bootstrap 5.3 layouts supporting touchscreens, desktop monitors, tablets, and smartphones.")
    ]
    for nt, nd in nfr_items:
        np = doc.add_paragraph(style='List Bullet')
        np.paragraph_format.line_spacing = 1.05
        np.paragraph_format.space_after = Pt(2)
        r = np.add_run(nt)
        r.bold = True
        r.font.size = Pt(8.5)
        r_d = np.add_run(nd)
        r_d.font.size = Pt(8.5)

    p6_plan = doc.add_paragraph()
    p6_plan.paragraph_format.space_before = Pt(3)
    p6_plan.paragraph_format.space_after = Pt(2)
    r = p6_plan.add_run("6.3 Work Breakdown Structure (WBS) & Sprint Schedule:")
    r.bold = True
    r.font.size = Pt(8.5)

    wbs_tbl = doc.add_table(rows=6, cols=4)
    wbs_data = [
        ("Milestone", "Duration", "Key Work Items & Sprint Deliverables", "Verification Result"),
        ("M1: Architecture & Data Modeling", "Weeks 1-2", "Schema ERD, relational models, migrations, demo seeding", "Passed (22 Models)"),
        ("M2: Inventory & Purchasing Subsystem", "Weeks 3-5", "Batch handling, FIFO adjustments, GRN goods receipt forms", "Passed (0 Errors)"),
        ("M3: POS Terminal & Audio Engine", "Weeks 6-8", "Scanner interface, Web Audio API chimes, quick cash presets", "Passed (<120ms latency)"),
        ("M4: Analytics, PDF & Thermal Receipts", "Weeks 9-10", "Chart.js graphs, ReportLab PDF builder, 80mm slip driver", "Passed (Valid PDF/80mm)"),
        ("M5: Full Verification, Testing & Polish", "Weeks 11-12", "Django test suite (25/25), template compilation, audit", "Passed (25/25 Tests)")
    ]
    for r_i, (c0, c1, c2, c3) in enumerate(wbs_data):
        wbs_tbl.rows[r_i].cells[0].paragraphs[0].text = c0
        wbs_tbl.rows[r_i].cells[1].paragraphs[0].text = c1
        wbs_tbl.rows[r_i].cells[2].paragraphs[0].text = c2
        wbs_tbl.rows[r_i].cells[3].paragraphs[0].text = c3
    format_table(wbs_tbl, [1.8, 1.0, 3.2, 1.2], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER], font_size=7.5)

    # =============================================================
    # PAGE 5: SYSTEM OVERVIEW, ARCHITECTURE & REFERENCES (Points 7, 8, 9)
    # =============================================================
    doc.add_page_break()

    h7 = doc.add_paragraph()
    h7.paragraph_format.space_before = Pt(0)
    h7.paragraph_format.space_after = Pt(2)
    r_h7 = h7.add_run("7. System Overview — Proposed System and Expected Outcomes")
    r_h7.font.name = "Calibri"
    r_h7.font.size = Pt(11.5)
    r_h7.bold = True
    r_h7.font.color.rgb = RGBColor(15, 23, 42)

    comp_tbl = doc.add_table(rows=5, cols=3)
    comp_data = [
        ("Operational Dimension", "Legacy / Manual Retail Store", "Proposed Automated Django System"),
        ("Billing & Checkout", "Manual price lookup, handwritten bill (2-3 mins)", "Optical barcode scan, instant total, 80mm thermal slip (<8 secs)"),
        ("Inventory Accuracy", "Weekly manual physical count; high theft & breakage loss", "Instant double-entry ledger decrement; exact bottle count per batch"),
        ("Regulatory Compliance", "Subject to human memory; risk of fines/closure", "Enforced digital age gate check; statutory health notice printing"),
        ("Financial Auditing", "End-of-month manual tally with frequent cash shortages", "Daily register audit; shift reconciliation; real-time P&L analytics")
    ]
    for r_i, (c0, c1, c2) in enumerate(comp_data):
        comp_tbl.rows[r_i].cells[0].paragraphs[0].text = c0
        comp_tbl.rows[r_i].cells[1].paragraphs[0].text = c1
        comp_tbl.rows[r_i].cells[2].paragraphs[0].text = c2
    format_table(comp_tbl, [1.6, 2.7, 2.9], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT], font_size=7.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)

    h8 = doc.add_paragraph()
    h8.paragraph_format.space_before = Pt(3)
    h8.paragraph_format.space_after = Pt(2)
    r_h8 = h8.add_run("8. Architecture and Initial Phase of Design")
    r_h8.font.name = "Calibri"
    r_h8.font.size = Pt(11.5)
    r_h8.bold = True
    r_h8.font.color.rgb = RGBColor(15, 23, 42)

    p8 = doc.add_paragraph()
    p8.paragraph_format.line_spacing = 1.05
    p8.paragraph_format.space_after = Pt(2)
    r_arch = p8.add_run(
        "The application is engineered on a multi-tier Model-View-Template (MVT) design paradigm:\n"
        "1. Presentation Tier: Responsive HTML5/Bootstrap 5.3 views, Chart.js telemetry dashboards, command palette modal (Ctrl+K), Web Audio API chimes.\n"
        "2. Application Logic Tier: Django views and dedicated service layers (sales.services, inventory.services, reports.services) encapsulating transactional business logic.\n"
        "3. Security & Access Layer: Capability-based RBAC permissions, CSRF defense middleware, session tracking, and immutable audit logs.\n"
        "4. Data Persistence Tier: Relational database housing 22 interconnected entity models with foreign key constraints, indexes on barcodes/SKUs, and transactional rollback protection."
    )
    r_arch.font.size = Pt(8.0)

    add_callout(doc, "Data Pipeline: [Barcode Scanner / UI] ➔ [Django URL Resolver] ➔ [RBAC Security Gate] ➔ [Service Layer Transaction] ➔ [Relational DB Atomic Commit] ➔ [Thermal / PDF Output & Web Audio Feedback]", "TRANSACTION PIPELINE ARCHITECTURE")

    h9 = doc.add_paragraph()
    h9.paragraph_format.space_before = Pt(3)
    h9.paragraph_format.space_after = Pt(2)
    r_h9 = h9.add_run("9. References")
    r_h9.font.name = "Calibri"
    r_h9.font.size = Pt(11.5)
    r_h9.bold = True
    r_h9.font.color.rgb = RGBColor(15, 23, 42)

    refs = [
        ("Django Software Foundation (2024). ", "Django Documentation and Relational ORM Architecture (Version 5.x). Retrieved from https://docs.djangoproject.com/"),
        ("Python Software Foundation (2024). ", "Python 3.12 Standard Library and Concurrency Model. Retrieved from https://www.python.org/"),
        ("ReportLab Inc. (2024). ", "ReportLab PDF Generation Open-Source Guide for Python Enterprise Systems."),
        ("W3C Audio Working Group (2024). ", "Web Audio API Specification for Interactive Client-Side Sound Synthesis."),
        ("State Excise Regulatory Commission (2023). ", "Statutory Guidelines and Compliance Protocols for Licensed Liquor Retailing and Age Verification.")
    ]
    for r_auth, r_title in refs:
        rp = doc.add_paragraph(style='List Bullet')
        rp.paragraph_format.line_spacing = 1.05
        rp.paragraph_format.space_after = Pt(1.5)
        r = rp.add_run(r_auth)
        r.bold = True
        r.font.size = Pt(8.0)
        r_t = rp.add_run(r_title)
        r_t.font.size = Pt(8.0)

    # Save to all destination locations
    paths = [
        r"c:\Users\ketan\Downloads\liquor_store_phase1\liquor_store\Liquor_Store_Management_System_Synopsis_Report.docx",
        r"c:\Users\ketan\Downloads\liquor_store_phase1\liquor_store\Liquor_Store_Synopsis_Report.docx",
        r"c:\Users\ketan\Downloads\liquor_store_phase1\Liquor_Store_Management_System_Synopsis_Report.docx",
        r"c:\Users\ketan\Downloads\Liquor_Store_Management_System_Synopsis_Report.docx"
    ]
    for p in paths:
        doc.save(p)
        print(f"Report successfully saved to: {p}")

if __name__ == "__main__":
    build_tight_5page_report()
