from django.utils import timezone
from .models import Notification, User


class NotificationService:
    """Service centralisé pour gérer les notifications"""

    @staticmethod
    def create_notification(user, title, message, notif_type='system', related_obj=None):
        """Créer une notification"""
        notification = Notification.objects.create(
            user=user,
            title=title,
            message=message,
            notification_type=notif_type,
            related_object_id=related_obj.id if related_obj else None,
            related_content_type=type(related_obj).__name__.lower() if related_obj else None
        )
        return notification

    @staticmethod
    def notify_grade_published(grade):
        """Notifier la publication d'une note"""
        return NotificationService.create_notification(
            user=grade.student,
            title="Nouvelle note disponible",
            message=f"Vous avez une nouvelle note en {grade.course.title} : {grade.value}/20",
            notif_type='grade',
            related_obj=grade
        )

    @staticmethod
    def notify_claim_processed(claim):
        """Notifier le traitement d'une réclamation"""
        status_display = "approuvée" if claim.status == 'approved' else "rejetée"
        return NotificationService.create_notification(
            user=claim.student,
            title=f"Réclamation {status_display}",
            message=f"Votre réclamation pour {claim.grade.course.title} a été {status_display}",
            notif_type='request',
            related_obj=claim
        )

    @staticmethod
    def notify_request_processed(request):
        """Notifier le traitement d'une demande administrative"""
        status_display = request.get_status_display().lower()
        return NotificationService.create_notification(
            user=request.requester,
            title=f"Demande {status_display}",
            message=f"Votre demande '{request.title}' a été {status_display}",
            notif_type='request',
            related_obj=request
        )

    @staticmethod
    def notify_new_event(event):
        """Notifier un nouvel événement"""
        # Notifier tous les étudiants (ou filtrer par filière si nécessaire)
        students = User.objects.filter(role='student')

        for student in students:
            NotificationService.create_notification(
                user=student,
                title="Nouvel événement",
                message=f"Nouvel événement : {event.title} le {event.date}",
                notif_type='event',
                related_obj=event
            )

    @staticmethod
    def notify_schedule_change(schedule):
        """Notifier un changement d'emploi du temps"""
        # Notifier les étudiants concernés par ce cours
        students = User.objects.filter(
            role='student',
            filiere=schedule.course.filiere,
            annee=schedule.course.annee
        )

        for student in students:
            NotificationService.create_notification(
                user=student,
                title="Changement d'emploi du temps",
                message=f"Modification : {schedule.course.code} le {schedule.get_day_display()} {schedule.start_time}-{schedule.end_time}",
                notif_type='system',
                related_obj=schedule
            )