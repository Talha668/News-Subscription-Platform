import { useState } from 'react';
import type { ChangeEvent, FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { describeError, post } from '../api/client';
import type { AuthResponse } from '../api/types';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function Signup() {
  const { isLoggedIn, login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: '', firstName: '', lastName: '', password: '', password2: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  if (isLoggedIn) return <Navigate to="/dashboard" replace />;

  const set = (key: keyof typeof form) => (e: ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    if (form.password !== form.password2) {
      setError("Passwords don't match");
      return;
    }
    setBusy(true);
    try {
      const data = await post<AuthResponse>('accounts/register/', {
        email: form.email,
        first_name: form.firstName,
        last_name: form.lastName,
        password: form.password,
        password2: form.password2,
      });
      login(data);
      showToast('Account created! Check your email to verify your address.');
      navigate('/dashboard');
    } catch (err) {
      setError(describeError(err));
    }
    setBusy(false);
  };

  return (
    <div className="form-wrap">
      <h1>Create your account</h1>
      <p className="sub">Free registration includes 3 premium previews per month.</p>
      <form onSubmit={onSubmit}>
        <label htmlFor="email">Email</label>
        <input id="email" type="email" required autoComplete="email"
          value={form.email} onChange={set('email')} />
        <label htmlFor="firstName">First name</label>
        <input id="firstName" type="text" autoComplete="given-name"
          value={form.firstName} onChange={set('firstName')} />
        <label htmlFor="lastName">Last name</label>
        <input id="lastName" type="text" autoComplete="family-name"
          value={form.lastName} onChange={set('lastName')} />
        <label htmlFor="password">Password</label>
        <input id="password" type="password" required autoComplete="new-password" minLength={8}
          value={form.password} onChange={set('password')} />
        <label htmlFor="password2">Confirm password</label>
        <input id="password2" type="password" required autoComplete="new-password"
          value={form.password2} onChange={set('password2')} />
        {error && <div className="form-error visible">{error}</div>}
        <div style={{ marginTop: 20 }}>
          <button className="btn" type="submit" disabled={busy} style={{ width: '100%' }}>Create account</button>
        </div>
      </form>
      <p className="form-foot">Already registered? <Link to="/login">Sign in</Link></p>
    </div>
  );
}
