import React from 'react';
import InfoTip from './InfoTip';

// Rhythm vs morphology contribution, measured by ablation on the fusion model.
// Shown as a single split bar, not a donut: the two shares are usually close
// (52/48 here) and a reader cannot compare two near-equal arcs by eye — a shared
// baseline can. The headline number carries the answer, the bar carries the split.
export default function ModalityRing({ data }) {
  const lf = data?.late_fusion;
  const r = lf && lf.rhythm_contribution != null ? lf.rhythm_contribution : null;
  const m = lf && lf.morphology_contribution != null ? lf.morphology_contribution : null;
  const source = lf?.modality_source || 'prior';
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
        <>
          <div className="dx-hero">
            <b>{Math.round((rhythmLed ? r : m) * 100)}%</b>
            <span>{rhythmLed ? 'rhythm-driven' : 'morphology-driven'}</span>
          </div>
          <div className="dx-split">
            <i style={{ width: `${r * 100}%`, background: 'var(--dx-accent)' }} />
            <i style={{ width: `${m * 100}%`, background: '#C4D1E0' }} />
          </div>
          <div className="dx-splitlab">
            <span><i style={{ background: 'var(--dx-accent)' }} />Rhythm · {Math.round(r * 100)}%</span>
            <span><i style={{ background: '#C4D1E0' }} />Morphology · {Math.round(m * 100)}%</span>
          </div>
          <p className="dx-ringnote">
            {rhythmLed
              ? 'Timing irregularity dominated — the call rests on R-R variability, not abnormal P/QRS/T shape.'
              : 'Wave shape dominated — the call rests on abnormal P/QRS/T morphology, not timing.'}
          </p>
        </>
      )}
    </div>
  );
}
