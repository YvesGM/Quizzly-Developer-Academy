"""Cookie-based registration, login, refresh and logout endpoints."""
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..services import issue_tokens, revoke_session, validate_refresh
from ..utils import clear_token_cookies, set_token_cookie
from .serializers import (
    LoginSerializer,
    RegistrationSerializer,
    UserSerializer,
)


class RegistrationView(APIView):
    """Register a new user."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Validate and save registration data."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"detail": "User created successfully!"},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate and issue the two JWT cookies."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get_authenticate_header(self, request):
        """Preserve HTTP 401 on invalid credentials."""
        return "Cookie"

    def post(self, request):
        """Return user data and set access and refresh cookies."""
        context = {"request": request}
        serializer = LoginSerializer(data=request.data, context=context)
        if not serializer.is_valid():
            raise AuthenticationFailed("Invalid username or password.")
        user = serializer.validated_data["user"]
        access, refresh = issue_tokens(user)
        response = Response({
            "detail": "Login successfully!", "user": UserSerializer(user).data,
        })
        set_token_cookie(response, "access_token", access)
        set_token_cookie(response, "refresh_token", refresh)
        return response


class TokenRefreshView(APIView):
    """Refresh an access cookie using only the refresh cookie."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get_authenticate_header(self, request):
        """Preserve HTTP 401 on invalid refresh."""
        return "Cookie"

    def post(self, request):
        """Validate the refresh cookie and issue a new access cookie."""
        raw = request.COOKIES.get("refresh_token")
        if not raw:
            raise AuthenticationFailed("Invalid refresh token.")
        refresh = validate_refresh(raw)
        response = Response({"detail": "Token refreshed"})
        set_token_cookie(response, "access_token", refresh.access_token)
        return response


class LogoutView(APIView):
    """Revoke the current JWT session and remove its cookies."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Invalidate the session and delete the authentication cookies."""
        revoke_session(request.auth, request.COOKIES.get("refresh_token"))
        response = Response({
            "detail": "Log-Out successfully! All Tokens will be deleted. "
                      "Refresh token is now invalid.",
        })
        clear_token_cookies(response)
        return response
