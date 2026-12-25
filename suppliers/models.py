from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal


class Supplier(models.Model):
    """Approved Supplier List (ASL) - UUDS-QA-Doc-6"""

    LOCATION_CHOICES = [
        ('LOCAL', 'Local'),
        ('FOREIGN', 'Foreign'),
    ]

    SUPPLIER_TYPE_CHOICES = [
        ('SUPPLIER', 'Supplier'),
        ('CONTRACTED', 'Contracted Organisation'),
        ('SUBCONTRACTOR', 'Subcontractor'),
    ]

    SCOPE_CHOICES = [
        ('AMO', 'AMO'),
        ('POA', 'POA'),
        ('AMO_POA', 'AMO & POA'),
    ]

    STATUS_CHOICES = [
        ('ACTIVE', 'Active / Approved'),
        ('UNDER_REVIEW', 'Under Review'),
        ('ENHANCED', 'Enhanced Surveillance'),
        ('SUSPENDED', 'Suspended'),
        ('WITHDRAWN', 'Withdrawn'),
        ('INACTIVE', 'Inactive'),
    ]

    AUDIT_TYPE_CHOICES = [
        ('ONSITE', 'On-site Audit'),
        ('DESKTOP', 'Desktop Audit'),
        ('REF_NOTE', 'Ref Note / Pending'),
    ]

    # Identity
    asl_number = models.CharField('ASL Number', max_length=20, unique=True, help_text='e.g. L1, F2')
    name = models.CharField('Supplier Name', max_length=255)
    location = models.CharField(max_length=10, choices=LOCATION_CHOICES, default='LOCAL')
    supplier_type = models.CharField(max_length=20, choices=SUPPLIER_TYPE_CHOICES, default='SUPPLIER')
    service = models.CharField('Service / Product', max_length=255)
    scope = models.CharField(max_length=20, choices=SCOPE_CHOICES, default='AMO_POA')
    regulation = models.CharField(max_length=50, default='GCAA')

    # Contact
    address = models.TextField(blank=True)
    contact_person = models.CharField(max_length=150, blank=True)
    contact_number = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)

    # Approval
    date_added = models.DateField(null=True, blank=True)
    date_expiry = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')

    # Audit baseline
    default_audit_type = models.CharField(max_length=20, choices=AUDIT_TYPE_CHOICES, default='DESKTOP')
    audit_frequency_months = models.PositiveIntegerField(default=24, help_text='Months')
    next_audit_due = models.DateField(null=True, blank=True)

    SERVICE_IMPACT_CHOICES = [
        ('CRITICAL', 'Critical (Airworthiness / Safety / Conformity / Special Process)'),
        ('SIGNIFICANT', 'Significant (Production / Traceability / Delivery / Continuity)'),
        ('ROUTINE', 'Routine / Non-Critical (General Support / Readily Replaceable)'),
    ]

    # UUDS-QP-05 Rev 10 Section G: Service Impact x Qualified Supplier Count (1=Highest Risk, 5=Lowest Risk)
    service_impact = models.CharField(
        'Service Impact (QP-05 Sec. G)',
        max_length=20,
        choices=SERVICE_IMPACT_CHOICES,
        default='SIGNIFICANT',
    )
    qualified_supplier_count = models.PositiveSmallIntegerField(
        'Qualified Alternative Suppliers (incl. this supplier)',
        default=3,
        validators=[MinValueValidator(1)],
        help_text='Include this supplier plus other approved suppliers capable of the same scope.',
    )

    # Legacy criticality fields retained for historical DB compatibility
    criticality_product = models.PositiveSmallIntegerField(
        'Product / Service Criticality', default=3,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='1=Low, 3=Medium, 5=High'
    )
    criticality_regulatory = models.PositiveSmallIntegerField(
        'Regulatory / Approval Dependency', default=3,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    criticality_process = models.PositiveSmallIntegerField(
        'Process Complexity / Special Process', default=3,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    criticality_continuity = models.PositiveSmallIntegerField(
        'Supply Continuity / Dependency', default=3,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='suppliers_created')

    class Meta:
        ordering = ['asl_number']
        verbose_name = 'Supplier'
        verbose_name_plural = 'Approved Suppliers (ASL)'

    def __str__(self):
        return f"{self.asl_number} – {self.name}"

    @property
    def criticality_score(self):
        """
        UUDS-QP-05 Rev 10 Section G Criticality Matrix.
        1 = Very High Risk (highest criticality), 5 = Very Low Risk (lowest criticality).
        """
        cnt = max(1, int(self.qualified_supplier_count or 1))
        if cnt == 1:
            col = 0
        elif cnt == 2:
            col = 1
        elif cnt <= 4:
            col = 2
        else:
            col = 3
        matrix = {
            'CRITICAL': (1, 2, 3, 4),
            'SIGNIFICANT': (2, 3, 4, 5),
            'ROUTINE': (3, 4, 5, 5),
        }
        row = matrix.get(self.service_impact or 'SIGNIFICANT', matrix['SIGNIFICANT'])
        return row[col]

    @property
    def criticality_classification(self):
        labels = {
            1: 'Very High',
            2: 'High',
            3: 'Medium',
            4: 'Low',
            5: 'Very Low',
        }
        return labels.get(self.criticality_score, 'Medium')

    @property
    def criticality_level(self):
        """Risk level per UUDS-QP-05 Rev 10 Section G: 1-2 = HIGH, 3 = MEDIUM, 4-5 = LOW."""
        score = self.criticality_score
        if score <= 2:
            return 'HIGH'
        if score == 3:
            return 'MEDIUM'
        return 'LOW'

    @property
    def days_to_expiry(self):
        if not self.date_expiry:
            return None
        delta = self.date_expiry - timezone.now().date()
        return delta.days

    @property
    def is_expiring_soon(self):
        days = self.days_to_expiry
        return days is not None and 0 <= days <= 60

    @property
    def is_expired(self):
        days = self.days_to_expiry
        return days is not None and days < 0

    def latest_assessment(self):
        return self.assessments.order_by('-period_end').first()


class KPIWeight(models.Model):
    """Controlled KPI weights – only DQA can change (audit trailed)."""
    name = models.CharField(max_length=100, unique=True)
    weight_percent = models.DecimalField(max_digits=5, decimal_places=2)
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField(default=timezone.now)
    notes = models.TextField(blank=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-effective_from']

    def __str__(self):
        return f"{self.name} ({self.weight_percent}%)"


class Assessment(models.Model):
    """
    Supplier Performance Evaluation (Surveillance)
    Follows UUDS-QP-05 Rev 9 KPI model.
    """

    PERIOD_CHOICES = [
        ('Q1', 'Q1'),
        ('Q2', 'Q2'),
        ('Q3', 'Q3'),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='assessments')
    period = models.CharField(max_length=20, choices=PERIOD_CHOICES, default='Q1')
    year = models.PositiveIntegerField(default=2026)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)

    # KPI scores (1-5 or null = N/A)
    compliance_score = models.DecimalField(
        max_digits=3, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='1-5 or leave blank for N/A'
    )
    rejection_score = models.DecimalField(
        max_digits=3, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    delivery_score = models.DecimalField(
        max_digits=3, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='On-time Delivery Score'
    )
    response_score = models.DecimalField(
        max_digits=3, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    dependency_score = models.DecimalField(
        max_digits=3, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Supplier Dependency / Continuity Risk'
    )

    # Optional raw % for traceability
    compliance_pct = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    rejection_pct = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    delivery_pct = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    response_pct = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    # Calculated (UUDS-QP-05 Rev 10: Overall = Performance*0.80 + Criticality*0.20)
    performance_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, editable=False)
    criticality_snapshot = models.PositiveSmallIntegerField(null=True, blank=True, editable=False)
    overall_kpi = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, editable=False)
    performance_band = models.CharField(max_length=20, blank=True, editable=False)

    # Decision
    recommended_status = models.CharField(max_length=20, blank=True)
    recommended_audit_type = models.CharField(max_length=20, blank=True)
    recommended_frequency_months = models.PositiveIntegerField(null=True, blank=True)

    # Override control
    is_overridden = models.BooleanField(default=False)
    override_justification = models.TextField(blank=True)
    override_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assessment_overrides'
    )

    evaluator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assessments_done')
    evaluation_date = models.DateField(default=timezone.now)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-year', '-period_end', '-created_at']
        unique_together = [['supplier', 'period', 'year']]
        verbose_name = 'Supplier Assessment'
        verbose_name_plural = 'Supplier Assessments'

    def __str__(self):
        return f"{self.supplier.asl_number} – {self.period} {self.year} ({self.overall_kpi or 'N/A'})"

    def calculate_kpi(self):
        """
        UUDS-QP-05 Rev 10 Section J formula:
          Performance KPIs (80% total):
            - Compliance / Conformity: 28%
            - Rejection / Quality:     28%
            - On-time Delivery:        16%
            - Response Performance:     8%
          Supplier Criticality (20%):
            - Section G matrix score (1 = Highest Risk, 5 = Lowest Risk)
          Overall Supplier Evaluation Score =
            (Supplier Performance Score * 0.80) + (Supplier Criticality Score * 0.20)
        """
        perf_weights = {
            'compliance': Decimal('0.28'),
            'rejection': Decimal('0.28'),
            'delivery': Decimal('0.16'),
            'response': Decimal('0.08'),
        }
        crit_weight = Decimal('0.20')
        try:
            for kw in KPIWeight.objects.filter(is_active=True):
                lname = (kw.name or '').lower()
                w = Decimal(str(kw.weight_percent)) / Decimal('100')
                if 'compliance' in lname or 'conformity' in lname:
                    perf_weights['compliance'] = w
                elif 'rejection' in lname or 'quality' in lname:
                    perf_weights['rejection'] = w
                elif 'delivery' in lname:
                    perf_weights['delivery'] = w
                elif 'response' in lname:
                    perf_weights['response'] = w
                elif 'criticality' in lname:
                    crit_weight = w
        except Exception:
            pass

        scores = {
            'compliance': self.compliance_score,
            'rejection': self.rejection_score,
            'delivery': self.delivery_score,
            'response': self.response_score,
        }

        total_perf_weight = Decimal('0')
        weighted_perf_sum = Decimal('0')
        for key, weight in perf_weights.items():
            score = scores[key]
            if score is not None:
                weighted_perf_sum += Decimal(str(score)) * weight
                total_perf_weight += weight

        if total_perf_weight == 0:
            self.performance_score = None
            self.criticality_snapshot = self.supplier.criticality_score if self.supplier_id else None
            self.overall_kpi = None
            self.performance_band = 'NO_DATA'
            return None

        perf_score = (weighted_perf_sum / total_perf_weight).quantize(Decimal('0.01'))
        crit_score = Decimal(str(self.supplier.criticality_score if self.supplier_id else 3))

        self.performance_score = perf_score
        self.criticality_snapshot = int(crit_score)

        perf_share = Decimal('1.00') - crit_weight
        if perf_share < Decimal('0'):
            perf_share = Decimal('0.80')
            crit_weight = Decimal('0.20')

        overall = (perf_score * perf_share + crit_score * crit_weight).quantize(Decimal('0.01'))
        self.overall_kpi = overall

        if overall < Decimal('1.50'):
            self.performance_band = 'CRITICAL'
        elif overall < Decimal('3.00'):
            self.performance_band = 'UNSATISFACTORY'
        else:
            self.performance_band = 'SATISFACTORY'

        return overall

    def apply_decision_matrix(self):
        """Apply UUDS-QP-05 Rev 10 Section H & L decision matrix (incl. Criticality 1-2 override)."""
        kpi = self.overall_kpi
        if kpi is None:
            self.recommended_status = 'UNDER_REVIEW'
            self.recommended_audit_type = 'REF_NOTE'
            self.recommended_frequency_months = 3
            return

        crit = self.criticality_snapshot
        if crit is None and self.supplier_id:
            crit = self.supplier.criticality_score

        if kpi < Decimal('1.50'):
            self.recommended_status = 'SUSPENDED'
            self.recommended_audit_type = 'ONSITE' if self.supplier.location == 'LOCAL' else 'DESKTOP'
            self.recommended_frequency_months = 0
        elif kpi < Decimal('3.00') or (crit is not None and crit <= 2):
            # Per Rev 10 Sec. L: Criticality 1-2 MUST remain on Enhanced (<=6 mo) regardless of overall score
            self.recommended_status = 'ENHANCED'
            self.recommended_audit_type = 'ONSITE' if self.supplier.location == 'LOCAL' else 'DESKTOP'
            self.recommended_frequency_months = 6
        else:
            self.recommended_status = 'ACTIVE'
            self.recommended_audit_type = self.supplier.default_audit_type
            self.recommended_frequency_months = 24

    def save(self, *args, **kwargs):
        if not self.is_overridden:
            self.calculate_kpi()
            self.apply_decision_matrix()
        super().save(*args, **kwargs)


class AssessmentAuditLog(models.Model):
    """Immutable audit trail for assessments."""
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=50)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-timestamp']


