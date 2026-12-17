"""JWT authentication via HttpOnly cookies only."""
from rest_framework_simplejwt.authentication import JWTAuthentication

from ..services import active_session


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate browser requests using a live JWT session."""

    def authenticate(self, request):
        """Validate an access cookie and return its user and token."""
        raw_token = request.COOKIES.get("access_token")
        if not raw_token:
            return None
        token = self.get_validated_token(raw_token)
        return active_session(token).user, token

    def authenticate_header(self, request):
        """Ensure unauthenticated API requests receive HTTP 401."""
        return "Cookie"
