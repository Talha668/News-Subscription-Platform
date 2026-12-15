import { Link } from 'react-router-dom';
import type { ArticleListItem } from '../api/types';
import { TierBadge, formatDate } from './ui';

export function ArticleCard({ article }: { article: ArticleListItem }) {
  return (
    <article className="card">
      {article.featured_image && (
        <img
          src={article.featured_image}
          alt=""
          loading="lazy"
          onError={(e) => { e.currentTarget.style.display = 'none'; }}
        />
      )}
      <div className="body">
        <div className="card-top">
          <span className="card-category">
            {article.category_names?.[0] ?? article.category_name ?? 'General'}
          </span>
          <TierBadge tier={article.required_tier} />
        </div>
        <h3><Link to={`/article/${article.slug}`}>{article.title}</Link></h3>
        <p className="excerpt">{article.excerpt}</p>
        <div className="meta">
          <span>{article.author_name || 'Staff'} · {formatDate(article.published_at)}</span>
          <span>👁 {article.view_count || 0}</span>
        </div>
      </div>
    </article>
  );
}
