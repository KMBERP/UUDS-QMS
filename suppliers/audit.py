"""
System-wide activity history helpers.
- log_event(): explicit logging from views
- model signals: automatic CREATE/UPDATE/DELETE with changed fields only
- request middleware context for user + IP + path
"""
from __future__ import annotations

import logging
import threading
from decimal import Decimal
from datetime import date, datetime
from django.db import models
from django.forms.models import model_to_dict
from django.utils import timezone

logger = logging.getLogger(__name__)
_thread = threading.local()

# Models we track automatically via signals
TRACKED_MODELS = {
    'Supplier',
    'Assessment',
    'SupplierDocument',
    'CapabilityLine',
    'SupplierCompliance',
    'KPIWeight',
    'UserProfile',
    'SupplierAudit',
    'NCR',
}

# Fields never stored in change diffs
SKIP_FIELDS = {
    'id', 'pk', 'created_at', 'updated_at', 'password',
}


def set_request_context(request):
    """Call from middleware so signals know current user/IP/path."""
    if request is None:
        clear_request_context()
        return
    user = getattr(request, 'user', None)
    _thread.user = user if (user is not None and getattr(user, 'is_authenticated', False)) else None
    _thread.ip = _client_ip(request)
    _thread.path = getattr(request, 'path', '')[:255]


def clear_request_context():
    for attr in ('user', 'ip', 'path'):
        if hasattr(_thread, attr):
            delattr(_thread, attr)


def _client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()[:45]
    return (request.META.get('REMOTE_ADDR') or '')[:45] or None


def _ctx():
    return {
        'user': getattr(_thread, 'user', None),
        'ip': getattr(_thread, 'ip', None),
        'path': getattr(_thread, 'path', '') or '',
    }


def _serialize(value):
    if value is None:
        return None
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, models.Model):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [_serialize(v) for v in value]
    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items()}
    try:
        if hasattr(value, 'pk'):
            return value.pk
    except Exception:
        pass
    return value


def snapshot_instance(instance, fields=None):
    data = {}
    opts = instance._meta
    for f in opts.fields:
        name = f.name
        if name in SKIP_FIELDS:
            continue
        if fields is not None and name not in fields:
            continue
        try:
            raw = getattr(instance, name)
            if f.is_relation and raw is not None:
                data[name] = _serialize(raw)
            else:
                data[name] = _serialize(raw)
        except Exception:
            continue
    return data


def diff_instances(old_data: dict, new_data: dict) -> dict:
    """Return only changed fields as {field: {old, new}}."""
    changes = {}
    keys = set(old_data) | set(new_data)
    for key in keys:
        if key in SKIP_FIELDS:
            continue
        o = old_data.get(key)
        n = new_data.get(key)
        if o != n:
            changes[key] = {'old': o, 'new': n}
    return changes


def log_event(
    action: str,
    *,
    instance=None,
    model_name: str = '',
    app_label: str = '',
    object_id: str = '',
    object_repr: str = '',
    changes: dict | None = None,
    notes: str = '',
    user=None,
    request=None,
):
    """Write one immutable history row."""
    from .models import SystemAuditLog

    ctx = _ctx()
    if request is not None:
        u = getattr(request, 'user', None)
        if u is not None and getattr(u, 'is_authenticated', False):
            user = u
        ip = _client_ip(request)
        path = getattr(request, 'path', '')[:255]
    else:
        ip = ctx['ip']
        path = ctx['path']
        if user is None:
            user = ctx['user']

    if instance is not None:
        app_label = app_label or instance._meta.app_label
        model_name = model_name or instance._meta.model_name
        object_id = object_id or str(getattr(instance, 'pk', '') or '')
        if not object_repr:
            try:
                object_repr = str(instance)[:255]
            except Exception:
                object_repr = f"{model_name}:{object_id}"

    username = ''
    if user is not None:
        username = getattr(user, 'username', '') or ''

    # Avoid recursive logging when saving SystemAuditLog itself
    if model_name in ('systemauditlog', 'SystemAuditLog'):
        return None

    return SystemAuditLog.objects.create(
        user=user if getattr(user, 'pk', None) else None,
        username_snapshot=username,
        action=action,
        app_label=app_label or 'suppliers',
        model_name=model_name,
        object_id=str(object_id or ''),
        object_repr=(object_repr or '')[:255],
        changes=changes or {},
        notes=notes or '',
        ip_address=ip,
        path=path or '',
    )


