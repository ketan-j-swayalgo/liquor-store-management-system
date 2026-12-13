import io
from decimal import Decimal
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from django.db.models import Count, F, Q, Sum
from django.utils import timezone
from apps.expenses.models import Expense
from apps.inventory.models import StockBatch
from apps.products.models import Product
from apps.sales.models import Sale, SaleItem, SaleReturn
from apps.settings_app.models import StoreSettings


def get_sales_report_data(start_date, end_date):
    qs = Sale.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date,
        status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
    ).select_related("cashier", "customer")

    total_gross = qs.aggregate(t=Sum("grand_total"))["t"] or Decimal("0.00")
    total_tax = qs.aggregate(t=Sum("tax_amount"))["t"] or Decimal("0.00")
    total_discount = qs.aggregate(t=Sum("discount_amount"))["t"] or Decimal("0.00")
    total_subtotal = qs.aggregate(t=Sum("subtotal"))["t"] or Decimal("0.00")
    count = qs.count()

    returns_qs = SaleReturn.objects.filter(return_date__date__gte=start_date, return_date__date__lte=end_date)
    total_refunds = returns_qs.aggregate(t=Sum("refund_amount"))["t"] or Decimal("0.00")
    net_sales = total_gross - total_refunds

    by_method = qs.values("payment_method").annotate(total=Sum("grand_total"), count=Count("id")).order_by("-total")

    return {
        "sales": qs,
        "total_gross": total_gross,
        "total_tax": total_tax,
        "total_discount": total_discount,
        "total_subtotal": total_subtotal,
        "count": count,
        "total_refunds": total_refunds,
        "net_sales": net_sales,
        "by_method": by_method,
    }


def get_product_sales_data(start_date, end_date):
    items = SaleItem.objects.filter(
        sale__created_at__date__gte=start_date,
        sale__created_at__date__lte=end_date,
        sale__status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
    ).values(
        "product__id", "product__name", "product__sku", "product__category__name"
    ).annotate(
        total_quantity=Sum("quantity"),
        total_revenue=Sum("total_price"),
        total_tax=Sum("tax_amount"),
    ).order_by("-total_revenue")

    return items


def get_profit_loss_data(start_date, end_date):
    sales_qs = Sale.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date,
        status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
    )
    total_revenue = sales_qs.aggregate(t=Sum("grand_total"))["t"] or Decimal("0.00")
    tax_collected = sales_qs.aggregate(t=Sum("tax_amount"))["t"] or Decimal("0.00")
    net_revenue_ex_tax = total_revenue - tax_collected

    # Calculate Cost of Goods Sold (COGS)
    sale_items = SaleItem.objects.filter(
        sale__created_at__date__gte=start_date,
        sale__created_at__date__lte=end_date,
        sale__status__in=[Sale.Status.COMPLETED, Sale.Status.PARTIAL_RETURN]
    )
    cogs = Decimal("0.00")
    for si in sale_items:
        cogs += si.total_cost

    gross_profit = net_revenue_ex_tax - cogs
    gross_margin_pct = (gross_profit / net_revenue_ex_tax * 100) if net_revenue_ex_tax > 0 else Decimal("0.00")

    # Operating Expenses
    expenses_qs = Expense.objects.filter(expense_date__gte=start_date, expense_date__lte=end_date)
    total_expenses = expenses_qs.aggregate(t=Sum("amount"))["t"] or Decimal("0.00")
    expenses_by_cat = expenses_qs.values("category__name").annotate(total=Sum("amount")).order_by("-total")

    # Net Profit
    net_profit = gross_profit - total_expenses
    net_margin_pct = (net_profit / net_revenue_ex_tax * 100) if net_revenue_ex_tax > 0 else Decimal("0.00")

    return {
        "total_revenue": total_revenue,
        "tax_collected": tax_collected,
        "net_revenue_ex_tax": net_revenue_ex_tax,
        "cogs": cogs,
        "gross_profit": gross_profit,
        "gross_margin_pct": gross_margin_pct,
        "total_expenses": total_expenses,
        "expenses_by_cat": expenses_by_cat,
        "net_profit": net_profit,
        "net_margin_pct": net_margin_pct,
    }


def get_inventory_valuation_data():
    today = timezone.localdate()
    batches = StockBatch.objects.filter(quantity__gt=0).select_related("product", "product__category")

    total_units = 0
    total_cost_valuation = Decimal("0.00")
    total_retail_valuation = Decimal("0.00")
    batch_rows = []

    for b in batches:
        cost_val = Decimal(b.quantity) * b.unit_cost
        retail_val = Decimal(b.quantity) * b.product.selling_price
        total_units += b.quantity
        total_cost_valuation += cost_val
        total_retail_valuation += retail_val

        is_expired = b.expiry_date and b.expiry_date < today
        batch_rows.append({
            "product_name": b.product.name,
            "sku": b.product.sku,
            "category": b.product.category.name,
            "batch_number": b.batch_number,
            "expiry_date": b.expiry_date,
            "quantity": b.quantity,
            "unit_cost": b.unit_cost,
            "selling_price": b.product.selling_price,
            "cost_valuation": cost_val,
            "retail_valuation": retail_val,
            "is_expired": is_expired,
        })

    return {
        "batches": batch_rows,
        "total_units": total_units,
        "total_cost_valuation": total_cost_valuation,
        "total_retail_valuation": total_retail_valuation,
        "potential_profit": total_retail_valuation - total_cost_valuation,
    }


def export_to_excel(title, headers, rows):
    """Generates a styled openpyxl Workbook in bytes."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title[:31]

    # Title Banner
    ws.merge_cells("A1:" + openpyxl.utils.get_column_letter(len(headers)) + "1")
    title_cell = ws["A1"]
    title_cell.value = title
    title_cell.font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    # Generated date in row 2
    ws.cell(row=2, column=1, value=f"Generated on {timezone.localtime().strftime('%Y-%m-%d %I:%M %p')}").font = Font(size=9, italic=True)
    ws.row_dimensions[2].height = 18

    # Headers in row 3
    header_fill = PatternFill(start_color="334155", end_color="334155", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style="thin", color="CCCCCC"),
        right=Side(style="thin", color="CCCCCC"),
        top=Side(style="thin", color="CCCCCC"),
        bottom=Side(style="thin", color="CCCCCC"),
    )

    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[3].height = 24

    # Data Rows
    for row_idx, row in enumerate(rows, 4):
        for col_idx, val in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = thin_border
            if isinstance(val, (int, float, Decimal)):
                cell.alignment = Alignment(horizontal="right")
            else:
                cell.alignment = Alignment(horizontal="left")

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()
