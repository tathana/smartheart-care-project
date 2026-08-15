import React from 'react';
import InfoTip from './InfoTip';

const GATES = [
  { id: 'flatline', label: 'Signal flatline', threshold: 'std ≥ 0.05' },
  { id: 'mobile_sqi', label: 'Mobile SQI', threshold: '≥ 0.60' },
  { id: 'beats_count', label: 'Beat count', threshold: '≥ 3' },
  { id: 'stability', label: 'Morphology stability', threshold: '≥ 0.35' },
];

// Always-on view of the deterministic 4-gate acceptance contract (Notebook 17).
export default function SafetyGatePanel({ data }) {
  const ps = data?.pipeline_status || {};
  const failed = new Set(ps.failed_safety_gates || []);
  // "Not in the failed list" only means "passed" for gates that were actually
  // evaluated; legacy sessions carry no per-gate audit at all. Present-vs-absent,
  // not empty-vs-filled: an empty list means "nothing could be evaluated" and
  // must stay unknown; only an older API omits the field entirely.
  const evaluated = ps.safety_gates_evaluated;
  const evaluatedSet = new Set(Array.isArray(evaluated) ? evaluated : GATES.map((g) => g.id));
  const source = ps.safety_gates_source || 'recorded';
  const gateState = (id) => (failed.has(id) ? 'fail' : evaluatedSet.has(id) ? 'pass' : 'unknown');
  const unknownCount = GATES.filter((g) => gateState(g.id) === 'unknown').length;
  const headline = failed.size
    ? `${failed.size} FAILED`
    : unknownCount === GATES.length
      ? 'NOT RECORDED'
      : unknownCount
        ? `${GATES.length - unknownCount} PASSED · ${unknownCount} NOT RECORDED`
        : 'ALL PASSED';
  const unc = data?.summary?.uncertainty_score;

  return (
    <div className="dx-card">
      <h4 style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap' }}>
        Clinical Safety Gate
        <span style={{ fontSize: 11, fontWeight: 700, marginLeft: 6, color: failed.size ? 'var(--dx-crit)' : unknownCount ? 'var(--dx-muted)' : 'var(--dx-good)' }}>
          · {headline}
        </span>
        {unc != null && (
          <span style={{ fontSize: 10.5, fontWeight: 600, color: 'var(--dx-warn)', background: 'var(--dx-warn-bg)', border: '1px solid #F0DFB8', padding: '3px 8px', borderRadius: 6, marginLeft: 8 }}>
            uncertainty <span className="dx-mono">{unc.toFixed(2)}</span> · indicator only, not a gate
            <InfoTip text="ความลังเลของ AI ต่อผลนี้ ค่าสูง = ก้ำกึ่ง ควรใช้วิจารณญาณเพิ่ม แต่ ‘ไม่ได้’ ทำให้ผลถูกปฏิเสธ (ตาม Notebook 17: มีแค่ 4 ด่านคุณภาพสัญญาณที่ปฏิเสธผลได้)" />
          </span>
        )}
      </h4>
      <p className="dx-sub">Deterministic 4-gate contract. A result is only refused if one of these four fails.</p>
      <div style={{ marginTop: 12 }}>
        {GATES.map((g) => {
          const state = gateState(g.id);
          return (
            <div className="dx-gate" key={g.id}>
              <span className="dx-gname">{g.label}</span>
              <span className={`dx-gstat ${state}`}>
                {state === 'fail' && <><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><path d="M18 6L6 18M6 6l12 12" /></svg>FAILED</>}
                {state === 'pass' && <><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><path d="M20 6L9 17l-5-5" /></svg>PASSED</>}
                {state === 'unknown' && <><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"><path d="M5 12h14" /></svg>NOT RECORDED</>}
              </span>
              <span className="dx-gnum">threshold {g.threshold}</span>
            </div>
          );
        })}
      </div>
      {source !== 'recorded' && (
        <p className="dx-sub" style={{ marginTop: 10 }}>
          This session predates the structured gate audit — the statuses above were re-evaluated at read
          time from the inputs still on file, and gates with nothing left to check read NOT RECORDED.
        </p>
      )}
      <p className="dx-sub" style={{ marginTop: 10 }}>Gate version: {ps.safety_gate_version || '—'}</p>
    </div>
  );
}
