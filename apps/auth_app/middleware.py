"""Origin-based CSRF defense for the unchanged browser frontend."""
from django.conf import settings
from django.http import JsonResponse

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def allowed_origin(request):
    """Check exact trusted origins; reject cross-site browser requests."""
    origin = request.headers.get("Origin")
    if origin is not None:
        return origin in settings.FRONTEND_ORIGINS
    browser_contexts = {"cross-site", "same-site", "none", "same-origin"}
    return request.headers.get("Sec-Fetch-Site") not in browser_contexts


class ApiOriginMiddleware:
    """Require trusted browser origins on unsafe API requests.

    Non-browser clients without Origin and Fetch Metadata remain supported.
    """

    def __init__(self, get_response):
        """Store the downstream handler."""
        self.get_response = get_response

    def __call__(self, request):
        """Reject unsafe API requests from untrusted browser origins."""
        unsafe = (
            request.path.startswith("/api/")
            and request.method not in SAFE_METHODS
        )
        if unsafe and not allowed_origin(request):
            return JsonResponse(
                {"detail": "Untrusted request origin."}, status=403,
            )
        return self.get_response(request)
