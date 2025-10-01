from rest_framework import permissions

class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Permission pour autoriser seulement le propriétaire ou un admin
    """
    def has_object_permission(self, request, view, obj):
        # Admin peut tout faire
        if request.user.is_staff or request.user.role == 'admin':
            return True
        # Utilisateur peut voir/modifier son propre profil
        return obj == request.user

class IsAdmin(permissions.BasePermission):
    """Permission pour les admins seulement"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.is_staff or request.user.role == 'admin')

class IsTeacher(permissions.BasePermission):
    """Permission pour les enseignants seulement"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'teacher'

class IsStudent(permissions.BasePermission):
    """Permission pour les étudiants seulement"""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'student'