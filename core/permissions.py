from rest_framework import permissions

class IsAdminOrManager(permissions.BasePermission):
    """
    Custom permission to only allow admin or manager users to access.
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        # Admin users have full access
        if request.user.user_type == 'admin':
            return True
        
        # Check if user is a manager
        if hasattr(request.user, 'employee_profile'):
            return request.user.employee_profile.employee_type == 'manager'
        
        return False

class IsAdminOrStaff(permissions.BasePermission):
    """
    Custom permission to allow admin or staff users.
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        if request.user.user_type == 'admin':
            return True
        
        if hasattr(request.user, 'employee_profile'):
            return request.user.employee_profile.employee_type in ['manager', 'staff']
        
        return False

class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to allow users to edit their own objects.
    """
    def has_object_permission(self, request, view, obj):
        if request.user.user_type == 'admin':
            return True
        
        # Check if the object has a user attribute
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False