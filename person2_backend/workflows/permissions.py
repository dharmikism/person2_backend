from rest_framework.permissions import BasePermission


class IsHOD(BasePermission):
    message = 'Only HOD users can access this endpoint.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.groups.filter(name='HOD').exists())
