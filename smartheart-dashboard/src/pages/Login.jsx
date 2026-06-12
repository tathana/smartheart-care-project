import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { login } from '../services/api';
import { Activity, ShieldAlert, Key, Mail } from 'lucide-react';
import './Login.css';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const data = await login(email, password);
      // Save user credentials
      localStorage.setItem('smartheart_token', data.access_token);
      localStorage.setItem('smartheart_user_id', data.user_id);
      localStorage.setItem('smartheart_role', data.role_id);
      localStorage.setItem('smartheart_name', data.full_name);

      // Redirect to dashboard
      navigate('/');
      // Trigger a page refresh to update App state (Logout header button, etc.)
      window.location.reload();
    } catch (err) {
      console.error('Login error:', err);
      const msg = err.response?.data?.detail || 'Invalid email or password. Please try again.';
      setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      <div className="login-card glass-card">
        <div className="login-header">
          <div className="login-logo">
            <Activity size={32} />
          </div>
          <h2>SmartHeart Portal</h2>
          <p>Clinical ECG Assessment & Monitoring</p>
        </div>

        {error && (
          <div className="login-error-box">
            <ShieldAlert size={16} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleLogin} className="login-form">
          <div className="input-group">
            <label htmlFor="email">Email Address</label>
            <div className="input-wrapper">
              <Mail size={18} className="input-icon" />
              <input
                id="email"
                type="email"
                placeholder="doctor@smartheart.local"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="input-group">
            <label htmlFor="password">Password</label>
            <div className="input-wrapper">
              <Key size={18} className="input-icon" />
              <input
                id="password"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
          </div>

          <button type="submit" className="login-submit-btn" disabled={loading}>
            {loading ? 'Authenticating...' : 'Sign In'}
          </button>
        </form>

        <div className="login-footer">
          <p style={{ marginBottom: '14px', fontSize: '0.85rem' }}>
            Don't have an account? <Link to="/register" style={{ color: 'var(--accent-blue)', fontWeight: '600', textDecoration: 'none' }}>Register Now</Link>
          </p>
          <span>Clinical Roles: Doctor, Caregiver, Patient</span>
          <p>For testing, use: <strong>doctor@smartheart.local</strong> / <strong>password123</strong></p>
        </div>
      </div>
    </div>
  );
}
