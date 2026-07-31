import base64
import logging
import qrcode
from io import BytesIO
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.urls import reverse
from django.http import HttpResponseForbidden
from django.contrib import messages
from .models import HealthRecord, MedicalEntry, Alert
from .forms import MedicalEntryForm

logger = logging.getLogger(__name__)


def _get_patient_health_record(user):
    """Return the patient's HealthRecord, creating it if it is missing.

    Accessing ``user.health_record`` directly raises ``RelatedObjectDoesNotExist``
    when the record does not exist (for example if the creation signal did not
    run), which surfaces as an opaque HTTP 500. Every patient is expected to
    have exactly one record, so we recover by creating it and log a warning so
    the underlying gap (a missing signal run) is not silently hidden.
    """
    record, created = HealthRecord.objects.get_or_create(patient=user)
    if created:
        logger.warning(
            "HealthRecord was missing for patient %s (id=%s) and had to be "
            "created on demand; the post_save signal may not have run.",
            user.username,
            user.pk,
        )
    return record


def _generate_qr(request, health_record):
    """Helper: generate base64 QR code image for patient's scan URL.

    Returns ``(base64_png, scan_url)``. If QR rendering fails the base64 image
    is ``None`` so callers can degrade gracefully instead of returning a 500;
    the failure is logged rather than swallowed silently.
    """
    scan_url = request.build_absolute_uri(
        reverse('records:scan_record', args=[health_record.qr_code_uuid])
    )
    try:
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(scan_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode(), scan_url
    except Exception:
        logger.exception("Failed to generate QR code for scan URL %s", scan_url)
        return None, scan_url


@login_required
def dashboard(request):
    if request.user.is_staff:
        return render(request, 'records/staff_dashboard.html')

    health_record = _get_patient_health_record(request.user)
    entries = health_record.entries.all().order_by('-created_at')
    alerts = request.user.alerts.filter(is_read=False).order_by('-created_at')
    qr_image_base64, scan_url = _generate_qr(request, health_record)

    context = {
        'record': health_record,
        'entries': entries,
        'alerts': alerts,
        'qr_image': f"data:image/png;base64,{qr_image_base64}" if qr_image_base64 else None,
        'scan_url': scan_url,
    }
    return render(request, 'records/dashboard.html', context)


@login_required
def medical_records(request):
    """Patient's full medical records page."""
    if request.user.is_staff:
        return redirect('records:dashboard')
    health_record = _get_patient_health_record(request.user)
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
    health_record = _get_patient_health_record(request.user)
    qr_image_base64, scan_url = _generate_qr(request, health_record)
    context = {
        'record': health_record,
        'qr_image': f"data:image/png;base64,{qr_image_base64}" if qr_image_base64 else None,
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
            try:
                # Save the entry and its notification atomically so we never
                # persist an entry without alerting the patient (or vice versa).
                with transaction.atomic():
                    entry.save()
                    Alert.objects.create(
                        patient=patient,
                        message=f"Le Dr. {request.user.get_full_name() or request.user.username} a ajouté une nouvelle entrée : {entry.get_entry_type_display()} - {entry.title}."
                    )
            except Exception:
                logger.exception(
                    "Failed to save medical entry for patient %s (id=%s) by user %s",
                    patient.username,
                    patient.pk,
                    request.user.username,
                )
                messages.error(request, "Une erreur est survenue lors de l'enregistrement de l'entrée. Veuillez réessayer.")
            else:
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
