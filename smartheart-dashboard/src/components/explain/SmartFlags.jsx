import React from 'react';
import {
  calibratedProbs, rawProbs, disagreeingWindows, avgHrv, sumAbnormalBeats, pct,
} from './explainUtils';

// Auto-surfaced observations that route the doctor's attention — computed from the
// real analysis payload (margin, per-window disagreement, modality split, HRV,
// calibration shift, abnormal beats).
export default function SmartFlags({ data, primaryLabel, onFocusWindow, scrollToId }) {
  const summary = data?.summary || {};
  const cal = calibratedProbs(data);
  const raw = rawProbs(data);
  const lf = data?.late_fusion;
  const hrv = avgHrv(data?.window_details);
  const disagree = disagreeingWindows(data?.window_details, primaryLabel);
  const abnormal = sumAbnormalBeats(data?.window_details);

  // Below this top1−top2 gap the call is treated as borderline (same number is
  // quoted in the flag text, so the two never drift apart).
  const BORDERLINE_MARGIN = 0.35;

  const entries = Object.entries(cal).sort((a, b) => b[1] - a[1]);
  const [topLabel, topVal] = entries[0] || [primaryLabel, 0];
  const [secondLabel, secondVal] = entries[1] || ['—', 0];
  const margin = (summary.margin != null) ? summary.margin : (topVal - secondVal);
  const uncertainty = summary.uncertainty_score;

  const flags = [];

  // 1. decisiveness
  if (margin != null) {
    const borderline = margin < BORDERLINE_MARGIN;
    flags.push({
      sev: borderline ? 'warn' : 'good',
      icon: borderline ? '⚠' : '✓',
      title: borderline ? 'Borderline call — not clear-cut' : 'Confident, well-separated call',
      body: <>{topLabel} <b>{pct(topVal)}</b> vs {secondLabel} <b>{pct(secondVal)}</b> (margin <b>{margin.toFixed(2)}</b>{uncertainty != null ? <>, uncertainty <b>{uncertainty.toFixed(2)}</b></> : null}). {borderline ? `Confident calls usually clear a ${BORDERLINE_MARGIN.toFixed(2)} margin — verify.` : ''}</>,
    });
  }

  // 2. window disagreement
  if (disagree.length) {
    const list = disagree.slice(0, 4).map((w) => `#${w.idx}`).join(', ');
    flags.push({
      sev: 'warn', icon: '⚡',
      title: `${disagree.length} window${disagree.length > 1 ? 's' : ''} disagree with the verdict`,
      body: <>Window{disagree.length > 1 ? 's' : ''} {list} classified differently inside a {primaryLabel}-dominant session — paroxysmal pattern or motion?</>,
      cta: `Open ECG at ${disagree[0].idx}`,
      onClick: () => onFocusWindow && onFocusWindow(disagree[0].idx),
    });
  }

  // 3. modality
  if (lf && (lf.rhythm_contribution != null)) {
    const r = Math.round((lf.rhythm_contribution || 0) * 100);
    const m = Math.round((lf.morphology_contribution || 0) * 100);
    const rhythmLed = (lf.rhythm_contribution || 0) >= (lf.morphology_contribution || 0);
    flags.push({
      sev: 'info', icon: '⚖',
      title: `Decision is ${rhythmLed ? 'rhythm' : 'morphology'}-driven`,
      body: <>Late-fusion weighting: <b>{r}%</b> rhythm / <b>{m}%</b> morphology{lf.modality_source === 'ablation' ? ' (measured by ablation on this session)' : ' (fallback prior)'}. {rhythmLed ? 'The call rests on beat-timing, not wave shape.' : 'The call rests on wave shape, not timing.'}</>,
      cta: 'Composition',
      onClick: () => scrollToId && scrollToId('dx-composition'),
    });
  }

  // 4. HRV
  if (hrv && hrv.cv_rr != null) {
    const irregular = hrv.cv_rr >= 0.12;
    const afContext = primaryLabel === 'AF';
    flags.push({
      sev: (irregular && afContext) ? 'good' : 'info', icon: irregular ? '〜' : '♥',
      title: irregular ? (afContext ? 'HRV is consistent with AF' : 'R-R is irregular') : 'R-R is fairly regular',
      body: <>RMSSD <b>{(hrv.rmssd * 1000).toFixed(0)} ms</b>, CV-R-R <b>{hrv.cv_rr.toFixed(3)}</b>. {irregular ? 'Beat-to-beat timing varies widely — see the Poincaré plot.' : 'Beat spacing is relatively even.'}</>,
      cta: 'Poincaré',
      onClick: () => scrollToId && scrollToId('dx-poincare'),
    });
  }

  // 5. calibration shift on the primary class
  const pk = primaryLabel;
  if (pk && raw[pk] != null && cal[pk] != null && Math.abs(raw[pk] - cal[pk]) > 0.03) {
    const dir = raw[pk] > cal[pk] ? 'lowered' : 'raised';
    flags.push({
      sev: 'info', icon: '⤵',
      title: `Calibration ${dir} the raw confidence`,
      body: <>Raw model output <b>{pct(raw[pk])}</b> → calibrated <b>{pct(cal[pk])}</b>. Temperature scaling corrects the network's over-confidence.</>,
      cta: 'Raw vs calibrated',
      onClick: () => scrollToId && scrollToId('dx-composition'),
    });
  }

  // 6. abnormal beats
  if (abnormal > 0) {
    flags.push({
      sev: 'info', icon: '•',
      title: `${abnormal} beat${abnormal > 1 ? 's' : ''} flagged abnormal`,
      body: <>Per-beat morphology flagged {abnormal} beat{abnormal > 1 ? 's' : ''} across the session — inspect their shape below.</>,
      cta: 'Morphology',
      onClick: () => scrollToId && scrollToId('dx-morph'),
    });
  }

  if (!flags.length) return null;

  return (
    <section className="dx-sec" id="dx-flags">
      <div className="dx-sechead">
        <span className="dx-n">01</span>
        <h3>Clinical Attention</h3>
        <p>Auto-surfaced observations worth a second look — the AI showing its own soft spots.</p>
      </div>
      <div className="dx-flags">
        {flags.map((f, i) => (
          <div
            key={i}
            className={`dx-flag ${f.sev}${f.onClick ? ' dx-click' : ''}`}
            onClick={f.onClick}
            role={f.onClick ? 'button' : undefined}
            tabIndex={f.onClick ? 0 : undefined}
            onKeyDown={f.onClick ? (e) => { if (e.key === 'Enter') f.onClick(); } : undefined}
          >
            <span className="dx-ic">{f.icon}</span>
            <div className="dx-b"><b>{f.title}</b><span>{f.body}</span></div>
            {f.cta ? <span className="dx-cta">{f.cta} →</span> : <span />}
          </div>
        ))}
      </div>
      <div className="dx-flaglegend">
        <span><i style={{ background: 'var(--dx-warn)' }} /> Needs review</span>
        <span><i style={{ background: 'var(--dx-accent)' }} /> Context / explanation</span>
        <span><i style={{ background: 'var(--dx-good)' }} /> Supporting evidence</span>
      </div>
    </section>
  );
}
