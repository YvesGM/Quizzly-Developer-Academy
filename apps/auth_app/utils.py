"""HTTP-only cookie helpers."""
from django.conf import settings
from django.utils import timezone

from .services import token_expiration

COOKIE_PATH = "/api/"


def set_token_cookie(response, name, token):
    """Set a JWT cookie for the lifetime of the token."""
    remaining = token_expiration(token) - timezone.now()
    max_age = max(0, int(remaining.total_seconds()))
    response.set_cookie(
        name, str(token), max_age=max_age, httponly=True,
        secure=settings.COOKIE_SECURE, samesite="Lax", path=COOKIE_PATH,
    )


def clear_token_cookies(response):
    """Remove both authentication cookies at their original path."""
    for name in ("access_token", "refresh_token"):
        response.delete_cookie(name, path=COOKIE_PATH, samesite="Lax")
