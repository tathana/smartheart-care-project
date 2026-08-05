import React from 'react';
import { pct, sumAbnormalBeats } from './explainUtils';

const WAVES = [
  { key: 'p_abnormality_avg', label: 'P Wave', sub: 'Atrial depolarization', thr: 0.90 },
  { key: 'qrs_abnormality_avg', label: 'QRS', sub: 'Ventricular depolarization', thr: 0.775 },
  { key: 't_abnormality_avg', label: 'T Wave', sub: 'Ventricular repolarization', thr: 0.775 },
];

// Beat-level wave-shape abnormality (P/QRS/T) with the per-beat drill-down entry.
export default function MorphologyPanel({ data, onViewBeats }) {
  const bm = data?.beat_morphology;
  if (!bm) return null;
  const abnormal = sumAbnormalBeats(data?.window_details);

  return (
    <section className="dx-sec" id="dx-morph">
      <div className="dx-sechead">
        <span className="dx-n">06</span>
        <h3>Beat-level Morphology</h3>
        <p>Wave-shape abnormality from the per-beat model — near-normal here confirms a rhythm-based call.</p>
      </div>
      <div className="dx-card">
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14 }} className="dx-morph3">
          {WAVES.map((w) => {
            const v = bm[w.key] || 0;
            const abn = v > w.thr;
            return (
              <div key={w.key} style={{ border: '1px solid var(--dx-line)', borderRadius: 9, padding: 14, background: 'var(--dx-surface-2)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div><b style={{ fontSize: 13 }}>{w.label}</b><small style={{ display: 'block', fontSize: 10.5, color: 'var(--dx-muted)' }}>{w.sub}</small></div>
                  <span style={{ fontSize: 10, fontWeight: 750, padding: '3px 8px', borderRadius: 6, background: abn ? 'var(--dx-crit-bg)' : 'var(--dx-good-bg)', color: abn ? 'var(--dx-crit)' : 'var(--dx-good)' }}>{abn ? 'Abnormal' : 'Normal'}</span>
                </div>
                <div className="dx-mono" style={{ fontSize: 22, fontWeight: 700, marginTop: 10 }}>{pct(v, 1)}</div>
                <div style={{ height: 8, borderRadius: 5, background: 'var(--dx-inset)', marginTop: 9, position: 'relative' }}>
                  <i style={{ position: 'absolute', left: 0, top: 0, bottom: 0, width: pct(v), borderRadius: 5, background: 'var(--dx-ink)', opacity: 0.65 }} />
                  <span style={{ position: 'absolute', top: -3, bottom: -3, width: 2, background: 'var(--dx-ink)', opacity: 0.5, left: `${w.thr * 100}%` }} />
                </div>
                <div className="dx-mono" style={{ fontSize: 10.5, color: 'var(--dx-muted)', marginTop: 7 }}>abnormality · threshold {(w.thr * 100).toFixed(1)}%</div>
              </div>
            );
          })}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 14, flexWrap: 'wrap' }}>
          {onViewBeats && (
            <button className="dx-cta" style={{ cursor: 'pointer' }} onClick={onViewBeats}>View all beats →</button>
          )}
          {abnormal > 0 && <span style={{ fontSize: 12, color: 'var(--dx-muted)' }}><b style={{ color: 'var(--dx-crit)' }}>{abnormal}</b> beat(s) flagged abnormal across the session</span>}
        </div>
      </div>
    </section>
  );
}
