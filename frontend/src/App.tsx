import { HashRouter, Route, Routes } from 'react-router-dom';
import { Navbar } from './components/Navbar';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import Home from './pages/Home';
import Articles from './pages/Articles';
import ArticleDetail from './pages/ArticleDetail';
import Login from './pages/Login';
import Signup from './pages/Signup';
import Pricing from './pages/Pricing';
import Dashboard from './pages/Dashboard';
import Contact from './pages/Contact';
import VerifyEmail from './pages/VerifyEmail';

function NotFound() {
  return (
    <div className="empty">
      <h2>404</h2>
      <p>Page not found. <a href="#/">Go home</a></p>
    </div>
  );
}

export default function App() {
  return (
    <HashRouter>
      <AuthProvider>
        <ToastProvider>
          <Navbar />
          <main>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/articles" element={<Articles />} />
              <Route path="/article/:slug" element={<ArticleDetail />} />
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<Signup />} />
              <Route path="/pricing" element={<Pricing />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/contact" element={<Contact />} />
              <Route path="/verify" element={<VerifyEmail />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </main>
          <footer className="site">
            © 2026 NewsHub — React + TypeScript frontend.
          </footer>
        </ToastProvider>
      </AuthProvider>
    </HashRouter>
  );
}
