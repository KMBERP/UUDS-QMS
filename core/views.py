from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse, Http404
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from datetime import timedelta, datetime as dt
import os
from django.db.models import Count, Q
from .models import ControlledProcedure
from suppliers.models import (
    Supplier, Assessment, SupplierDocument, CapabilityLine,
    SupplierCompliance, AssessmentAuditLog, SystemAuditLog,
    UserProfile, KPIWeight, EmailTemplate,
)
from suppliers.audit import log_event


@login_required
def dashboard(request):
    today = timezone.now().date()
    agg = Supplier.objects.aggregate(
        total=Count('id'),
        active=Count('id', filter=Q(status='ACTIVE')),
        enhanced=Count('id', filter=Q(status='ENHANCED')),
        suspended=Count('id', filter=Q(status__in=['SUSPENDED', 'WITHDRAWN'])),
        expiring_60=Count('id', filter=Q(date_expiry__lte=today + timedelta(days=60), date_expiry__gte=today)),
        local=Count('id', filter=Q(location='LOCAL')),
        foreign=Count('id', filter=Q(location='FOREIGN')),
        onsite=Count('id', filter=Q(default_audit_type='ONSITE')),
        desktop=Count('id', filter=Q(default_audit_type='DESKTOP')),
        ref_note=Count('id', filter=Q(default_audit_type='REF_NOTE')),
    )
    total_suppliers = agg['total']
    active_suppliers = agg['active']
    enhanced_suppliers = agg['enhanced']
    suspended_suppliers = agg['suspended']
    other_suppliers = max(0, total_suppliers - active_suppliers - enhanced_suppliers - suspended_suppliers)
    expiring_60 = agg['expiring_60']
    local_suppliers = agg['local']
    foreign_suppliers = agg['foreign']
    onsite_count = agg['onsite']
    desktop_count = agg['desktop']
    ref_note_count = agg['ref_note']

    # Count unique suppliers by their latest assessment band in 2026 (single query)
    latest_by_supplier = {}
    for a in Assessment.objects.filter(year=2026).order_by('supplier_id', '-period_end', '-created_at').values(
        'supplier_id', 'performance_band', 'overall_kpi'
    ):
        sid = a['supplier_id']
        if sid not in latest_by_supplier:
            latest_by_supplier[sid] = a

    not_assessed = max(0, total_suppliers - len(latest_by_supplier))
    satisfactory_count = sum(1 for a in latest_by_supplier.values() if a['performance_band'] == 'SATISFACTORY')
    enhanced_band_count = sum(1 for a in latest_by_supplier.values() if a['performance_band'] == 'UNSATISFACTORY')
    critical_count = sum(1 for a in latest_by_supplier.values() if a['performance_band'] == 'CRITICAL')
    chart_enhanced = enhanced_band_count

    kpi_vals = [float(a['overall_kpi']) for a in latest_by_supplier.values() if a['overall_kpi'] is not None]
    average_kpi = round(sum(kpi_vals) / len(kpi_vals), 2) if kpi_vals else None

    def pct(n):
        return f"{(100 * n / total_suppliers):.1f}" if total_suppliers else "0"

    now = timezone.now()

    return render(request, 'core/dashboard.html', {
        'total_suppliers': total_suppliers,
        'active_suppliers': active_suppliers,
        'enhanced_suppliers': enhanced_suppliers,
        'suspended_suppliers': suspended_suppliers,
        'other_suppliers': other_suppliers,
        'expiring_60': expiring_60,
        'not_assessed': not_assessed,
        'active_percentage': pct(active_suppliers),
        'enhanced_percentage': pct(enhanced_suppliers),
        'suspended_percentage': pct(suspended_suppliers),
        'expiring_percentage': pct(expiring_60),
        'not_assessed_percentage': pct(not_assessed),
        'satisfactory_count': satisfactory_count,
        'chart_enhanced': chart_enhanced,
        'critical_count': critical_count,
        'average_kpi': average_kpi,
        'local_suppliers': local_suppliers,
        'foreign_suppliers': foreign_suppliers,
        'local_percentage': pct(local_suppliers),
        'foreign_percentage': pct(foreign_suppliers),
        'onsite_count': onsite_count,
        'desktop_count': desktop_count,
        'ref_note_count': ref_note_count,
        'data_as_of': now.strftime('%d-%b-%Y %H:%M'),
    })


