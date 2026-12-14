from django.db import migrations, models
from django.db.models import OuterRef, Subquery


def backfill_actor_username(apps, schema_editor):
    """Existing entries get the username of their (still existing) actor."""
    AuditLog = apps.get_model("adminpanel", "AuditLog")
    User = apps.get_model("accounts", "User")
    AuditLog.objects.filter(actor__isnull=False).update(
        actor_username=Subquery(User.objects.filter(pk=OuterRef("actor_id")).values("username")[:1])
    )


class Migration(migrations.Migration):

    dependencies = [
        ('adminpanel', '0001_initial'),
        ('accounts', '0002_user_email_ci_unique'),
    ]

    operations = [
        migrations.AddField(
            model_name='auditlog',
            name='actor_username',
            field=models.CharField(blank=True, max_length=150),
        ),
        migrations.RunPython(backfill_actor_username, migrations.RunPython.noop),
    ]
