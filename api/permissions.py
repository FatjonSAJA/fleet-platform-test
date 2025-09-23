from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        # if it is in safe methods such as "GET", "HEAD", "OPTIONS", allow to access
        if request.method in permissions.SAFE_METHODS:
            return True
        # otherwise check if it is owner
        if hasattr(obj, "created_by") and obj.created_by:
            return obj.created_by == request.user
        # if user doesn't have this property we should let change values, depends on business situation
        return True