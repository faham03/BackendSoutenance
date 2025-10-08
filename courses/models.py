from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError


class Filiere(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Nom de la filière")
    description = models.TextField(blank=True, null=True, verbose_name="Description")

    class Meta:
        verbose_name = "Filière"
        verbose_name_plural = "Filières"
        ordering = ['name']

    def __str__(self):
        return self.name


class Annee(models.Model):
    name = models.CharField(max_length=50, verbose_name="Nom de l'année")
    filiere = models.ForeignKey(Filiere, on_delete=models.CASCADE, related_name='annees')
    is_active = models.BooleanField(default=True, verbose_name="Année active")

    class Meta:
        verbose_name = "Année académique"
        verbose_name_plural = "Années académiques"
        unique_together = ['name', 'filiere']
        ordering = ['filiere', 'name']

    def __str__(self):
        return f"{self.name} ({self.filiere.name})"


class Room(models.Model):
    ROOM_TYPE = (
        ("amphi", "Amphithéâtre"),
        ("tp", "TP / Lab"),
        ("td", "TD"),
        ("salle", "Salle de cours"),
    )

    name = models.CharField(max_length=50, unique=True, verbose_name="Nom de la salle")
    capacity = models.IntegerField(null=True, blank=True, verbose_name="Capacité")
    room_type = models.CharField(max_length=10, choices=ROOM_TYPE, default="salle", verbose_name="Type de salle")
    is_available = models.BooleanField(default=True, verbose_name="Salle disponible")

    class Meta:
        verbose_name = "Salle"
        verbose_name_plural = "Salles"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.room_type})"


class Course(models.Model):
    LEVEL_CHOICES = (
        ('licence1', 'Licence 1'),
        ('licence2', 'Licence 2'),
        ('licence3', 'Licence 3'),
        ('master', 'Master'),
    )

    title = models.CharField(max_length=200, verbose_name="Titre du cours")
    code = models.CharField(max_length=50, unique=True, verbose_name="Code du cours")
    description = models.TextField(blank=True, null=True, verbose_name="Description")
    credits = models.IntegerField(default=3, verbose_name="Crédits ECTS")
    volume_horaire = models.IntegerField(default=45, verbose_name="Volume horaire total (heures)")
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='licence1', verbose_name="Niveau")
    filiere = models.ForeignKey(Filiere, on_delete=models.CASCADE, related_name='courses', verbose_name="Filière")
    annee = models.ForeignKey(
        'Annee',
        on_delete=models.CASCADE,
        related_name='courses',
        verbose_name="Année académique",
        #null=True,  # Temporairement null pour la migration
        blank=True
    )

    teacher = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'teacher'},
        related_name='courses_teaching',
        verbose_name="Enseignant assigné"
    )
    class Meta:
        verbose_name = "Cours"
        verbose_name_plural = "Cours"
        ordering = ['filiere', 'level', 'code']

    def __str__(self):
        return f"{self.code} - {self.title}"


