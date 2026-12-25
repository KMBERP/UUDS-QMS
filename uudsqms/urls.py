from pathlib import Path
from django.contrib import admin
from django.urls import path, re_path
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve
from core.views import dashboard, system_settings, procedure_viewer, procedure_file
from suppliers import views as supplier_views

ADMIN_STATIC_ROOT = Path(admin.__file__).resolve().parent / 'static' / 'admin'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard, name='dashboard'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    re_path(r'^favicon\.ico$', serve, {'document_root': settings.BASE_DIR / 'static', 'path': 'favicon.ico'}),
    re_path(r'^manifest\.json$', serve, {'document_root': settings.BASE_DIR / 'static', 'path': 'manifest.json'}),
    re_path(r'^static/admin/(?P<path>.*)$', serve, {'document_root': ADMIN_STATIC_ROOT}),
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.BASE_DIR / 'static'}),

    path('suppliers/', supplier_views.supplier_list, name='supplier_list'),
    path('suppliers/export/', supplier_views.export_asl, name='export_asl'),
    path('suppliers/add/', supplier_views.supplier_create, name='supplier_create'),
    path('suppliers/<int:pk>/', supplier_views.supplier_detail, name='supplier_detail'),
    path('suppliers/<int:pk>/edit/', supplier_views.supplier_edit, name='supplier_edit'),
    path('suppliers/<int:pk>/scorecard/', supplier_views.supplier_scorecard, name='supplier_scorecard'),

    path('assessments/', supplier_views.assessment_list, name='assessment_list'),
    path('assessments/add/', supplier_views.assessment_create, name='assessment_create'),
    path('assessments/<int:pk>/', supplier_views.assessment_detail, name='assessment_detail'),

    path('notifications/', supplier_views.notifications, name='notifications'),
    path('import-surveillance/', supplier_views.import_surveillance, name='import_surveillance'),
    path('import-asl/', supplier_views.import_asl, name='import_asl'),
    path('kpi-collection-form/', supplier_views.generate_kpi_form, name='generate_kpi_form'),
    path('bulk-import-kpi/', supplier_views.bulk_import_kpi, name='bulk_import_kpi'),
    path('audits/', supplier_views.audit_management, name='audit_management'),
    path('ncr/', supplier_views.ncr_list, name='ncr_list'),
    path('api/supplier-history/<int:pk>/', supplier_views.supplier_history_api, name='supplier_history_api'),
    path('history/', supplier_views.system_history, name='system_history'),
    path('settings/', system_settings, name='system_settings'),
    path('procedure/qp-05/', procedure_viewer, name='procedure_viewer'),
    path('procedure/qp-05/file/', procedure_file, name='procedure_file'),
    path('api/email-templates/', supplier_views.email_template_save, name='email_template_save'),
    path('api/email-templates/<int:pk>/delete/', supplier_views.email_template_delete, name='email_template_delete'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0] if settings.STATICFILES_DIRS else None)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = 'UUDS QMS Portal Administration'
admin.site.site_title = 'UUDS QMS'
admin.site.index_title = 'Quality Management System'
