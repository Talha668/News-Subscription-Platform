import { useCallback, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { describeError, get, post } from '../api/client';
import type { CurrentSubscription, Transaction } from '../api/types';
import type { ArticleListItem } from '../api/types';
import { ArticleCard } from '../components/ArticleCard';
import { Spinner, TierBadge, formatDate, formatMoney } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

type Tab = 'subscription' | 'reading' | 'bookmarks' | 'transactions';

const TABS: readonly [Tab, string][] = [
  ['subscription', 'Subscription'],
  ['reading', 'Reading list'],
  ['bookmarks', 'Bookmarks'],
  ['transactions', 'Payments'],
];

export default function Dashboard() {
  const { user, isLoggedIn } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [tab, setTab] = useState<Tab>('subscription');
  const [panel, setPanel] = useState<ReactNode>(null);
  const [panelError, setPanelError] = useState('');
  const [resending, setResending] = useState(false);

  const loadPanel = useCallback(async (which: Tab) => {
    setPanel(null);
    setPanelError('');
    try {
      switch (which) {
        case 'subscription': {
          const data = await get<CurrentSubscription>('payments/current-subscription/');
          if (!data.has_active_subscription) {
            setPanel(
              <>
                <h2 style={{ marginBottom: 8 }}>No active subscription</h2>
                <p style={{ color: 'var(--muted)' }}>
                  You're on the free tier — 3 premium previews per month.
                </p>
                <Link to="/pricing" className="btn" style={{ marginTop: 12 }}>Upgrade</Link>
              </>,
            );
            return;
          }
          const s = data.subscription!;
          const p = s.plan_details;
          setPanel(
            <>
              <h2 style={{ marginBottom: 12 }}>{p.name} plan</h2>
              <dl className="kv">
                <dt>Status</dt><dd><TierBadge tier={s.status} /></dd>
                <dt>Price</dt><dd>{formatMoney(p.price)} / {p.interval || 'month'}</dd>
                <dt>Renews</dt><dd>{formatDate(s.current_period_end)}</dd>
                <dt>Cancel at period end</dt><dd>{s.cancel_at_period_end ? 'Yes' : 'No'}</dd>
              </dl>
              <div className="actions">
                {!s.cancel_at_period_end && (
                  <button
                    className="btn danger"
                    onClick={async (e) => {
                      if (!window.confirm(
                        'Cancel your subscription? You keep access until the end of the billing period.',
                      )) return;
                      const btn = e.currentTarget;
                      btn.disabled = true;
                      try {
                        const res = await post<{ message?: string }>('payments/cancel-subscription/');
                        showToast(res.message || 'Subscription cancelled');
                        loadPanel('subscription');
                      } catch (err) {
                        showToast(describeError(err), 'error');
                        btn.disabled = false;
                      }
                    }}
                  >
                    Cancel subscription
                  </button>
                )}
                <Link to="/pricing" className="btn secondary">Change plan</Link>
              </div>
            </>,
          );
          return;
        }
        case 'reading':
        case 'bookmarks': {
          const items = await get<{ article: ArticleListItem }[]>(
            which === 'reading' ? 'articles/articles/reading_list/' : 'articles/articles/bookmarks/',
          );
          setPanel(items.length === 0 ? (
            <p className="empty">
              {which === 'reading'
                ? 'Nothing saved yet. Save articles with the "Save" button.'
                : 'No bookmarks yet.'}
            </p>
          ) : (
            <div className="grid">
              {items.map((i, idx) => <ArticleCard key={idx} article={i.article} />)}
            </div>
          ));
          return;
        }
        case 'transactions': {
          const txs = await get<Transaction[]>('payments/transactions/');
          setPanel(txs.length === 0 ? <p className="empty">No payments yet.</p> : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Date</th><th>Order</th><th>Amount</th><th>Status</th></tr>
                </thead>
                <tbody>
                  {txs.map((t) => (
                    <tr key={t.id}>
                      <td>{formatDate(t.created_at)}</td>
                      <td>#{t.lemon_squeezy_order_id}</td>
                      <td>{formatMoney(t.amount, t.currency)}</td>
                      <td><TierBadge tier={t.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ));
          return;
        }
      }
    } catch (err) {
      const status = (err as { status?: number }).status;
      if (status === 401) {
        navigate('/login');
        return;
      }
      setPanelError(describeError(err));
    }
  }, [navigate, showToast]);

  useEffect(() => { loadPanel(tab); }, [tab, loadPanel]);

  if (!isLoggedIn) return <Navigate to="/login" replace />;

  const resend = async () => {
    setResending(true);
    try {
      const data = await post<{ message?: string }>('accounts/resend-verification/');
      showToast(data.message || 'Verification email sent');
    } catch (err) {
      showToast(describeError(err), 'error');
    }
    setResending(false);
  };

  return (
    <>
      <h1 className="page-title">Your dashboard</h1>
      <p style={{ color: 'var(--muted)' }}>
        {user?.email} ·{' '}
        <span className={`badge ${user?.is_email_verified ? 'free' : 'premium'}`}>
          {user?.is_email_verified ? 'email verified' : 'email not verified'}
        </span>
      </p>
      {user?.is_email_verified === false && (
        <div className="notice">
          Haven't received the email?{' '}
          <button className="btn secondary" style={{ padding: '4px 14px' }} disabled={resending} onClick={resend}>
            Resend verification
          </button>
        </div>
      )}
      <div className="dash-tabs">
        {TABS.map(([key, label]) => (
          <button key={key} className={tab === key ? 'active' : ''} onClick={() => setTab(key)}>
            {label}
          </button>
        ))}
      </div>
      <div className="dash-panel">
        {panelError ? <p className="empty">{panelError}</p> : panel ?? <Spinner />}
      </div>
    </>
  );
}
