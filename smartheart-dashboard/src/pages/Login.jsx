import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { login } from '../services/api';
import { Activity, ShieldAlert, Key, Mail, User, Shield } from 'lucide-react';
import './Login.css';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [activeRole, setActiveRole] = useState('role_doctor'); // role_doctor or role_caregiver
  const navigate = useNavigate();

  const handleRoleChange = (role) => {
    setActiveRole(role);
    setError('');
    // Clear inputs or reset placeholders
    setEmail('');
    setPassword('');
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const data = await login(email, password);

      // Enforce Role Validation to match the selected Tab
      if (activeRole === 'role_doctor' && data.role_id !== 'role_doctor') {
        throw new Error('บัญชีนี้ลงทะเบียนในบทบาทผู้ดูแล/ญาติ กรุณาเข้าใช้งานผ่านแท็บผู้ดูแล');
      }
      if (activeRole === 'role_caregiver' && data.role_id !== 'role_caregiver') {
        throw new Error('บัญชีนี้ลงทะเบียนในบทบาทแพทย์ กรุณาเข้าใช้งานผ่านแท็บแพทย์');
      }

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
      const msg = err.message || err.response?.data?.detail || 'อีเมลหรือรหัสผ่านไม่ถูกต้อง กรุณาลองใหม่อีกครั้ง';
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
          <p>ระบบติดตามและวิเคราะห์คลื่นไฟฟ้าหัวใจ</p>
        </div>

        {/* CES Portal Role Tabs */}
        <div className="login-role-tabs">
          <button
            type="button"
            className={`login-role-tab ${activeRole === 'role_doctor' ? 'active' : ''}`}
            onClick={() => handleRoleChange('role_doctor')}
          >
            <Shield size={16} />
            <span>แพทย์ / บุคลากร</span>
          </button>
          <button
            type="button"
            className={`login-role-tab ${activeRole === 'role_caregiver' ? 'active' : ''}`}
            onClick={() => handleRoleChange('role_caregiver')}
          >
            <User size={16} />
            <span>ผู้ดูแล / ญาติ</span>
          </button>
        </div>

        {error && (
          <div className="login-error-box">
            <ShieldAlert size={16} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleLogin} className="login-form">
          <div className="input-group">
            <label htmlFor="email">อีเมล (Email Address)</label>
            <div className="input-wrapper">
              <Mail size={18} className="input-icon" />
              <input
                id="email"
                type="email"
                placeholder={activeRole === 'role_doctor' ? 'doctor@smartheart.local' : 'caregiver@smartheart.local'}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="input-group">
            <label htmlFor="password">รหัสผ่าน (Password)</label>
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
            {loading ? 'กำลังเข้าสู่ระบบ...' : 'เข้าสู่ระบบ'}
          </button>
        </form>

        <div className="login-footer">
          <p style={{ marginBottom: '14px', fontSize: '0.85rem' }}>
            ยังไม่มีบัญชีใช้งาน? <Link to="/register" style={{ color: 'var(--accent-blue)', fontWeight: '600', textDecoration: 'none' }}>สมัครใช้งานที่นี่</Link>
          </p>
          <span>สิทธิ์การเข้าถึงระบบ: แพทย์ (Doctor), ผู้ดูแล (Caregiver)</span>
          <p style={{ marginTop: '8px' }}>
            ทดสอบระบบใช้งาน: <br />
            <strong>{activeRole === 'role_doctor' ? 'doctor@smartheart.local' : 'caregiver@smartheart.local'}</strong> / <strong>password123</strong>
          </p>
        </div>
      </div>
    </div>
  );
}

