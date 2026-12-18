"""User and authentication session data."""
import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    """Account with a unique email address."""

    email = models.EmailField(unique=True)

    class Meta:
        """Configure account labels, ordering and uniqueness."""

        verbose_name = "user"
        verbose_name_plural = "users"
        ordering = ["username"]
        constraints = [
            models.UniqueConstraint(
                Lower("email"), name="unique_email_case_insensitive",
            ),
        ]

    def __str__(self):
        """Return the account username."""
        return self.get_username()


class AuthSession(models.Model):
    """Server-side session enabling immediate JWT revocation."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="auth_sessions",
    )
    expires_at = models.DateTimeField(db_index=True)
    revoked = models.BooleanField(default=False)

    class Meta:
        """Configure session labels and deterministic ordering."""

        verbose_name = "authentication session"
        verbose_name_plural = "authentication sessions"
        ordering = ["-expires_at", "pk"]

    def __str__(self):
        """Describe this authentication session."""
        return str(self.pk)
