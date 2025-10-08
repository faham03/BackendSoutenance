import os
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
            return Request.objects.filter(requester=user)
        elif user.role in ['admin', 'teacher'] or user.is_staff:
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
            serializer.save(
                processed_by=self.request.user,
                processed_at=timezone.now()
            )
        else:
            serializer.save()

    # ✅ ACTION EXISTANTE : Mes demandes
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_requests(self, request):
        requests = Request.objects.filter(requester=request.user)
        serializer = self.get_serializer(requests, many=True)
        return Response(serializer.data)

    # ✅ ACTION EXISTANTE : Demandes en attente
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def pending(self, request):
        pending_requests = Request.objects.filter(status='pending')
        serializer = self.get_serializer(pending_requests, many=True)
        return Response(serializer.data)

    # ✅ ACTION EXISTANTE : Approuver
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def approve(self, request, pk=None):
        request_obj = self.get_object()
        response_text = request.data.get('admin_response', '')
        document_file = request.FILES.get('admin_document')  # ✅ AJOUT

        if not response_text:
            return Response(
                {"admin_response": "Une réponse est requise pour approuver la demande."},
                status=status.HTTP_400_BAD_REQUEST
            )

        request_obj.status = 'approved'
        request_obj.admin_response = response_text
        request_obj.admin_document = document_file  # ✅ AJOUT document
        request_obj.processed_by = request.user
        request_obj.processed_at = timezone.now()
        request_obj.save()

        serializer = self.get_serializer(request_obj)
        return Response(serializer.data)

    # ✅ ACTION EXISTANTE : Rejeter
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def reject(self, request, pk=None):
        request_obj = self.get_object()
        response_text = request.data.get('admin_response', '')
        document_file = request.FILES.get('admin_document')  # ✅ AJOUT

        if not response_text:
            return Response(
                {"admin_response": "Une réponse est requise pour rejeter la demande."},
                status=status.HTTP_400_BAD_REQUEST
            )

        request_obj.status = 'rejected'
        request_obj.admin_response = response_text
        request_obj.admin_document = document_file  # ✅ AJOUT document
        request_obj.processed_by = request.user
        request_obj.processed_at = timezone.now()
        request_obj.save()

        serializer = self.get_serializer(request_obj)
        return Response(serializer.data)

    # ✅ NOUVELLE ACTION : Télécharger le document admin (VERSION CORRIGÉE)
    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def download_admin_document(self, request, pk=None):
        """Télécharger le document réponse de l'admin"""
        request_obj = self.get_object()

        # Vérifier les permissions
        if request.user.role == 'student' and request_obj.requester != request.user:
            return Response(
                {"detail": "Vous ne pouvez télécharger que vos propres documents."},
                status=403
            )

        if not request_obj.admin_document:
            return Response(
                {"detail": "Aucun document disponible pour cette demande."},
                status=404
            )

        # ✅ CORRECTION : Utiliser le bon chemin pour l'URL
        from django.urls import reverse
        document_url = request_obj.admin_document.url

        return Response({
            "document_url": request.build_absolute_uri(document_url),
            "filename": os.path.basename(request_obj.admin_document.name)
        })