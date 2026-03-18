from django.contrib import admin
from .models import *

admin.site.register(HealthRecord)
admin.site.register(MedicalEntry)
admin.site.register(Alert)   