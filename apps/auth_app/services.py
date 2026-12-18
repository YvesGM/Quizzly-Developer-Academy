"""JWT issuance, validation and revocation."""
from datetime import datetime, timezone

from django.db import transaction
from django.utils import timezone as django_timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AuthSession


def token_expiration(token):
    """Convert JWT expiry into an aware datetime."""
    return datetime.fromtimestamp(token["exp"], tz=timezone.utc)


def active_session(token):
    """Resolve the live session associated with a verified token."""
    try:
        session = AuthSession.objects.select_related("user").get(
            pk=token["sid"], user_id=token["user_id"], revoked=False,
            expires_at__gt=django_timezone.now(), user__is_active=True,
        )
    except (AuthSession.DoesNotExist, KeyError, ValueError) as exc:
        raise AuthenticationFailed("Invalid or expired session.") from exc
    return session


@transaction.atomic
def issue_tokens(user):
    """Create a session and issue a matching access and refresh token."""
    refresh = RefreshToken.for_user(user)
    session = AuthSession.objects.create(
        user=user, expires_at=token_expiration(refresh),
    )
    refresh["sid"] = str(session.pk)
    return refresh.access_token, refresh


def validate_refresh(raw_token):
    """Validate refresh signature, expiry, blacklist and session."""
    try:
        token = RefreshToken(raw_token)
    except TokenError as exc:
        raise AuthenticationFailed("Invalid refresh token.") from exc
    active_session(token)
    return token


@transaction.atomic
def revoke_session(access, raw_refresh):
    """Revoke the entire current session and blacklist its refresh token."""
    session = active_session(access)
    if raw_refresh:
        try:
            refresh = RefreshToken(raw_refresh)
            if refresh.get("sid") == str(session.pk):
                refresh.blacklist()
        except TokenError:
            pass
    session.revoked = True
    session.save(update_fields=["revoked"])
