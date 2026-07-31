import logging

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User

from .models import HealthRecord

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def create_health_record(sender, instance, created, **kwargs):
    if not created or getattr(instance, 'is_staff', False):
        return
    try:
        # get_or_create keeps this idempotent so a re-run never raises an
        # IntegrityError on the OneToOne relation.
        _, was_created = HealthRecord.objects.get_or_create(patient=instance)
    except Exception:
        # Don't swallow this silently: a patient without a health record is a
        # broken state, so log it with a traceback and re-raise so the caller
        # (e.g. signup) fails loudly instead of leaving an orphaned user.
        logger.exception(
            "Failed to create HealthRecord for user %s (id=%s)",
            instance.username,
            instance.pk,
        )
        raise
    if not was_created:
        logger.warning(
            "HealthRecord already existed for newly-created user %s (id=%s).",
            instance.username,
            instance.pk,
        )