class UserProfile(models.Model):
    """Extended user roles for QMS."""
    ROLE_CHOICES = [
        ('DQA', 'Director Quality Assurance'),
        ('AUDIT_MGR', 'Audit Manager'),
        ('QA_OFFICER', 'Quality Officer'),
        ('PROCUREMENT', 'Procurement'),
        ('STORES', 'Stores / Receiving'),
        ('VIEWER', 'Viewer'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='VIEWER')
    department = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    @property
    def is_dqa_or_audit(self):
        return self.role in ('DQA', 'AUDIT_MGR')

    @property
    def can_edit_assessments(self):
        return self.role in ('DQA', 'AUDIT_MGR', 'QA_OFFICER')

    @property
    def can_approve(self):
        return self.role in ('DQA', 'AUDIT_MGR')


class SupplierDocument(models.Model):
    """Approval certificates / compliance documents for a supplier."""

    DOC_TYPE_CHOICES = [
        ('ISO_CERT', 'ISO Certificates'),
        ('RELEASE_DOC', 'Release Documents'),
        ('REGULATORY', 'Regulatory Approvals'),
        ('OTHER', 'Others'),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='documents')
    doc_type = models.CharField(max_length=20, choices=DOC_TYPE_CHOICES, default='OTHER')
    expiry_date = models.DateField(null=True, blank=True)
    file = models.FileField(upload_to='supplier_docs/%Y/%m/')
    original_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(default=0, help_text='Bytes')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Supplier Document'
        verbose_name_plural = 'Supplier Documents'

    def __str__(self):
        return f"{self.get_doc_type_display()} – {self.original_name or self.file.name}"

    @property
    def size_display(self):
        if self.file_size < 1024:
            return f"{self.file_size} B"
        if self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.0f} KB"
        return f"{self.file_size / (1024 * 1024):.1f} MB"


