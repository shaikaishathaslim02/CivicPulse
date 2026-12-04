from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.accounts.models import User


class IsCivicAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.ADMIN)


class IsAssignedWorker(BasePermission):
    def has_object_permission(self, request, view, obj):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.WORKER and obj.assigned_worker_id == request.user.id)


class IsReporterOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.role == User.Role.ADMIN or obj.reporter_id == user.id or obj.assigned_worker_id == user.id


class IsAdminOrAssignedWorker(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.role == User.Role.ADMIN or (user.role == User.Role.WORKER and obj.assigned_worker_id == user.id)


class IsReadOnlyOrAdmin(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.ADMIN)
