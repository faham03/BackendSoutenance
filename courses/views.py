from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Filiere, Annee, Room, Course, Schedule, Event
from .serializers import (
    FiliereSerializer, AnneeSerializer, RoomSerializer,
    CourseSerializer, ScheduleSerializer, ScheduleCreateSerializer,
    EventSerializer, EventCreateSerializer
)
from .permissions import IsAdminOrReadOnly
from users.permissions import IsAdmin

class FiliereViewSet(viewsets.ModelViewSet):
    queryset = Filiere.objects.all()
    serializer_class = FiliereSerializer
    permission_classes = [IsAdminOrReadOnly]


class AnneeViewSet(viewsets.ModelViewSet):
    queryset = Annee.objects.all()
    serializer_class = AnneeSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['filiere', 'is_active']


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['room_type', 'is_available']

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def available(self, request):
        available_rooms = Room.objects.filter(is_available=True)
        serializer = self.get_serializer(available_rooms, many=True)
        return Response(serializer.data)


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['filiere', 'level', 'teacher']  # ✅ AJOUT teacher

    # ✅ ENDPOINT EXISTANT - Cours de l'étudiant
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_courses(self, request):
        """Cours de l'utilisateur connecté (étudiant ou professeur)"""
        user = request.user

        if user.role == 'student':
            # Étudiant : cours de sa filière/année
            if not user.filiere or not user.annee:
                return Response(
                    {"detail": "Réservé aux étudiants avec filière et année définies."},
                    status=403
                )
            courses = Course.objects.filter(
                filiere=user.filiere,
                annee=user.annee
            )

        elif user.role == 'teacher':
            # ✅ NOUVEAU : Professeur : cours qui lui sont assignés
            courses = Course.objects.filter(teacher=user)

        else:
            # Admin : tous les cours
            courses = Course.objects.all()

        serializer = self.get_serializer(courses, many=True)
        return Response(serializer.data)

    # ✅ NOUVELLE ACTION : Cours par professeur (pour admin)
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated, IsAdmin])
    def by_teacher(self, request):
        """Cours par professeur (pour admin)"""
        teacher_id = request.query_params.get('teacher_id')
        if not teacher_id:
            return Response({"detail": "Paramètre teacher_id requis."}, status=400)

        courses = Course.objects.filter(teacher_id=teacher_id)
        serializer = self.get_serializer(courses, many=True)
        return Response(serializer.data)


class ScheduleViewSet(viewsets.ModelViewSet):
    queryset = Schedule.objects.filter(is_active=True)
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['course', 'room', 'day', 'course_type']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ScheduleCreateSerializer
        return ScheduleSerializer

    @action(detail=False, methods=['get'])
    def weekly(self, request):
        schedules = Schedule.objects.filter(is_active=True)
        weekly_data = {}
        for schedule in schedules:
            day = schedule.get_day_display()
            if day not in weekly_data:
                weekly_data[day] = []
            weekly_data[day].append(ScheduleSerializer(schedule).data)
        return Response(weekly_data)

    # ✅ NOUVEL ENDPOINT - MON EMPLOI DU TEMPS (PERSONNALISÉ)
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_schedule(self, request):
        """Emploi du temps personnel de l'étudiant connecté"""
        user = request.user

        if user.role != 'student' or not user.filiere:
            return Response(
                {"detail": "Réservé aux étudiants avec filière définie."},
                status=403
            )

        schedules = Schedule.objects.filter(
            course__filiere=user.filiere,
            course__annee=user.annee,
            is_active=True
        )
        serializer = self.get_serializer(schedules, many=True)
        return Response(serializer.data)


class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.filter(is_active=True)
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['event_type', 'room', 'date']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return EventCreateSerializer
        return EventSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        from django.utils import timezone
        today = timezone.now().date()

        upcoming_events = Event.objects.filter(
            date__gte=today,
            is_active=True
        ).order_by('date', 'start_time')[:10]

        serializer = self.get_serializer(upcoming_events, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_month(self, request):
        year = request.query_params.get('year')
        month = request.query_params.get('month')

        if not year or not month:
            return Response({"detail": "Les paramètres year et month sont requis."}, status=400)

        events = Event.objects.filter(
            date__year=year,
            date__month=month,
            is_active=True
        ).order_by('date', 'start_time')

        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)