from django.urls import path, include  # ✅ AJOUTER 'include'
from rest_framework import routers  # ✅ AJOUTER CETTE LIGNE
from .views import (
    StudentRegisterView,
    TeacherRegisterView,
    UserListView,
    UserDetailView,
    UserProfileView,
    ChangePasswordView,
    NotificationViewSet
)

# ✅ ROUTER POUR NOTIFICATIONS
notification_router = routers.DefaultRouter()
notification_router.register(r"notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    # Inscriptions séparées
    path("register/student/", StudentRegisterView.as_view(), name="student-register"),
    path("register/teacher/", TeacherRegisterView.as_view(), name="teacher-register"),

    # Gestion des utilisateurs
    path("list/", UserListView.as_view(), name="user-list"),
    path("me/", UserProfileView.as_view(), name="user-profile"),
    path("me/password/", ChangePasswordView.as_view(), name="change-password"),
    path("<int:pk>/", UserDetailView.as_view(), name="user-detail"),

    # ✅ NOTIFICATIONS
    path("", include(notification_router.urls)),
]