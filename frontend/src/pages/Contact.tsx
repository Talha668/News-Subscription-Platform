import { useState } from 'react';
import type { FormEvent } from 'react';
import { API_BASE, describeError } from '../api/client';
import { useToast } from '../context/ToastContext';

export default function Contact() {
  const { showToast } = useToast();
  const [form, setForm] = useState({ name: '', email: '', message: '' });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [busy, setBusy] = useState(false);

  const onSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE}contact/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      });
      const data = (await res.json()) as { message?: string; error?: string };
      if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
      setSuccess(data.message || 'Message sent!');
      showToast(data.message || 'Message sent!');
      setForm({ name: '', email: '', message: '' });
    } catch (err) {
      setError(describeError(err));
    }
    setBusy(false);
  };

  return (
    <div className="form-wrap">
      <h1>Contact us</h1>
      <p className="sub">Questions about plans or your account? We usually reply within a day.</p>
      <form onSubmit={onSubmit}>
        <label htmlFor="name">Name</label>
        <input id="name" type="text" required value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })} />
        <label htmlFor="email">Email</label>
        <input id="email" type="email" required value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <label htmlFor="message">Message</label>
        <textarea id="message" rows={5} required value={form.message}
          onChange={(e) => setForm({ ...form, message: e.target.value })} />
        {error && <div className="form-error visible">{error}</div>}
        {success && <div className="form-success visible">{success}</div>}
        <div style={{ marginTop: 20 }}>
          <button className="btn" type="submit" disabled={busy} style={{ width: '100%' }}>Send message</button>
        </div>
      </form>
    </div>
  );
}
