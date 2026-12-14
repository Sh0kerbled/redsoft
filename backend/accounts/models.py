from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Q
from django.db.models.functions import Lower


class User(AbstractUser):
    first_name = models.CharField(max_length=50)

    class Meta(AbstractUser.Meta):
        constraints = [
            # Login is by email, so it must identify exactly one account,
            # whatever the letter case. Blank emails (legacy rows) are exempt.
            models.UniqueConstraint(
                Lower("email"),
                condition=~Q(email=""),
                name="accounts_user_email_ci_unique",
            ),
        ]
