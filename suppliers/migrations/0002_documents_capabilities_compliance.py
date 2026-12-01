# Generated manually for SupplierDocument, CapabilityLine, SupplierCompliance
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('suppliers', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='CapabilityLine',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('line_text', models.CharField(help_text='e.g. P/N 123456 – Wheel Assembly – Approved for AMO', max_length=500)),
                ('sort_order', models.PositiveSmallIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('supplier', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='capabilities', to='suppliers.supplier')),
            ],
            options={
                'verbose_name': 'Capability Line',
                'verbose_name_plural': 'Capability Lines',
                'ordering': ['sort_order', 'id'],
            },
        ),
        migrations.CreateModel(
            name='SupplierCompliance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('has_easa_form1', models.BooleanField(default=False)),
                ('has_iso_9001', models.BooleanField(default=False)),
                ('has_gcaa', models.BooleanField(default=False)),
                ('has_scope_cert', models.BooleanField(default=False)),
                ('contact_complete', models.BooleanField(default=False)),
                ('expiry_set', models.BooleanField(default=False)),
                ('audit_type_set', models.BooleanField(default=False)),
                ('has_capability', models.BooleanField(default=False)),
                ('notes', models.TextField(blank=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('supplier', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='compliance', to='suppliers.supplier')),
            ],
            options={
                'verbose_name': 'Supplier Compliance',
                'verbose_name_plural': 'Supplier Compliance',
            },
        ),
        migrations.CreateModel(
            name='SupplierDocument',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('doc_type', models.CharField(choices=[('EASA_FORM1', 'EASA Form 1'), ('ISO_9001', 'ISO 9001'), ('GCAA_APPROVAL', 'GCAA Approval'), ('POA', 'POA Certificate'), ('AMO', 'AMO Certificate'), ('OTHER', 'Other')], default='OTHER', max_length=20)),
                ('file', models.FileField(upload_to='supplier_docs/%Y/%m/')),
                ('original_name', models.CharField(blank=True, max_length=255)),
                ('file_size', models.PositiveIntegerField(default=0, help_text='Bytes')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('supplier', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='documents', to='suppliers.supplier')),
                ('uploaded_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Supplier Document',
                'verbose_name_plural': 'Supplier Documents',
                'ordering': ['-uploaded_at'],
            },
        ),
    ]
