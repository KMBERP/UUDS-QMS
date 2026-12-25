from django import forms
from django.utils import timezone
from .models import Supplier, Assessment, SupplierDocument, CapabilityLine


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = [
            'asl_number', 'name', 'location', 'service', 'scope', 'address',
            'date_added', 'date_expiry', 'status',
            'default_audit_type', 'service_impact', 'qualified_supplier_count',
            'contact_person', 'contact_number', 'email', 'notes',
        ]
        widgets = {
            'date_added': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'date_expiry': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'asl_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. L21 or F34'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'service': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'location': forms.Select(attrs={'class': 'form-select'}),
            'scope': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'default_audit_type': forms.Select(attrs={'class': 'form-select'}),
            'service_impact': forms.Select(attrs={'class': 'form-select', 'id': 'id_service_impact'}),
            'qualified_supplier_count': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_qualified_supplier_count', 'min': 1, 'max': 99}),
        }


def current_quarter_and_dates():
    """3 quarters × 4 months: Q1 Jan–Apr, Q2 May–Aug, Q3 Sep–Dec."""
    today = timezone.now().date()
    y = today.year
    m = today.month
    if m <= 4:
        return 'Q1', y, timezone.datetime(y, 1, 1).date(), timezone.datetime(y, 4, 30).date()
    if m <= 8:
        return 'Q2', y, timezone.datetime(y, 5, 1).date(), timezone.datetime(y, 8, 31).date()
    return 'Q3', y, timezone.datetime(y, 9, 1).date(), timezone.datetime(y, 12, 31).date()


QUARTER_DATES = {
    'Q1': (1, 1, 4, 30),
    'Q2': (5, 1, 8, 31),
    'Q3': (9, 1, 12, 31),
}


class AssessmentForm(forms.ModelForm):
    location_filter = forms.ChoiceField(
        choices=[('', 'All Locations'), ('LOCAL', 'Local'), ('FOREIGN', 'Foreign')],
        required=False,
        label='Filter suppliers',
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'id_location_filter'}),
    )

    class Meta:
        model = Assessment
        fields = [
            'supplier', 'period', 'year', 'period_start', 'period_end',
            'compliance_score', 'rejection_score', 'delivery_score',
            'response_score', 'dependency_score', 'notes',
        ]
        widgets = {
            'period_start': forms.DateInput(attrs={'type': 'date', 'class': 'form-control', 'id': 'id_period_start'}),
            'period_end': forms.DateInput(attrs={'type': 'date', 'class': 'form-control', 'id': 'id_period_end'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'period': forms.Select(attrs={'class': 'form-select', 'id': 'id_period'}),
            'year': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_year'}),
            'supplier': forms.Select(attrs={'class': 'form-select', 'id': 'id_supplier'}),
            'compliance_score': forms.HiddenInput(),
            'rejection_score': forms.HiddenInput(),
            'delivery_score': forms.HiddenInput(),
            'response_score': forms.HiddenInput(),
            'dependency_score': forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['period'].choices = [
            ('Q1', 'Q1'), ('Q2', 'Q2'), ('Q3', 'Q3'),
        ]
        self.fields['supplier'].queryset = Supplier.objects.all().order_by('asl_number')
        self.fields['supplier'].label_from_instance = lambda obj: f"{obj.asl_number} – {obj.name}"

        if not self.instance.pk:
            period, year, start, end = current_quarter_and_dates()
            self.fields['period'].initial = period
            self.fields['year'].initial = year
            self.fields['period_start'].initial = start
            self.fields['period_end'].initial = end


class SupplierDocumentForm(forms.ModelForm):
    class Meta:
        model = SupplierDocument
        fields = ['doc_type', 'file']
        widgets = {
            'doc_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'file': forms.ClearableFileInput(attrs={'class': 'form-control form-control-sm', 'accept': '.pdf,.png,.jpg,.jpeg'}),
        }


class CapabilityLineForm(forms.ModelForm):
    class Meta:
        model = CapabilityLine
        fields = ['line_text']
        widgets = {
            'line_text': forms.TextInput(attrs={
                'class': 'form-control form-control-sm',
                'placeholder': 'e.g. P/N 123456 – Wheel Assembly – Approved for AMO',
            }),
        }
