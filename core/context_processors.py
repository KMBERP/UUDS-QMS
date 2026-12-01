from django.conf import settings


def global_context(request):
    role = ''
    can_view_history = False
    user = getattr(request, 'user', None)
    if user is not None and getattr(user, 'is_authenticated', False):
        if user.is_superuser:
            can_view_history = True
        try:
            profile = user.profile
            role = profile.role or ''
            if role in ('DQA', 'AUDIT_MGR'):
                can_view_history = True
        except Exception:
            role = ''
    return {
        'COMPANY_NAME': getattr(settings, 'QMS_COMPANY_NAME', 'UUDS Aero DWC LLC'),
        'PORTAL_NAME': getattr(settings, 'QMS_PORTAL_NAME', 'UUDS QMS Portal'),
        'PROCEDURE': getattr(settings, 'QMS_PROCEDURE', 'UUDS-QP-05 Rev 9'),
        'user_role': role,
        'can_view_history': can_view_history,
    }
