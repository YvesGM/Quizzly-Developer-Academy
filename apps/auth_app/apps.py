"""Authentication application configuration."""
from django.apps import AppConfig


class AuthAppConfig(AppConfig):
    """Configure the authentication application."""

    name = "apps.auth_app"
    verbose_name = "Accounts"