class CapabilityLine(models.Model):
    """Free-text capability / approved part line for a supplier."""

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='capabilities')
    line_text = models.CharField(max_length=500, help_text='e.g. P/N 123456 – Wheel Assembly – Approved for AMO')
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', 'id']
        verbose_name = 'Capability Line'
        verbose_name_plural = 'Capability Lines'

    def __str__(self):
        return self.line_text[:80]


# Default compliance checklist items (keys used for scoring)
COMPLIANCE_CHECKLIST = [
    ('has_easa_form1', 'EASA Form 1 / Release certificate on file'),
    ('has_iso_9001', 'ISO 9001 quality system certificate'),
    ('has_gcaa', 'GCAA / authority approval certificate'),
    ('has_scope_cert', 'AMO / POA scope certificate'),
    ('contact_complete', 'Contact person & email recorded'),
    ('expiry_set', 'Approval expiry date set'),
    ('audit_type_set', 'Default audit type assigned'),
    ('has_capability', 'At least one capability line defined'),
]


class SupplierCompliance(models.Model):
    """
    Live compliance checklist status for a supplier.
    Score is computed from completed required items.
    """
    supplier = models.OneToOneField(Supplier, on_delete=models.CASCADE, related_name='compliance')
    has_easa_form1 = models.BooleanField(default=False)
    has_iso_9001 = models.BooleanField(default=False)
    has_gcaa = models.BooleanField(default=False)
    has_scope_cert = models.BooleanField(default=False)
    contact_complete = models.BooleanField(default=False)
    expiry_set = models.BooleanField(default=False)
    audit_type_set = models.BooleanField(default=False)
    has_capability = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Supplier Compliance'
        verbose_name_plural = 'Supplier Compliance'

    def __str__(self):
        return f"Compliance – {self.supplier.asl_number}"

    def refresh_from_supplier(self):
        """Auto-sync some flags from supplier data and related objects."""
        s = self.supplier
        self.contact_complete = bool(s.contact_person and s.email)
        self.expiry_set = bool(s.date_expiry)
        self.audit_type_set = bool(s.default_audit_type)
        self.has_capability = s.capabilities.exists()
        # Document-based flags
        docs = set(s.documents.values_list('doc_type', flat=True))
        self.has_easa_form1 = bool({'RELEASE_DOC', 'EASA_FORM1'} & docs)
        self.has_iso_9001 = bool({'ISO_CERT', 'ISO_9001'} & docs)
        self.has_gcaa = bool({'REGULATORY', 'GCAA_APPROVAL'} & docs)
        self.has_scope_cert = bool({'REGULATORY', 'POA', 'AMO'} & docs)
        self.save()

    @property
    def completed_count(self):
        flags = [
            self.has_easa_form1, self.has_iso_9001, self.has_gcaa,
            self.has_scope_cert, self.contact_complete, self.expiry_set,
            self.audit_type_set, self.has_capability,
        ]
        return sum(1 for f in flags if f)

    @property
    def total_count(self):
        return 8

    @property
    def score_percent(self):
        return int(round(100 * self.completed_count / self.total_count))

    @property
    def score_badge(self):
        p = self.score_percent
        if p >= 90:
            return 'Green'
        if p >= 70:
            return 'Amber'
        return 'Red'

    @property
    def items(self):
        """List of (key, label, completed) for template."""
        mapping = {
            'has_easa_form1': self.has_easa_form1,
            'has_iso_9001': self.has_iso_9001,
            'has_gcaa': self.has_gcaa,
            'has_scope_cert': self.has_scope_cert,
            'contact_complete': self.contact_complete,
            'expiry_set': self.expiry_set,
            'audit_type_set': self.audit_type_set,
            'has_capability': self.has_capability,
        }
        return [(k, label, mapping[k]) for k, label in COMPLIANCE_CHECKLIST]


