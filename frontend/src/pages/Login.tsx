import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { describeError, post } from '../api/client';
import type { AuthResponse } from '../api/types';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function Login() {
  const { isLoggedIn, login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (isLoggedIn) return <Navigate to="/dashboard" replace />;

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const data = await post<AuthResponse>('accounts/login/', { email, password });
      login(data);
      showToast(`Welcome back, ${data.user.first_name || data.user.email}`);
      navigate('/dashboard');
    } catch (err) {
      setError(describeError(err));
    }
    setBusy(false);
  };

  return (
    <div className="form-wrap">
      <h1>Welcome back</h1>
      <p className="sub">Sign in to read premium articles and manage your subscription.</p>
      <form onSubmit={onSubmit}>
        <label htmlFor="email">Email</label>
        <input id="email" type="email" required autoComplete="email"
          value={email} onChange={(e) => setEmail(e.target.value)} />
        <label htmlFor="password">Password</label>
        <input id="password" type="password" required autoComplete="current-password"
          value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <div className="form-error visible">{error}</div>}
        <div style={{ marginTop: 20 }}>
          <button className="btn" type="submit" disabled={busy} style={{ width: '100%' }}>Sign in</button>
        </div>
      </form>
      <p className="form-foot">No account yet? <Link to="/signup">Create one</Link></p>
    </div>
  );
}
