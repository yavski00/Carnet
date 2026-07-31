import uuid as uuid_lib

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import MedicalEntryForm
from .models import Alert, HealthRecord, MedicalEntry


class HealthRecordSignalTests(TestCase):
    def test_health_record_created_for_new_patient(self):
        user = User.objects.create_user(username='patient', password='pw')
        self.assertTrue(HealthRecord.objects.filter(patient=user).exists())

    def test_no_health_record_for_staff_user(self):
        staff = User.objects.create_user(username='doctor', password='pw', is_staff=True)
        self.assertFalse(HealthRecord.objects.filter(patient=staff).exists())

    def test_no_duplicate_record_on_update(self):
        user = User.objects.create_user(username='patient', password='pw')
        user.first_name = 'Jean'
        user.save()
        self.assertEqual(HealthRecord.objects.filter(patient=user).count(), 1)


class ModelStrTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(username='patient', password='pw')
        self.record = self.patient.health_record

    def test_health_record_str(self):
        self.assertEqual(str(self.record), 'Record for patient')

    def test_health_record_has_uuid(self):
        self.assertIsInstance(self.record.qr_code_uuid, uuid_lib.UUID)

    def test_medical_entry_str(self):
        entry = MedicalEntry.objects.create(
            health_record=self.record, entry_type='allergy', title='Pollen'
        )
        self.assertEqual(str(entry), 'Allergie - Pollen')

    def test_medical_entry_added_by_set_null_on_user_delete(self):
        doctor = User.objects.create_user(username='doctor', password='pw', is_staff=True)
        entry = MedicalEntry.objects.create(
            health_record=self.record, entry_type='vaccine', title='Grippe', added_by=doctor
        )
        doctor.delete()
        entry.refresh_from_db()
        self.assertIsNone(entry.added_by)

    def test_alert_str_and_default_unread(self):
        alert = Alert.objects.create(patient=self.patient, message='Nouvelle entrée')
        self.assertEqual(str(alert), 'Alert for patient')
        self.assertFalse(alert.is_read)


class MedicalEntryFormTests(TestCase):
    def test_valid_data(self):
        form = MedicalEntryForm(
            data={'entry_type': 'disease', 'title': 'Diabète', 'description': 'Type 2'}
        )
        self.assertTrue(form.is_valid())

    def test_description_is_optional(self):
        form = MedicalEntryForm(data={'entry_type': 'disease', 'title': 'Diabète'})
        self.assertTrue(form.is_valid())

    def test_title_required(self):
        form = MedicalEntryForm(data={'entry_type': 'disease', 'title': ''})
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)

    def test_invalid_entry_type(self):
        form = MedicalEntryForm(data={'entry_type': 'unknown', 'title': 'X'})
        self.assertFalse(form.is_valid())
        self.assertIn('entry_type', form.errors)


class PatientViewTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(username='patient', password='pw')
        self.record = self.patient.health_record
        self.client.force_login(self.patient)

    def test_dashboard_shows_qr_and_entries(self):
        MedicalEntry.objects.create(
            health_record=self.record, entry_type='disease', title='Asthme'
        )
        Alert.objects.create(patient=self.patient, message='Coucou')
        response = self.client.get(reverse('records:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'records/dashboard.html')
        self.assertTrue(response.context['qr_image'].startswith('data:image/png;base64,'))
        self.assertIn(str(self.record.qr_code_uuid), response.context['scan_url'])
        self.assertEqual(list(response.context['entries']), list(self.record.entries.all()))
        self.assertEqual(response.context['alerts'].count(), 1)

    def test_dashboard_alerts_exclude_read(self):
        Alert.objects.create(patient=self.patient, message='Lu', is_read=True)
        response = self.client.get(reverse('records:dashboard'))
        self.assertEqual(response.context['alerts'].count(), 0)

    def test_medical_records_groups_entries_by_type(self):
        for entry_type in ('disease', 'allergy', 'vaccine', 'antecedent'):
            MedicalEntry.objects.create(
                health_record=self.record, entry_type=entry_type, title=entry_type
            )
        response = self.client.get(reverse('records:medical_records'))
        self.assertEqual(response.status_code, 200)
        for key in ('diseases', 'allergies', 'vaccines', 'antecedents'):
            self.assertEqual(response.context[key].count(), 1)

    def test_notifications_marks_alerts_as_read(self):
        Alert.objects.create(patient=self.patient, message='A')
        Alert.objects.create(patient=self.patient, message='B')
        response = self.client.get(reverse('records:notifications'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['unread_count'], 2)
        self.assertFalse(Alert.objects.filter(patient=self.patient, is_read=False).exists())

    def test_qr_code_page(self):
        response = self.client.get(reverse('records:qr_code'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'records/qr_code.html')
        self.assertTrue(response.context['qr_image'].startswith('data:image/png;base64,'))

    def test_patient_cannot_scan_record(self):
        response = self.client.get(
            reverse('records:scan_record', args=[self.record.qr_code_uuid])
        )
        self.assertEqual(response.status_code, 403)

    def test_patient_cannot_open_scanner(self):
        response = self.client.get(reverse('records:qr_scanner'))
        self.assertEqual(response.status_code, 403)


class AnonymousAccessTests(TestCase):
    def test_views_require_login(self):
        for name in ('dashboard', 'medical_records', 'notifications', 'qr_code', 'qr_scanner'):
            response = self.client.get(reverse(f'records:{name}'))
            self.assertRedirects(
                response, f"{reverse('users:login')}?next={reverse(f'records:{name}')}"
            )


class StaffViewTests(TestCase):
    def setUp(self):
        self.doctor = User.objects.create_user(
            username='doctor', password='pw', first_name='Alice', last_name='Martin', is_staff=True
        )
        self.patient = User.objects.create_user(username='patient', password='pw')
        self.record = self.patient.health_record
        self.client.force_login(self.doctor)

    def test_staff_dashboard(self):
        response = self.client.get(reverse('records:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'records/staff_dashboard.html')

    def test_staff_redirected_from_patient_pages(self):
        for name in ('medical_records', 'notifications', 'qr_code'):
            response = self.client.get(reverse(f'records:{name}'))
            self.assertRedirects(response, reverse('records:dashboard'))

    def test_scanner_page_accessible(self):
        response = self.client.get(reverse('records:qr_scanner'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'records/qr_scanner.html')

    def test_scan_record_get(self):
        response = self.client.get(
            reverse('records:scan_record', args=[self.record.qr_code_uuid])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['patient'], self.patient)
        self.assertIsInstance(response.context['form'], MedicalEntryForm)

    def test_scan_record_unknown_uuid_returns_404(self):
        response = self.client.get(
            reverse('records:scan_record', args=[uuid_lib.uuid4()])
        )
        self.assertEqual(response.status_code, 404)

    def test_scan_record_post_creates_entry_and_alert(self):
        url = reverse('records:scan_record', args=[self.record.qr_code_uuid])
        response = self.client.post(
            url, {'entry_type': 'allergy', 'title': 'Pénicilline', 'description': 'Grave'}
        )
        self.assertRedirects(response, url)
        entry = MedicalEntry.objects.get()
        self.assertEqual(entry.health_record, self.record)
        self.assertEqual(entry.added_by, self.doctor)
        alert = Alert.objects.get(patient=self.patient)
        self.assertIn('Alice Martin', alert.message)
        self.assertIn('Pénicilline', alert.message)

    def test_scan_record_post_invalid_form(self):
        url = reverse('records:scan_record', args=[self.record.qr_code_uuid])
        response = self.client.post(url, {'entry_type': 'allergy', 'title': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MedicalEntry.objects.exists())
        self.assertFalse(Alert.objects.exists())
        self.assertTrue(response.context['form'].errors)

    def test_alert_uses_username_when_no_full_name(self):
        self.doctor.first_name = ''
        self.doctor.last_name = ''
        self.doctor.save()
        url = reverse('records:scan_record', args=[self.record.qr_code_uuid])
        self.client.post(url, {'entry_type': 'vaccine', 'title': 'Grippe'})
        self.assertIn('doctor', Alert.objects.get().message)
