import { useEffect, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { post } from '../api/client';
import { tokenStore } from '../api/client';

const links = [
  ['/', 'Home'],
  ['/articles', 'Articles'],
  ['/pricing', 'Pricing'],
  ['/contact', 'Contact'],
] as const;

export function Navbar() {
  const { user, isLoggedIn, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  // Close the mobile menu whenever the route changes
  useEffect(() => setMenuOpen(false), [location.pathname]);

  const handleLogout = async () => {
    try {
      await post('accounts/logout/', { refresh: tokenStore.refresh });
    } catch { /* logging out regardless */ }
    logout();
    showToast('Logged out');
    navigate('/');
  };

  return (
    <header className="site">
      <nav className="nav">
        <Link to="/" className="brand">📰 NewsHub</Link>
        <button
          className="nav-toggle"
          aria-label="Toggle navigation"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((o) => !o)}
        >
          ☰
        </button>
        <div className={`nav-links ${menuOpen ? 'open' : ''}`}>
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === '/'}>{label}</NavLink>
          ))}
          {isLoggedIn && <NavLink to="/dashboard">Dashboard</NavLink>}
          {isLoggedIn ? (
            <button className="btn secondary" onClick={handleLogout}>
              Logout ({user?.email})
            </button>
          ) : (
            <Link to="/login" className="btn">Sign in</Link>
          )}
        </div>
      </nav>
    </header>
  );
}