@login_required
def system_settings(request):
    """Superuser-only Settings page: User Management & System Data Reset."""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied. Only superusers can access System Settings.')
        return redirect('dashboard')

    if request.method == 'POST':
        action = request.POST.get('action', '')

        if action == 'user_create':
            username = (request.POST.get('username') or '').strip()
            password = request.POST.get('password') or ''
            first_name = (request.POST.get('first_name') or '').strip()
            last_name = (request.POST.get('last_name') or '').strip()
            email = (request.POST.get('email') or '').strip()
            role = request.POST.get('role') or 'VIEWER'
            department = (request.POST.get('department') or '').strip()
            is_superuser = request.POST.get('is_superuser') == 'on'

            if not username or not password:
                messages.error(request, 'Username and password are required.')
            elif User.objects.filter(username__iexact=username).exists():
                messages.error(request, f'Username "{username}" already exists.')
            else:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
                if is_superuser:
                    user.is_superuser = True
                    user.is_staff = True
                    user.save()
                UserProfile.objects.update_or_create(
                    user=user,
                    defaults={'role': role, 'department': department},
                )
                log_event(
                    'CREATE',
                    model_name='User',
                    app_label='auth',
                    object_id=str(user.pk),
                    object_repr=user.username,
                    notes=f'Created user via Settings (role={role}, superuser={is_superuser})',
                    request=request,
                )
                messages.success(request, f'User "{user.username}" created successfully.')
            return redirect('system_settings')

        elif action == 'user_edit':
            uid = request.POST.get('user_id')
            target = get_object_or_404(User, pk=uid)
            first_name = (request.POST.get('first_name') or '').strip()
            last_name = (request.POST.get('last_name') or '').strip()
            email = (request.POST.get('email') or '').strip()
            role = request.POST.get('role') or 'VIEWER'
            department = (request.POST.get('department') or '').strip()
            is_active = request.POST.get('is_active') == 'on'
            is_superuser = request.POST.get('is_superuser') == 'on'
            new_password = request.POST.get('new_password') or ''

            if target.pk == request.user.pk:
                is_active = True
                is_superuser = True

            target.first_name = first_name
            target.last_name = last_name
            target.email = email
            target.is_active = is_active
            target.is_superuser = is_superuser
            target.is_staff = is_superuser
            if new_password:
                target.set_password(new_password)
            target.save()

            UserProfile.objects.update_or_create(
                user=target,
                defaults={'role': role, 'department': department},
            )
            log_event(
                'UPDATE',
                model_name='User',
                app_label='auth',
                object_id=str(target.pk),
                object_repr=target.username,
                notes=f'Updated user via Settings (role={role}, active={is_active}, superuser={is_superuser}'
                      + (', password_reset=True' if new_password else '') + ')',
                request=request,
            )
            messages.success(request, f'User "{target.username}" updated successfully.')
            return redirect('system_settings')

        elif action == 'user_delete':
            uid = request.POST.get('user_id')
            target = get_object_or_404(User, pk=uid)
            if target.pk == request.user.pk:
                messages.error(request, 'You cannot delete your own account while logged in.')
            else:
                uname = target.username
                upk = str(target.pk)
                target.delete()
                log_event(
                    'DELETE',
                    model_name='User',
                    app_label='auth',
                    object_id=upk,
                    object_repr=uname,
                    notes='Deleted user via Settings',
                    request=request,
                )
                messages.success(request, f'User "{uname}" has been deleted.')
            return redirect('system_settings')

        elif action == 'data_reset':
            confirm_text = (request.POST.get('confirm_text') or '').strip()
            confirm_password = request.POST.get('confirm_password') or ''
            targets = request.POST.getlist('reset_targets')

            if not targets:
                messages.error(request, 'Select at least one data category to remove.')
                return redirect('system_settings')
            if confirm_text != 'RESET':
                messages.error(request, 'Confirmation failed. Type RESET in all caps to proceed.')
                return redirect('system_settings')
            if not request.user.check_password(confirm_password):
                messages.error(request, 'Incorrect password. Data reset aborted.')
                return redirect('system_settings')

            deleted_summary = []
            with transaction.atomic():
                if 'suppliers' in targets:
                    s_count = Supplier.objects.count()
                    a_count = Assessment.objects.count()
                    d_count = SupplierDocument.objects.count()
                    c_count = CapabilityLine.objects.count()
                    Supplier.objects.all().delete()
                    deleted_summary.append(
                        f'{s_count} suppliers, {a_count} assessments, {d_count} documents, {c_count} capabilities'
                    )
                else:
                    if 'assessments' in targets:
                        a_count = Assessment.objects.count()
                        AssessmentAuditLog.objects.all().delete()
                        Assessment.objects.all().delete()
                        deleted_summary.append(f'{a_count} assessments')
                    if 'documents' in targets:
                        d_count = SupplierDocument.objects.count()
                        c_count = CapabilityLine.objects.count()
                        SupplierDocument.objects.all().delete()
                        CapabilityLine.objects.all().delete()
                        deleted_summary.append(f'{d_count} documents, {c_count} capabilities')

                if 'history' in targets:
                    h_count = SystemAuditLog.objects.count()
                    SystemAuditLog.objects.all().delete()
                    deleted_summary.append(f'{h_count} history logs')

            summary_str = '; '.join(deleted_summary) or 'No records'
            log_event(
                'DELETE',
                model_name='SystemReset',
                app_label='core',
                object_repr='System Data Reset',
                notes=f'Cleared via Settings: {summary_str}',
                request=request,
            )
            messages.success(request, f'System data cleared successfully ({summary_str}). User accounts and KPI weights were preserved.')
            return redirect('system_settings')

        elif action == 'upload_procedure':
            ok, msg = _save_qp05_upload(request)
            if ok:
                messages.success(request, msg)
            else:
                messages.error(request, msg)
            return redirect('system_settings')

    users = User.objects.select_related('profile').order_by('id')
    counts = {
        'suppliers': Supplier.objects.count(),
        'assessments': Assessment.objects.count(),
        'documents': SupplierDocument.objects.count(),
        'capabilities': CapabilityLine.objects.count(),
        'compliance': SupplierCompliance.objects.count(),
        'history': SystemAuditLog.objects.count(),
        'users': users.count(),
        'kpi_weights': KPIWeight.objects.count(),
        'email_templates': EmailTemplate.objects.count(),
    }

    return render(request, 'core/settings.html', {
        'users': users,
        'role_choices': UserProfile.ROLE_CHOICES,
        'counts': counts,
        'qp05_procedure': ControlledProcedure.objects.defer('file_data').select_related('uploaded_by').filter(code='UUDS-QP-05').first(),
    })


