from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Alert, MedicalEntry


class RecordsViewTests(TestCase):
    def setUp(self):
        self.patient = User.objects.create_user('patient', password='pw', first_name='Sophie')
        self.doctor = User.objects.create_user('doctor', password='pw', is_staff=True, last_name='House')
        self.record = self.patient.health_record
        for entry_type, _label in MedicalEntry.ENTRY_TYPES:
            MedicalEntry.objects.create(
                health_record=self.record,
                entry_type=entry_type,
                title=f"{entry_type} title",
                added_by=self.doctor,
            )
        Alert.objects.create(patient=self.patient, message="Nouvelle entrée")

    def test_patient_pages_render(self):
        self.client.force_login(self.patient)
        for name in ['dashboard', 'medical_records', 'notifications', 'qr_code']:
            with self.subTest(view=name):
                response = self.client.get(reverse(f'records:{name}'))
                self.assertEqual(response.status_code, 200)

    def test_medical_records_lists_every_type(self):
        self.client.force_login(self.patient)
        response = self.client.get(reverse('records:medical_records'))
        for _value, label in MedicalEntry.ENTRY_TYPES:
            self.assertContains(response, label)

    def test_notifications_marks_alerts_as_read(self):
        self.client.force_login(self.patient)
        self.client.get(reverse('records:notifications'))
        self.assertFalse(self.patient.alerts.filter(is_read=False).exists())

    def test_patient_only_pages_redirect_staff(self):
        self.client.force_login(self.doctor)
        for name in ['medical_records', 'notifications', 'qr_code']:
            with self.subTest(view=name):
                response = self.client.get(reverse(f'records:{name}'))
                self.assertRedirects(response, reverse('records:dashboard'))

    def test_staff_only_pages_forbidden_for_patients(self):
        self.client.force_login(self.patient)
        for url in [
            reverse('records:qr_scanner'),
            reverse('records:scan_record', args=[self.record.qr_code_uuid]),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_scan_page_add_entry_creates_alert(self):
        self.client.force_login(self.doctor)
        url = reverse('records:scan_record', args=[self.record.qr_code_uuid])
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {
            'entry_type': 'allergy',
            'title': 'Pénicilline',
            'description': '',
        })
        self.assertRedirects(response, url)
        self.assertTrue(self.record.entries.filter(title='Pénicilline').exists())
        self.assertTrue(self.patient.alerts.filter(message__contains='Pénicilline').exists())

    def test_anonymous_users_are_redirected_to_login(self):
        response = self.client.get(reverse('records:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('users:login'), response['Location'])
