from rest_framework import permissions

class IsLibrarian(permissions.BasePermission):
    """
    Allow only librarians.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.user_profile.is_librarian())

class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Allow owners to edit; read-only for others.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user
