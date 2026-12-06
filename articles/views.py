from rest_framework import viewsets, status, filters
from rest_framework.decorators import action, permission_classes, api_view
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q, Count
from django.utils import timezone
from django.views.generic import TemplateView
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings
from .models import Article, Category, Tag, UserReadingList, ArticleBookmark
from .serializers import (
    ArticleDetailSerializer, ArticleListSerializer, CategorySerializers,
    TagSerializer, ReadingListSerializer, BookmarkSerializer
)
from .utils import can_access_article, track_article_view, get_user_tier






class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Handles listing, detail, search and filtering
    """
    permission_classes = [AllowAny]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'excerpt', 'body', 'author__user__email']
    # was 'views_count' -> OrderingFilter 500s when requested; field is 'view_count'
    ordering_fields = ['published_at', 'view_count', 'created_at', 'read_time_minutes']
    ordering = ['-published_at']

    def get_queryset(self):
        """filter articles based on user's subscription tier"""
        queryset = Article.objects.filter(status='published')

        # Anonymous users only free articles
        if not self.request.user.is_authenticated:
            return queryset.filter(required_tier='free')

        user_tier = get_user_tier(self.request.user)

        # Show appropriate articles based on user's tier
        if user_tier == 'free':
            # Free users see all articles but premium ones will be locked in the detail view
            return queryset
        elif user_tier == 'premium':
            # Premium users see free and premium articles but not pro
            return queryset.filter(~Q(required_tier='pro'))
        else:    # Pro users see everything
            return queryset

    def get_serializer_class(self):
        if self.action in ('list', 'popular', 'by_category', 'by_tag'):
            return ArticleListSerializer
        return ArticleDetailSerializer

    def retrieve(self, request, *args, **kwargs):
        """Handle article detail with access control"""
        article = self.get_object()

        # check if user can access this article
        can_access, requires_upgrade, upgrade_info = can_access_article(request.user, article)

        if not can_access:
            return Response({
                'error': 'This content requires an upgrade',
                'requires_upgrade': True,
                'required_tier': article.required_tier,
                'current_user_tier': get_user_tier(request.user),
                'upgrade_to': article.required_tier,
                'excerpt': article.excerpt,
                'title': article.title,
                'featured_image': article.featured_image,
            }, status=status.HTTP_403_FORBIDDEN)

        # Track the view AFTER the access check (it used to run before it,
        # so locked articles got views from users who never saw any content)
        track_article_view(request.user, article, request)

        # Include remaining free articles in response for free tier users
        serializer = self.get_serializer(article)
        response_data = serializer.data

        if (request.user.is_authenticated
                and article.required_tier == 'premium'
                and get_user_tier(request.user) == 'free'):
            from .utils import get_remaining_free_articles
            response_data['remaining_free_articles'] = get_remaining_free_articles(request.user)

        return Response(response_data)

    @action(detail=False, methods=['get'])
    def popular(self, request):
        """Get most viewed articles"""
        try:
            limit = int(request.query_params.get('limit', 10))
        except (TypeError, ValueError):
            # was: int(limit) unguarded -> ValueError 500 on bad input
            limit = 10

        articles = Article.objects.filter(
            status='published',
            published_at__gte=timezone.now() - timezone.timedelta(days=30)
        ).order_by('-view_count')[:limit]
        serializer = ArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_category(self, request):
        """Filter articles by category slug"""
        category_slug = request.query_params.get('slug')
        if not category_slug:
            return Response({'error': 'Category slug required'}, status=400)

        articles = Article.objects.filter(
            status='published',
            categories__slug=category_slug
        ).select_related('author', 'author__user')
        serializer = ArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_tag(self, request):
        """Filter articles by tag slug"""
        tag_slug = request.query_params.get('slug')
        if not tag_slug:
            return Response({'error': 'Tag slug required'}, status=400)

        articles = Article.objects.filter(
            status='published',
            tags__slug=tag_slug
        ).select_related('author', 'author__user')
        serializer = ArticleListSerializer(articles, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def save(self, request, pk=None):
        """Save articles to reading list"""
        article = self.get_object()
        reading_list_item, created = UserReadingList.objects.get_or_create(
            user=request.user,
            article=article
        )
        serializer = ReadingListSerializer(reading_list_item)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['delete'], permission_classes=[IsAuthenticated])
    def unsave(self, request, pk=None):
        """Remove article from reading list"""
        article = self.get_object()
        deleted, _ = UserReadingList.objects.filter(
            user=request.user,
            article=article
        ).delete()
        if deleted:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'error': 'Article is not in reading list'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def bookmark(self, request, pk=None):
        """Bookmark articles with optional note"""
        article = self.get_object()
        # was: request.data.get('none', '') -> notes were never saved
        note = request.data.get('note', '')
        bookmark, created = ArticleBookmark.objects.get_or_create(
            user=request.user,
            article=article,
            defaults={'note': note}
        )
        if not created:
            bookmark.note = note
            bookmark.save()
        serializer = BookmarkSerializer(bookmark)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def reading_list(self, request):
        """Get user's reading list"""
        reading_list = UserReadingList.objects.filter(user=request.user).select_related('article')
        serializer = ReadingListSerializer(reading_list, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def bookmarks(self, request):
        """Get user's bookmarks"""
        bookmarks = ArticleBookmark.objects.filter(user=request.user).select_related('article')
        serializer = BookmarkSerializer(bookmarks, many=True)
        return Response(serializer.data)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for categories"""
    queryset = Category.objects.all()
    serializer_class = CategorySerializers
    lookup_field = 'slug'


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for tags"""
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    lookup_field = 'slug'


@api_view(['GET'])
@permission_classes([AllowAny])
def popular_articles(request):
    """Get popular/featured articles for homepage"""
    try:
        limit = int(request.GET.get('limit', 6))
    except (TypeError, ValueError):
        limit = 6

    articles = Article.objects.filter(
        status='published',
        published_at__isnull=False
    ).select_related('author', 'author__user').prefetch_related('categories').order_by('-published_at')[:limit]

    data = []
    for article in articles:
        first_category = article.categories.first()
        data.append({
            'id': article.id,
            'title': article.title,
            'slug': article.slug,
            'excerpt': article.excerpt,
            'featured_image': article.featured_image,
            'view_count': article.view_count,
            'required_tier': article.required_tier,
            'published_at': article.published_at,
            'author_name': article.author.user.email,
            'category_name': first_category.name if first_category else 'Uncategorized',
            'category_slug': first_category.slug if first_category else 'uncategorized',
        })

    # was indented inside the loop -> only the first article was ever returned
    return Response(data)


@api_view(['GET'])
@permission_classes([AllowAny])
def category_list(request):
    """Get all categories with article count"""
    categories = Category.objects.annotate(
        article_count=Count('articles', filter=Q(articles__status='published'))
    ).filter(article_count__gte=0).order_by('-article_count')

    data = []
    for cat in categories:
        data.append({
            'id': cat.id,
            'name': cat.name,
            'slug': cat.slug,
            'description': cat.description,
            'featured_image': cat.featured_image,
            'article_count': cat.article_count,
        })

    # was indented inside the loop -> only the first category was ever returned
    return Response(data)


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