from payments.views import SubscriptionWebhookView



def lemon_squeezy_webhook(request, *args, **kwargs):
    """Handle lemon squeezy webhook event - delegates to the canonical views"""
    return SubscriptionWebhookView.as_view()(request, *args, **kwargs)