from django.contrib import admin
from django.db.models import Case, When, IntegerField, Value
from django.db.models.functions import Substr, Length, Cast
from .models import EmailTemplate  # noqa
from .models import (
    Supplier, Assessment, KPIWeight, AssessmentAuditLog, UserProfile,
    SupplierDocument, CapabilityLine, SupplierCompliance, SystemAuditLog,
    SupplierAudit, NCR,
)


class SupplierDocumentInline(admin.TabularInline):
    model = SupplierDocument
    extra = 0
    readonly_fields = ('uploaded_at', 'file_size')


class CapabilityLineInline(admin.TabularInline):
    model = CapabilityLine
    extra = 1


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = (
        'asl_number', 'name', 'location', 'scope', 'status',
        'date_expiry', 'criticality_level',
    )
    list_filter = ('location', 'status', 'scope', 'supplier_type')
    search_fields = ('asl_number', 'name', 'service')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('asl_number',)
    list_per_page = 50
    inlines = [SupplierDocumentInline, CapabilityLineInline]

    def get_queryset(self, request):
        """
        Natural-ish ASL sequence: L1, L2, … L10 (not L1, L10, L2).
        Sort by prefix letter, then numeric part of code.
        """
        from django.db.models.functions import Substr, Cast, Length
        from django.db.models import IntegerField, CharField, Value
        qs = super().get_queryset(request)
        return qs.annotate(
            asl_prefix=Substr('asl_number', 1, 1),
            asl_num=Cast(Substr('asl_number', 2), IntegerField()),
        ).order_by('asl_prefix', 'asl_num', 'asl_number')


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = (
        'supplier', 'period', 'year', 'overall_kpi',
        'performance_band', 'evaluation_date',
    )
    list_filter = ('year', 'period', 'performance_band')
    search_fields = ('supplier__asl_number', 'supplier__name')
    readonly_fields = (
        'overall_kpi', 'performance_band', 'recommended_status',
        'recommended_audit_type', 'recommended_frequency_months',
    )
    ordering = ('-year', 'period', 'supplier__asl_number')
    list_select_related = ('supplier',)
    list_per_page = 50

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == 'period':
            kwargs['choices'] = [
                ('Q1', 'Q1'),
                ('Q2', 'Q2'),
                ('Q3', 'Q3'),
            ]
        return super().formfield_for_choice_field(db_field, request, **kwargs)


@admin.register(SupplierDocument)
class SupplierDocumentAdmin(admin.ModelAdmin):
    list_display = ('supplier', 'doc_type', 'original_name', 'file_size', 'uploaded_at')
    list_filter = ('doc_type',)
    ordering = ('supplier__asl_number',)


@admin.register(CapabilityLine)
class CapabilityLineAdmin(admin.ModelAdmin):
    list_display = ('supplier', 'line_text', 'sort_order')
    ordering = ('supplier__asl_number', 'sort_order')


@admin.register(SupplierCompliance)
class SupplierComplianceAdmin(admin.ModelAdmin):
    list_display = ('supplier', 'score_percent_display', 'updated_at')
    ordering = ('supplier__asl_number',)

    def score_percent_display(self, obj):
        return f"{obj.score_percent}%"
    score_percent_display.short_description = 'Score'


@admin.register(AssessmentAuditLog)
class AssessmentAuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'assessment', 'action', 'performed_by', 'notes_short')
    list_filter = ('action',)
    search_fields = (
        'assessment__supplier__asl_number',
        'assessment__supplier__name',
        'notes', 'old_value', 'new_value',
    )
    readonly_fields = (
        'assessment', 'action', 'old_value', 'new_value',
        'performed_by', 'timestamp', 'notes',
    )
    ordering = ('-timestamp',)
    list_select_related = ('assessment', 'assessment__supplier', 'performed_by')
    list_per_page = 50

    def notes_short(self, obj):
        return (obj.notes or '')[:60]
    notes_short.short_description = 'Notes'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


admin.site.register(KPIWeight)
admin.site.register(UserProfile)


@admin.register(SystemAuditLog)
class SystemAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        'timestamp', 'username_snapshot', 'action',
        'model_name', 'object_repr', 'ip_address',
    )
    list_filter = ('action', 'model_name', 'app_label')
    search_fields = ('object_repr', 'username_snapshot', 'notes', 'object_id')
    readonly_fields = [f.name for f in SystemAuditLog._meta.fields]
    ordering = ('-timestamp',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


try:
    from .models import EmailTemplate
    @admin.register(EmailTemplate)
    class EmailTemplateAdmin(admin.ModelAdmin):
        list_display = ('title', 'subject', 'is_active', 'sort_order', 'updated_at')
        list_filter = ('is_active',)
        search_fields = ('title', 'subject', 'body')
        ordering = ('sort_order', 'title')
except Exception:
    pass


@admin.register(SupplierAudit)
class SupplierAuditAdmin(admin.ModelAdmin):
    list_display = ('supplier', 'audit_date', 'audit_type', 'result', 'findings_major', 'findings_minor', 'observations', 'lead_auditor')
    list_filter = ('result', 'audit_type', 'audit_date')
    search_fields = ('supplier__asl_number', 'supplier__name', 'lead_auditor', 'scope')
    ordering = ('-audit_date',)


@admin.register(NCR)
class NCRAdmin(admin.ModelAdmin):
    list_display = ('ncr_number', 'supplier', 'source', 'severity', 'status', 'raised_date', 'target_date')
    list_filter = ('status', 'severity', 'source')
    search_fields = ('ncr_number', 'supplier__asl_number', 'supplier__name', 'title')
    ordering = ('-raised_date',)
