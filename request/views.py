from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import Request
from .serializers import RequestSerializer, RequestCreateSerializer, RequestProcessSerializer
from .permissions import IsOwnerOrAdmin, CanCreateRequest, IsAdmin


class RequestViewSet(viewsets.ModelViewSet):
    queryset = Request.objects.all()
    permission_classes = [permissions.IsAuthenticated, CanCreateRequest]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['type_request', 'status', 'requester']

    def get_queryset(self):
        user = self.request.user

        if user.role == 'student':
            # Étudiants voient seulement leurs demandes
            return Request.objects.filter(requester=user)
        elif user.role in ['admin', 'teacher'] or user.is_staff:
            # Admins et enseignants voient toutes les demandes
            return Request.objects.all()
        return Request.objects.none()

    def get_serializer_class(self):
        if self.action == 'create':
            return RequestCreateSerializer
        elif self.action in ['update', 'partial_update']:
            if self.request.user.role in ['admin', 'teacher']:
                return RequestProcessSerializer
            return RequestCreateSerializer
        return RequestSerializer

    def get_permissions(self):
        if self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
        return super().get_permissions()

    def perform_update(self, serializer):
        if self.request.user.role in ['admin', 'teacher']:
            # Si c'est un admin qui met à jour, enregistrer qui a traité
            serializer.save(
                processed_by=self.request.user,
                processed_at=timezone.now()
            )
        else:
            serializer.save()

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_requests(self, request):
        """Demandes de l'utilisateur connecté"""
        requests = Request.objects.filter(requester=request.user)
        serializer = self.get_serializer(requests, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def pending(self, request):
        """Demandes en attente (pour admins)"""
        pending_requests = Request.objects.filter(status='pending')
        serializer = self.get_serializer(pending_requests, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def approve(self, request, pk=None):
        """Approuver une demande (admin)"""
        request_obj = self.get_object()
        response_text = request.data.get('admin_response', '')

        if not response_text:
            return Response(
                {"admin_response": "Une réponse est requise pour approuver la demande."},
                status=status.HTTP_400_BAD_REQUEST
            )

        request_obj.status = 'approved'
        request_obj.admin_response = response_text
        request_obj.processed_by = request.user
        request_obj.processed_at = timezone.now()
        request_obj.save()

        serializer = self.get_serializer(request_obj)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def reject(self, request, pk=None):
        """Rejeter une demande (admin)"""
        request_obj = self.get_object()
        response_text = request.data.get('admin_response', '')

        if not response_text:
            return Response(
                {"admin_response": "Une réponse est requise pour rejeter la demande."},
                status=status.HTTP_400_BAD_REQUEST
            )

        request_obj.status = 'rejected'
        request_obj.admin_response = response_text
        request_obj.processed_by = request.user
        request_obj.processed_at = timezone.now()
        request_obj.save()

        serializer = self.get_serializer(request_obj)
        return Response(serializer.data)