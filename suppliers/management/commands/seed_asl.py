from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from suppliers.models import Supplier, KPIWeight
from datetime import datetime
from decimal import Decimal
import openpyxl
from pathlib import Path

def parse_date(val):
    if not val:
        return None
    if isinstance(val, datetime):
        return val.date()
    s = str(val).strip()
    for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%Y/%m/%d', '%d-%m-%y'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None

class Command(BaseCommand):
    help = 'Seed ASL and KPI weights'

    def handle(self, *args, **options):
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@uudsaero.ae', 'UudsQms2026!')
            self.stdout.write(self.style.SUCCESS('Created admin / UudsQms2026!'))

        defaults = [
            ('Compliance / conformity', Decimal('30.00')),
            ('Rejection / quality', Decimal('30.00')),
            ('On-time delivery', Decimal('20.00')),
            ('Response performance', Decimal('10.00')),
            ('Supplier Dependency / Business Continuity Risk', Decimal('10.00')),
        ]
        for name, w in defaults:
            KPIWeight.objects.update_or_create(name=name, defaults={'weight_percent': w, 'is_active': True})
        self.stdout.write('KPI weights OK')

        excel_paths = [
            Path('/home/workdir/attachments/Approved Suppliers List.xlsx'),
            Path('Approved Suppliers List.xlsx'),
        ]
        excel = next((p for p in excel_paths if p.exists()), None)
        if not excel:
            self.stdout.write(self.style.WARNING('ASL Excel not found'))
            return

        wb = openpyxl.load_workbook(excel, data_only=True)
        count = 0
        for sheet_name, location in list(zip(wb.sheetnames[:2], ['LOCAL', 'FOREIGN'])):
            ws = wb[sheet_name]
            rows = list(ws.iter_rows(values_only=True))
            header_idx = 0
            for i, row in enumerate(rows):
                if row and row[0] and 'ASL' in str(row[0]).upper():
                    header_idx = i
                    break
            for row in rows[header_idx+1:]:
                if not row or not row[0]:
                    continue
                asl = str(row[0]).strip()
                if not asl or 'ASL' in asl.upper():
                    continue
                name = str(row[1] or '').strip()
                if not name:
                    continue
                service = str(row[2] or 'Aviation Materials').strip()
                scope_raw = str(row[3] or 'AMO & POA').upper()
                scope = 'AMO_POA' if ('AMO' in scope_raw and 'POA' in scope_raw) else ('POA' if 'POA' in scope_raw else 'AMO')
                date_added = parse_date(row[4] if len(row) > 4 else None)
                date_expiry = parse_date(row[5] if len(row) > 5 else None)
                Supplier.objects.update_or_create(
                    asl_number=asl,
                    defaults={
                        'name': name, 'location': location, 'service': service,
                        'scope': scope, 'date_added': date_added, 'date_expiry': date_expiry,
                        'status': 'ACTIVE', 'default_audit_type': 'DESKTOP',
                        'audit_frequency_months': 24, 'regulation': 'GCAA',
                    }
                )
                count += 1
        self.stdout.write(self.style.SUCCESS(f'Seeded {count} suppliers'))
