import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { apiFetch, describeError, post } from '../api/client';
import type { ArticleDetail as ArticleType, Paywall } from '../api/types';
import { TierBadge, Spinner, formatDate } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function ArticleDetail() {
  const { slug = '' } = useParams();
  const navigate = useNavigate();
  const { isLoggedIn } = useAuth();
  const { showToast } = useToast();

  const [article, setArticle] = useState<ArticleType | null>(null);
  const [paywall, setPaywall] = useState<Paywall | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setArticle(null);
    setPaywall(null);
    setError('');
    apiFetch(`articles/articles/${encodeURIComponent(slug)}/`)
      .then(async (res) => {
        if (res.status === 403) {
          // The API's paywall payload (locked article)
          setPaywall(await res.json() as Paywall);
        } else if (res.ok) {
          setArticle(await res.json() as ArticleType);
        } else {
          const data = await res.json().catch(() => ({})) as { detail?: string };
          setError(data.detail || `Request failed (${res.status})`);
        }
      })
      .catch((err) => setError(describeError(err)));
  }, [slug]);

  const requireLogin = () => {
    if (!isLoggedIn) {
      navigate('/login');
      return true;
    }
    return false;
  };

  const onSave = async () => {
    if (requireLogin()) return;
    setBusy(true);
    try {
      await post(`articles/articles/${encodeURIComponent(slug)}/save/`);
      showToast('Saved to your reading list');
    } catch (err) {
      showToast(describeError(err), 'error');
    }
    setBusy(false);
  };

  const onBookmark = async () => {
    if (requireLogin()) return;
    setBusy(true);
    try {
      await post(`articles/articles/${encodeURIComponent(slug)}/bookmark/`, { note: '' });
      showToast('Bookmarked');
    } catch (err) {
      showToast(describeError(err), 'error');
    }
    setBusy(false);
  };

  if (error) {
    return (
      <div className="empty">
        <p>Article not found: {error}</p>
        <Link to="/articles">← Back to articles</Link>
      </div>
    );
  }

  if (paywall) {
    return (
      <div className="article-page">
        <TierBadge tier={paywall.required_tier} />
        <h1>{paywall.title}</h1>
        <div className="paywall">
          <h3>🔒 This is a {paywall.required_tier} article</h3>
          <p>Upgrade your plan to unlock this and every other {paywall.required_tier} article.</p>
          <Link to="/pricing" className="btn">Upgrade now</Link>
        </div>
      </div>
    );
  }

  if (!article) return <Spinner />;

  const paragraphs = (article.body ?? '')
    .split(/\n{2,}|\r\n{2,}/)
    .map((p, i) => <p key={i}>{p}</p>);

  return (
    <div className="article-page">
      <div className="article-topline">
        <TierBadge tier={article.required_tier} />
        {article.remaining_free_articles !== undefined && isLoggedIn && (
          <span className="badge free">
            Free preview · {article.remaining_free_articles} left this month
          </span>
        )}
      </div>
      <h1>{article.title}</h1>
      <div className="byline">
        By {article.author?.name || article.author_name || 'Staff'}
        {article.published_at && <> · {formatDate(article.published_at)}</>}
        {' · '}👁 {article.view_count || 0} views
      </div>
      {article.featured_image && (
        <img
          className="article-image"
          src={article.featured_image}
          alt=""
          onError={(e) => { e.currentTarget.style.display = 'none'; }}
        />
      )}
      <div className="article-body">{paragraphs}</div>
      <div className="actions">
        <button className="btn secondary" disabled={busy} onClick={onSave}>Save to reading list</button>
        <button className="btn secondary" disabled={busy} onClick={onBookmark}>Bookmark</button>
        <Link to="/articles" className="btn link-style">← All articles</Link>
      </div>
    </div>
  );
}
