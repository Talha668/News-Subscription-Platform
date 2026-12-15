# subscriptions/management/commands/create_plan.py
#
# Rewritten for Lemon Squeezy. The old version imported `stripe` and read
# settings.STRIPE_SECRET_KEY (which does not exist) and wrote `stripe_price_id`
# (which is not a Plan field) - it crashed on every run.
#
# Set the variant IDs in your .env after creating the products in Lemon Squeezy:
#   LS_VARIANT_PREMIUM=123456
#   LS_VARIANT_PRO=123457
import os

from django.core.management.base import BaseCommand
from subscriptions.models import Plan


class Command(BaseCommand):
    help = 'Create or update subscription plans (Free / Premium / Pro)'

    def handle(self, *args, **options):
        plans = [
            {
                'name': 'Free',
                'tier': 'free',
                'description': 'Browse free articles and a monthly preview of premium content',
                'interval': 'month',
                'price': 0,
                'features': ['Free articles', '3 premium previews per month'],
                'free_articles_per_month': 3,
                'is_active': True,
                'env_var': None,  # free tier has no checkout - use a fixed marker id
                'variant_id': 'free-tier',
            },
            {
                'name': 'Premium',
                'tier': 'premium',
                'description': 'Unlimited premium articles for regular readers',
                'interval': 'month',
                'price': 9.99,
                'features': ['All free + premium articles', 'Reading list & bookmarks', 'Monthly newsletter'],
                'free_articles_per_month': 0,
                'is_active': True,
                'env_var': 'LS_VARIANT_PREMIUM',
                'variant_id': None,
            },
            {
                'name': 'Pro',
                'tier': 'pro',
                'description': 'Everything, including pro-only analysis and early access',
                'interval': 'month',
                'price': 29.99,
                'features': ['All articles incl. pro-only', 'Priority support', 'API access'],
                'free_articles_per_month': 0,
                'is_active': True,
                'env_var': 'LS_VARIANT_PRO',
                'variant_id': None,
            },
        ]

        for plan_data in plans:
            env_var = plan_data.pop('env_var')
            variant_id = plan_data.pop('variant_id') or os.environ.get(env_var, '')

            if not variant_id:
                self.stdout.write(self.style.WARNING(
                    f"Skipped plan '{plan_data['name']}' - set {env_var} in .env first"
                ))
                continue

            plan, created = Plan.objects.update_or_create(
                name=plan_data['name'],
                defaults={**plan_data, 'lemon_squeezy_variant_id': variant_id}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created plan: {plan.name} (variant {variant_id})'))
            else:
                self.stdout.write(f'Updated plan: {plan.name} (variant {variant_id})')
