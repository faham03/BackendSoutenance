from rest_framework import serializers
from .models import Filiere, Annee, Room, Course, Schedule, Event


class FiliereSerializer(serializers.ModelSerializer):
    class Meta:
        model = Filiere
        fields = ['id', 'name', 'description']
        read_only_fields = ['id']


class AnneeSerializer(serializers.ModelSerializer):
    filiere_name = serializers.CharField(source='filiere.name', read_only=True)

    class Meta:
        model = Annee
        fields = ['id', 'name', 'filiere', 'filiere_name', 'is_active']
        read_only_fields = ['id']


class RoomSerializer(serializers.ModelSerializer):
    room_type_display = serializers.CharField(source='get_room_type_display', read_only=True)

    class Meta:
        model = Room
        fields = ['id', 'name', 'capacity', 'room_type', 'room_type_display', 'is_available']
        read_only_fields = ['id']


class CourseSerializer(serializers.ModelSerializer):
    filiere_name = serializers.CharField(source='filiere.name', read_only=True)
    level_display = serializers.CharField(source='get_level_display', read_only=True)
    annee_name = serializers.CharField(source='annee.name', read_only=True)
    teacher_name = serializers.CharField(source='teacher.get_full_name', read_only=True)
    class Meta:
        model = Course
        fields = ['id', 'title', 'code', 'description', 'credits', 'volume_horaire', 'level', 'level_display',
                  'filiere', 'filiere_name', 'annee', 'annee_name','teacher', 'teacher_name'  ]
        read_only_fields = ['id']


class ScheduleSerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    room_name = serializers.CharField(source='room.name', read_only=True)
    day_display = serializers.CharField(source='get_day_display', read_only=True)
    course_type_display = serializers.CharField(source='get_course_type_display', read_only=True)
    duration = serializers.SerializerMethodField()
    date = serializers.DateField(format='%Y-%m-%d', required=False)

    class Meta:
        model = Schedule
        fields = [
            'id', 'course', 'course_code', 'course_title', 'room', 'room_name',
            'day', 'day_display', 'date', 'start_time', 'end_time', 'course_type',
            'course_type_display', 'is_active', 'duration'
        ]
        read_only_fields = ['id']

    def get_duration(self, obj):
        return obj.get_duration()


class ScheduleCreateSerializer(serializers.ModelSerializer):
    # ✅ AJOUT du champ date optionnel
    date = serializers.DateField(required=False, format='%Y-%m-%d')

    class Meta:
        model = Schedule
        fields = ['course', 'room', 'day', 'date', 'start_time', 'end_time', 'course_type']

    def validate(self, data):
        from datetime import datetime, date, timedelta

        room = data.get('room')
        day = data.get('day')
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        schedule_date = data.get('date')

        # Validation de base des heures
        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError({
                'end_time': "L'heure de fin doit être après l'heure de début."
            })

        if room and day and start_time and end_time:
            # Vérification conflits emploi du temps
            overlapping = Schedule.objects.filter(
                room=room,
                day=day,
                is_active=True
            )

            if self.instance and self.instance.pk:
                overlapping = overlapping.exclude(pk=self.instance.pk)

            overlapping = overlapping.filter(
                start_time__lt=end_time,
                end_time__gt=start_time
            )

            if overlapping.exists():
                conflict = overlapping.first()
                raise serializers.ValidationError({
                    'room': f'Chevauchement détecté : {conflict.course.code} de {conflict.start_time} à {conflict.end_time}'
                })

            # ✅ Vérification pause 30 minutes
            next_courses = Schedule.objects.filter(
                room=room,
                day=day,
                start_time__gte=end_time,
                is_active=True
            )
            if self.instance and self.instance.pk:
                next_courses = next_courses.exclude(pk=self.instance.pk)

            for next_course in next_courses:
                time_diff = datetime.combine(date.today(), next_course.start_time) - datetime.combine(date.today(),
                                                                                                      end_time)
                if time_diff.total_seconds() < 1800:
                    raise serializers.ValidationError({
                        'end_time': f"Pause de 30 minutes requise avant {next_course.start_time}"
                    })

            # ✅ Vérification conflits avec événements (si date fournie)
            if schedule_date:
                from .models import Event
                event_conflicts = Event.objects.filter(
                    room=room,
                    date=schedule_date,
                    is_active=True
                ).filter(
                    start_time__lt=end_time,
                    end_time__gt=start_time
                )

                if event_conflicts.exists():
                    raise serializers.ValidationError({
                        'room': "Conflit avec un événement programmé"
                    })

        return data


class EventSerializer(serializers.ModelSerializer):
    room_name = serializers.CharField(source='room.name', read_only=True)
    room_type = serializers.CharField(source='room.room_type', read_only=True)
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'event_type', 'event_type_display',
            'room', 'room_name', 'room_type', 'date', 'start_time', 'end_time',
            'created_by', 'created_by_name', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class EventCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['title', 'description', 'event_type', 'room', 'date', 'start_time', 'end_time']

    def validate(self, data):
        start_time = data.get('start_time')
        end_time = data.get('end_time')

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError({
                'end_time': "L'heure de fin doit être après l'heure de début."
            })

        return data