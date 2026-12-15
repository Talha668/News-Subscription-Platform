import hashlib
import hmac
import json
from decimal import Decimal
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from payments.models import PaymentTransaction
from subscriptions.models import Plan, Subscription
from webhooks.models import WebhookEvent

WEBHOOK_SECRET = 'test-webhook-secret'


def sign_payload(body: bytes) -> str:
    return hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()


def ls_payload(event_name, obj_id, attributes, user=None):
    """Build a Lemon Squeezy-style webhook payload."""
    payload = {
        'meta': {'event_name': event_name},
        'data': {'type': event_name, 'id': obj_id, 'attributes': attributes},
    }
    if user is not None:
        payload['meta']['custom_data'] = {'user_id': str(user.id)}
    return json.dumps(payload).encode()


@override_settings(LEMON_SQUEEZY_WEBHOOK_SECRET=WEBHOOK_SECRET)
class PlansEndpointTests(TestCase):
    """GET /api/payments/plans/"""

    def setUp(self):
        self.client = APIClient()
        Plan.objects.create(
            name='Premium', price=Decimal('9.99'), interval='month',
            lemon_squeezy_variant_id='var-premium', tier='premium', is_active=True,
        )
        Plan.objects.create(
            name='Pro', price=Decimal('29.99'), interval='month',
            lemon_squeezy_variant_id='var-pro', tier='pro', is_active=True,
        )

    def test_lists_active_plans_without_auth(self):
        response = self.client.get('/api/payments/plans/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)

    def test_current_subscription_requires_auth(self):
        response = self.client.get('/api/payments/current-subscription/')
        self.assertEqual(response.status_code, 401)

    def test_current_subscription_no_active_sub(self):
        user = User.objects.create_user(email='sub@example.com', username='sub', password='Whatever-123!')
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        response = self.client.get('/api/payments/current-subscription/')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['has_active_subscription'])

    def test_current_subscription_with_active_sub(self):
        user = User.objects.create_user(email='sub@example.com', username='sub', password='Whatever-123!')
        plan = Plan.objects.get(lemon_squeezy_variant_id='var-premium')
        Subscription.objects.create(
            user=user, plan=plan, lemon_squeezy_subscription_id='sub-42',
            status='active',
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timezone.timedelta(days=30),
        )
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
        response = self.client.get('/api/payments/current-subscription/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['has_active_subscription'])
        self.assertEqual(response.data['subscription']['plan_details']['name'], 'Premium')


@override_settings(LEMON_SQUEEZY_WEBHOOK_SECRET=WEBHOOK_SECRET)
class SubscriptionWebhookTests(TestCase):
    """POST /api/payments/webhook/ - Lemon Squeezy events"""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/payments/webhook/'
        self.user = User.objects.create_user(
            email='buyer@example.com', username='buyer', password='Whatever-123!'
        )
        self.plan = Plan.objects.create(
            name='Premium', price=Decimal('49.99'), interval='month',
            lemon_squeezy_variant_id='var-premium', tier='premium', is_active=True,
        )

    def _post(self, payload: bytes, signature=None):
        return self.client.post(
            self.url,
            data=payload,
            content_type='application/json',
            HTTP_X_SIGNATURE=signature if signature is not None else sign_payload(payload),
        )

    def test_invalid_signature_rejected(self):
        payload = ls_payload('order_created', 'order-1', {'total': 4999})
        response = self._post(payload, signature='bad-signature')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(PaymentTransaction.objects.count(), 0)

    def test_missing_signature_rejected(self):
        payload = ls_payload('order_created', 'order-1', {'total': 4999})
        response = self.client.post(self.url, data=payload, content_type='application/json')
        self.assertEqual(response.status_code, 401)

    def test_order_created_stores_amount_in_dollars_not_cents(self):
        # LS sends total in CENTS: 4999 -> $49.99 (it used to store $4999.00)
        payload = ls_payload(
            'order_created', 'order-77',
            {'total': 4999, 'currency': 'USD', 'order_id': 77, 'customer_email': self.user.email},
            user=self.user,
        )
        response = self._post(payload)
        self.assertEqual(response.status_code, 200)

        tx = PaymentTransaction.objects.get()
        self.assertEqual(tx.amount, Decimal('49.99'))
        self.assertEqual(tx.status, 'paid')
        self.assertEqual(tx.user, self.user)
        self.assertEqual(tx.lemon_squeezy_order_id, '77')

    def test_subscription_created_activates_subscription(self):
        payload = ls_payload(
            'subscription_created', 'sub-99',
            {
                'variant_id': 'var-premium',
                'status': 'active',
                'current_period_start': '2026-12-01T00:00:00Z',
                'renews_at': '2027-01-01T00:00:00Z',
            },
            user=self.user,
        )
        response = self._post(payload)
        self.assertEqual(response.status_code, 200)

        sub = Subscription.objects.get(lemon_squeezy_subscription_id='sub-99')
        self.assertEqual(sub.status, 'active')
        self.assertEqual(sub.plan, self.plan)
        self.assertEqual(sub.user, self.user)
        self.assertEqual(sub.current_period_end.strftime('%Y-%m-%d'), '2027-01-01')

    def test_unknown_variant_does_not_crash(self):
        payload = ls_payload(
            'subscription_created', 'sub-100',
            {'variant_id': 'not-a-real-variant', 'status': 'active',
             'renews_at': '2027-01-01T00:00:00Z'},
            user=self.user,
        )
        response = self._post(payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Subscription.objects.count(), 0)

    def test_duplicate_event_is_processed_once(self):
        # LS retries deliveries - a retried order_created must not double-record
        payload = ls_payload(
            'order_created', 'order-77',
            {'total': 4999, 'currency': 'USD', 'order_id': 77, 'customer_email': self.user.email},
            user=self.user,
        )
        self._post(payload)
        self._post(payload)  # same event again

        self.assertEqual(PaymentTransaction.objects.count(), 1)
        self.assertEqual(WebhookEvent.objects.count(), 1)
        event = WebhookEvent.objects.get()
        self.assertTrue(event.processed)

    def test_subscription_cancelled_updates_status(self):
        # The old code looked for 'susbcription_cancelled' - never matched
        Subscription.objects.create(
            user=self.user, plan=self.plan, lemon_squeezy_subscription_id='sub-42',
            status='active',
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timezone.timedelta(days=30),
        )
        payload = ls_payload('subscription_cancelled', 'sub-42', {'status': 'cancelled'})
        response = self._post(payload)
        self.assertEqual(response.status_code, 200)

        sub = Subscription.objects.get(lemon_squeezy_subscription_id='sub-42')
        self.assertEqual(sub.status, 'cancelled')
        self.assertIsNotNone(sub.cancelled_at)

    def test_subscription_updated_maps_real_status(self):
        Subscription.objects.create(
            user=self.user, plan=self.plan, lemon_squeezy_subscription_id='sub-42',
            status='active',
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timezone.timedelta(days=30),
        )
        payload = ls_payload(
            'subscription_updated', 'sub-42',
            {'variant_id': 'var-premium', 'status': 'past_due'},
        )
        response = self._post(payload)
        self.assertEqual(response.status_code, 200)

        sub = Subscription.objects.get(lemon_squeezy_subscription_id='sub-42')
        self.assertEqual(sub.status, 'past_due')

    def test_subscription_expired_updates_status(self):
        Subscription.objects.create(
            user=self.user, plan=self.plan, lemon_squeezy_subscription_id='sub-42',
            status='active',
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timezone.timedelta(days=30),
        )
        payload = ls_payload('subscription_expired', 'sub-42', {'status': 'expired'})
        self._post(payload)

        sub = Subscription.objects.get(lemon_squeezy_subscription_id='sub-42')
        self.assertEqual(sub.status, 'expired')
