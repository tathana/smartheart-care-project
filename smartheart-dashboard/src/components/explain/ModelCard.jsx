import React from 'react';
import InfoTip from './InfoTip';

// Provenance of the result: which model/contract produced it, plus the honest
// engineering-not-clinical disclaimer.
export default function ModelCard({ data }) {
  const dec = data?.decision || {};
  const ps = data?.pipeline_status || {};
  const sha = dec.artifact_sha256 ? `${dec.artifact_sha256.slice(0, 10)}…` : '—';

  const cells = [
    ['Model version', data?.model_version || '—'],
    ['Decision contract', dec.contract_version || '—'],
    ['Safety gate', ps.safety_gate_version || '—'],
    ['Decision artifact', sha],
  ];

  return (
    <section className="dx-sec" id="dx-model">
      <div className="dx-sechead">
        <span className="dx-n">06</span>
        <h3>AI Provenance <InfoTip text="รหัสและเวอร์ชันของโมเดล/สัญญาที่ผลิตผลนี้ ไว้ตรวจสอบย้อนกลับและอ้างอิงในรายงาน — หมอไม่จำเป็นต้องอ่านรายละเอียด แค่รู้ว่าทุกผลระบุที่มาได้" /></h3>
        <p>Exactly which model, contract and gate produced this result.</p>
      </div>
      <div className="dx-modelcard">
        {cells.map(([k, v]) => (
          <div className="dx-mc" key={k}><div className="dx-k">{k}</div><div className="dx-v">{v}</div></div>
        ))}
      </div>
      <div className="dx-disc">
        <b>Engineering / research prototype — not a certified medical device.</b> Probabilities are calibrated model outputs, not clinically-validated diagnostic probabilities. This dashboard supports, and never replaces, the physician's own diagnosis.
      </div>
    </section>
  );
}
