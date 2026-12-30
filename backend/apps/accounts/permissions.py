from rest_framework.permissions import BasePermission

from .models import User


class IsBHW(BasePermission):
    message = "Only Barangay Health Workers can do this."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.role == User.Role.BHW


class IsResident(BasePermission):
    message = "Only resident accounts can do this."

    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.role == User.Role.RESIDENT