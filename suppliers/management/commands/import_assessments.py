from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from suppliers.models import Supplier, Assessment
from decimal import Decimal
from datetime import date
import openpyxl
from pathlib import Path
import re
from difflib import get_close_matches

class Command(BaseCommand):
    help = 'Import actual Q1 2026 assessments, including zero scores, with fuzzy matching'

    def handle(self, *args, **options):
        admin = User.objects.filter(is_superuser=True).first()
        if not admin:
            self.stdout.write(self.style.ERROR('No superuser found. Please run createsuperuser first.'))
            return

        excel_path = Path('Assessmment Q-1 2026.xlsx')
        if not excel_path.exists():
            self.stdout.write(self.style.ERROR(f'File not found: {excel_path}'))
            return

        wb = openpyxl.load_workbook(excel_path, data_only=True)
        if 'Surveillance' not in wb.sheetnames:
            self.stdout.write(self.style.ERROR('Sheet "Surveillance" not found in the Excel file.'))
            return
            
        ws = wb['Surveillance']
        rows = list(ws.iter_rows(values_only=True))
        
        created = 0
        skipped = 0

        ignore_list = [
            'name of the company', 'data', 'no. of services', 'compliance', 
            'rejection', 'response', 'delivery time', 'risk of losing the supplier', 
            'total weight', 'nan', 'none'
        ]

        all_db_suppliers = list(Supplier.objects.all())
        db_supplier_names = [s.name for s in all_db_suppliers]

        for row in rows[3:]:
            raw_name = str(row[0] or '').strip()
            company_name = re.sub(r'\s+', ' ', raw_name).strip()
            
            if not company_name or company_name.lower() in ignore_list:
                continue
                
            supplier = None
            
            # 1st Pass: Try exact substring match
            for s in all_db_suppliers:
                if s.name.lower() in company_name.lower() or company_name.lower() in s.name.lower():
                    supplier = s
                    break
            
            # 2nd Pass: Fuzzy Matching for Typos
            if not supplier:
                closest_matches = get_close_matches(company_name, db_supplier_names, n=1, cutoff=0.5)
                if closest_matches:
                    best_match_name = closest_matches[0]
                    supplier = next(s for s in all_db_suppliers if s.name == best_match_name)
                    self.stdout.write(self.style.WARNING(f'  [Fuzzy Match] Linked "{company_name}" --> "{best_match_name}"'))

            if not supplier:
                self.stdout.write(self.style.ERROR(f'Skipped: Still could not match "{company_name}"'))
                skipped += 1
                continue

            if Assessment.objects.filter(supplier=supplier, period='Q1', year=2026).exists():
                continue

            try:
                # Get the scores
                compliance = Decimal(str(row[2] or 0))
                
                # If rejection is 0 in the sheet, it meant perfect score (5.0). 
                # If it's a completely 0-scored assessment, this will make rejection 5.0, 
                # but let's check if the whole row was originally 0s.
                raw_rejection = Decimal(str(row[3] or 0))
                response = Decimal(str(row[4] or 0))
                delivery = Decimal(str(row[5] or 0))
                dependency = Decimal(str(row[6] or 0))
                
                # Adjust rejection score logic: if all other scores are 0, it's a true 0 assessment.
                if compliance == 0 and response == 0 and delivery == 0 and dependency == 0 and raw_rejection == 0:
                    rejection = Decimal('0.0')
                else:
                    rejection = Decimal('5.0') if raw_rejection == 0 else raw_rejection

                # Removed the rule that skips assessments with a total score of 0!

                a = Assessment(
                    supplier=supplier,
                    period='Q1',
                    year=2026,
                    period_start=date(2026, 1, 1),
                    period_end=date(2026, 3, 31),
                    compliance_score=compliance,
                    rejection_score=rejection,
                    delivery_score=delivery,
                    response_score=response,
                    dependency_score=dependency,
                    evaluator=admin,
                    evaluation_date=date(2026, 3, 31),
                    notes=f'Imported from actual data: Assessmment Q-1 2026.xlsx.',
                )
                a.save() 
                
                if a.recommended_status and a.recommended_status != supplier.status:
                    if a.recommended_status in ('ENHANCED', 'SUSPENDED', 'ACTIVE'):
                        supplier.status = a.recommended_status
                        supplier.save(update_fields=['status'])
                        
                created += 1
                self.stdout.write(f'  {supplier.asl_number} ({supplier.name}) → KPI {a.overall_kpi} ({a.performance_band})')
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Error processing {company_name}: {e}'))

        self.stdout.write(self.style.SUCCESS(f'Done! Created {created} actual assessments. Skipped {skipped} unmatched suppliers.'))