class SystemAuditLog(models.Model):
    """
    Immutable system-wide activity history.
    Tracks create / update / delete / import / login / export / override.
    """
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('IMPORT', 'Import'),
        ('EXPORT', 'Export'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('OVERRIDE', 'Override'),
        ('VIEW', 'View'),
    ]

    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='system_audit_logs'
    )
    username_snapshot = models.CharField(max_length=150, blank=True, help_text='Preserved if user is deleted')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, db_index=True)
    app_label = models.CharField(max_length=50, blank=True, db_index=True)
    model_name = models.CharField(max_length=80, blank=True, db_index=True)
    object_id = models.CharField(max_length=64, blank=True, db_index=True)
    object_repr = models.CharField(max_length=255, blank=True)
    changes = models.JSONField(default=dict, blank=True, help_text='Changed fields only: {field: {old, new}}')
    notes = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    path = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'System History'
        verbose_name_plural = 'System History'
        indexes = [
            models.Index(fields=['-timestamp', 'action']),
            models.Index(fields=['model_name', 'object_id']),
        ]

    def __str__(self):
        who = self.username_snapshot or (self.user.username if self.user else 'system')
        return f"{self.timestamp:%Y-%m-%d %H:%M} · {who} · {self.action} · {self.object_repr or self.model_name}"

    @property
    def changes_summary(self):
        if not self.changes:
            return self.notes or '—'
        parts = []
        for field, vals in self.changes.items():
            if isinstance(vals, dict):
                old = vals.get('old', '')
                new = vals.get('new', '')
                parts.append(f"{field}: {old} → {new}")
            else:
                parts.append(f"{field}: {vals}")
        return '; '.join(parts[:8]) + ('…' if len(parts) > 8 else '')


