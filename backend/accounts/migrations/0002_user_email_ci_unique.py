from django.db import migrations, models
from django.db.models.functions import Lower


def refuse_duplicate_emails(apps, schema_editor):
    """Fail with a readable message instead of a bare IntegrityError."""
    User = apps.get_model("accounts", "User")
    duplicates = (
        User.objects.exclude(email="")
        .annotate(email_lower=Lower("email"))
        .values("email_lower")
        .annotate(n=models.Count("pk"))
        .filter(n__gt=1)
        .order_by("email_lower")
    )
    found = [f"{d['email_lower']} ({d['n']} accounts)" for d in duplicates]
    if found:
        raise RuntimeError(
            "Cannot add the case-insensitive unique constraint on accounts_user.email: "
            "these emails are used by more than one account: "
            + ", ".join(found)
            + ". Merge, change or delete the duplicates, then run migrate again."
        )


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(refuse_duplicate_emails, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                Lower("email"),
                condition=models.Q(("email", ""), _negated=True),
                name="accounts_user_email_ci_unique",
            ),
        ),
    ]
