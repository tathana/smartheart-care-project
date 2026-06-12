import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Activity, Clock, ShieldAlert, CheckCircle, Heart,
  TrendingUp, Users, AlertCircle, RefreshCw, ArrowLeft, Mail, Phone, User
} from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts';
import { getPatients, getStats, getSessions } from '../services/api';
import './PatientProfile.css';

function formatTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function shortId(id = '') { return id.substring(0, 8); }

function signalColor(quality) {
  if (!quality) return 'var(--text-secondary)';
  const q = quality.toLowerCase();
  if (q === 'good' || q === 'excellent') return 'var(--status-normal)';
  if (q === 'poor' || q === 'bad') return 'var(--status-critical)';
  return 'var(--accent-blue)';
}

function statusBadgeClass(status) {
  if (!status) return 'badge-unknown';
  const s = status.toLowerCase();
  if (s === 'normal' || s === 'completed') return 'badge-normal';
  if (s === 'refused') return 'badge-refused';
  if (s === 'af' || s === 'abnormal' || s === 'critical') return 'badge-critical';
  if (s === 'pac' || s === 'pvc') return 'badge-warning';
  return 'badge-unknown';
}

function formatStatus(status) {
  if (!status) return 'Unknown';
  const s = status.toLowerCase();
  if (s === 'normal') return 'Normal';
  if (s === 'completed') return 'Completed';
  if (s === 'refused') return 'Refused';
  if (s === 'af') return 'AFib';
  if (s === 'pac') return 'PAC';
  if (s === 'pvc') return 'PVC';
  return status;
}

function HRTooltip({ active, payload, label }) {
  if (active && payload && payload.length) {
    return (
      <div className="hr-tooltip">
        <p className="hr-tooltip-label">{label}</p>
        <p className="hr-tooltip-value">
          <Heart size={12} style={{ marginRight: 4 }} />
          {Number(payload[0].value).toFixed(1)} bpm
        </p>
      </div>
    );
  }
  return null;
}

function renderMiniECGStrip(status, heartRate) {
  const hr = parseFloat(heartRate) || 75;
  const stat = (status || '').toLowerCase();
  const isRefused = stat === 'refused';
  const isAbnormal = stat === 'abnormal' || stat === 'critical' || stat === 'af' || stat === 'pac' || stat === 'pvc';
  
  const height = 40;
  const width = 240;
  const yBase = height / 2;
  let path = '';
  
  if (isRefused) {
    // Flatline with micro noise
    path = `M 0 ${yBase}`;
    for (let x = 5; x <= width; x += 5) {
      const noise = (x % 10 === 0) ? 0.6 : -0.6;
      path += ` L ${x} ${yBase + noise}`;
    }
  } else if (isAbnormal) {
    // Irregular AFib: irregular R-peak spacing, chaotic baseline
    path = `M 0 ${yBase}`;
    const peaks = [22, 40, 68, 88, 120, 142, 175, 198, 228];
    let lastX = 0;
    for (const px of peaks) {
      for (let x = lastX + 2; x < px - 6; x += 3) {
        const fibNoise = Math.sin(x * 0.9) * 1.2;
        path += ` L ${x} ${yBase + fibNoise}`;
      }
      path += ` L ${px - 5} ${yBase + 1}`;
      path += ` L ${px - 3} ${yBase + 2}`;
      path += ` L ${px} ${yBase - 15}`;
      path += ` L ${px + 3} ${yBase + 12}`;
      path += ` L ${px + 5} ${yBase}`;
      path += ` Q ${px + 10} ${yBase - 4}, ${px + 15} ${yBase}`;
      lastX = px + 15;
    }
    path += ` L ${width} ${yBase}`;
  } else {
    // Regular normal rhythm: clean P-QRS-T waves at regular intervals
    const interval = Math.max(35, Math.min(65, 3750 / hr));
    path = `M 0 ${yBase}`;
    let lastX = 10;
    while (lastX < width - 15) {
      const px = lastX + interval / 2;
      path += ` L ${px - 15} ${yBase}`;
      path += ` Q ${px - 10} ${yBase - 3}, ${px - 7} ${yBase}`;
      path += ` L ${px - 5} ${yBase}`;
      path += ` L ${px - 3} ${yBase + 2}`;
      path += ` L ${px} ${yBase - 16}`;
      path += ` L ${px + 3} ${yBase + 10}`;
      path += ` L ${px + 5} ${yBase}`;
      path += ` Q ${px + 10} ${yBase - 4}, ${px + 15} ${yBase}`;
      lastX = px + 15;
    }
    path += ` L ${width} ${yBase}`;
  }
  
  const strokeColor = isRefused ? '#94A3B8' : isAbnormal ? '#EF4444' : '#10B981';
  const opacity = isRefused ? 0.4 : 0.85;
  
  return (
    <div className="mini-ecg-strip">
      <svg width="100%" height={height} viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none">
        <line x1="0" y1={yBase} x2={width} y2={yBase} stroke="#E2E8F0" strokeWidth="0.75" strokeDasharray="3 3" />
        <path d={path} fill="none" stroke={strokeColor} strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" opacity={opacity} />
      </svg>
    </div>
  );
}

export default function PatientProfile() {
  const { patientId } = useParams();
  const [patient, setPatient] = useState(null);
  const [stats, setStats] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('All');
  const [sort, setSort] = useState('Newest');
  const [lastRefresh, setLastRefresh] = useState(new Date());

  const userRole = localStorage.getItem('smartheart_role') || 'role_doctor';
  const isPatientSelf = userRole === 'role_patient';

  const fetchData = useCallback(async () => {
    try {
      const [patientsList, statsData, sessionsData] = await Promise.all([
        getPatients(),
        getStats(patientId),
        getSessions(patientId)
      ]);
      
      const p = patientsList.find(item => item.user_id === patientId);
      if (p) {
        setPatient(p);
      } else if (isPatientSelf) {
        // Fallback for patient self view if list query is restricted
        setPatient({
          full_name: localStorage.getItem('smartheart_name') || 'My Profile',
          user_id: patientId,
          role_id: 'role_patient'
        });
      } else {
        setError('Patient not found or access permission denied.');
      }
      
      setStats(statsData);
      setSessions(Array.isArray(sessionsData) ? sessionsData : []);
      setLastRefresh(new Date());
    } catch (err) {
      console.error('Patient Profile fetch error:', err);
      setError('Failed to load patient details. You may not have permission to access this data.');
    } finally {
      setLoading(false);
    }
  }, [patientId, isPatientSelf]);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [fetchData]);

  const filteredSessions = sessions
    .filter((s) => {
      if (filter === 'All') return true;
      const st = (s.status || '').toLowerCase();
      if (filter === 'Normal') return st === 'normal' || st === 'completed';
      if (filter === 'Abnormal') return st === 'af' || st === 'pac' || st === 'pvc' || st === 'abnormal';
      if (filter === 'Refused') return st === 'refused';
      return true;
    })
    .sort((a, b) => {
      const aHR = parseFloat(a.avg_heart_rate) || 0;
      const bHR = parseFloat(b.avg_heart_rate) || 0;
      const aTime = new Date(a.start_time || 0).getTime();
      const bTime = new Date(b.start_time || 0).getTime();
      if (sort === 'Newest') return bTime - aTime;
      if (sort === 'Oldest') return aTime - bTime;
      if (sort === 'HR High') return bHR - aHR;
      if (sort === 'HR Low') return aHR - bHR;
      return 0;
    });

  const trendData = (stats?.hr_trend || []).map((point) => ({
    ...point,
    label: point.time
      ? new Date(point.time).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
      : `#${point.session_id?.substring(0, 4) || '?'}`,
  }));

  if (loading) {
    return (
      <div className="dashboard-loading">
        <Activity size={40} className="spin-icon" />
        <p>Loading patient profile…</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="profile-error-container">
        <div className="profile-error-card glass-card">
          <AlertCircle size={48} className="error-icon" />
          <h2>Access Denied / Error</h2>
          <p>{error}</p>
          {!isPatientSelf && (
            <Link to="/" className="back-link-btn">
              <ArrowLeft size={16} /> Back to Patients Directory
            </Link>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="patient-profile">
      {/* Back navigation & Profile Header */}
      <div className="profile-header-section">
        {!isPatientSelf && (
          <Link to="/" className="back-link">
            <ArrowLeft size={16} />
            <span>Back to Patients Directory</span>
          </Link>
        )}
        
        <div className="patient-card-detail glass-card">
          <div className="profile-avatar">
            <User size={32} />
          </div>
          <div className="profile-info-grid">
            <div className="info-main">
              <h2>{patient?.full_name}</h2>
              <span className="gender-age">
                {patient?.gender || 'Gender N/A'}{patient?.age ? `, ${patient?.age} years old` : ''}
              </span>
            </div>
            <div className="contact-details">
              <div className="detail-row">
                <Mail size={14} />
                <span>{patient?.email || '—'}</span>
              </div>
              <div className="detail-row">
                <Phone size={14} />
                <span>{patient?.phone || '—'}</span>
              </div>
            </div>
            <div className="sync-status">
              <div className="live-badge">
                <span className="live-dot" />
                Live
              </div>
              <div className="refresh-info">
                <RefreshCw size={13} />
                <span>Refreshed {lastRefresh.toLocaleTimeString()}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Bar */}
      <div className="stats-bar">
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--blue"><Activity size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{stats?.total_sessions ?? 0}</span>
            <span className="stat-label">Total Sessions</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--green"><CheckCircle size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{stats?.normal_count ?? 0}</span>
            <span className="stat-label">Normal Readings</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--orange"><AlertCircle size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{stats?.abnormal_count ?? 0}</span>
            <span className="stat-label">Arrhythmia Rhythm</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--red"><ShieldAlert size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{stats?.refused_count ?? 0}</span>
            <span className="stat-label">Refused (Noisy)</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--purple"><Heart size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">
              {stats?.avg_heart_rate != null ? Number(stats.avg_heart_rate).toFixed(1) : '—'}
            </span>
            <span className="stat-label">Avg Heart Rate (bpm)</span>
          </div>
        </div>
      </div>

      {/* HR Trend Chart */}
      {trendData.length > 0 && (
        <div className="trend-section glass-card">
          <div className="trend-header">
            <TrendingUp size={18} className="trend-icon" />
            <h2 className="trend-title">Heart Rate Trend</h2>
            <span className="trend-count">{trendData.length} sessions</span>
          </div>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={trendData} margin={{ top: 10, right: 24, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#64748B' }} tickLine={false} axisLine={{ stroke: '#CBD5E1' }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 11, fill: '#64748B' }} tickLine={false} axisLine={false} domain={['auto', 'auto']} width={40} />
              <Tooltip content={<HRTooltip />} />
              <Line type="monotone" dataKey="heart_rate" stroke="#2563EB" strokeWidth={2.5} dot={{ r: 4, fill: '#2563EB', strokeWidth: 0 }} activeDot={{ r: 6, fill: '#1D4ED8' }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Sessions History Header & Filter */}
      <div className="filter-area">
        <div className="filter-chips">
          {['All', 'Normal', 'Abnormal', 'Refused'].map((chip) => (
            <button key={chip} className={`filter-chip ${filter === chip ? 'filter-chip--active' : ''}`} onClick={() => setFilter(chip)}>
              {chip === 'All' && <Users size={13} />}
              {chip === 'Normal' && <CheckCircle size={13} />}
              {chip === 'Abnormal' && <AlertCircle size={13} />}
              {chip === 'Refused' && <ShieldAlert size={13} />}
              {chip}
              {chip !== 'All' && (
                <span className="chip-count">
                  {chip === 'Normal' ? (stats?.normal_count ?? 0) :
                   chip === 'Abnormal' ? (stats?.abnormal_count ?? 0) :
                   (stats?.refused_count ?? 0)}
                </span>
              )}
            </button>
          ))}
        </div>
        <div className="filter-right">
          <span className="session-count-label">{filteredSessions.length} session{filteredSessions.length !== 1 ? 's' : ''}</span>
          <select className="sort-select" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="Newest">Newest First</option>
            <option value="Oldest">Oldest First</option>
            <option value="HR High">HR: High → Low</option>
            <option value="HR Low">HR: Low → High</option>
          </select>
        </div>
      </div>

      {/* Sessions Grid */}
      {filteredSessions.length === 0 ? (
        <div className="empty-state">
          <AlertCircle size={48} className="empty-icon" />
          <h3>No Sessions Found</h3>
          <p>{filter === 'All' ? 'No sessions have been recorded yet.' : `No "${filter}" sessions found.`}</p>
          <button className="filter-chip filter-chip--active" onClick={() => setFilter('All')}>View All Sessions</button>
        </div>
      ) : (
        <div className="sessions-grid">
          {filteredSessions.map((session) => (
            <Link key={session.session_id} to={`/session/${session.session_id}`} className="session-card glass-card">
              <div className="session-card-header">
                <div className="session-id-block">
                  <span className="session-id-label">Session</span>
                  <span className="session-id-value">#{shortId(session.session_id)}</span>
                </div>
                <span className={`status-badge ${statusBadgeClass(session.status)}`}>{formatStatus(session.status)}</span>
              </div>
              <div className="session-hr-row">
                <Heart size={16} className="session-hr-icon" />
                <span className="session-hr-value">
                  {session.avg_heart_rate != null ? Number(session.avg_heart_rate).toFixed(1) : '—'}
                  <span className="session-hr-unit"> bpm</span>
                </span>
              </div>

              {renderMiniECGStrip(session.status, session.avg_heart_rate)}

              <div className="session-card-footer">
                <div className="session-signal">
                  <Activity size={12} />
                  <span style={{ color: signalColor(session.signal_quality) }} className="session-signal-text">
                    {session.signal_quality || 'N/A'}
                  </span>
                </div>
                <div className="session-time">
                  <Clock size={12} />
                  <span>{formatTime(session.start_time)}</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
