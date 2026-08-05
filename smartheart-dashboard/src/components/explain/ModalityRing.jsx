import React from 'react';
import InfoTip from './InfoTip';

// Rhythm vs morphology contribution, measured by ablation on the fusion model.
export default function ModalityRing({ data }) {
  const lf = data?.late_fusion;
  const r = lf && lf.rhythm_contribution != null ? lf.rhythm_contribution : null;
  const m = lf && lf.morphology_contribution != null ? lf.morphology_contribution : null;
  const source = lf?.modality_source || 'prior';

  const R = 46, CX = 60, CY = 60, CI = 2 * Math.PI * R;
  const rhythmLed = (r || 0) >= (m || 0);

  return (
    <div className="dx-card">
      <h4>Modality contribution
        <InfoTip text="บอกว่า AI ตัดสินจาก “จังหวะการเต้น” หรือ “รูปร่างคลื่น” มากกว่ากัน ใช้เช็คว่าเหตุผลของ AI ตรงกับธรรมชาติของโรคไหม — AF ควรมาจากจังหวะ, PVC ควรมาจากรูปคลื่น" />
        <span className={`dx-srctag ${source}`}>{source === 'ablation' ? 'measured (ablation)' : 'prior'}</span>
      </h4>
      <p className="dx-sub">How much rhythm (beat timing) vs morphology (wave shape) drove this decision.</p>
      {r == null ? (
        <p className="dx-ringnote" style={{ marginTop: 14 }}>Contribution not available for this session.</p>
      ) : (
        <div className="dx-ringwrap">
          <svg viewBox="0 0 120 120" width="132" height="132" role="img" aria-label="Modality contribution">
            <circle cx={CX} cy={CY} r={R} fill="none" stroke="#EAEFF5" strokeWidth="15" />
            <circle cx={CX} cy={CY} r={R} fill="none" stroke="var(--dx-accent)" strokeWidth="15"
              strokeDasharray={`${(r * CI).toFixed(2)} ${CI.toFixed(2)}`} transform={`rotate(-90 ${CX} ${CY})`} />
            <circle cx={CX} cy={CY} r={R} fill="none" stroke="#C4D1E0" strokeWidth="15"
              strokeDasharray={`${(m * CI).toFixed(2)} ${CI.toFixed(2)}`} strokeDashoffset={`${(-r * CI).toFixed(2)}`} transform={`rotate(-90 ${CX} ${CY})`} />
            <text x={CX} y={CY - 1} textAnchor="middle" fontSize="21" fontWeight="700" fontFamily="ui-monospace,monospace" fill="#0E1B2C">{Math.round(r * 100)}%</text>
            <text x={CX} y={CY + 15} textAnchor="middle" fontSize="10" fill="#78899F">Rhythm</text>
          </svg>
          <div>
            <div className="dx-ringleg">
              <div><i style={{ background: 'var(--dx-accent)' }} /> Rhythm · {Math.round(r * 100)}%</div>
              <div><i style={{ background: '#C4D1E0' }} /> Morphology · {Math.round(m * 100)}%</div>
            </div>
            <p className="dx-ringnote">
              {rhythmLed
                ? 'Timing irregularity dominated — the call rests on R-R variability, not abnormal P/QRS/T shape.'
                : 'Wave shape dominated — the call rests on abnormal P/QRS/T morphology, not timing.'}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
