from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from articles.models import Article, Author, Category, ArticleView, UserReadingList, ArticleBookmark
from subscriptions.models import Plan, Subscription


def make_published_article(author, slug, tier='free', title='A title', views=0):
    return Article.objects.create(
        title=title,
        slug=slug,
        excerpt='An excerpt',
        body='Full body text',
        author=author,
        required_tier=tier,
        status='published',
        published_at=timezone.now(),
        view_count=views,
    )


class ArticleAccessBase(TestCase):
    """Shared fixtures: one author, one free user, three tiers of articles."""

    def setUp(self):
        self.client = APIClient()
        self.free_user = User.objects.create_user(
            email='reader@example.com', username='reader', password='Whatever-123!'
        )
        self.author_user = User.objects.create_user(
            email='author@example.com', username='author', password='Whatever-123!'
        )
        self.author = Author.objects.create(user=self.author_user, bio='Writes stuff')
        self.category = Category.objects.create(name='Tech', slug='tech')
        self.article_free = make_published_article(self.author, 'free-article', 'free')
        self.article_premium = make_published_article(self.author, 'premium-article', 'premium')
        self.article_pro = make_published_article(self.author, 'pro-article', 'pro')
        self.article_free.categories.add(self.category)

    def _login(self, user):
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')


class ArticleListTests(ArticleAccessBase):
    """GET /api/articles/articles/"""

    def test_anonymous_sees_only_free_articles(self):
        response = self.client.get('/api/articles/articles/')
        self.assertEqual(response.status_code, 200)
        slugs = [item['slug'] for item in response.data['results']]
        self.assertIn('free-article', slugs)
        self.assertNotIn('premium-article', slugs)
        self.assertNotIn('pro-article', slugs)

    def test_free_user_list_includes_locked_articles(self):
        # Free users see everything in the list; the paywall hits on retrieve
        self._login(self.free_user)
        response = self.client.get('/api/articles/articles/')
        slugs = [item['slug'] for item in response.data['results']]
        self.assertEqual(slugs, ['pro-article', 'premium-article', 'free-article'])

    def test_filter_by_category(self):
        self._login(self.free_user)
        response = self.client.get('/api/articles/articles/?category=tech')
        slugs = [item['slug'] for item in response.data['results']]
        self.assertEqual(slugs, ['free-article'])

    def test_filter_by_tier(self):
        self._login(self.free_user)
        response = self.client.get('/api/articles/articles/?tier=premium')
        slugs = [item['slug'] for item in response.data['results']]
        self.assertEqual(slugs, ['premium-article'])

    def test_search(self):
        # search covers title/excerpt/body/author email - not the slug
        make_published_article(self.author, 'quantum-computing', 'free', 'Quantum computing boom')
        response = self.client.get('/api/articles/articles/?search=quantum')
        self.assertEqual(response.data['count'], 1)

    def test_ordering_by_view_count(self):
        # article_list.html sends ordering=-view_count - used to 500 on views_count
        make_published_article(self.author, 'popular-one', 'free', 'Popular', views=42)
        response = self.client.get('/api/articles/articles/?ordering=-view_count')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['results'][0]['slug'], 'popular-one')


class ArticleRetrieveTests(ArticleAccessBase):
    """GET /api/articles/articles/<slug>/ - paywall + free previews"""

    def test_free_article_readable_without_login(self):
        response = self.client.get('/api/articles/articles/free-article/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['slug'], 'free-article')

    def test_premium_article_locked_for_free_user(self):
        self._login(self.free_user)
        # Burn the 3 free previews first
        for _ in range(3):
            response = self.client.get('/api/articles/articles/premium-article/')
            self.assertEqual(response.status_code, 200)
        # 4th view is blocked
        response = self.client.get('/api/articles/articles/premium-article/')
        self.assertEqual(response.status_code, 403)
        self.assertTrue(response.data['requires_upgrade'])
        self.assertEqual(response.data['required_tier'], 'premium')

    def test_free_preview_count_decrements(self):
        self._login(self.free_user)
        response = self.client.get('/api/articles/articles/premium-article/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['remaining_free_articles'], 2)

    def test_pro_article_never_free_previewable(self):
        self._login(self.free_user)
        response = self.client.get('/api/articles/articles/pro-article/')
        self.assertEqual(response.status_code, 403)

    def test_premium_user_reads_premium(self):
        premium_plan = Plan.objects.create(
            name='Premium', price=Decimal('9.99'), interval='month',
            lemon_squeezy_variant_id='var-premium', tier='premium',
        )
        Subscription.objects.create(
            user=self.free_user, plan=premium_plan,
            lemon_squeezy_subscription_id='sub-1',
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timezone.timedelta(days=30),
        )
        self._login(self.free_user)
        response = self.client.get('/api/articles/articles/premium-article/')
        self.assertEqual(response.status_code, 200)

    def test_view_tracking_increments_counter_atomically(self):
        self._login(self.free_user)
        self.client.get('/api/articles/articles/free-article/')
        self.article_free.refresh_from_db()
        self.assertEqual(self.article_free.view_count, 1)
        self.assertEqual(ArticleView.objects.count(), 1)


class PopularAndCategoryEndpointTests(ArticleAccessBase):
    """GET /api/articles/popular/ and /api/articles/api/categories/"""

    def test_popular_returns_multiple_articles(self):
        # The return used to sit inside the loop -> only one item ever
        make_published_article(self.author, 'older-one', 'free', 'Older', views=1)
        response = self.client.get('/api/articles/popular/?limit=5')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data), 2)

    def test_popular_bad_limit_does_not_500(self):
        response = self.client.get('/api/articles/popular/?limit=abc')
        self.assertEqual(response.status_code, 200)

    def test_category_list_returns_all_categories_with_counts(self):
        response = self.client.get('/api/articles/api/categories/')
        self.assertEqual(response.status_code, 200)
        tech = [c for c in response.data if c['slug'] == 'tech']
        self.assertEqual(len(tech), 1)
        self.assertEqual(tech[0]['article_count'], 1)


class ReadingListTests(ArticleAccessBase):
    """POST save, DELETE unsave, GET reading_list, POST bookmark"""

    def test_save_and_unsave_article(self):
        self._login(self.free_user)
        response = self.client.post('/api/articles/articles/free-article/save/')
        self.assertEqual(response.status_code, 201)
        # Saving again is idempotent (200, not a duplicate row)
        response = self.client.post('/api/articles/articles/free-article/save/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(UserReadingList.objects.count(), 1)

        response = self.client.delete('/api/articles/articles/free-article/unsave/')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(UserReadingList.objects.count(), 0)

    def test_unsave_missing_article_404(self):
        self._login(self.free_user)
        response = self.client.delete('/api/articles/articles/free-article/unsave/')
        self.assertEqual(response.status_code, 404)

    def test_bookmark_saves_note(self):
        # The note used to be read from request.data.get('none') - never saved
        self._login(self.free_user)
        response = self.client.post(
            '/api/articles/articles/free-article/bookmark/',
            {'note': 'read this later'}, format='json'
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['note'], 'read this later')

    def test_reading_list_returns_saved_articles(self):
        self._login(self.free_user)
        self.client.post('/api/articles/articles/free-article/save/')
        response = self.client.get('/api/articles/articles/reading_list/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['article']['slug'], 'free-article')

    def test_save_requires_authentication(self):
        response = self.client.post('/api/articles/articles/free-article/save/')
        self.assertEqual(response.status_code, 401)
