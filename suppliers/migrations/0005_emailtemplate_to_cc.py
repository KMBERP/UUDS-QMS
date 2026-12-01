from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('suppliers', '0004_emailtemplate'),
    ]

    operations = [
        migrations.AddField(
            model_name='emailtemplate',
            name='email_to',
            field=models.CharField(blank=True, help_text='Default To addresses (comma-separated)', max_length=255),
        ),
        migrations.AddField(
            model_name='emailtemplate',
            name='email_cc',
            field=models.CharField(blank=True, help_text='Default CC addresses (comma-separated)', max_length=255),
        ),
    ]
