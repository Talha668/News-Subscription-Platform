import { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { describeError, get } from '../api/client';
import type { ArticleListItem, Category, Paginated } from '../api/types';
import { ArticleCard } from '../components/ArticleCard';
import { Spinner } from '../components/ui';

const TIERS = ['free', 'premium', 'pro'] as const;
const ORDERINGS = [
  ['-published_at', 'Newest'],
  ['-view_count', 'Most read'],
  ['published_at', 'Oldest'],
] as const;

export default function Articles() {
  const [params, setParams] = useSearchParams();

  const search = params.get('search') ?? '';
  const category = params.get('category') ?? '';
  const tier = params.get('tier') ?? '';
  const ordering = params.get('ordering') ?? '-published_at';
  const page = Number(params.get('page') ?? '1') || 1;

  const [categories, setCategories] = useState<Category[]>([]);
  const [data, setData] = useState<Paginated<ArticleListItem> | null>(null);
  const [error, setError] = useState('');
  const [searchInput, setSearchInput] = useState(search);
  const debounce = useRef<ReturnType<typeof setTimeout> | null>(null);

  const update = useCallback((changes: Record<string, string | number | undefined>) => {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) {
      if (value === undefined || value === '' || value === null) next.delete(key);
      else next.set(key, String(value));
    }
    setParams(next);
  }, [params, setParams]);

  // Debounced search input -> ?search=
  const onSearchInput = (value: string) => {
    setSearchInput(value);
    if (debounce.current) clearTimeout(debounce.current);
    debounce.current = setTimeout(() => update({ search: value, page: 1 }), 350);
  };

  useEffect(() => {
    get<Paginated<ArticleListItem>>(
      `articles/articles/?page=${page}&ordering=${encodeURIComponent(ordering)}` +
      (search ? `&search=${encodeURIComponent(search)}` : '') +
      (category ? `&category=${encodeURIComponent(category)}` : '') +
      (tier ? `&tier=${encodeURIComponent(tier)}` : ''),
    )
      .then(setData)
      .catch((err) => setError(describeError(err)));
  }, [page, ordering, search, category, tier]);

  useEffect(() => {
    get<Category[]>('articles/api/categories/').then(setCategories).catch(() => setCategories([]));
  }, []);

  const goToPage = (n: number) => {
    update({ page: n > 1 ? n : undefined });
    window.scrollTo(0, 0);
  };

  return (
    <>
      <h1 className="page-title">All articles</h1>
      <div className="search-bar">
        <input
          type="search"
          placeholder="Search articles…"
          value={searchInput}
          onChange={(e) => onSearchInput(e.target.value)}
        />
        <select aria-label="Category" value={category} onChange={(e) => update({ category: e.target.value, page: 1 })}>
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.slug} value={c.slug}>{c.name} ({c.article_count})</option>
          ))}
        </select>
        <select aria-label="Tier" value={tier} onChange={(e) => update({ tier: e.target.value, page: 1 })}>
          <option value="">All tiers</option>
          {TIERS.map((t) => <option key={t} value={t}>{t[0].toUpperCase() + t.slice(1)}</option>)}
        </select>
        <select aria-label="Sort" value={ordering} onChange={(e) => update({ ordering: e.target.value, page: 1 })}>
          {ORDERINGS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>

      {data === null ? (
        error ? <p className="empty">Failed to load: {error}</p> : <Spinner />
      ) : data.results.length > 0 ? (
        <div className="grid">
          {data.results.map((a) => <ArticleCard key={a.id} article={a} />)}
        </div>
      ) : (
        <p className="empty">No articles match your filters.</p>
      )}

      <div className="pagination">
        {data?.previous && <button className="btn secondary" onClick={() => goToPage(page - 1)}>← Previous</button>}
        {data?.next && <button className="btn secondary" onClick={() => goToPage(page + 1)}>Next →</button>}
      </div>
    </>
  );
}
