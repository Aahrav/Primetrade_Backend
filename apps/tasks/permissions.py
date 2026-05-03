from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.tasks.models import Task


class OwnerOrAdmin(permissions.BasePermission):
    """Owners can mutate their rows; admins can mutate any."""

    message = 'Forbidden: insufficient permissions'

    def has_object_permission(self, request: Request, view: APIView, obj: Task) -> bool:
        uid = getattr(request.user, 'id', None)
        if getattr(request.user, 'role', '') == User.Role.ADMIN:
            return True
        return obj.user_id == uid


class AuthenticatedJWT(permissions.IsAuthenticated):
    """Thin alias documenting JWT usage in Swagger."""
