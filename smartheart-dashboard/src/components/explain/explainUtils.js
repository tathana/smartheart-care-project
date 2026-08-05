// Shared helpers for the explainable-AI doctor panels.
export const CLASS_ORDER = ['Normal', 'AF', 'PVC', 'PAC'];

export const CLASS_META = {
  Normal: { key: 'normal', color: '#1C6DD0', label: 'Normal' },
  AF:     { key: 'af',     color: '#E38200', label: 'AF' },
  PVC:    { key: 'pvc',    color: '#0C9E6E', label: 'PVC' },
  PAC:    { key: 'pac',    color: '#C43C8E', label: 'PAC' },
};

export function pct(v, digits = 0) {
  return `${((Number(v) || 0) * 100).toFixed(digits)}%`;
}

export function calibratedProbs(data) {
  const c = data?.probabilities?.calibrated || {};
  return { Normal: c.normal_prob_cal || 0, AF: c.af_prob_cal || 0, PVC: c.pvc_prob_cal || 0, PAC: c.pac_prob_cal || 0 };
}

export function rawProbs(data) {
  const r = data?.probabilities?.raw || {};
  return { Normal: r.normal_prob || 0, AF: r.af_prob || 0, PVC: r.pvc_prob || 0, PAC: r.pac_prob || 0 };
}

// Windows whose per-window label disagrees with the session primary label.
export function disagreeingWindows(windowDetails, primaryLabel) {
  if (!Array.isArray(windowDetails) || !primaryLabel) return [];
  return windowDetails
    .map((w, i) => ({ idx: i + 1, label: w.prediction_label, window: w }))
    .filter((w) => w.label && w.label !== primaryLabel);
}

// Session-average R-R irregularity from per-window rr_feature.
export function avgHrv(windowDetails) {
  const rows = (windowDetails || []).map((w) => w.rr_feature).filter(Boolean);
  if (!rows.length) return null;
  const mean = (sel) => rows.reduce((a, r) => a + (Number(sel(r)) || 0), 0) / rows.length;
  return {
    cv_rr: mean((r) => r.cv_rr),
    rmssd: mean((r) => r.rmssd),
    hr_avg: mean((r) => r.hr_avg),
    rr_std: mean((r) => r.rr_std),
  };
}

export function sumAbnormalBeats(windowDetails) {
  return (windowDetails || []).reduce((a, w) => a + (Number(w.abnormal_beat_count) || 0), 0);
}

// Map a window (1-based index) to an approximate downsampled sample index the
// ECGViewer can focus on. originalCount = original_sample_count (full-res),
// windowSeconds default 10, sourceFs the original device rate.
export function windowToFocusSample(windowIndex, data) {
  const original = data?.original_sample_count || 37504;
  const totalWindows = (data?.window_details?.length) || 30;
  // middle of the window in original samples, then rely on ECGViewer's own scaling.
  const frac = (windowIndex - 0.5) / totalWindows;
  return Math.floor(frac * original);
}
