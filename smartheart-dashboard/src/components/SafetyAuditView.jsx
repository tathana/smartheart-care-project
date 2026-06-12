import React from 'react';
import { CheckCircle2, XCircle, ShieldAlert, AlertTriangle } from 'lucide-react';
import './SafetyAuditView.css';

function parseFailedGates(reasoningMessage = '') {
  const msg = reasoningMessage.toLowerCase();
  const failed = new Set();
  if (msg.includes('flatline')) failed.add(1);
  if (msg.includes('sqi') || msg.includes('quality')) failed.add(2);
  if (msg.includes('beat') || msg.includes('heartbeat') || msg.includes('insufficient')) failed.add(3);
  if (msg.includes('stability') || msg.includes('motion') || msg.includes('artifact')) failed.add(4);
  if (msg.includes('uncertainty')) failed.add(5);
  return failed;
}

const GATES = [
  { id: 1, label: 'Signal Flatline Check', description: 'Ensures the ECG signal contains meaningful variation and is not flat.' },
  { id: 2, label: 'Mobile SQI Score', description: 'Validates signal quality index meets the minimum threshold (> 0.60) for analysis.' },
  { id: 3, label: 'Beat Detection Count', description: 'Confirms a sufficient number of heartbeats (≥ 3) were detected across all windows.' },
  { id: 4, label: 'Signal Stability', description: 'Checks for excessive motion artifacts or baseline wander (stability > 0.35).' },
  { id: 5, label: 'AI Uncertainty Score', description: 'Verifies model confidence entropy is below the safe threshold (< 0.65).' },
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
      <span className="sav-gate-name">Gate {gate.id}: {gate.label}</span>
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
  const failedGates = parseFailedGates(reasoning_message);

  return (
    <div className="glass-card sav-container">
      <div className="sav-header">
        <ShieldAlert size={22} className="sav-header-icon" />
        <h3 className="sav-title">Safety Gate Analysis</h3>
        <span className="sav-subtitle">Deterministic Clinical Safety Gating v1.0</span>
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
        <span className="sav-verdict-label">VERDICT: ANALYSIS REFUSED</span>
      </div>

      {recommendation && (
        <p className="sav-recommendation">
          <strong>Clinical Action:</strong> {recommendation}
        </p>
      )}
    </div>
  );
};

export default SafetyAuditView;
