import React, { useMemo, useRef, useState } from 'react';
import { CLASS_ORDER, CLASS_META } from './explainUtils';

// Per-window calibrated probability of each class across the whole session.
// Hover to inspect a window; click to jump the ECG viewer there.
export default function WindowTrend({ data, onFocusWindow, primaryLabel }) {
  const svgRef = useRef(null);
  const [hover, setHover] = useState(null);

  const points = useMemo(() => {
    const wins = data?.window_details || [];
    return wins.map((w, i) => {
      const a = w.ai_analysis || {};
      return {
        i: i + 1,
        Normal: a.normal_prob_cal || 0,
        AF: a.af_prob_cal || 0,
        PVC: a.pvc_prob_cal || 0,
        PAC: a.pac_prob_cal || 0,
        label: w.prediction_label,
      };
    });
  }, [data]);

  if (points.length < 2) {
    return (
      <div className="dx-card">
        <h4>Per-window class probability</h4>
        <p className="dx-sub" style={{ marginTop: 12 }}>Per-window data is not available for this session.</p>
      </div>
    );
  }

  // PR leaves room for the end-of-line labels: identity must not rest on hue alone
  // (PVC/PAC sit only ΔE 6.6 apart for deuteranopes).
  const W = 520, H = 220, PL = 32, PR = 62, PT = 12, PB = 24;
  const iw = W - PL - PR, ih = H - PT - PB;
  const n = points.length;
  const xs = (i) => PL + iw * (i / (n - 1));
  const ys = (v) => PT + ih * (1 - v);

  // Emphasis follows the session's own verdict, not a hard-coded class.
  const emphasized = CLASS_ORDER.includes(primaryLabel) ? primaryLabel : null;
  const drawOrder = [...CLASS_ORDER].sort((a, b) => (a === emphasized ? 1 : 0) - (b === emphasized ? 1 : 0));

  // End-of-line labels, pushed apart so near-equal series stay readable.
  const last = points[points.length - 1];
  const endLabels = CLASS_ORDER.map((c) => ({ c, y: ys(last[c]) })).sort((a, b) => a.y - b.y);
  const MIN_GAP = 11, TOP = PT + 4, BOTTOM = PT + ih;
  // push down from the top, then back up from the bottom — a single uniform shift
  // would drag well-separated labels off the plot with the crowded ones.
  for (let i = 1; i < endLabels.length; i++) {
    endLabels[i].y = Math.max(endLabels[i].y, endLabels[i - 1].y + MIN_GAP);
  }
  endLabels[endLabels.length - 1].y = Math.min(endLabels[endLabels.length - 1].y, BOTTOM);
  for (let i = endLabels.length - 2; i >= 0; i--) {
    endLabels[i].y = Math.min(endLabels[i].y, endLabels[i + 1].y - MIN_GAP);
  }
  endLabels.forEach((l) => { l.y = Math.max(TOP, l.y); });

  const onMove = (e) => {
    const bb = svgRef.current.getBoundingClientRect();
    const px = ((e.clientX - bb.left) / bb.width) * W;
    let i = Math.round(((px - PL) / iw) * (n - 1));
    i = Math.max(0, Math.min(n - 1, i));
    setHover(i);
  };

  return (
    <div className="dx-card">
      <h4>Per-window class probability</h4>
      <p className="dx-sub">Calibrated probability of each class across all {n} windows. Hover to inspect; click to jump the ECG here.</p>
      <div className="dx-chart">
        <svg ref={svgRef} viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Per-window class probability trend"
          onMouseMove={onMove} onMouseLeave={() => setHover(null)}
          onClick={() => hover != null && onFocusWindow && onFocusWindow(hover + 1)}
          style={{ cursor: 'pointer' }}>
          {[0, 0.25, 0.5, 0.75, 1].map((g) => (
            <g key={g}>
              <line className="dx-gridln" x1={PL} x2={W - PR} y1={ys(g)} y2={ys(g)} />
              <text className="dx-ax" x={PL - 6} y={ys(g) + 3} textAnchor="end">{g * 100}</text>
            </g>
          ))}
          {[1, Math.ceil(n / 3), Math.ceil((2 * n) / 3), n].map((t) => (
            <text key={t} className="dx-ax" x={xs(t - 1)} y={H - 8} textAnchor="middle">{t}</text>
          ))}
          {drawOrder.map((c) => {
            const emphasize = c === emphasized;
            const d = points.map((p, i) => `${i ? 'L' : 'M'}${xs(i).toFixed(1)} ${ys(p[c]).toFixed(1)}`).join(' ');
            return <path key={c} d={d} fill="none" stroke={CLASS_META[c].color} strokeWidth={emphasize ? 2.6 : 1.5} strokeLinejoin="round" strokeLinecap="round" opacity={emphasize ? 1 : 0.85} />;
          })}
          {endLabels.map(({ c, y }) => (
            <g key={`lbl-${c}`}>
              <circle cx={xs(n - 1) + 8} cy={y} r="3" fill={CLASS_META[c].color} />
              <text className="dx-ax" x={xs(n - 1) + 14} y={y + 3.5}
                style={c === emphasized ? { fill: 'var(--dx-ink)', fontWeight: 700 } : null}>{c}</text>
            </g>
          ))}
          {hover != null && (
            <line x1={xs(hover)} x2={xs(hover)} y1={PT} y2={PT + ih} stroke="var(--dx-muted)" strokeWidth="1" strokeDasharray="3 3" />
          )}
        </svg>
        {hover != null && (
          <div className="dx-tip" style={{ opacity: 1, left: `${(xs(hover) / W) * 100}%`, top: 8 }}>
            <b>Window {points[hover].i}</b>
            {CLASS_ORDER.map((c) => (
              <div className="dx-k" key={c}><em>{c}</em>{(points[hover][c] * 100).toFixed(0)}%</div>
            ))}
          </div>
        )}
      </div>
      <div className="dx-legend">
        {CLASS_ORDER.map((c) => (
          <span key={c}><i style={{ background: CLASS_META[c].color }} />{c}</span>
        ))}
      </div>
    </div>
  );
}
