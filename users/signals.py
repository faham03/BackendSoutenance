# ✅ CRÉER UN NOUVEAU FICHIER users/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from courses.models import Event
from grades.models import Grade
from request.models import Request
from .models import Notification

User = get_user_model()


@receiver(post_save, sender=Grade)
def notify_new_grade(sender, instance, created, **kwargs):
    """Notification automatique quand une nouvelle note est ajoutée"""
    if created and instance.student.role == 'student':
        Notification.objects.create(
            user=instance.student,
            title="Nouvelle note disponible",
            message=f"Vous avez une nouvelle note en {instance.course.title} : {instance.value}/20",
            notification_type='grade',
            related_object_id=instance.id,
            related_content_type='grade'
        )


@receiver(post_save, sender=Event)
def notify_new_event(sender, instance, created, **kwargs):
    """Notification pour les nouveaux événements"""
    if created and instance.is_active:
        # Notifier tous les étudiants (ou filtrer par filière si nécessaire)
        students = User.objects.filter(role='student')

        for student in students:
            Notification.objects.create(
                user=student,
                title="Nouvel événement",
                message=f"Nouvel événement : {instance.title} le {instance.date}",
                notification_type='event',
                related_object_id=instance.id,
                related_content_type='event'
            )


@receiver(post_save, sender=Request)
def notify_request_processed(sender, instance, created, **kwargs):
    """Notification quand une demande est traitée"""
    if not created and instance.status in ['approved', 'rejected']:
        Notification.objects.create(
            user=instance.requester,
            title=f"Demande {instance.get_status_display().lower()}",
            message=f"Votre demande '{instance.title}' a été {instance.get_status_display().lower()}",
            notification_type='request',
            related_object_id=instance.id,
            related_content_type='request'
        )