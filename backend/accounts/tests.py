from django.core import mail
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


class RegisterAPITests(TestCase):
    """POST /api/accounts/register/"""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/accounts/register/'
        self.payload = {
            'email': 'newuser@example.com',
            'password': 'Strong-Passw0rd!',
            'password2': 'Strong-Passw0rd!',
            'first_name': 'New',
            'last_name': 'User',
        }

    def test_register_success_returns_tokens_and_sends_verification(self):
        response = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['email'], 'newuser@example.com')

        user = User.objects.get(email='newuser@example.com')
        self.assertFalse(user.is_email_verified)

        # A verification email went out
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Verify your email', mail.outbox[0].subject)
        self.assertIn(user.email, mail.outbox[0].to)

    def test_register_password_mismatch(self):
        self.payload['password2'] = 'different'
        response = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(email='newuser@example.com').exists())

    def test_register_duplicate_email(self):
        User.objects.create_user(email='newuser@example.com', username='newuser', password='Whatever-123!')
        response = self.client.post(self.url, self.payload, format='json')
        self.assertEqual(response.status_code, 400)


class LoginAPITests(TestCase):
    """POST /api/accounts/login/"""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/accounts/login/'
        self.user = User.objects.create_user(
            email='login@example.com', username='login', password='Whatever-123!'
        )

    def test_login_success(self):
        response = self.client.post(
            self.url,
            {'email': 'login@example.com', 'password': 'Whatever-123!'},
            format='json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)
        self.assertEqual(response.data['user']['email'], 'login@example.com')

    def test_login_wrong_password(self):
        response = self.client.post(
            self.url,
            {'email': 'login@example.com', 'password': 'nope'},
            format='json'
        )
        self.assertEqual(response.status_code, 401)

    def test_login_unknown_email(self):
        response = self.client.post(
            self.url,
            {'email': 'ghost@example.com', 'password': 'nope'},
            format='json'
        )
        self.assertEqual(response.status_code, 401)


class ProfileTests(TestCase):
    """GET/PATCH /api/accounts/profile/ and the /api/auth/user/ alias"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='profile@example.com', username='profile', password='Whatever-123!'
        )

    def _authenticate(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

    def test_profile_requires_authentication(self):
        response = self.client.get('/api/accounts/profile/')
        self.assertEqual(response.status_code, 401)

    def test_profile_returns_user(self):
        self._authenticate()
        response = self.client.get('/api/accounts/profile/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['email'], 'profile@example.com')

    def test_auth_user_alias_works(self):
        # base.html calls /api/auth/user/
        self._authenticate()
        response = self.client.get('/api/auth/user/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['email'], 'profile@example.com')

    def test_profile_patch_updates_names(self):
        self._authenticate()
        response = self.client.patch(
            '/api/accounts/profile/',
            {'first_name': 'Updated'}, format='json'
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')


class VerifyEmailTests(TestCase):
    """POST /api/accounts/verify-email/ and /resend-verification/"""

    def setUp(self):
        self.client = APIClient()

    def _register(self):
        response = self.client.post(
            '/api/accounts/register/',
            {
                'email': 'verify@example.com',
                'password': 'Strong-Passw0rd!',
                'password2': 'Strong-Passw0rd!',
            },
            format='json'
        )
        self.assertEqual(response.status_code, 201)
        return User.objects.get(email='verify@example.com')

    def _token_from_outbox(self):
        # Link format: {FRONTEND_URL}/#/verify?token=<token> - the token is
        # followed by a newline, so take everything up to the next whitespace
        body = mail.outbox[-1].body
        return body.split('token=')[1].split()[0]

    def test_verify_email_success(self):
        user = self._register()
        self.assertFalse(user.is_email_verified)

        token = self._token_from_outbox()
        response = self.client.post(
            '/api/accounts/verify-email/', {'token': token}, format='json'
        )
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_email_verified)

    def test_verify_email_invalid_token(self):
        response = self.client.post(
            '/api/accounts/verify-email/',
            {'token': 'not-a-real-token'}, format='json'
        )
        self.assertEqual(response.status_code, 400)

    def test_verify_email_missing_token(self):
        response = self.client.post('/api/accounts/verify-email/', {}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_resend_verification(self):
        user = self._register()
        initial_count = len(mail.outbox)

        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        response = self.client.post('/api/accounts/resend-verification/', format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), initial_count + 1)

    def test_resend_verification_already_verified(self):
        user = self._register()
        user.is_email_verified = True
        user.save()

        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        response = self.client.post('/api/accounts/resend-verification/', format='json')
        self.assertEqual(response.status_code, 200)


class LogoutTests(TestCase):
    """POST /api/accounts/logout/"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='logout@example.com', username='logout', password='Whatever-123!'
        )

    def test_logout_blacklists_refresh_token(self):
        refresh = RefreshToken.for_user(self.user)
        response = self.client.post(
            '/api/accounts/logout/', {'refresh': str(refresh)}, format='json'
        )
        self.assertEqual(response.status_code, 200)

        # The same refresh token can no longer be used to get a new access token
        response = self.client.post(
            '/api/accounts/token/refresh/', {'refresh': str(refresh)}, format='json'
        )
        self.assertEqual(response.status_code, 401)

    def test_logout_requires_refresh_token(self):
        response = self.client.post('/api/accounts/logout/', {}, format='json')
        self.assertEqual(response.status_code, 400)
