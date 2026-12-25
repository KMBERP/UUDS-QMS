from django.conf import settings


def global_context(request):
    role = ''
    can_view_history = False
    qp05_doc = None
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
        try:
            from .models import ControlledProcedure
            qp05_doc = (
                ControlledProcedure.objects.only(
                    'id', 'code', 'title', 'document_ref', 'issue_no',
                    'revision', 'effective_date', 'file_name', 'file_size', 'uploaded_at',
                )
                .filter(code='UUDS-QP-05')
                .first()
            )
        except Exception:
            qp05_doc = None
    return {
        'COMPANY_NAME': getattr(settings, 'QMS_COMPANY_NAME', 'UUDS Aero DWC LLC'),
        'PORTAL_NAME': getattr(settings, 'QMS_PORTAL_NAME', 'UUDS QMS Portal'),
        'PROCEDURE': f"UUDS-QP-05 {qp05_doc.revision}" if qp05_doc and qp05_doc.revision else getattr(settings, 'QMS_PROCEDURE', 'UUDS-QP-05 Rev 10'),
        'qp05_doc': qp05_doc,
        'user_role': role,
        'can_view_history': can_view_history,
    }
