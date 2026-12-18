"""Add explicit display labels and default ordering without schema changes."""
from django.db import migrations


class Migration(migrations.Migration):
    """Set metadata for accounts and sessions."""

    dependencies = [("auth_app", "0001_initial")]
    operations = [
        migrations.AlterModelOptions(
            name="user",
            options={
                "verbose_name": "user",
                "verbose_name_plural": "users",
                "ordering": ["username"],
            },
        ),
        migrations.AlterModelOptions(
            name="authsession",
            options={
                "verbose_name": "authentication session",
                "verbose_name_plural": "authentication sessions",
                "ordering": ["-expires_at", "pk"],
            },
        ),
    ]
