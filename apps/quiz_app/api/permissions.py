"""Quiz ownership permission."""
from rest_framework.permissions import BasePermission


class IsQuizOwner(BasePermission):
    """Allow object access only to the creator."""

    def has_object_permission(self, request, view, obj):
        """Compare the quiz owner with the authenticated user."""
        return obj.owner_id == request.user.pk
