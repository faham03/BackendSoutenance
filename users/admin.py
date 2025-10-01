from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'matricule', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser')
    fieldsets = UserAdmin.fieldsets + (
        ('Informations Ayuda', {
            'fields': ('role', 'matricule', 'photo_profile', 'numero_etudiant', 'contact_urgence')
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations Ayuda', {
            'fields': ('role', 'matricule', 'photo_profile', 'numero_etudiant', 'contact_urgence')
        }),
    )