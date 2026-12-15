"""Lemon Squeezy webhook entry point.

The webhooks app previously contained a second, diverging copy of the
webhook handling logic with several fatal typos ('susbcription_cancelled',
'cuurent_period_end', a wrong Plan field name and an unguarded
Plan.get_or_create). Rather than maintaining two implementations, this
view now delegates to the canonical handler in payments.views.
"""
from payments.views import SubscriptionWebhookView


def lemon_squeezy_webhook(request, *args, **kwargs):
    """Handle Lemon Squeezy webhook events - delegates to the canonical view."""
    return SubscriptionWebhookView.as_view()(request, *args, **kwargs)
