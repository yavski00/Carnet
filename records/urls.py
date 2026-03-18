from django.urls import path
from . import views

app_name = 'records'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('dossier/', views.medical_records, name='medical_records'),
    path('notifications/', views.notifications, name='notifications'),
    path('qr-code/', views.qr_code, name='qr_code'),
    path('scanner/', views.qr_scanner, name='qr_scanner'),
    path('scan/<uuid:uuid>/', views.scan_record, name='scan_record'),
]
