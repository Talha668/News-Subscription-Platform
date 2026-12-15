"""
Celery task definitions for articles.

The old tasks.py contained a `fetch_and_store_news` task that wrote to
non-existent Article fields (summary / content / cource_name) and omitted
the required author - it crashed on every run. The real implementation
lives in articles/services.py; this module exposes it under the
`articles.tasks.*` task names that core/celery.py's beat schedule uses.
"""
from celery import shared_task


@shared_task(name="articles.tasks.fetch_all_news_sources_filtered")
def fetch_all_news_sources_filtered():
    """Master task: fetch from NewsAPI + all RSS feeds (beat: every 2 hours)."""
    from articles.services import fetch_all_news_sources_filtered as _fetch
    return _fetch()


@shared_task(name="articles.tasks.fetch_all_news_sources")
def fetch_all_news_sources():
    """Backward-compatible wrapper used by the fetchallnews management command."""
    return fetch_all_news_sources_filtered()


@shared_task(name="articles.tasks.cleanup_old_draft_articles")
def cleanup_old_draft_articles(days=30):
    """Clean up old un-reviewed drafts (beat: daily at 3 AM)."""
    from articles.services import cleanup_old_draft_articles as _cleanup
    return _cleanup(days=days)
