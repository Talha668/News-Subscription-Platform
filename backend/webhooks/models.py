from django.db import models
from django.utils import timezone

# NOTE: removed `from django.contrib.postgres.fields import JSONField` -
# that field was removed in Django 4.0 and the import crashed the whole
# webhooks app on startup. The live model below already uses models.JSONField.


class WebhookEvent(models.Model):
    """Store incoming webhook events from Lemon Squeezy"""
    event_id = models.CharField(max_length=255, unique=True)
    event_name = models.CharField(max_length=100, db_index=True)
    data = models.JSONField(default=dict, blank=True)
    processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.event_name} - {self.event_id}"

    def mark_processed(self):
        """Mark webhook as processed"""
        self.processed = True
        self.processed_at = timezone.now()
        self.save()