class EmailTemplate(models.Model):
    """QMS email templates stored in database (not browser localStorage)."""
    title = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    subject = models.CharField(max_length=255)
    body = models.TextField()
    email_to = models.CharField(max_length=255, blank=True, help_text='Default To addresses (comma-separated)')
    email_cc = models.CharField(max_length=255, blank=True, help_text='Default CC addresses (comma-separated)')
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        'auth.User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='email_templates_created'
    )

    class Meta:
        ordering = ['sort_order', 'title']
        verbose_name = 'Email Template'
        verbose_name_plural = 'Email Templates'

    def __str__(self):
        return self.title


class SupplierAudit(models.Model):
    """Completed supplier audit results (UUDS-QP-05 / GCAA)."""

    RESULT_CHOICES = [
        ('SATISFACTORY', 'Satisfactory'),
        ('CONDITIONAL', 'Conditional / Findings Open'),
        ('UNSATISFACTORY', 'Unsatisfactory'),
    ]

    AUDIT_TYPE_CHOICES = [
        ('ONSITE', 'On-site Audit'),
        ('DESKTOP', 'Desktop Audit'),
        ('FOLLOW_UP', 'Follow-up Audit'),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='audit_records')
    audit_date = models.DateField(default=timezone.now)
    audit_type = models.CharField(max_length=20, choices=AUDIT_TYPE_CHOICES, default='DESKTOP')
    lead_auditor = models.CharField(max_length=150, blank=True)
    scope = models.CharField(max_length=255, blank=True)
    result = models.CharField(max_length=20, choices=RESULT_CHOICES, default='SATISFACTORY')
    findings_major = models.PositiveSmallIntegerField('Major Findings', default=0)
    findings_minor = models.PositiveSmallIntegerField('Minor Findings', default=0)
    observations = models.PositiveSmallIntegerField('Observations', default=0)
    summary = models.TextField(blank=True)
    report_file = models.FileField(upload_to='audit_reports/%Y/%m/', blank=True, null=True)
    next_audit_due = models.DateField(null=True, blank=True)
    recorded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audits_recorded'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-audit_date', '-created_at']
        verbose_name = 'Supplier Audit Result'
        verbose_name_plural = 'Supplier Audit Results'

    def __str__(self):
        return f"{self.supplier.asl_number} – {self.audit_date} ({self.get_result_display()})"

    @property
    def total_findings(self):
        return self.findings_major + self.findings_minor + self.observations


