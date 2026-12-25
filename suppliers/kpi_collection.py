"""
Quarterly Multi-Supplier KPI Data Collection
Pre-fills active ASL suppliers for Procurement / Stores input.
Raw counts map to Rev 9 1–5 scores when imported.
"""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill, Protection
from openpyxl.utils import get_column_letter
from django.utils import timezone
from .models import Supplier


def build_kpi_collection_workbook(quarter='Q2', year=2026, department='Procurement'):
    wb = Workbook()
    ws = wb.active
    ws.title = 'KPI Data Collection'

    thin = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1'),
    )
    header_fill = PatternFill('solid', fgColor='0A4D8C')
    header_font = Font(bold=True, color='FFFFFF', size=10)
    title_font = Font(bold=True, size=14, color='0A4D8C')
    label_font = Font(bold=True, size=10)

    ws.merge_cells('A1:K1')
    ws['A1'] = 'UUDS QMS PORTAL — QUARTERLY MULTI-SUPPLIER KPI DATA COLLECTION FORM'
    ws['A1'].font = title_font

    ws.merge_cells('A2:K2')
    ws['A2'] = (
        f'Quarter: {quarter}    Year: {year}    Department: {department}    '
        f'Generated: {timezone.now().strftime("%d-%b-%Y %H:%M")}    Form: UUDS-QA-Audit-15'
    )
    ws['A2'].font = Font(size=9, color='64748B')

    ws.merge_cells('A3:K3')
    ws['A3'] = (
        'Instruction: Complete one row per supplier for the selected quarter. '
        'Enter N/A if not applicable. QMS Portal converts this data to KPI scores (Rev 9).'
    )
    ws['A3'].font = Font(size=9, italic=True, color='475569')

    headers = [
        'No.', 'ASL No.', 'Supplier / Vendor Name', 'Orders Placed', 'Deliveries Received',
        'On-Time Deliveries', 'Late Deliveries', 'Responses On Time', 'Rejections / NCRs',
        'Compliance (notes or %)', 'Supplier Dependency / Business Continuity Risk (1-5 or note)',
        'Remarks',
    ]
    # Use 11 columns matching form + ASL
    headers = [
        'No.', 'ASL No.', 'Supplier / Vendor Name',
        'Orders Placed', 'Deliveries Received', 'On-Time Deliveries', 'Late Deliveries',
        'Responses On Time', 'Rejections / NCRs', 'Compliance',
        'Dependency / Continuity Risk', 'Remarks',
    ]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(4, col, h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(wrap_text=True, horizontal='center', vertical='center')
        cell.border = thin
    ws.row_dimensions[4].height = 36

    suppliers = Supplier.objects.filter(status__in=['ACTIVE', 'ENHANCED', 'UNDER_REVIEW']).order_by('asl_number')
    for i, s in enumerate(suppliers, 1):
        row = i + 4
        values = [i, s.asl_number, s.name, '', '', '', '', '', '', '', '', '']
        for col, val in enumerate(values, 1):
            cell = ws.cell(row, col, val)
            cell.border = thin
            cell.alignment = Alignment(vertical='center')
            if col <= 3:
                cell.font = Font(bold=(col == 2), size=10)

    widths = [5, 10, 32, 12, 14, 12, 12, 12, 12, 14, 18, 22]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Confirmation sheet
    ws2 = wb.create_sheet('Confirmation')
    ws2['A1'] = 'CONFIRMATION'
    ws2['A1'].font = title_font
    ws2['A3'] = 'I confirm that the information provided is accurate for the selected quarter.'
    ws2['A5'] = 'Submitted By:'
    ws2['B5'] = ''
    ws2['A6'] = 'Department:'
    ws2['B6'] = department
    ws2['A7'] = 'Date:'
    ws2['B7'] = ''
    ws2['A9'] = 'QA USE ONLY'
    ws2['A9'].font = label_font
    ws2['A10'] = 'Received By / Date / Portal Ref / Data Status / Comments'

    # Instructions sheet
    ws3 = wb.create_sheet('How to score (QA)')
    ws3['A1'] = 'Mapping raw data → 1–5 KPI scores (UUDS-QP-05 Rev 9)'
    ws3['A1'].font = title_font
    lines = [
        '',
        'Compliance: based on accepted vs total / documentation compliance %',
        '  5 = ≥95%   4 = 90–<95%   3 = 80–<90%   2 = 70–<80%   1 = <70%',
        '',
        'Rejection: rejected qty ÷ received qty',
        '  5 = 0%   4 = >0–<1%   3 = 1–<2%   2 = 2–<5%   1 = >5%',
        '',
        'On-time delivery: on-time ÷ total due',
        '  5 = ≥95%   4 = 90–<95%   3 = 80–<90%   2 = 70–<80%   1 = <70%',
        '',
        'Response: on-time responses ÷ total requests',
        '  same bands as delivery',
        '',
        'Dependency: QA judgment 1–5 on continuity risk if supplier unavailable',
        '',
        'Weights: Compliance 28% · Rejection 28% · Delivery 16% · Response 8% · Criticality 20% (QP-05 Rev 10)',
    ]
    for i, line in enumerate(lines, 2):
        ws3.cell(i, 1, line)
    ws3.column_dimensions['A'].width = 80

    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio
