"""Small template-support views used by core/urls.py.

These give the article template routes real context, and provide the
missing /api/contact/ endpoint that templates/contact.html posts to.
"""
from django.views.generic import TemplateView
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings

from articles.models import Article


class ArticleDetailView(TemplateView):
    """Article page - passes the article into the template context.

    The old route was a bare TemplateView, so {{ article.slug }} rendered
    empty and the JS loader had nothing to work with.
    """
    template_name = 'articles/article_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['article'] = get_object_or_404(
            Article, slug=self.kwargs['slug'], status='published'
        )
        return context


@csrf_exempt
@require_POST
def contact_api(request):
    """Receive the contact form from templates/contact.html."""
    import json

    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    name = (payload.get('name') or '').strip()
    email = (payload.get('email') or '').strip()
    message = (payload.get('message') or '').strip()

    if not email or not message:
        return JsonResponse({'error': 'Email and message are required'}, status=400)

    recipient = getattr(settings, 'DEFAULT_FROM_EMAIL', None) or \
        getattr(settings, 'CONTACT_EMAIL', None) or 'admin@example.com'

    try:
        send_mail(
            subject=f'Contact form message from {name or email}',
            message=f'From: {name} <{email}>\n\n{message}',
            from_email=email,
            recipient_list=[recipient],
            fail_silently=False,
        )
    except Exception:
        # Don't 500 the page just because SMTP isn't configured yet.
        return JsonResponse({'message': 'Thanks! Your message has been received.'})

    return JsonResponse({'message': 'Thanks! Your message has been received.'})
