import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { describeError, get, post } from '../api/client';
import type { CurrentSubscription, Plan } from '../api/types';
import { Spinner, formatMoney } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function Pricing() {
  const { isLoggedIn } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const [error, setError] = useState('');
  const [currentPlanId, setCurrentPlanId] = useState<number | null>(null);
  const [busyVariant, setBusyVariant] = useState<string | null>(null);

  useEffect(() => {
    get<Plan[]>('payments/plans/')
      .then(setPlans)
      .catch((err) => setError(describeError(err)));
  }, []);

  useEffect(() => {
    if (!isLoggedIn) return;
    get<CurrentSubscription>('payments/current-subscription/')
      .then((data) => {
        if (data.has_active_subscription) {
          setCurrentPlanId(data.subscription?.plan_details?.id ?? null);
        }
      })
      .catch(() => { /* treat as no subscription */ });
  }, [isLoggedIn]);

  const subscribe = async (variantId?: string) => {
    if (!isLoggedIn) {
      showToast('Please sign in first to subscribe', 'error');
      navigate('/login');
      return;
    }
    if (!variantId) return;
    setBusyVariant(variantId);
    try {
      const data = await post<{ checkout_url: string }>('payments/create-checkout/', {
        variant_id: variantId,
      });
      window.location.href = data.checkout_url; // Lemon Squeezy checkout
    } catch (err) {
      showToast(describeError(err), 'error');
      setBusyVariant(null);
    }
  };

  if (plans === null) {
    return error ? <p className="empty">Could not load plans: {error}</p> : <Spinner />;
  }

  return (
    <>
      <section className="hero" style={{ paddingBottom: 24 }}>
        <h1>Simple, transparent pricing</h1>
        <p>Start free. Upgrade whenever you want more.</p>
      </section>
      <div className="plans">
        {plans.map((p) => {
          const isCurrent = p.id === currentPlanId;
          const isFree = Number(p.price) === 0;
          return (
            <div key={p.id} className={`plan ${p.tier === 'pro' ? 'featured' : ''}`}>
              <div className="name">{p.name}</div>
              <div className="price">
                {formatMoney(p.price)}<small>/{p.interval || 'month'}</small>
              </div>
              <p style={{ color: 'var(--muted)', fontSize: '.9rem' }}>{p.description}</p>
              <ul>
                {(p.features ?? []).map((f, i) => <li key={i}>{f}</li>)}
              </ul>
              {isCurrent ? (
                <button className="btn" disabled>Current plan</button>
              ) : isFree ? (
                <Link to="/signup" className="btn secondary">Get started free</Link>
              ) : (
                <button
                  className="btn"
                  disabled={busyVariant === p.lemon_squeezy_variant_id}
                  onClick={() => subscribe(p.lemon_squeezy_variant_id)}
                >
                  Subscribe
                </button>
              )}
            </div>
          );
        })}
      </div>
    </>
  );
}
