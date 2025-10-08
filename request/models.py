from django.db import models
from django.core.exceptions import ValidationError


def request_file_path(instance, filename):
    return f"requests/{instance.requester.username}/{filename}"


def request_response_path(instance, filename):
    return f"request_responses/{instance.requester.username}/{filename}"


class Request(models.Model):
    TYPE_CHOICES = (
        ("academic_record", "Relevé de notes"),
        ("certificate", "Attestation de scolarité"),
        ("grade_appeal", "Réclamation de note"),
        ("administrative", "Demande administrative"),
        ("other", "Autre"),
    )

    STATUS_CHOICES = (
        ("pending", "En attente"),
        ("in_progress", "En cours de traitement"),
        ("approved", "Approuvée"),
        ("rejected", "Rejetée"),
        ("cancelled", "Annulée"),
    )

    requester = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name="requests",
        limit_choices_to={'role': 'student'}
    )
    type_request = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Type de demande")
    title = models.CharField(max_length=200, verbose_name="Titre de la demande", default="Demande administrative",
                             blank=True)
    description = models.TextField(verbose_name="Description")

    grade = models.ForeignKey(
        'grades.Grade',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Note concernée"
    )

    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="pending", verbose_name="Statut")
    admin_response = models.TextField(blank=True, null=True, verbose_name="Réponse de l'administration")

    # ✅ CHAMP EXISTANT : Document de l'étudiant
    document = models.FileField(upload_to=request_file_path, blank=True, null=True,
                                verbose_name="Document justificatif")

    # ✅ NOUVEAU CHAMP : Document de réponse de l'admin (PDF)
    admin_document = models.FileField(
        upload_to=request_response_path,
        blank=True,
        null=True,
        verbose_name="Document réponse (PDF)"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière modification")
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name="Date de traitement")
    processed_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_requests",
        limit_choices_to={'role__in': ['admin', 'teacher']},
        verbose_name="Traité par"
    )

    class Meta:
        verbose_name = "Demande"
        verbose_name_plural = "Demandes"
        ordering = ['-created_at']

    def clean(self):
        """Validation des données"""
        if self.requester.role != 'student':
            raise ValidationError("Seuls les étudiants peuvent faire des demandes.")

        if self.type_request == 'grade_appeal' and not self.grade:
            raise ValidationError({
                'grade': "Une réclamation de note doit être associée à une note spécifique."
            })

        if self.grade and self.grade.student != self.requester:
            raise ValidationError({
                'grade': "Vous ne pouvez réclamer que vos propres notes."
            })

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} - {self.requester.username} ({self.status})"

    # ✅ NOUVELLE MÉTHODE : Vérifier si un document réponse existe
    def has_admin_document(self):
        return bool(self.admin_document)