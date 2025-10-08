from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from courses.models import Event, Schedule
from grades.models import Grade, GradeClaim
from request.models import Request
from .models import Notification
from .notification_service import NotificationService

User = get_user_model()

# ✅ NOTIFICATIONS POUR LES NOTES
@receiver(post_save, sender=Grade)
def notify_new_grade(sender, instance, created, **kwargs):
    """Notification quand une nouvelle note est publiée"""
    if created and instance.status == 'validated':
        NotificationService.notify_grade_published(instance)

# ✅ NOTIFICATIONS POUR LES RÉCLAMATIONS
@receiver(post_save, sender=GradeClaim)
def notify_claim_processed(sender, instance, created, **kwargs):
    """Notification quand une réclamation est traitée"""
    if not created and instance.status in ['approved', 'rejected']:
        NotificationService.notify_claim_processed(instance)

# ✅ NOTIFICATIONS POUR LES DEMANDES ADMINISTRATIVES
@receiver(post_save, sender=Request)
def notify_request_processed(sender, instance, created, **kwargs):
    """Notification quand une demande est traitée"""
    if not created and instance.status in ['approved', 'rejected']:
        NotificationService.notify_request_processed(instance)

# ✅ NOTIFICATIONS POUR LES ÉVÉNEMENTS
@receiver(post_save, sender=Event)
def notify_new_event(sender, instance, created, **kwargs):
    """Notification pour les nouveaux événements"""
    if created and instance.is_active:
        NotificationService.notify_new_event(instance)

# ✅ NOTIFICATIONS POUR LES CHANGEMENTS D'EMPLOI DU TEMPS
@receiver(post_save, sender=Schedule)
def notify_schedule_change(sender, instance, created, **kwargs):
    """Notification pour les changements d'emploi du temps"""
    if not created:  # Seulement pour les modifications
        NotificationService.notify_schedule_change(instance)

@receiver(post_delete, sender=Schedule)
def notify_schedule_deletion(sender, instance, **kwargs):
    """Notification pour la suppression d'un cours"""
    NotificationService.notify_schedule_change(instance)