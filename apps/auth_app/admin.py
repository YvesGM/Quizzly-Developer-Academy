"""Account administration."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AuthSession, User

admin.site.register(User, UserAdmin)


@admin.register(AuthSession)
class AuthSessionAdmin(admin.ModelAdmin):
    """Inspect authentication sessions."""

    list_display = ["id", "user", "expires_at", "revoked"]
    readonly_fields = ["id", "user", "expires_at"]
    list_filter = ["revoked"]

    def has_add_permission(self, request):
        """Prevent manually fabricated authentication sessions."""
        return False
