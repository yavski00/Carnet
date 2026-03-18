import base64
import qrcode
from io import BytesIO
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.http import HttpResponseForbidden
from django.contrib import messages
from .models import HealthRecord, MedicalEntry, Alert
from .forms import MedicalEntryForm


def _generate_qr(request, health_record):
    """Helper: generate base64 QR code image for patient's scan URL."""
    scan_url = request.build_absolute_uri(
        reverse('records:scan_record', args=[health_record.qr_code_uuid])
    )
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(scan_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode(), scan_url


@login_required
def dashboard(request):
    if request.user.is_staff:
        return render(request, 'records/staff_dashboard.html')

    health_record = request.user.health_record
    entries = health_record.entries.all().order_by('-created_at')
    alerts = request.user.alerts.filter(is_read=False).order_by('-created_at')
    qr_image_base64, scan_url = _generate_qr(request, health_record)

    context = {
        'record': health_record,
        'entries': entries,
        'alerts': alerts,
        'qr_image': f"data:image/png;base64,{qr_image_base64}",
        'scan_url': scan_url,
    }
    return render(request, 'records/dashboard.html', context)


@login_required
def medical_records(request):
    """Patient's full medical records page."""
    if request.user.is_staff:
        return redirect('records:dashboard')
    health_record = request.user.health_record
    entries = health_record.entries.all().order_by('-created_at')
    context = {
        'record': health_record,
        'entries': entries,
        'diseases': entries.filter(entry_type='disease'),
        'allergies': entries.filter(entry_type='allergy'),
        'vaccines': entries.filter(entry_type='vaccine'),
        'antecedents': entries.filter(entry_type='antecedent'),
    }
    return render(request, 'records/medical_records.html', context)


@login_required
def notifications(request):
    """Patient notifications page — marks all as read on visit."""
    if request.user.is_staff:
        return redirect('records:dashboard')
    all_alerts = request.user.alerts.all().order_by('-created_at')
    unread_count = all_alerts.filter(is_read=False).count()
    # Mark all as read
    all_alerts.filter(is_read=False).update(is_read=True)
    context = {
        'alerts': all_alerts,
        'unread_count': unread_count,
    }
    return render(request, 'records/notifications.html', context)


@login_required
def qr_code(request):
    """Patient's QR code page."""
    if request.user.is_staff:
        return redirect('records:dashboard')
    health_record = request.user.health_record
    qr_image_base64, scan_url = _generate_qr(request, health_record)
    context = {
        'record': health_record,
        'qr_image': f"data:image/png;base64,{qr_image_base64}",
        'scan_url': scan_url,
    }
    return render(request, 'records/qr_code.html', context)


@login_required
def scan_record(request, uuid):
    if not request.user.is_staff:
        return HttpResponseForbidden("Accès réservé aux professionnels de la santé.")

    health_record = get_object_or_404(HealthRecord, qr_code_uuid=uuid)
    patient = health_record.patient

    if request.method == 'POST':
        form = MedicalEntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.health_record = health_record
            entry.added_by = request.user
            entry.save()
            Alert.objects.create(
                patient=patient,
                message=f"Le Dr. {request.user.get_full_name() or request.user.username} a ajouté une nouvelle entrée : {entry.get_entry_type_display()} - {entry.title}."
            )
            messages.success(request, "L'entrée médicale a été ajoutée avec succès.")
            return redirect('records:scan_record', uuid=uuid)
    else:
        form = MedicalEntryForm()

    entries = health_record.entries.all().order_by('entry_type', '-created_at')
    context = {
        'patient': patient,
        'form': form,
        'entries': entries,
        'uuid': uuid,
    }
    return render(request, 'records/scan.html', context)


@login_required
def qr_scanner(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Accès réservé aux professionnels de la santé.")
    return render(request, 'records/qr_scanner.html')
