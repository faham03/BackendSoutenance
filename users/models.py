from django.contrib.auth.models import AbstractUser
from django.db import models
import random


def user_profile_path(instance, filename):
    return f'profiles/{instance.username}/{filename}'


class User(AbstractUser):
    ROLE_CHOICES = (
        ("student", "Student"),
        ("teacher", "Teacher"),
        ("admin", "Admin"),
    )

    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')

    # Champs étudiants
    matricule = models.CharField(max_length=50, blank=True, null=True, unique=True)
    photo_profile = models.ImageField(upload_to=user_profile_path, null=True, blank=True)
    numero_etudiant = models.CharField(max_length=20, blank=True, null=True)
    contact_urgence = models.CharField(max_length=50, blank=True, null=True)

    # ✅ NOUVEAUX CHAMPS - LIEN AVEC FILIÈRE/ANNÉE
    filiere = models.ForeignKey(
        'courses.Filiere',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Filière de l'étudiant"
    )
    annee = models.ForeignKey(
        'courses.Annee',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Année académique"
    )

    def __str__(self):
        return f"{self.username} ({self.role})"

    def generate_unique_matricule(self):
        """Génère un matricule unique"""
        while True:
            matricule = f"ETU{random.randint(10000, 99999)}"
            if not User.objects.filter(matricule=matricule).exists():
                return matricule

    def save(self, *args, **kwargs):
        # Génération automatique du matricule pour les étudiants
        if self.role == 'student' and not self.matricule:
            self.matricule = self.generate_unique_matricule()

        # Validation cohérence rôle/filière
        if self.role != 'student':
            self.filiere = None
            self.annee = None

        super().save(*args, **kwargs)


# ✅ AJOUTER À LA FIN DE users/models.py

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('grade', 'Nouvelle note'),
        ('event', 'Nouvel événement'),
        ('request', 'Demande traitée'),
        ('system', 'Notification système'),
        ('other', 'Autre'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    title = models.CharField(max_length=200, verbose_name="Titre")
    message = models.TextField(verbose_name="Message")
    notification_type = models.CharField(
        max_length=10,
        choices=NOTIFICATION_TYPES,
        default='system'
    )
    is_read = models.BooleanField(default=False, verbose_name="Lu")

    # Lien vers l'objet concerné (optionnel)
    related_object_id = models.PositiveIntegerField(null=True, blank=True)
    related_content_type = models.CharField(max_length=50, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.user.username} ({'lu' if self.is_read else 'non lu'})"