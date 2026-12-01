from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('suppliers', '0002_documents_capabilities_compliance'),
    ]

    operations = [
        migrations.CreateModel(
            name='SystemAuditLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('timestamp', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('username_snapshot', models.CharField(blank=True, help_text='Preserved if user is deleted', max_length=150)),
                ('action', models.CharField(choices=[
                    ('CREATE', 'Create'), ('UPDATE', 'Update'), ('DELETE', 'Delete'),
                    ('IMPORT', 'Import'), ('EXPORT', 'Export'), ('LOGIN', 'Login'),
                    ('LOGOUT', 'Logout'), ('OVERRIDE', 'Override'), ('VIEW', 'View'),
                ], db_index=True, max_length=20)),
                ('app_label', models.CharField(blank=True, db_index=True, max_length=50)),
                ('model_name', models.CharField(blank=True, db_index=True, max_length=80)),
                ('object_id', models.CharField(blank=True, db_index=True, max_length=64)),
                ('object_repr', models.CharField(blank=True, max_length=255)),
                ('changes', models.JSONField(blank=True, default=dict, help_text='Changed fields only: {field: {old, new}}')),
                ('notes', models.TextField(blank=True)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('path', models.CharField(blank=True, max_length=255)),
                ('user', models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name='system_audit_logs', to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'verbose_name': 'System History',
                'verbose_name_plural': 'System History',
                'ordering': ['-timestamp'],
            },
        ),
        migrations.AddIndex(
            model_name='systemauditlog',
            index=models.Index(fields=['-timestamp', 'action'], name='suppliers_s_timesta_idx'),
        ),
        migrations.AddIndex(
            model_name='systemauditlog',
            index=models.Index(fields=['model_name', 'object_id'], name='suppliers_s_model_n_idx'),
        ),
    ]
