import React, { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity, Clock, ShieldAlert, CheckCircle, Heart,
  Search, Users, AlertCircle, RefreshCw, ChevronRight, User, Mail, Phone
} from 'lucide-react';
import { getPatients } from '../services/api';
import './DashboardHome.css';

function formatTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function statusBadgeClass(status) {
  if (!status) return 'badge-unknown';
  const s = status.toLowerCase();
  if (s === 'normal' || s === 'completed') return 'badge-normal';
  if (s === 'refused' || s === 'failed') return 'badge-refused';
  if (s === 'af' || s === 'abnormal' || s === 'critical') return 'badge-critical';
  if (s === 'pac' || s === 'pvc') return 'badge-warning';
  if (s === 'processing' || s === 'uploaded') return 'badge-unknown';
  return 'badge-unknown';
}

// Resolve what a session card should display. Lifecycle status wins over the AI
// label, so a refused/failed/processing session never surfaces a medical AI
// result. Only a completed session shows its AI label (Normal/AF/PVC/PAC).
function resolveDisplayState(status, aiLabel) {
  const s = (status || '').toLowerCase();
  if (s === 'completed') return aiLabel || status || '';
  if (s) return status;
  return aiLabel || '';
}

function formatStatus(status, isCaregiver = false) {
  if (!status) return isCaregiver ? 'ยังไม่มีข้อมูลการตรวจ' : 'No sessions';
  const s = status.toLowerCase();
  if (isCaregiver) {
    if (s === 'normal' || s === 'completed') return 'ปกติ';
    if (s === 'refused') return 'สัญญาณรบกวน';
    if (s === 'af' || s === 'abnormal' || s === 'critical') return 'ผิดปกติ (AFib)';
    if (s === 'pac') return 'ผิดปกติ (PAC)';
    if (s === 'pvc') return 'ผิดปกติ (PVC)';
    if (s === 'processing') return 'กำลังประมวลผล';
    if (s === 'uploaded') return 'รอประมวลผล';
    if (s === 'failed') return 'ประมวลผลไม่สำเร็จ';
    return status;
  }
  if (s === 'normal') return 'Normal';
  if (s === 'completed') return 'Completed';
  if (s === 'refused') return 'Refused';
  if (s === 'af') return 'AFib';
  if (s === 'pac') return 'PAC';
  if (s === 'pvc') return 'PVC';
  if (s === 'processing') return 'Processing';
  if (s === 'uploaded') return 'Uploaded';
  if (s === 'failed') return 'Failed';
  return status;
}

