from rest_framework import generics, permissions, status, viewsets  # ✅ AJOUTER 'viewsets'
from rest_framework.decorators import action  # ✅ AJOUTER CETTE LIGNE
from rest_framework.response import Response
from django.contrib.auth import update_session_auth_hash
from .models import User, Notification
from .serializers import (
    StudentRegisterSerializer,
    TeacherRegisterSerializer,
    UserSerializer,
    UserProfileSerializer,
    ChangePasswordSerializer,
    NotificationSerializer
)
from .permissions import IsOwnerOrAdmin, IsAdmin


class StudentRegisterView(generics.CreateAPIView):
    """Inscription réservée aux étudiants seulement"""
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = StudentRegisterSerializer


class TeacherRegisterView(generics.CreateAPIView):
    """Inscription enseignants - seulement par admin"""
    queryset = User.objects.all()
    permission_classes = [IsAdmin]  # Seul l'admin peut créer des enseignants
    serializer_class = TeacherRegisterSerializer


class UserListView(generics.ListAPIView):
    queryset = User.objects.all()
    permission_classes = [IsAdmin]
    serializer_class = UserSerializer


class UserDetailView(generics.RetrieveUpdateAPIView):
    queryset = User.objects.all()
    permission_classes = [IsOwnerOrAdmin]
    serializer_class = UserSerializer


class UserProfileView(generics.RetrieveUpdateAPIView):
    """Vue pour récupérer et modifier son propre profil"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(generics.UpdateAPIView):
    """Vue pour changer son mot de passe"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            if not user.check_password(serializer.validated_data['old_password']):
                return Response(
                    {"old_password": ["Mot de passe incorrect."]},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user.set_password(serializer.validated_data['new_password'])
            user.save()
            update_session_auth_hash(request, user)

            return Response({"message": "Mot de passe changé avec succès."})

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Chaque utilisateur ne voit que ses notifications"""
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Marquer une notification comme lue"""
        notification = self.get_object()
        notification.is_read = True
        notification.save()

        return Response({"message": "Notification marquée comme lue."})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Marquer toutes les notifications comme lues"""
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({"message": "Toutes les notifications ont été marquées comme lues."})

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Compter les notifications non lues"""
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response({"unread_count": count})

    # ✅ NOUVELLES ACTIONS AJOUTÉES
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Dernières notifications (limité à 10)"""
        notifications = self.get_queryset()[:10]
        serializer = self.get_serializer(notifications, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """Notifications filtrées par type"""
        notif_type = request.query_params.get('type')
        if notif_type:
            notifications = self.get_queryset().filter(notification_type=notif_type)
        else:
            notifications = self.get_queryset()

        serializer = self.get_serializer(notifications, many=True)
        return Response(serializer.data)