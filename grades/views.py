from django.db import models
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Avg, Sum, Count
from django.utils import timezone
from .models import Grade, GradeClaim
from .serializers import (
    GradeSerializer, GradeCreateSerializer,
    GradeClaimSerializer, GradeClaimCreateSerializer
)
from .permissions import IsOwnerOrTeacher, CanCreateGrade, IsTeacherOrAdmin, IsAdmin


class GradeViewSet(viewsets.ModelViewSet):
    queryset = Grade.objects.all()
    permission_classes = [permissions.IsAuthenticated, CanCreateGrade]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['student', 'course', 'evaluation_type', 'semester', 'status']

    def get_queryset(self):
        user = self.request.user

        if user.role == 'student':
            # Étudiants voient seulement leurs notes validées
            return Grade.objects.filter(student=user, status='validated')
        elif user.role == 'teacher':
            # Enseignants voient toutes les notes qu'ils ont créées
            return Grade.objects.filter(created_by=user)
        else:
            # Admin voit tout
            return Grade.objects.all()

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return GradeCreateSerializer
        return GradeSerializer

    def get_permissions(self):
        if self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [permissions.IsAuthenticated, IsTeacherOrAdmin]
        return super().get_permissions()

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_grades(self, request):
        """Notes de l'utilisateur connecté (étudiants uniquement)"""
        if request.user.role == 'student':
            grades = Grade.objects.filter(student=request.user, status='validated')
            serializer = self.get_serializer(grades, many=True)
            return Response(serializer.data)
        else:
            return Response({"detail": "Réservé aux étudiants."}, status=403)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated, IsTeacherOrAdmin])
    def course_grades(self, request):
        """Notes par cours (pour enseignants/admins)"""
        course_id = request.query_params.get('course_id')
        if not course_id:
            return Response({"detail": "Paramètre course_id requis."}, status=400)

        grades = Grade.objects.filter(course_id=course_id)
        serializer = self.get_serializer(grades, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def averages(self, request):
        """Calcul des moyennes (étudiants uniquement)"""
        user = request.user

        if user.role == 'student':
            avg = Grade.objects.filter(
                student=user,
                status='validated'
            ).aggregate(
                average=Avg('value'),
                weighted_avg=Avg('value')
            )
            return Response(avg)
        else:
            return Response({"detail": "Réservé aux étudiants."}, status=403)

    # ✅ NOUVEAU : Valider une note (Admin uniquement)
    @action(detail=True, methods=['post'],
            permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def validate_grade(self, request, pk=None):
        """
        Valider une note en attente
        Endpoint: POST /api/grades/grades/{id}/validate_grade/
        """
        grade = self.get_object()

        if grade.status == 'validated':
            return Response(
                {"detail": "Cette note est déjà validée."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Valider la note
        grade.status = 'validated'
        grade.save()

        # Déclencher notification automatique (via signal)
        from users.notification_service import NotificationService
        NotificationService.notify_grade_published(grade)

        serializer = self.get_serializer(grade)
        return Response({
            "message": f"Note validée pour {grade.student.get_full_name()}",
            "grade": serializer.data
        })

    # ✅ NOUVEAU : Rejeter une note (Admin uniquement)
    @action(detail=True, methods=['post'],
            permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def reject_grade(self, request, pk=None):
        """
        Rejeter une note avec raison
        Endpoint: POST /api/grades/grades/{id}/reject_grade/
        Body: {"reason": "Erreur de saisie"}
        """
        grade = self.get_object()
        reason = request.data.get('reason', 'Non conforme')

        if not reason:
            return Response(
                {"detail": "Le champ 'reason' est requis."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Rejeter la note
        grade.status = 'rejected'
        grade.comment = f"[REJETÉE - {timezone.now().strftime('%d/%m/%Y')}] {reason}\n\n{grade.comment or ''}"
        grade.save()

        serializer = self.get_serializer(grade)
        return Response({
            "message": f"Note rejetée : {reason}",
            "grade": serializer.data
        })

    # ✅ NOUVEAU : Liste des notes en attente (Admin uniquement)
    @action(detail=False, methods=['get'],
            permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def pending_grades(self, request):
        """
        Liste toutes les notes en attente de validation
        Endpoint: GET /api/grades/grades/pending_grades/
        """
        pending = Grade.objects.filter(status='pending').order_by('-created_at')
        serializer = self.get_serializer(pending, many=True)

        return Response({
            "count": pending.count(),
            "results": serializer.data
        })

    # ✅ NOUVEAU : Statistiques notes (Admin/Enseignant)
    @action(detail=False, methods=['get'],
            permission_classes=[permissions.IsAuthenticated, IsTeacherOrAdmin])
    def statistics(self, request):
        """
        Statistiques globales des notes
        Endpoint: GET /api/grades/grades/statistics/
        """
        stats = Grade.objects.aggregate(
            total=Count('id'),
            validated=Count('id', filter=models.Q(status='validated')),
            pending=Count('id', filter=models.Q(status='pending')),
            rejected=Count('id', filter=models.Q(status='rejected')),
            average_value=Avg('value', filter=models.Q(status='validated'))
        )

        return Response(stats)


class GradeClaimViewSet(viewsets.ModelViewSet):
    queryset = GradeClaim.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['student', 'grade', 'status']

    def get_queryset(self):
        user = self.request.user

        if user.role == 'student':
            return GradeClaim.objects.filter(student=user)
        elif user.role in ['teacher', 'admin'] or user.is_staff:
            return GradeClaim.objects.all()
        return GradeClaim.objects.none()

    def get_serializer_class(self):
        if self.action in ['create']:
            return GradeClaimCreateSerializer
        return GradeClaimSerializer

    def get_permissions(self):
        if self.action in ['update', 'partial_update']:
            self.permission_classes = [permissions.IsAuthenticated, IsAdmin]
        return super().get_permissions()

    @action(detail=True, methods=['post'],
            permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def respond(self, request, pk=None):
        """
        Réponse admin à une réclamation
        Endpoint: POST /api/grades/claims/{id}/respond/
        Body: {"response": "...", "status": "approved" ou "rejected"}
        """
        claim = self.get_object()
        response_text = request.data.get('response')
        new_status = request.data.get('status')

        if not response_text or new_status not in ['approved', 'rejected']:
            return Response(
                {"detail": "Les champs 'response' et 'status' sont requis."},
                status=400
            )

        claim.admin_response = response_text
        claim.status = new_status
        claim.responded_by = request.user
        claim.responded_at = timezone.now()
        claim.save()

        serializer = self.get_serializer(claim)
        return Response(serializer.data)

    # ✅ NOUVEAU : Réclamations en attente
    @action(detail=False, methods=['get'],
            permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def pending_claims(self, request):
        """
        Liste des réclamations en attente
        Endpoint: GET /api/grades/claims/pending_claims/
        """
        pending = GradeClaim.objects.filter(status='pending').order_by('-created_at')
        serializer = self.get_serializer(pending, many=True)

        return Response({
            "count": pending.count(),
            "results": serializer.data
        })