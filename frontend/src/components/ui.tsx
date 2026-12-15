import type { Tier } from '../api/types';

export function TierBadge({ tier }: { tier?: Tier | string | null }) {
  const t = tier ?? 'free';
  return <span className={`badge ${t}`}>{t}</span>;
}

export function Spinner() {
  return <div className="spinner" role="status" aria-label="Loading" />;
}

export function formatDate(dateString?: string | null): string {
  if (!dateString) return '';
  return new Date(dateString).toLocaleDateString('en-US',
    { year: 'numeric', month: 'short', day: 'numeric' });
}

export function formatMoney(amount: string | number, currency = 'USD'): string {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency }).format(Number(amount));
}