function renderMiniECGStrip(status, heartRate) {
  if (!status) return null;
  const hr = parseFloat(heartRate) || 75;
  const stat = status.toLowerCase();
  // Non-outcome lifecycle states have no waveform to characterise; don't draw a
  // (misleadingly normal-looking) strip for them.
  if (stat === 'processing' || stat === 'uploaded' || stat === 'failed') return null;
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

export default function DashboardHome() {
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('All'); // All, Normal, Abnormal, Refused
  const [sort, setSort] = useState('Name A-Z'); // Name A-Z, Name Z-A, Last Measured, Session Count
  const [lastRefresh, setLastRefresh] = useState(new Date());
  const [loadError, setLoadError] = useState(''); // '' | 'server' | 'network'

  const navigate = useNavigate();
  const userRole = localStorage.getItem('smartheart_role') || 'role_doctor';
  const isCaregiver = userRole === 'role_caregiver';

  // Redirection logic for patients
  useEffect(() => {
    if (userRole === 'role_patient') {
      const userId = localStorage.getItem('smartheart_user_id');
      if (userId) {
        navigate(`/patient/${userId}`, { replace: true });
      }
    }
  }, [userRole, navigate]);

  const fetchData = useCallback(async () => {
    try {
      const data = await getPatients();
      setPatients(Array.isArray(data) ? data : []);
      setLoadError('');
      setLastRefresh(new Date());
    } catch (err) {
      // Swallowing this used to leave the page showing "no patients have shared
      // access with you yet" whenever the request failed — an outage reading as an
      // empty result. The last good list is kept on screen and flagged as stale.
      console.error('Error fetching patients list:', err);
      setLoadError(err.response ? 'server' : 'network');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [fetchData]);

  // Filter & Sort Logic
  const filteredPatients = patients
    .filter((p) => {
      // Search query filter
      const nameMatch = p.full_name?.toLowerCase().includes(search.toLowerCase()) || 
                        p.email?.toLowerCase().includes(search.toLowerCase()) || 
                        p.phone?.includes(search);
      if (!nameMatch) return false;

      // Status filter
      if (filter === 'All') return true;
      const s = resolveDisplayState(p.last_session_status, p.last_session_ai_label).toLowerCase();
      if (filter === 'Normal') return s === 'normal' || s === 'completed';
      if (filter === 'Abnormal') return s === 'af' || s === 'abnormal' || s === 'critical' || s === 'pac' || s === 'pvc';
      if (filter === 'Refused') return s === 'refused';
      return true;
    })
    .sort((a, b) => {
      if (sort === 'Name A-Z') {
        return (a.full_name || '').localeCompare(b.full_name || '');
      }
      if (sort === 'Name Z-A') {
        return (b.full_name || '').localeCompare(a.full_name || '');
      }
      if (sort === 'Last Measured') {
        const aTime = a.last_session_time ? new Date(a.last_session_time).getTime() : 0;
        const bTime = b.last_session_time ? new Date(b.last_session_time).getTime() : 0;
        return bTime - aTime; // Newest first
      }
      if (sort === 'Session Count') {
        return (b.total_sessions || 0) - (a.total_sessions || 0); // Highest first
      }
      return 0;
    });

  // Clinician Network Statistics
  const totalPatients = patients.length;
  const normalCount = patients.filter(p => {
    const s = resolveDisplayState(p.last_session_status, p.last_session_ai_label).toLowerCase();
    return s === 'normal' || s === 'completed';
  }).length;
  const abnormalCount = patients.filter(p => {
    const s = resolveDisplayState(p.last_session_status, p.last_session_ai_label).toLowerCase();
    return s === 'af' || s === 'abnormal' || s === 'critical' || s === 'pac' || s === 'pvc';
  }).length;
  const refusedCount = patients.filter(p => (p.last_session_status || '').toLowerCase() === 'refused').length;
  const totalSessionsCount = patients.reduce((acc, p) => acc + (p.total_sessions || 0), 0);

  if (loading) {
    return (
      <div className="dashboard-loading">
        <Activity size={40} className="spin-icon" />
        <p>Loading Patients Directory…</p>
      </div>
    );
  }

  return (
    <div className="dashboard-home">
      {/* Header */}
      <div className="dashboard-header">
        <div className="header-left">
          <h1 className="dashboard-title">
            <Users size={24} className="title-icon" />
            {isCaregiver ? 'รายชื่อผู้สูงอายุในความดูแล' : 'Patients Directory'}
          </h1>
          <p className="dashboard-subtitle">
            {isCaregiver ? 'เลือกสมาชิกในครอบครัวที่ต้องการติดตามสุขภาพหัวใจและชีพจร' : 'Search and manage patients sharing clinical data access'}
          </p>
        </div>
        <div className="header-right">
          <div className="live-badge">
            <span className="live-dot" />
            {isCaregiver ? 'เชื่อมต่อสด' : 'Live'}
          </div>
          <div className="refresh-info">
            <RefreshCw size={13} />
            <span>{isCaregiver ? `อัปเดตเมื่อ ${lastRefresh.toLocaleTimeString()}` : `Updated ${lastRefresh.toLocaleTimeString()}`}</span>
          </div>
        </div>
      </div>

      {/* Stats Bar */}
      <div className="stats-bar">
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--blue"><Users size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{totalPatients}</span>
            <span className="stat-label">{isCaregiver ? 'ผู้สูงอายุในการดูแล' : 'Total Patients'}</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--green"><CheckCircle size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{normalCount}</span>
            <span className="stat-label">{isCaregiver ? 'สถานะปกติ' : 'Normal Status'}</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--orange"><AlertCircle size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{abnormalCount}</span>
            <span className="stat-label">{isCaregiver ? 'พบชีพจรผิดปกติ' : 'Arrhythmia Detected'}</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--red"><ShieldAlert size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{refusedCount}</span>
            <span className="stat-label">{isCaregiver ? 'สัญญาณรบกวน' : 'Noisy / Refused'}</span>
          </div>
        </div>
        <div className="stat-card glass-card">
          <div className="stat-icon stat-icon--purple"><Activity size={20} /></div>
          <div className="stat-body">
            <span className="stat-value">{totalSessionsCount}</span>
            <span className="stat-label">{isCaregiver ? 'จำนวนการตรวจรวม' : 'Total Sessions'}</span>
          </div>
        </div>
      </div>

      {/* Search and Filters Area */}
      <div className="filter-area">
        <div className="search-bar-container">
          <Search size={18} className="search-icon" />
          <input
            type="text"
            placeholder={isCaregiver ? 'ค้นหาด้วยชื่อ อีเมล หรือเบอร์โทร...' : 'Search by name, email or phone...'}
            className="search-input"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <div className="filter-chips">
          {['All', 'Normal', 'Abnormal', 'Refused'].map((chip) => (
            <button key={chip} className={`filter-chip ${filter === chip ? 'filter-chip--active' : ''}`} onClick={() => setFilter(chip)}>
              {chip === 'All' && <Users size={13} />}
              {chip === 'Normal' && <CheckCircle size={13} />}
              {chip === 'Abnormal' && <AlertCircle size={13} />}
              {chip === 'Refused' && <ShieldAlert size={13} />}
              {chip === 'All' ? (isCaregiver ? 'ทั้งหมด' : 'All') :
               chip === 'Normal' ? (isCaregiver ? 'ปกติ' : 'Normal') :
               chip === 'Abnormal' ? (isCaregiver ? 'ชีพจรผิดปกติ' : 'Abnormal') :
               (isCaregiver ? 'สัญญาณรบกวน' : 'Refused')}
              {chip !== 'All' && (
                <span className="chip-count">
                  {chip === 'Normal' ? normalCount :
                   chip === 'Abnormal' ? abnormalCount :
                   refusedCount}
                </span>
              )}
            </button>
          ))}
        </div>
        <div className="filter-right">
          <span className="session-count-label">
            {isCaregiver 
              ? `พบผู้สูงอายุ ${filteredPatients.length} คน`
              : `${filteredPatients.length} patient${filteredPatients.length !== 1 ? 's' : ''}`
            }
          </span>
          <select className="sort-select" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="Name A-Z">{isCaregiver ? 'เรียงชื่อ: ก → ฮ' : 'Name: A → Z'}</option>
            <option value="Name Z-A">{isCaregiver ? 'เรียงชื่อ: ฮ → ก' : 'Name: Z → A'}</option>
            <option value="Last Measured">{isCaregiver ? 'ตรวจวัดล่าสุด' : 'Last Measured'}</option>
            <option value="Session Count">{isCaregiver ? 'จำนวนการตรวจ' : 'Session Count'}</option>
          </select>
        </div>
      </div>

      {/* Load failure — distinct from "there is nothing here" */}
      {loadError && (
        <div className="load-error-banner">
          <AlertCircle size={20} />
          <div>
            <strong>{isCaregiver ? 'โหลดข้อมูลไม่สำเร็จ' : 'Could not load patients'}</strong>
            <span>
              {loadError === 'network'
                ? (isCaregiver
                    ? 'เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ ระบบกำลังลองใหม่อัตโนมัติทุก 10 วินาที'
                    : 'Cannot reach the server. Retrying automatically every 10 seconds.')
                : (isCaregiver
                    ? 'เซิร์ฟเวอร์ตอบกลับผิดพลาด ระบบกำลังลองใหม่อัตโนมัติทุก 10 วินาที'
                    : 'The server returned an error. Retrying automatically every 10 seconds.')}
              {patients.length > 0 && (isCaregiver
                ? ' รายชื่อด้านล่างเป็นข้อมูลล่าสุดที่โหลดสำเร็จ'
                : ' The list below is the last data loaded successfully.')}
            </span>
          </div>
        </div>
      )}

      {/* Patients Grid */}
      {filteredPatients.length === 0 && !loadError ? (
        <div className="empty-state">
          <Users size={48} className="empty-icon" />
          <h3>{isCaregiver ? 'ไม่พบข้อมูลผู้สูงอายุ' : 'No Patients Found'}</h3>
          <p>
            {isCaregiver
              ? (search || filter !== 'All' ? 'ลองปรับตัวกรองหรือคำค้นหาของคุณอีกครั้ง' : 'ยังไม่มีผู้สูงอายุแชร์ข้อมูลสุขภาพให้คุณในขณะนี้')
              : (search || filter !== 'All' ? 'Try adjusting your filters or search query.' : 'No patients have shared access with you yet.')
            }
          </p>
          {(search || filter !== 'All') && (
            <button className="filter-chip filter-chip--active" onClick={() => { setSearch(''); setFilter('All'); }}>
              {isCaregiver ? 'ล้างตัวกรอง' : 'Clear Filters'}
            </button>
          )}
        </div>
      ) : (
        <div className="patients-grid">
          {filteredPatients.map((patient) => {
            // Translate gender to Thai for Caregiver view
            let displayGender = patient.gender || (isCaregiver ? 'ไม่ระบุเพศ' : 'Unknown gender');
            if (isCaregiver && patient.gender) {
              if (patient.gender.toLowerCase() === 'male') displayGender = 'เพศชาย';
              else if (patient.gender.toLowerCase() === 'female') displayGender = 'เพศหญิง';
            }
            const ageSuffix = isCaregiver ? ' ปี' : ' yrs';
            
            return (
              <Link key={patient.user_id} to={`/patient/${patient.user_id}`} className="patient-card glass-card">
                <div className="patient-card-header">
                  <div className="patient-info-block">
                    <span className="patient-name">{patient.full_name}</span>
                    <span className="patient-meta-desc">
                      {displayGender}{patient.age ? `, ${patient.age}${ageSuffix}` : ''}
                    </span>
                  </div>
                  <span className={`status-badge ${statusBadgeClass(resolveDisplayState(patient.last_session_status, patient.last_session_ai_label))}`}>
                    {formatStatus(resolveDisplayState(patient.last_session_status, patient.last_session_ai_label), isCaregiver)}
                  </span>
                  {patient.last_session_requires_attention && (
                    <span className="status-badge badge-warning">Requires attention</span>
                  )}
                </div>

                <div className="patient-contact-info">
                  <div className="contact-item">
                    <Mail size={12} />
                    <span>{patient.email || '—'}</span>
                  </div>
                  <div className="contact-item">
                    <Phone size={12} />
                    <span>{patient.phone || '—'}</span>
                  </div>
                </div>

                {patient.last_session_status ? (
                  <>
                    <div className="patient-latest-measured">
                      <Clock size={12} />
                      <span>{isCaregiver ? 'ตรวจวัดล่าสุด: ' : 'Last Measured: '}{formatTime(patient.last_session_time)}</span>
                    </div>
                    {patient.last_session_hr && (
                      <div className="patient-hr-row">
                        <Heart size={14} className="patient-hr-icon" />
                        <span className="patient-hr-value">
                          {Number(patient.last_session_hr).toFixed(1)} <span className="patient-hr-unit">{isCaregiver ? 'ครั้ง/นาที' : 'bpm'}</span>
                        </span>
                      </div>
                    )}
                    {renderMiniECGStrip(resolveDisplayState(patient.last_session_status, patient.last_session_ai_label), patient.last_session_hr)}
                  </>
                ) : (
                  <div className="no-measured-placeholder">
                    <span>{isCaregiver ? 'ยังไม่มีข้อมูลการตรวจวัด' : 'No recorded measurements yet'}</span>
                  </div>
                )}

                <div className="patient-card-footer">
                  <span className="patient-session-count">
                    {isCaregiver 
                      ? `ตรวจไปแล้ว ${patient.total_sessions} ครั้ง`
                      : `${patient.total_sessions} session${patient.total_sessions !== 1 ? 's' : ''}`
                    }
                  </span>
                  <span className="view-profile-btn">
                    {isCaregiver ? 'ดูประวัติสุขภาพ' : 'View Profile'}
                    <ChevronRight size={14} />
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
