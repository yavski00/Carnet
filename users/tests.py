from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class SignUpTests(TestCase):
    def test_signup_page_renders(self):
        self.assertEqual(self.client.get(reverse('users:signup')).status_code, 200)

    def test_login_page_renders(self):
        self.assertEqual(self.client.get(reverse('users:login')).status_code, 200)

    def test_landing_page_renders(self):
        self.assertEqual(self.client.get(reverse('landing')).status_code, 200)

    def test_signup_creates_patient_with_health_record(self):
        response = self.client.post(reverse('users:signup'), {
            'username': 'sophie',
            'first_name': 'Sophie',
            'last_name': 'Martin',
            'email': 'sophie@example.com',
            'password1': 'sup3r-s3cret-pw',
            'password2': 'sup3r-s3cret-pw',
        })
        self.assertRedirects(response, reverse('records:dashboard'))
        user = User.objects.get(username='sophie')
        self.assertFalse(user.is_staff)
        self.assertIsNotNone(user.health_record)

    def test_signup_shows_field_errors(self):
        response = self.client.post(reverse('users:signup'), {
            'username': 'sophie',
            'first_name': 'Sophie',
            'last_name': 'Martin',
            'email': 'sophie@example.com',
            'password1': 'pw',
            'password2': 'other',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='sophie').exists())
        self.assertContains(response, 'text-red-600')