def can_view_history(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    if profile is None:
        return False
    return profile.role in ('DQA', 'AUDIT_MGR')


# ---------- signal handlers ----------

def _pre_save_snapshot(sender, instance, **kwargs):
    if sender.__name__ not in TRACKED_MODELS:
        return
    if instance.pk:
        try:
            old = sender.objects.filter(pk=instance.pk).first()
            if old:
                instance._audit_old = snapshot_instance(old)
        except Exception:
            instance._audit_old = None
    else:
        instance._audit_old = None


def _write_assessment_audit_log(instance, action, changes, user=None):
    """Keep legacy AssessmentAuditLog in sync for admin visibility."""
    try:
        from .models import AssessmentAuditLog
        ctx = _ctx()
        user = user or ctx.get('user')
        # Compact text for old/new columns
        if changes:
            old_bits, new_bits = [], []
            for field, vals in changes.items():
                if isinstance(vals, dict):
                    old_bits.append(f"{field}={vals.get('old')}")
                    new_bits.append(f"{field}={vals.get('new')}")
            old_value = '; '.join(old_bits)[:2000]
            new_value = '; '.join(new_bits)[:2000]
        else:
            old_value, new_value = '', ''
        AssessmentAuditLog.objects.create(
            assessment=instance,
            action=action,
            old_value=old_value,
            new_value=new_value,
            performed_by=user if getattr(user, 'pk', None) else None,
            notes=f'{action} via portal',
        )
    except Exception:
        pass


def _post_save_log(sender, instance, created, **kwargs):
    if sender.__name__ not in TRACKED_MODELS:
        return
    if kwargs.get('raw'):
        return
    try:
        new_data = snapshot_instance(instance)
        if created:
            changes = {k: {'old': None, 'new': v} for k, v in new_data.items()}
            log_event('CREATE', instance=instance, changes=changes)
            if sender.__name__ == 'Assessment':
                _write_assessment_audit_log(instance, 'CREATE', changes)
        else:
            old_data = getattr(instance, '_audit_old', None) or {}
            changes = diff_instances(old_data, new_data)
            if changes:
                log_event('UPDATE', instance=instance, changes=changes)
                if sender.__name__ == 'Assessment':
                    _write_assessment_audit_log(instance, 'UPDATE', changes)
    except Exception:
        # Never break business saves because of audit, but record the failure
        logger.exception("Audit logging failed in _post_save_log for %s", sender.__name__)


def _post_delete_log(sender, instance, **kwargs):
    if sender.__name__ not in TRACKED_MODELS:
        return
    try:
        snap = snapshot_instance(instance)
        log_event(
            'DELETE',
            instance=instance,
            changes={k: {'old': v, 'new': None} for k, v in snap.items()},
            object_id=str(getattr(instance, 'pk', '') or ''),
            object_repr=str(instance)[:255],
        )
    except Exception:
        pass


def connect_signals():
    from django.db.models.signals import pre_save, post_save, post_delete
    from django.contrib.auth.signals import user_logged_in, user_logged_out
    from . import models as m

    for name in TRACKED_MODELS:
        model = getattr(m, name, None)
        if model is None:
            continue
        pre_save.connect(_pre_save_snapshot, sender=model, dispatch_uid=f'audit_pre_{name}')
        post_save.connect(_post_save_log, sender=model, dispatch_uid=f'audit_post_{name}')
        post_delete.connect(_post_delete_log, sender=model, dispatch_uid=f'audit_del_{name}')

    def on_login(sender, request, user, **kwargs):
        set_request_context(request)
        log_event(
            'LOGIN',
            model_name='User',
            app_label='auth',
            object_id=str(user.pk),
            object_repr=user.username,
            user=user,
            request=request,
            notes='User signed in',
        )

    def on_logout(sender, request, user, **kwargs):
        set_request_context(request)
        if user and user.is_authenticated:
            log_event(
                'LOGOUT',
                model_name='User',
                app_label='auth',
                object_id=str(user.pk),
                object_repr=user.username,
                user=user,
                request=request,
                notes='User signed out',
            )

    user_logged_in.connect(on_login, dispatch_uid='audit_login')
    user_logged_out.connect(on_logout, dispatch_uid='audit_logout')
