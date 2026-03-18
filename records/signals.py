from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User 
from .models import HealthRecord

@receiver(post_save, sender=User)
def create_health_record(sender, instance, created, **kwargs):
    if created and not getattr(instance, 'is_staff', False):
        HealthRecord.objects.create(patient=instance)
