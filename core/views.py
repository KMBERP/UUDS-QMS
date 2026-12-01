from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count
from suppliers.models import (
    Supplier, Assessment, SupplierDocument, CapabilityLine,
    SupplierCompliance, AssessmentAuditLog, SystemAuditLog,
    UserProfile, KPIWeight, EmailTemplate,
)
from suppliers.audit import log_event


@login_required
def dashboard(request):
    today = timezone.now().date()
    total_suppliers = Supplier.objects.count()
    active_suppliers = Supplier.objects.filter(status='ACTIVE').count()
    enhanced_suppliers = Supplier.objects.filter(status='ENHANCED').count()
    suspended_suppliers = Supplier.objects.filter(status__in=['SUSPENDED', 'WITHDRAWN']).count()
    other_suppliers = Supplier.objects.exclude(
        status__in=['ACTIVE', 'ENHANCED', 'SUSPENDED', 'WITHDRAWN']
    ).count()

    expiring_60 = Supplier.objects.filter(
        date_expiry__lte=today + timedelta(days=60),
        date_expiry__gte=today,
    ).count()

    # Latest assessment band per supplier for distribution (prefer latest overall)
    assessed_ids = set(
        Assessment.objects.filter(year=2026).values_list('supplier_id', flat=True).distinct()
    )
    not_assessed = Supplier.objects.exclude(id__in=assessed_ids).count()

    # Count unique suppliers by their latest assessment band in 2026
    latest_by_supplier = {}
    for a in Assessment.objects.filter(year=2026).order_by('supplier_id', '-period_end', '-created_at'):
        if a.supplier_id not in latest_by_supplier:
            latest_by_supplier[a.supplier_id] = a

    satisfactory_count = sum(
        1 for a in latest_by_supplier.values() if a.performance_band == 'SATISFACTORY'
    )
    # Enhanced in chart = UNSATISFACTORY band
    enhanced_band_count = sum(
        1 for a in latest_by_supplier.values() if a.performance_band == 'UNSATISFACTORY'
    )
    critical_count = sum(
        1 for a in latest_by_supplier.values() if a.performance_band == 'CRITICAL'
    )
    # Chart "Enhanced" uses status ENHANCED; also show band enhanced_band_count for assessment chart
    # Assessment distribution chart: Satisfactory / Enhanced (unsat) / Critical / Not Assessed
    chart_enhanced = enhanced_band_count

    # Average overall KPI across latest 2026 assessments
    kpi_vals = [float(a.overall_kpi) for a in latest_by_supplier.values() if a.overall_kpi is not None]
    average_kpi = round(sum(kpi_vals) / len(kpi_vals), 2) if kpi_vals else None

    local_suppliers = Supplier.objects.filter(location='LOCAL').count()
    foreign_suppliers = Supplier.objects.filter(location='FOREIGN').count()

    onsite_count = Supplier.objects.filter(default_audit_type='ONSITE').count()
    desktop_count = Supplier.objects.filter(default_audit_type='DESKTOP').count()
    ref_note_count = Supplier.objects.filter(default_audit_type='REF_NOTE').count()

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
        'data_as_of': now.strftime('%d %b %Y %H:%M'),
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
    })
