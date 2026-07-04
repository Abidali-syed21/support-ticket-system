import logging

from django.core.mail import send_mail
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Comment, Ticket

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Ticket)
def notify_on_ticket_created(sender, instance, created, **kwargs):
    if created:
        logger.info("New ticket created: %s", instance.ticket_number)
        _send_email(
            subject=f"[{instance.ticket_number}] Ticket received",
            message=(
                f"Hi {instance.customer.first_name or instance.customer.username},\n\n"
                f"Your support ticket '{instance.title}' has been received. "
                f"We'll get back to you soon.\n\nTicket: {instance.ticket_number}"
            ),
            recipient=instance.customer.email,
        )


@receiver(post_save, sender=Comment)
def notify_on_new_comment(sender, instance, created, **kwargs):
    if created and not instance.is_internal:
        ticket = instance.ticket
        # Notify the customer only when an agent/admin replies (not their own comment).
        if instance.author_id != ticket.customer_id:
            _send_email(
                subject=f"[{ticket.ticket_number}] New reply on your ticket",
                message=f"{instance.author.username} replied:\n\n{instance.message}",
                recipient=ticket.customer.email,
            )


def _send_email(subject, message, recipient):
    if not recipient:
        return
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=True)
    except Exception:  # pragma: no cover
        logger.exception("Failed to send notification email")
