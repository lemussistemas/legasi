from rest_framework.permissions import BasePermission

from .models import User


def _persona(user):
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and user.role in {User.Role.ADMIN, User.Role.MIEMBRO}
    )


class IsMiembro(BasePermission):
    message = 'No tienes acceso a esto.'

    def has_permission(self, request, view):
        return _persona(request.user)


class IsAdmin(BasePermission):
    message = 'No tienes acceso a esto.'

    def has_permission(self, request, view):
        user = request.user
        return _persona(user) and user.role == User.Role.ADMIN