class Schedule(models.Model):
    DAY_CHOICES = (
        ('monday', 'Lundi'),
        ('tuesday', 'Mardi'),
        ('wednesday', 'Mercredi'),
        ('thursday', 'Jeudi'),
        ('friday', 'Vendredi'),
        ('saturday', 'Samedi'),
    )

    COURSE_TYPE_CHOICES = (
        ('cours', 'Cours'),
        ('td', 'TD'),
        ('tp', 'TP'),
    )

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='schedules', verbose_name="Cours")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='schedules', verbose_name="Salle")
    day = models.CharField(max_length=10, choices=DAY_CHOICES, verbose_name="Jour")
    # ✅ NOUVEAU CHAMP DATE POUR CONFLITS AVEC ÉVÉNEMENTS
    date = models.DateField(verbose_name="Date du cours", null=True, blank=True)
    start_time = models.TimeField(verbose_name="Heure de début")
    end_time = models.TimeField(verbose_name="Heure de fin")
    course_type = models.CharField(max_length=10, choices=COURSE_TYPE_CHOICES, default='cours',
                                   verbose_name="Type de cours")
    is_active = models.BooleanField(default=True, verbose_name="Cours actif")

    class Meta:
        verbose_name = "Emploi du temps"
        verbose_name_plural = "Emplois du temps"
        ordering = ['day', 'start_time']

    def clean(self):
        """Validation améliorée avec toutes les règles métier"""
        from datetime import datetime, date, timedelta

        # Validation de base : heures cohérentes
        if self.start_time >= self.end_time:
            raise ValidationError({
                'end_time': "L'heure de fin doit être après l'heure de début."
            })

        # ✅ RÈGLE 1: Vérifier les chevauchements dans la même salle
        overlapping_schedules = Schedule.objects.filter(
            room=self.room,
            day=self.day,
            is_active=True
        ).exclude(pk=self.pk).filter(
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        )

        if overlapping_schedules.exists():
            conflicting_schedule = overlapping_schedules.first()
            raise ValidationError({
                'room': f"Cette salle est déjà occupée le {self.get_day_display()} de {conflicting_schedule.start_time} à {conflicting_schedule.end_time} par {conflicting_schedule.course.code}"
            })

        # ✅ RÈGLE 2: Vérification pause de 30 minutes entre cours
        # Cours qui commencent juste après celui-ci
        next_courses = Schedule.objects.filter(
            room=self.room,
            day=self.day,
            start_time__gte=self.end_time,
            is_active=True
        ).exclude(pk=self.pk)

        for next_course in next_courses:
            time_diff = datetime.combine(date.today(), next_course.start_time) - datetime.combine(date.today(),
                                                                                                  self.end_time)
            if time_diff.total_seconds() < 1800:  # 30 minutes en secondes
                raise ValidationError({
                    'end_time': f"Pause de 30 minutes requise avant le cours suivant à {next_course.start_time}"
                })

        # ✅ RÈGLE 3: Vérification conflits avec événements (si date renseignée)
        if self.date:
            overlapping_events = Event.objects.filter(
                room=self.room,
                date=self.date,
                is_active=True
            ).filter(
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            )

            if overlapping_events.exists():
                raise ValidationError({
                    'room': "Cette salle est occupée par un événement à cet horaire."
                })

        # ✅ RÈGLE 4: Respect des créneaux par niveau
        # Vérifier que le cours correspond au niveau de l'étudiant
        # (À adapter selon vos règles spécifiques)

    def save(self, *args, **kwargs):
        # ✅ Calcul automatique de la date si non renseignée
        if not self.date:
            # Logique pour trouver la prochaine occurrence du jour
            from datetime import datetime, timedelta
            today = datetime.now().date()
            days_ahead = list(Schedule.DAY_CHOICES).index((self.day, self.get_day_display())) - today.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            self.date = today + timedelta(days=days_ahead)

        self.clean()
        super().save(*args, **kwargs)

    def get_duration(self):
        start_minutes = self.start_time.hour * 60 + self.start_time.minute
        end_minutes = self.end_time.hour * 60 + self.end_time.minute
        return (end_minutes - start_minutes) / 60

    def __str__(self):
        return f"{self.course.code} - {self.get_day_display()} {self.start_time.strftime('%H:%M')}-{self.end_time.strftime('%H:%M')}"

class Event(models.Model):
    EVENT_TYPE_CHOICES = (
        ("conference", "Conférence"),
        ("meeting", "Réunion"),
        ("workshop", "Atelier"),
        ("celebration", "Célébration"),
        ("sport", "Événement sportif"),
        ("other", "Autre"),
    )

    title = models.CharField(max_length=200, verbose_name="Titre de l'événement")
    description = models.TextField(blank=True, null=True, verbose_name="Description")
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES, default="other",
                                  verbose_name="Type d'événement")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="events", verbose_name="Salle")
    date = models.DateField(verbose_name="Date de l'événement")
    start_time = models.TimeField(verbose_name="Heure de début")
    end_time = models.TimeField(verbose_name="Heure de fin")
    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'role__in': ['teacher', 'admin']},
        verbose_name="Créé par"
    )
    is_active = models.BooleanField(default=True, verbose_name="Événement actif")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Événement"
        verbose_name_plural = "Événements"
        ordering = ['date', 'start_time']

    def clean(self):
        """Validation améliorée des événements"""
        from datetime import datetime, date

        # Validation de base
        if self.start_time >= self.end_time:
            raise ValidationError({
                'end_time': "L'heure de fin doit être après l'heure de début."
            })

        # ✅ Vérification conflits avec autres événements
        overlapping_events = Event.objects.filter(
            room=self.room,
            date=self.date,
            is_active=True
        ).exclude(pk=self.pk).filter(
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        )

        if overlapping_events.exists():
            raise ValidationError({
                'room': "Cette salle est déjà occupée par un autre événement à cet horaire."
            })

        # ✅ NOUVEAU: Vérification conflits avec emploi du temps
        overlapping_schedules = Schedule.objects.filter(
            room=self.room,
            date=self.date,  # Utilise le nouveau champ date
            is_active=True
        ).filter(
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        )

        if overlapping_schedules.exists():
            conflict = overlapping_schedules.first()
            raise ValidationError({
                'room': f"Conflit avec le cours {conflict.course.code} programmé à cet horaire"
            })

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

