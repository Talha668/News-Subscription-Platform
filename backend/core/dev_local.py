"""Sandbox-only local dev settings: sqlite + locmem email.
NOT part of the deliverable - the user's real project keeps core/settings.py
with Postgres. Used to run the API alongside the SPA for visual checks.
"""
import os

os.environ.setdefault('DJANGO_SECRET_KEY', 'dev-secret-key')
os.environ.setdefault('DJANGO_DEBUG', 'True')
os.environ.setdefault('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')
os.environ.setdefault('DB_NAME', 'dev')
os.environ.setdefault('DB_USER', 'dev')
os.environ.setdefault('DB_PASSWORD', 'dev')
os.environ.setdefault('DB_HOST', 'localhost')
os.environ.setdefault('DB_PORT', '5432')

from core.settings import *  # noqa: F401,F403

DEBUG = True
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'local_dev.sqlite3',
    }
}
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
CELERY_TASK_ALWAYS_EAGER = True
CORS_ALLOW_ALL_ORIGINS = True