def _can_manage_procedure(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    try:
        return user.profile.role in ('DQA', 'AUDIT_MGR')
    except Exception:
        return False


MAX_PROCEDURE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


def _save_qp05_upload(request):
    """Validate and save uploaded UUDS-QP-05 PDF to database (works on both local PC and Vercel)."""
    pdf = request.FILES.get('procedure_file')
    revision = (request.POST.get('revision') or '').strip() or 'Rev 10'
    issue_no = (request.POST.get('issue_no') or '').strip() or '01'
    document_ref = (request.POST.get('document_ref') or '').strip() or 'UD-TP-002'
    title = (request.POST.get('title') or '').strip() or 'Vendor Evaluation, Approval & Surveillance'
    eff_raw = (request.POST.get('effective_date') or '').strip()
    change_note = (request.POST.get('change_note') or '').strip()

    proc, _ = ControlledProcedure.objects.get_or_create(
        code='UUDS-QP-05',
        defaults={'title': title, 'document_ref': document_ref, 'issue_no': issue_no, 'revision': revision},
    )

    if pdf:
        ext = os.path.splitext(pdf.name or '')[1].lower()
        if ext != '.pdf':
            return False, 'Only PDF files (.pdf) are allowed for controlled procedures.'
        if pdf.size > MAX_PROCEDURE_SIZE_BYTES:
            return False, 'Procedure PDF must be under 15 MB.'
        data = pdf.read()
        proc.file_name = os.path.basename(pdf.name)
        proc.file_size = len(data)
        proc.content_type = 'application/pdf'
        proc.file_data = data
    elif not proc.has_file:
        return False, 'Please choose a PDF file to upload.'

    proc.title = title
    proc.document_ref = document_ref
    proc.issue_no = issue_no
    proc.revision = revision
    if eff_raw:
        try:
            proc.effective_date = dt.strptime(eff_raw, '%Y-%m-%d').date()
        except ValueError:
            pass
    proc.change_note = change_note
    proc.uploaded_by = request.user
    proc.save()

    log_event(
        'UPDATE',
        model_name='ControlledProcedure',
        app_label='core',
        object_id=str(proc.pk),
        object_repr=f'{proc.code} ({proc.revision})',
        notes=f'Uploaded controlled procedure {proc.code} {proc.revision} ({proc.file_name}, {proc.size_display})',
        request=request,
    )
    return True, f'{proc.code} ({proc.revision}) saved successfully.'


@login_required
def procedure_viewer(request):
    """Embedded PDF viewer for controlled procedure UUDS-QP-05."""
    can_upload = _can_manage_procedure(request.user)
    if request.method == 'POST' and request.POST.get('action') == 'upload_procedure':
        if not can_upload:
            messages.error(request, 'Only Superuser, DQA, or Audit Manager can upload procedure revisions.')
            return redirect('procedure_viewer')
        ok, msg = _save_qp05_upload(request)
        if ok:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
        return redirect('procedure_viewer')

    proc = (
        ControlledProcedure.objects.defer('file_data')
        .select_related('uploaded_by')
        .filter(code='UUDS-QP-05')
        .first()
    )
    return render(request, 'core/procedure_viewer.html', {
        'procedure': proc,
        'can_upload': can_upload,
    })


@login_required
@xframe_options_sameorigin
def procedure_file(request):
    """Stream UUDS-QP-05 PDF inline for iframe viewer or as download (?download=1)."""
    proc = ControlledProcedure.objects.filter(code='UUDS-QP-05').first()
    if not proc or not proc.file_data:
        raise Http404('UUDS-QP-05 PDF has not been uploaded yet.')
    disposition = 'attachment' if request.GET.get('download') == '1' else 'inline'
    filename = (proc.file_name or 'UUDS-QP-05.pdf').replace('"', '')
    resp = HttpResponse(bytes(proc.file_data), content_type='application/pdf')
    resp['Content-Disposition'] = f'{disposition}; filename="{filename}"'
    resp['Cache-Control'] = 'private, max-age=300'
    return resp
