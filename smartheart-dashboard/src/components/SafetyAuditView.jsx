import React from 'react';
import { CheckCircle2, XCircle, ShieldAlert, AlertTriangle } from 'lucide-react';
import './SafetyAuditView.css';

const GATES = [
  { id: 'flatline', label: 'Signal Flatline Check', description: 'Stored raw-signal standard deviation must be ≥ 0.05.' },
  { id: 'mobile_sqi', label: 'Mobile SQI Score', description: 'Mobile signal quality index must be ≥ 0.60.' },
  { id: 'beats_count', label: 'Beat Detection Count', description: 'At least 3 heartbeats must be detected across the session.' },
  { id: 'stability', label: 'Morphology Stability', description: 'Session morphology stability must be ≥ 0.35.' },
];

const GateRow = ({ gate, failed }) => (
  <div className={`sav-gate-row ${failed ? 'sav-gate-row--failed' : 'sav-gate-row--passed'}`}>
    <div className="sav-gate-icon">
      {failed
        ? <XCircle size={20} className="sav-icon sav-icon--fail" />
        : <CheckCircle2 size={20} className="sav-icon sav-icon--pass" />
      }
    </div>
    <div className="sav-gate-info">
      <span className="sav-gate-name">{gate.label}</span>
      <span className="sav-gate-desc">{gate.description}</span>
    </div>
    <span className={`sav-badge ${failed ? 'sav-badge--fail' : 'sav-badge--pass'}`}>
      {failed ? 'FAILED ❌' : 'PASSED ✅'}
    </span>
  </div>
);

const SafetyAuditView = ({ summary = {}, pipelineStatus = {}, isRefused }) => {
  if (!isRefused) return null;
  const { reasoning_message = '', recommendation = '' } = summary;
  const failedGates = new Set(pipelineStatus.failed_safety_gates || []);

  return (
    <div className="glass-card sav-container">
      <div className="sav-header">
        <ShieldAlert size={22} className="sav-header-icon" />
        <h3 className="sav-title">Safety Gate Analysis</h3>
        <span className="sav-subtitle">Deterministic 4-Gate Signal Acceptance Contract</span>
      </div>

      {reasoning_message && (
        <div className="sav-reason-box">
          <AlertTriangle size={16} className="sav-reason-icon" />
          <p className="sav-reason-text">{reasoning_message}</p>
        </div>
      )}

      <div className="sav-gate-list">
        {GATES.map((gate) => (
          <GateRow key={gate.id} gate={gate} failed={failedGates.has(gate.id)} />
        ))}
      </div>

      <div className="sav-verdict">
        <XCircle size={22} className="sav-verdict-icon" />
        <span className="sav-verdict-label">AI RESULT UNAVAILABLE — SIGNAL REFUSED</span>
      </div>

      {recommendation && (
        <p className="sav-recommendation">
          <strong>Recommended action:</strong> {recommendation}
        </p>
      )}
    </div>
  );
};

export default SafetyAuditView;
