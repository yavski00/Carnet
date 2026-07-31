from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from records.models import HealthRecord

from .forms import PatientSignUpForm


VALID_DATA = {
    'username': 'patient',
    'first_name': 'Jean',
    'last_name': 'Dupont',
    'email': 'jean@example.com',
    'password1': 'sup3r-s3cret-pw',
    'password2': 'sup3r-s3cret-pw',
}


class PatientSignUpFormTests(TestCase):
    def test_valid_form_saves_non_staff_user(self):
        form = PatientSignUpForm(data=VALID_DATA)
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertFalse(user.is_staff)
        self.assertEqual(user.first_name, 'Jean')
        self.assertEqual(user.email, 'jean@example.com')
        self.assertTrue(user.check_password('sup3r-s3cret-pw'))

    def test_save_without_commit_does_not_persist(self):
        form = PatientSignUpForm(data=VALID_DATA)
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save(commit=False)
        self.assertIsNone(user.pk)
        self.assertFalse(User.objects.filter(username='patient').exists())

    def test_required_fields(self):
        form = PatientSignUpForm(data={})
        self.assertFalse(form.is_valid())
        for field in ('username', 'first_name', 'last_name', 'email'):
            self.assertIn(field, form.errors)

    def test_invalid_email(self):
        form = PatientSignUpForm(data={**VALID_DATA, 'email': 'not-an-email'})
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_password_mismatch(self):
        form = PatientSignUpForm(data={**VALID_DATA, 'password2': 'different-pw'})
        self.assertFalse(form.is_valid())
        self.assertIn('password2', form.errors)

    def test_duplicate_username(self):
        User.objects.create_user(username='patient', password='pw')
        form = PatientSignUpForm(data=VALID_DATA)
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)


class SignUpViewTests(TestCase):
    def test_get_renders_form(self):
        response = self.client.get(reverse('users:signup'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/signup.html')
        self.assertIsInstance(response.context['form'], PatientSignUpForm)

    def test_post_creates_user_record_and_logs_in(self):
        response = self.client.post(reverse('users:signup'), VALID_DATA)
        self.assertRedirects(response, reverse('records:dashboard'))
        user = User.objects.get(username='patient')
        self.assertTrue(HealthRecord.objects.filter(patient=user).exists())
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_post_shows_success_message(self):
        response = self.client.post(reverse('users:signup'), VALID_DATA, follow=True)
        messages = [str(m) for m in response.context['messages']]
        self.assertTrue(any('Jean' in m for m in messages))

    def test_post_invalid_redisplays_form(self):
        response = self.client.post(
            reverse('users:signup'), {**VALID_DATA, 'password2': 'mismatch'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='patient').exists())


class AuthUrlTests(TestCase):
    def test_login_page_renders(self):
        response = self.client.get(reverse('users:login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/login.html')

    def test_login_success_redirects_to_dashboard(self):
        User.objects.create_user(username='patient', password='sup3r-s3cret-pw')
        response = self.client.post(
            reverse('users:login'), {'username': 'patient', 'password': 'sup3r-s3cret-pw'}
        )
        self.assertRedirects(response, reverse('records:dashboard'))

    def test_logout_redirects_to_login(self):
        User.objects.create_user(username='patient', password='pw')
        self.client.force_login(User.objects.get(username='patient'))
        response = self.client.post(reverse('users:logout'))
        self.assertRedirects(response, reverse('users:login'))
        self.assertNotIn('_auth_user_id', self.client.session)
