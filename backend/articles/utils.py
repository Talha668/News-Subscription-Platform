from datetime import date
from django.db.models import F
from django.utils import timezone
from subscriptions.models import Subscription
from .models import Article, ArticleView


# Fallback limit for registered users who have no subscription record yet.
# (Previously they always got 0, so the "3 free premium previews per month"
# never worked for them.)
FREE_ARTICLES_PER_MONTH_DEFAULT = 3


def get_user_active_subscription(user):
    """Get user's active subscription or return None"""
    if not user.is_authenticated:
        return None

    # was: current_period_end___gt (triple underscore) -> FieldError on
    # EVERY tier check. filter().first() never raises, so no try/except.
    return Subscription.objects.filter(
        user=user,
        status='active',
        current_period_end__gt=timezone.now()
    ).select_related('plan').first()


def get_user_tier(user):
    """Get user's subscription tier (free, premium, or pro)"""
    subscription = get_user_active_subscription(user)
    if subscription and subscription.plan:
        return subscription.plan.tier
    return 'free'


def get_remaining_free_articles(user):
    """Get how many premium articles the user can still preview this month"""
    if not user.is_authenticated:
        return 0

    subscription = get_user_active_subscription(user)

    today = timezone.localdate()

    if subscription:
        # Users holding a (free-tier) subscription record: use the counter
        # stored on the subscription.
        free_limit = subscription.plan.free_articles_per_month if subscription.plan \
            else FREE_ARTICLES_PER_MONTH_DEFAULT

        # Reset the monthly counter - compare month+year, not the exact day.
        # (Comparing to `today` reset the "monthly" limit every day.)
        if (subscription.last_reset_date.year != today.year
                or subscription.last_reset_date.month != today.month):
            subscription.articles_viewed_this_month = 0
            subscription.last_reset_date = today
            subscription.save(update_fields=['articles_viewed_this_month', 'last_reset_date'])

        return max(0, free_limit - subscription.articles_viewed_this_month)

    # Registered user without any subscription record: count this month's
    # premium-article views directly.
    month_start = today.replace(day=1)
    viewed_this_month = ArticleView.objects.filter(
        user=user,
        article__required_tier='premium',
        viewed_at__gte=month_start,
    ).count()

    return max(0, FREE_ARTICLES_PER_MONTH_DEFAULT - viewed_this_month)


def can_access_article(user, article):
    """
    Check if user can access a specific article.
    Returns (can_access, requires_upgrade, remaining_free_articles)
    """
    # Free articles are always accessible
    if article.required_tier == 'free':
        return True, False, None

    user_tier = get_user_tier(user)

    # Check tier access
    tier_access_map = {
        'free': {'free': True, 'premium': False, 'pro': False},
        'premium': {'free': True, 'premium': True, 'pro': False},
        'pro': {'free': True, 'premium': True, 'pro': True},
    }

    can_access = tier_access_map.get(user_tier, {}).get(article.required_tier, False)

    if can_access:
        return True, False, None

    # User can't access this tier - check if they have remaining free previews
    # (only applies if article is premium but user is free tier)
    if user_tier == 'free' and article.required_tier == 'premium':
        remaining = get_remaining_free_articles(user)
        if remaining > 0:
            # They can view this as a free preview
            return True, False, remaining

    # They need to upgrade
    required_plan = article.required_tier
    return False, True, required_plan


def track_article_view(user, article, request):
    """Track when a user views an article for analytics and free tier counting"""
    # Record the view
    ArticleView.objects.create(
        user=user if user.is_authenticated else None,
        article=article,
        ip_address=request.META.get('REMOTE_ADDR'),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
    )

    # Increment article view count atomically (was read-modify-write,
    # which loses counts under concurrent requests)
    Article.objects.filter(pk=article.pk).update(
        view_count=F('view_count') + 1
    )

    # If user is on free tier and viewed a premium article, count it toward
    # the monthly limit
    if user.is_authenticated and article.required_tier == 'premium':
        subscription = get_user_active_subscription(user)
        if subscription and subscription.plan and subscription.plan.tier == 'free':
            subscription.articles_viewed_this_month += 1
            subscription.save(update_fields=['articles_viewed_this_month'])
