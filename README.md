# UUDS QMS Portal – UUDS Aero DWC LLC

**Phase 1: Supplier Quality / Vendor Performance / ASL**  
Compliant with **UUDS-QP-05 Rev 9 (August 2026)**

## What’s included

### Premium UI
- Modern aviation-themed design (blue gradient sidebar, soft cards, hover animations)
- Improved sidebar with sections + “SOON” tags for future modules
- Dashboard with **Chart.js** doughnut charts (KPI distribution + Local/Foreign split)
- Color-coded KPI circles and status badges
- Visual 1–5 score buttons on Assessment form (with N/A)

### Supplier Quality
- Full ASL (Local / Foreign, Scope AMO/POA, Expiry tracking, Criticality)
- Performance assessments using official 5-KPI weights (30/30/20/10/10)
- Automatic Overall KPI + Decision Matrix (Satisfactory / Enhanced / Critical)
- Alerts & Email Notifications page (expiry + low KPI) using your exact templates

### Email notifications
- Expiry warning (60 days)
- Enhanced surveillance alert (KPI 1.50–<3.00)
- Critical / stop-new-POs alert (KPI < 1.50)
- In development they print to the console; set SMTP in settings for production

## Quick Start

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

pip install django openpyxl pillow django-crispy-forms crispy-bootstrap5

python manage.py migrate
python manage.py seed_asl          # imports ASL + creates admin user
python manage.py seed_assessments  # sample Q1 2026 KPIs from legacy Excel

python manage.py runserver
```

Open **http://127.0.0.1:8000**

**Login:** `admin` / `UudsQms2026!`

Place `Approved Suppliers List.xlsx` next to `manage.py` (or keep the attachments path) so `seed_asl` can import all suppliers.

## Commands
| Command | Purpose |
|---------|---------|
| `python manage.py seed_asl` | Import ASL + KPI weights + admin user |
| `python manage.py seed_assessments` | Create sample assessments from old surveillance data |

## Next phases (structure ready)
NCR · CAPA / 8D · Audits · Inspections · Training · SSO · PostgreSQL

Built for Quality Department – UUDS Aero DWC.
