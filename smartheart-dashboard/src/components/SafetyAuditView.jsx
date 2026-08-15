import React from 'react';
import { CheckCircle2, XCircle, MinusCircle, ShieldAlert, AlertTriangle } from 'lucide-react';
import './SafetyAuditView.css';

const GATES = [
  { id: 'flatline', label: 'Signal Flatline Check', description: 'Stored raw-signal standard deviation must be ≥ 0.05.' },
  { id: 'mobile_sqi', label: 'Mobile SQI Score', description: 'Mobile signal quality index must be ≥ 0.60.' },
  { id: 'beats_count', label: 'Beat Detection Count', description: 'At least 3 heartbeats must be detected across the session.' },
  { id: 'stability', label: 'Morphology Stability', description: 'Session morphology stability must be ≥ 0.35.' },
];

const ICONS = {
  failed: <XCircle size={20} className="sav-icon sav-icon--fail" />,
  passed: <CheckCircle2 size={20} className="sav-icon sav-icon--pass" />,
  unknown: <MinusCircle size={20} className="sav-icon sav-icon--unknown" />,
};
const BADGES = { failed: 'FAILED ❌', passed: 'PASSED ✅', unknown: 'NOT RECORDED' };

const GateRow = ({ gate, state }) => (
  <div className={`sav-gate-row sav-gate-row--${state}`}>
    <div className="sav-gate-icon">{ICONS[state]}</div>
    <div className="sav-gate-info">
      <span className="sav-gate-name">{gate.label}</span>
      <span className="sav-gate-desc">{gate.description}</span>
    </div>
    <span className={`sav-badge sav-badge--${state}`}>{BADGES[state]}</span>
  </div>
);

const SafetyAuditView = ({ summary = {}, pipelineStatus = {}, isRefused }) => {
  if (!isRefused) return null;
  const { reasoning_message = '', recommendation = '' } = summary;
  const failedGates = new Set(pipelineStatus.failed_safety_gates || []);
  // A gate absent from BOTH lists was never evaluated: old sessions carry no
  // per-gate audit, and drawing those as PASSED made a refused result look as if
  // every gate had cleared. Discriminate on the field being PRESENT, not on it
  // being non-empty — an empty list is a real answer ("nothing could be
  // evaluated"), while an API build that predates the field omits it entirely
  // and should keep the previous all-four-evaluated behaviour.
  const evaluated = pipelineStatus.safety_gates_evaluated;
  const evaluatedSet = new Set(Array.isArray(evaluated) ? evaluated : GATES.map((g) => g.id));
  const source = pipelineStatus.safety_gates_source || 'recorded';
  const gateState = (id) => (failedGates.has(id) ? 'failed' : evaluatedSet.has(id) ? 'passed' : 'unknown');
  const unknownCount = GATES.filter((g) => gateState(g.id) === 'unknown').length;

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
          <GateRow key={gate.id} gate={gate} state={gateState(gate.id)} />
        ))}
      </div>

      {source !== 'recorded' && (
        <p className="sav-legacy-note">
          เซสชันนี้บันทึกไว้ก่อนระบบจัดเก็บผลรายด่าน — สถานะที่แสดงคำนวณย้อนหลังจากค่าที่ยังเก็บอยู่ในระบบ
          {unknownCount > 0 && <> ส่วนด่านที่ขึ้น <strong>NOT RECORDED</strong> คือด่านที่ไม่มีข้อมูลเหลือให้ตรวจสอบย้อนหลังได้</>}
          {' '}เหตุผลการปฏิเสธจริงดูได้จากข้อความด้านบน
        </p>
      )}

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
