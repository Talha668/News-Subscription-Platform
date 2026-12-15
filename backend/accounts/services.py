"""Email verification for accounts.

Uses Django's TimestampSigner instead of a database token: the token is a
signed, timestamped user id, so there is nothing to store and nothing to
clean up. Tokens expire after 3 days.
"""
from django.conf import settings
from django.core.mail import send_mail
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner

VERIFICATION_MAX_AGE_SECONDS = 60 * 60 * 24 * 3  # 3 days

_signer = TimestampSigner(salt='accounts.email-verification')


def generate_verification_token(user):
    """Create a signed, expiring token that encodes the user's id."""
    return _signer.sign(str(user.pk))


def get_user_from_verification_token(token):
    """Return the User for a valid, unexpired token, else None."""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    try:
        user_pk = _signer.unsign(token, max_age=VERIFICATION_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired):
        return None
    return User.objects.filter(pk=user_pk).first()


def send_verification_email(user):
    """Send the verification link to the user's email address.

    Never raises: if SMTP is not configured (dev), we log and continue so
    registration still works. In dev with the console backend the email
    is printed to the runserver output.
    """
    import logging
    logger = logging.getLogger(__name__)

    token = generate_verification_token(user)
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:8000')
    verify_url = f"{frontend_url}/#/verify?token={token}"

    try:
        send_mail(
            subject='Verify your email address',
            message=(
                f'Hi {user.first_name or user.email},\n\n'
                f'Please verify your email address by clicking the link below:\n'
                f'{verify_url}\n\n'
                f'The link is valid for 3 days. If you did not create this '
                f'account, you can ignore this email.'
            ),
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
            recipient_list=[user.email],
            fail_silently=False,
        )
        return True
    except Exception as exc:
        # Don't block registration because SMTP isn't configured
        logger.warning('Could not send verification email to %s: %s', user.email, exc)
        return False