class NCR(models.Model):
    """Non-Conformance Report (NCR) & CAPA tracking."""

    SOURCE_CHOICES = [
        ('SUPPLIER_AUDIT', 'Supplier Audit'),
        ('INCOMING', 'Incoming Inspection'),
        ('KPI', 'KPI Performance'),
        ('INTERNAL', 'Internal Audit'),
        ('CUSTOMER', 'Customer Feedback'),
    ]

    SEVERITY_CHOICES = [
        ('LEVEL_1', 'Level-1'),
        ('LEVEL_2', 'Level-2'),
        ('LEVEL_3', 'Level-3'),
    ]

    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('ROOT_CAUSE', 'Root Cause / CAPA'),
        ('PENDING_VERIFICATION', 'Pending QA Verification'),
        ('CLOSED', 'Closed'),
    ]

    ncr_number = models.CharField('NCR Number', max_length=30, unique=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name='ncrs')
    audit = models.ForeignKey(
        SupplierAudit, on_delete=models.SET_NULL, null=True, blank=True, related_name='ncrs'
    )
    audit_number = models.CharField('Audit Number', max_length=60, blank=True)
    raised_date = models.DateField(default=timezone.now)
    target_date = models.DateField(null=True, blank=True)
    closed_date = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='SUPPLIER_AUDIT')
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='LEVEL_2')
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default='OPEN')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    root_cause = models.TextField('Root Cause (5-Why)', blank=True)
    corrective_action = models.TextField(blank=True)
    preventive_action = models.TextField(blank=True)
    verification_notes = models.TextField('QA Verification Notes', blank=True)
    evidence_file = models.FileField(upload_to='ncr_evidence/%Y/%m/', blank=True, null=True)
    raised_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ncrs_raised'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-raised_date', '-created_at']
        verbose_name = 'NCR / CAPA'
        verbose_name_plural = 'NCR / CAPA Reports'

    def __str__(self):
        return f"{self.ncr_number} – {self.supplier.asl_number} ({self.get_status_display()})"

    @property
    def is_overdue(self):
        return bool(
            self.status != 'CLOSED'
            and self.target_date
            and self.target_date < timezone.now().date()
        )
