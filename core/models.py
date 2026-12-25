from django.db import models
from django.contrib.auth.models import User


class ControlledProcedure(models.Model):
    """Stores controlled QMS procedure PDFs (e.g. UUDS-QP-05) in the DB so local PC & Vercel stay in sync."""

    code = models.CharField(max_length=40, unique=True, default='UUDS-QP-05')
    title = models.CharField(max_length=200, default='Vendor Evaluation, Approval & Surveillance')
    document_ref = models.CharField(max_length=80, blank=True, default='UD-TP-002')
    issue_no = models.CharField(max_length=20, blank=True, default='01')
    revision = models.CharField(max_length=40, blank=True, default='Rev 10')
    effective_date = models.DateField(null=True, blank=True)
    change_note = models.TextField(blank=True)

    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(default=0)
    content_type = models.CharField(max_length=100, default='application/pdf')
    file_data = models.BinaryField(null=True, blank=True, editable=False)

    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Controlled Procedure'
        verbose_name_plural = 'Controlled Procedures'

    def __str__(self):
        return f"{self.code} ({self.revision})" if self.revision else self.code

    @property
    def has_file(self):
        return bool(self.file_name and self.file_size > 0)

    @property
    def size_display(self):
        if self.file_size < 1024:
            return f"{self.file_size} B"
        if self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.0f} KB"
        return f"{self.file_size / (1024 * 1024):.1f} MB"
