from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Alert, HealthRecord, MedicalEntry


class HealthRecordSignalTests(TestCase):
    def test_record_created_for_patient(self):
        user = User.objects.create_user(username='patient', password='pw')
        self.assertTrue(HealthRecord.objects.filter(patient=user).exists())

    def test_no_record_for_staff(self):
        staff = User.objects.create_user(username='doc', password='pw', is_staff=True)
        self.assertFalse(HealthRecord.objects.filter(patient=staff).exists())

    def test_signal_is_idempotent(self):
        user = User.objects.create_user(username='patient', password='pw')
        # Re-saving with created=True (simulated) must not raise on the OneToOne.
        from records.signals import create_health_record
        create_health_record(sender=User, instance=user, created=True)
        self.assertEqual(HealthRecord.objects.filter(patient=user).count(), 1)


class MissingRecordRecoveryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='patient', password='pw')
        self.client.force_login(self.user)

    def test_dashboard_recovers_when_record_missing(self):
        HealthRecord.objects.filter(patient=self.user).delete()
        response = self.client.get(reverse('records:dashboard'))
        self.assertEqual(response.status_code, 200)
        # Record is recreated on demand instead of raising a 500.
        self.assertTrue(HealthRecord.objects.filter(patient=self.user).exists())

    def test_medical_records_recovers_when_record_missing(self):
        HealthRecord.objects.filter(patient=self.user).delete()
        response = self.client.get(reverse('records:medical_records'))
        self.assertEqual(response.status_code, 200)

    def test_qr_code_recovers_when_record_missing(self):
        HealthRecord.objects.filter(patient=self.user).delete()
        response = self.client.get(reverse('records:qr_code'))
        self.assertEqual(response.status_code, 200)


class QRFallbackTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='patient', password='pw')
        self.client.force_login(self.user)

    def test_dashboard_renders_when_qr_generation_fails(self):
        with mock.patch('records.views.qrcode.QRCode', side_effect=RuntimeError('boom')):
            response = self.client.get(reverse('records:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context['qr_image'])


class ScanRecordAtomicityTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user(username='patient', password='pw')
        self.staff = User.objects.create_user(username='doc', password='pw', is_staff=True)
        self.record = HealthRecord.objects.get(patient=self.patient)
        self.client.force_login(self.staff)
        self.url = reverse('records:scan_record', args=[self.record.qr_code_uuid])

    def _post(self):
        return self.client.post(self.url, {
            'entry_type': 'disease',
            'title': 'Test',
            'description': 'Desc',
        })

    def test_successful_post_creates_entry_and_alert(self):
        response = self._post()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(MedicalEntry.objects.filter(health_record=self.record).count(), 1)
        self.assertEqual(Alert.objects.filter(patient=self.patient).count(), 1)

    def test_entry_not_persisted_when_alert_creation_fails(self):
        with mock.patch('records.views.Alert.objects.create', side_effect=RuntimeError('boom')):
            response = self._post()
        # Page re-renders (no redirect) and neither row is persisted.
        self.assertEqual(response.status_code, 200)
        self.assertEqual(MedicalEntry.objects.filter(health_record=self.record).count(), 0)
        self.assertEqual(Alert.objects.filter(patient=self.patient).count(), 0)
