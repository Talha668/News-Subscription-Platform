import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { describeError, post } from '../api/client';

interface VerifyResponse { message: string; email?: string; }

export default function VerifyEmail() {
  // The email links to <frontend>/#/verify?token=... — the query lives in the
  // hash fragment, which useSearchParams reads with HashRouter.
  const [params] = useSearchParams();
  const token = params.get('token');

  const [state, setState] = useState<'loading' | 'ok' | 'error' | 'missing'>(
    token ? 'loading' : 'missing');
  const [message, setMessage] = useState('');

  useEffect(() => {
    if (!token) return;
    post<VerifyResponse>('accounts/verify-email/', { token })
      .then((data) => {
        setMessage(data.message);
        setState('ok');
      })
      .catch((err) => {
        setMessage(describeError(err));
        setState('error');
      });
  }, [token]);

  if (state === 'loading') return <div className="form-wrap"><p className="sub">Verifying…</p></div>;

  if (state === 'ok') {
    return (
      <div className="form-wrap" style={{ textAlign: 'center' }}>
        <h1>✅ {message}</h1>
        <p className="sub">Your email address is now verified.</p>
        <Link to="/dashboard" className="btn">Go to dashboard</Link>
      </div>
    );
  }

  return (
    <div className="form-wrap" style={{ textAlign: 'center' }}>
      <h1>⚠️ Verification failed</h1>
      <p className="sub">{state === 'missing' ? 'No verification token in the link.' : message}</p>
      <Link to="/dashboard" className="btn secondary">Go to dashboard</Link>
    </div>
  );
}
