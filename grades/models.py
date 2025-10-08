from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError


class Grade(models.Model):
    STATUS_CHOICES = (
        ("pending", "En attente"),
        ("validated", "Validée"),
        ("rejected", "Rejetée"),
    )

    EVALUATION_TYPE_CHOICES = (
        ("exam", "Examen"),
        ("test", "Contrôle continu"),
        ("project", "Projet"),
        ("participation", "Participation"),
    )

    student = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name="grades",
        limit_choices_to={'role': 'student'}
    )
    course = models.ForeignKey('courses.Course', on_delete=models.CASCADE)

    value = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(20)],
        verbose_name="Note"
    )
    weight = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.1), MaxValueValidator(5.0)],
        verbose_name="Coefficient"
    )
    evaluation_type = models.CharField(
        max_length=15,
        choices=EVALUATION_TYPE_CHOICES,
        default="test",
        verbose_name="Type d'évaluation"
    )
    comment = models.TextField(blank=True, null=True, verbose_name="Commentaire")
    evaluation_date = models.DateField(verbose_name="Date de l'évaluation")
    semester = models.CharField(max_length=10, default="S1", verbose_name="Semestre")

    created_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name="given_grades",
        limit_choices_to={'role': 'teacher'}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="pending",
        verbose_name="Statut"
    )

    class Meta:
        verbose_name = "Note"
        verbose_name_plural = "Notes"
        ordering = ['-evaluation_date', 'course']
        unique_together = ['student', 'course', 'evaluation_type', 'evaluation_date','semester']

    def clean(self):
        # Validations existantes...
        if self.created_by and self.created_by.role != 'teacher':
            raise ValidationError({
                'created_by': "Seuls les enseignants peuvent attribuer des notes."
            })

        if self.student.role != 'student':
            raise ValidationError({
                'student': "Seuls les étudiants peuvent recevoir des notes."
            })

        # ✅ NOUVELLE VALIDATION: Cohérence étudiant/cours
        if (self.student.filiere and self.course.filiere and
                self.student.filiere != self.course.filiere):
            raise ValidationError({
                'student': f"L'étudiant n'appartient pas à la filière {self.course.filiere.name}"
            })

        if (self.student.annee and self.course.annee and
                self.student.annee != self.course.annee):
            raise ValidationError({
                'student': f"L'étudiant n'est pas dans l'année {self.course.annee.name}"
            })

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.username} - {self.course.code} : {self.value}/20 ({self.status})"

    def get_weighted_value(self):
        return float(self.value) * self.weight


class GradeClaim(models.Model):
    STATUS_CHOICES = (
        ("pending", "En attente"),
        ("approved", "Approuvée"),
        ("rejected", "Rejetée"),
    )

    grade = models.ForeignKey(Grade, on_delete=models.CASCADE, related_name="claims")
    student = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name="grade_claims",
        limit_choices_to={'role': 'student'}
    )
    reason = models.TextField(verbose_name="Motif de la réclamation")
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    admin_response = models.TextField(blank=True, null=True, verbose_name="Réponse de l'administration")
    responded_at = models.DateTimeField(blank=True, null=True)
    responded_by = models.ForeignKey(
        'users.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="handled_claims",
        limit_choices_to={'role': 'admin'}
    )

    class Meta:
        verbose_name = "Réclamation de note"
        verbose_name_plural = "Réclamations de notes"
        ordering = ['-created_at']

    def __str__(self):
        return f"Réclamation de {self.student.username} pour {self.grade.course.code}"