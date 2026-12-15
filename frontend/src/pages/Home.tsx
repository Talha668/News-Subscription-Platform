import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { API_BASE, describeError } from '../api/client';
import type { ArticleListItem, Category } from '../api/types';
import { ArticleCard } from '../components/ArticleCard';
import { Spinner } from '../components/ui';

export default function Home() {
  const [featured, setFeatured] = useState<ArticleListItem[] | null>(null);
  const [featuredError, setFeaturedError] = useState('');
  const [categories, setCategories] = useState<Category[] | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}articles/popular/?limit=6`)
      .then((r) => r.json())
      .then((data: ArticleListItem[]) => setFeatured(data))
      .catch((err) => setFeaturedError(describeError(err)));

    fetch(`${API_BASE}articles/api/categories/`)
      .then((r) => r.json())
      .then((data: Category[]) => setCategories(data))
      .catch(() => setCategories([]));
  }, []);

  return (
    <>
      <section className="hero">
        <h1>Stay ahead of the news cycle</h1>
        <p>
          Hand-picked analysis on tech, business and policy. Free articles every week,
          premium deep-dives for subscribers.
        </p>
        <Link to="/pricing" className="btn">See plans</Link>{' '}
        <Link to="/articles" className="btn secondary">Browse articles</Link>
      </section>

      <h2 className="section">Featured</h2>
      {featured === null ? (
        featuredError ? <p className="empty">Could not load articles: {featuredError}</p> : <Spinner />
      ) : featured.length > 0 ? (
        <div className="grid">
          {featured.map((a) => <ArticleCard key={a.id} article={a} />)}
        </div>
      ) : (
        <p className="empty">No articles published yet — check back soon.</p>
      )}

      <h2 className="section">Popular topics</h2>
      {categories === null ? <Spinner /> : (
        <div className="topics">
          {categories.map((c) => (
            <Link key={c.slug} to={`/articles?category=${c.slug}`}>
              {c.name} <span className="count">({c.article_count})</span>
            </Link>
          ))}
        </div>
      )}
    </>
  );
}
