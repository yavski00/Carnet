from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .entry_types import group_by_type
from .models import HealthRecord, Alert
from .forms import MedicalEntryForm
from .permissions import patient_required, staff_required
from .qr import build_qr_context


@login_required
def dashboard(request):
    if request.user.is_staff:
        return render(request, 'records/staff_dashboard.html')

    health_record = request.user.health_record
    context = {
        'record': health_record,
        'entries': health_record.entries.all(),
        'alerts': request.user.alerts.filter(is_read=False),
        **build_qr_context(request, health_record),
    }
    return render(request, 'records/dashboard.html', context)


@patient_required
def medical_records(request):
    """Patient's full medical records page."""
    entries = request.user.health_record.entries.all()
    context = {
        'record': request.user.health_record,
        'entries': entries,
        'entry_groups': group_by_type(entries),
    }
    return render(request, 'records/medical_records.html', context)


@patient_required
def notifications(request):
    """Patient notifications page — marks all as read on visit."""
    all_alerts = request.user.alerts.all()
    unread_count = all_alerts.filter(is_read=False).count()
    # Mark all as read
    all_alerts.filter(is_read=False).update(is_read=True)
    context = {
        'alerts': all_alerts,
        'unread_count': unread_count,
    }
    return render(request, 'records/notifications.html', context)


@patient_required
def qr_code(request):
    """Patient's QR code page."""
    health_record = request.user.health_record
    context = {
        'record': health_record,
        **build_qr_context(request, health_record),
    }
    return render(request, 'records/qr_code.html', context)


@staff_required
def scan_record(request, uuid):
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

    context = {
        'patient': patient,
        'form': form,
        'entries': health_record.entries.order_by('entry_type', '-created_at'),
        'uuid': uuid,
    }
    return render(request, 'records/scan.html', context)


@staff_required
def qr_scanner(request):
    return render(request, 'records/qr_scanner.html')
