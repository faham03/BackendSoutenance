from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Avg, Sum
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
            return Grade.objects.filter(student=user)
        elif user.role == 'teacher':
            return Grade.objects.filter(created_by=user)
        else:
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
        """Notes de l'utilisateur connecté"""
        if request.user.role == 'student':
            grades = Grade.objects.filter(student=request.user)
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
        """Calcul des moyennes"""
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


class GradeClaimViewSet(viewsets.ModelViewSet):
    # LIGNE CRITIQUE AJOUTÉE :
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

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def respond(self, request, pk=None):
        """Réponse admin à une réclamation"""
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
        claim.save()

        serializer = self.get_serializer(claim)
        return Response(serializer.data)