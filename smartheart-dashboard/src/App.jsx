import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import DashboardHome from './pages/DashboardHome';
import PatientProfile from './pages/PatientProfile';
import SessionDetail from './pages/SessionDetail';
import Login from './pages/Login';
import Register from './pages/Register';
import PrivateRoute from './components/PrivateRoute';
import { LogOut, User as UserIcon } from 'lucide-react';
import './index.css';

function App() {
  const token = localStorage.getItem('smartheart_token');
  const name = localStorage.getItem('smartheart_name');
  const role = localStorage.getItem('smartheart_role');

  const handleLogout = () => {
    localStorage.removeItem('smartheart_token');
    localStorage.removeItem('smartheart_user_id');
    localStorage.removeItem('smartheart_role');
    localStorage.removeItem('smartheart_name');
    window.location.href = '/login';
  };

  const getRoleLabel = (roleId) => {
    if (roleId === 'role_doctor') return 'Doctor';
    if (roleId === 'role_caregiver') return 'Caregiver';
    if (roleId === 'role_patient') return 'Patient';
    return '';
  };

  return (
    <Router>
      <div className="app-container">
        <header className="app-header">
          <h1>SmartHeart <span style={{color: 'var(--accent-blue)'}}>Clinical View</span></h1>
          <nav className="header-nav">
            {token && (
              <div className="user-profile-header">
                <div className="user-profile-info">
                  <UserIcon size={14} style={{ marginRight: 4 }} />
                  <span className="user-name-text">{name}</span>
                  <span className="user-role-badge">{getRoleLabel(role)}</span>
                </div>
                <button className="logout-header-btn" onClick={handleLogout} title="Sign Out">
                  <LogOut size={14} />
                  <span>Logout</span>
                </button>
              </div>
            )}
            {!token && (
              <span className="status-badge">🟢 System Online</span>
            )}
          </nav>
        </header>
        <main className="app-content">
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route element={<PrivateRoute />}>
              <Route path="/" element={<DashboardHome />} />
              <Route path="/patient/:patientId" element={<PatientProfile />} />
              <Route path="/session/:id" element={<SessionDetail />} />
            </Route>
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
