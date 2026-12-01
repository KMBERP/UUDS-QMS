"""
Seed sample assessments derived from the old Vendor Surveillance Excel.
Maps approximate old scores into the new 5-KPI model for demonstration.
Usage: python manage.py seed_assessments
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from suppliers.models import Supplier, Assessment
from decimal import Decimal
from datetime import date

# Sample mapping from old surveillance data (approximate into new model)
# name_fragment -> (compliance, rejection, delivery, response, dependency)
SAMPLES = {
    'Metromac': (5, 5, 5, 5, 5),
    'Blue Chem': (4, 5, 5, 4, 5),
    'Ethihad': (5, 5, 5, 5, 5),
    'Etihad': (5, 5, 5, 5, 5),
    'PPG': (5, 5, 5, 5, 5),
    'Sky Aero': (4, 5, 5, 5, 5),
    'Pacific Coast': (4, 5, 4, 5, 4),
    'Skandia': (5, 5, 5, 5, 5),
    'ISOVOLTA': (5, 5, 5, 5, 5),
    'Mankiewicz': (5, 5, 2, 5, 5),
    'Mapaero': (5, 5, 5, 5, 5),
    'Cheng Chang': (5, 5, 5, 5, 5),
    'Black Project': (4, 5, 4, 4, 4),
    'Aerospheres': (4, 5, 5, 4, 5),
    'MMM': (5, 5, 5, 5, 5),
    'Kimoha': (5, 5, 5, 5, 5),
    'Tapis': (5, 5, 5, 5, 5),
    'Vietnam Paiho': (5, 5, 5, 5, 5),
    'Taica': (5, 5, 5, 5, 5),
    'Safari': (5, 5, 5, 5, 5),
    'Arabian Calibration': (5, 5, 5, 5, 5),
    'Callington': (5, 5, 4, 4, 4),
    'Al Moizziyah': (5, 5, 5, 5, 5),
    'Engineered Custom': (5, 5, 5, 5, 5),
    'Corderie': (1, 5, 1, 1, 1),
    'Giorgetti': (1, 5, 1, 1, 1),
    'ACCU': (1, 5, 1, 1, 1),
    'Logo Sky': (5, 5, 5, 5, 5),
}

class Command(BaseCommand):
    help = 'Seed sample Q1 2026 assessments from legacy surveillance data'

    def handle(self, *args, **options):
        admin = User.objects.filter(is_superuser=True).first()
        created = 0
        for supplier in Supplier.objects.all():
            matched = None
            for key, scores in SAMPLES.items():
                if key.lower() in supplier.name.lower():
                    matched = scores
                    break
            if not matched:
                continue
            # Skip if already exists
            if Assessment.objects.filter(supplier=supplier, period='Q1', year=2026).exists():
                continue
            c, r, d, resp, dep = matched
            a = Assessment(
                supplier=supplier,
                period='Q1',
                year=2026,
                period_start=date(2026, 1, 1),
                period_end=date(2026, 3, 31),
                compliance_score=Decimal(str(c)),
                rejection_score=Decimal(str(r)),
                delivery_score=Decimal(str(d)),
                response_score=Decimal(str(resp)),
                dependency_score=Decimal(str(dep)),
                evaluator=admin,
                evaluation_date=date(2026, 3, 31),
                notes='Migrated from legacy Vendor Surveillance Form Q1_26 (approximate mapping to Rev 9 KPI model).',
            )
            a.save()  # triggers calculate_kpi + decision matrix
            # Optionally update supplier status from recommendation
            if a.recommended_status and a.recommended_status != supplier.status:
                if a.recommended_status in ('ENHANCED', 'SUSPENDED', 'ACTIVE'):
                    supplier.status = a.recommended_status
                    supplier.save(update_fields=['status'])
            created += 1
            self.stdout.write(f'  {supplier.asl_number} → KPI {a.overall_kpi} ({a.performance_band})')
        self.stdout.write(self.style.SUCCESS(f'Created {created} sample assessments.'))
