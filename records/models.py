from django.db import models
from django.contrib.auth.models import User 
import uuid 

from .entry_types import ENTRY_TYPE_CHOICES 



class HealthRecord(models.Model):
    patient = models.OneToOneField(User, on_delete=models.CASCADE, related_name='health_record')
    qr_code_uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Record for {self.patient.username}"

class MedicalEntry(models.Model):
    ENTRY_TYPES = ENTRY_TYPE_CHOICES
    health_record = models.ForeignKey(HealthRecord, on_delete=models.CASCADE, related_name='entries')
    entry_type = models.CharField(max_length=20, choices=ENTRY_TYPES)
    title = models.CharField(max_length=255) 
    description = models.TextField(blank=True)
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='added_entries')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_entry_type_display()} - {self.title}"

class Alert(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Alert for {self.patient.username}"
