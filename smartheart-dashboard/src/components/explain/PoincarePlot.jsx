import React, { useMemo, useState } from 'react';
import InfoTip from './InfoTip';

// HRV Poincaré plot: R-R(n) vs R-R(n+1). Tight cluster = regular; wide fan = AF.
// R-R intervals are derived from consecutive beat timestamps (real beat data).
export default function PoincarePlot({ beats }) {
  const [hover, setHover] = useState(null);

  const { rr, pairs, sd1, sd2 } = useMemo(() => {
    const times = (beats || [])
      .map((b) => (b.beat_start ? new Date(b.beat_start).getTime() / 1000 : null))
      .filter((t) => t != null && !Number.isNaN(t))
      .sort((a, b) => a - b);
    const rrArr = [];
    for (let i = 1; i < times.length; i++) {
      const d = times[i] - times[i - 1];
      if (d >= 0.3 && d <= 2.0) rrArr.push(d);
    }
    const prs = [];
    for (let i = 0; i < rrArr.length - 1; i++) prs.push([rrArr[i], rrArr[i + 1]]);
    // SD1 / SD2
    let s1 = 0, s2 = 0;
    if (rrArr.length > 2) {
      const mean = rrArr.reduce((a, v) => a + v, 0) / rrArr.length;
      const sdnn = Math.sqrt(rrArr.reduce((a, v) => a + (v - mean) ** 2, 0) / rrArr.length);
      const diffs = [];
      for (let i = 1; i < rrArr.length; i++) diffs.push(rrArr[i] - rrArr[i - 1]);
      const sdsd = Math.sqrt(diffs.reduce((a, v) => a + v * v, 0) / diffs.length);
      s1 = sdsd / Math.SQRT2;
      s2 = Math.sqrt(Math.max(0, 2 * sdnn * sdnn - s1 * s1));
    }
    return { rr: rrArr, pairs: prs, sd1: s1 * 1000, sd2: s2 * 1000 };
  }, [beats]);

  const W = 480, H = 280, pad = 42;
  const size = Math.min(W, H) - 2 * pad;
  const lo = 0.35, hi = 1.35;
  // Axis ticks in seconds (the plotting domain), labelled in ms to match the
  // axis titles and the tooltip.
  const TICKS = [0.5, 0.75, 1.0, 1.25];
  // Both axes share one scale (a Poincaré plot must stay square), so the plot
  // area is a square centred in the wider viewBox instead of hugging the left.
  const x0 = (W - size) / 2;
  const sx = (v) => x0 + ((v - lo) / (hi - lo)) * size;
  const sy = (v) => (H - pad) - ((v - lo) / (hi - lo)) * size;

  return (
    <div className="dx-card" id="dx-poincare">
      <h4>Poincaré plot (R-R<sub>n</sub> vs R-R<sub>n+1</sub>)
        <InfoTip text="เอาช่วงห่างระหว่างการเต้นมาพล็อต (ครั้งนี้ vs ครั้งถัดไป) จุดกระจุกแน่น = จังหวะสม่ำเสมอ, กระจายเป็นพัด = หัวใจเต้นรวน (AF)" />
      </h4>
      <p className="dx-sub">Each dot is one beat pair. Tight cluster = regular rhythm; wide fan = atrial fibrillation.</p>
      {pairs.length < 3 ? (
        <p className="dx-sub" style={{ marginTop: 14 }}>Beat-level R-R data is not available for this session.</p>
      ) : (
        <>
          <div className="dx-chart">
            <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Poincaré plot">
              <line className="dx-axln" x1={x0} y1={H - pad} x2={x0 + size} y2={H - pad} />
              <line className="dx-axln" x1={x0} y1={pad} x2={x0} y2={H - pad} />
              <line x1={sx(lo)} y1={sy(lo)} x2={sx(1.15)} y2={sy(1.15)} stroke="var(--dx-muted)" strokeDasharray="4 4" strokeWidth="1" opacity="0.5" />
              {TICKS.map((t) => (
                <g key={t}>
                  <line className="dx-axln" x1={sx(t)} x2={sx(t)} y1={H - pad} y2={H - pad + 4} />
                  <text className="dx-ax" x={sx(t)} y={H - pad + 14} textAnchor="middle">{t * 1000}</text>
                  <line className="dx-axln" x1={x0 - 4} x2={x0} y1={sy(t)} y2={sy(t)} />
                  <text className="dx-ax" x={x0 - 7} y={sy(t) + 3} textAnchor="end">{t * 1000}</text>
                </g>
              ))}
              {pairs.map((p, i) => (
                // visible dot stays small; a transparent disc gives it a hit area
                // you can actually land on without pixel-hunting.
                <g key={i} onMouseEnter={() => setHover({ x: sx(p[0]), y: sy(p[1]), a: p[0], b: p[1] })} onMouseLeave={() => setHover(null)}>
                  <circle cx={sx(p[0]).toFixed(1)} cy={sy(p[1]).toFixed(1)} r="3.2" fill="var(--dx-c-af)" opacity="0.42" />
                  <circle cx={sx(p[0]).toFixed(1)} cy={sy(p[1]).toFixed(1)} r="9" fill="transparent" />
                </g>
              ))}
              <text className="dx-ax" x={x0 + size / 2} y={H - 8} textAnchor="middle">R-R n (ms)</text>
              <text className="dx-ax" x={x0 - 40} y={H / 2} textAnchor="middle" transform={`rotate(-90 ${x0 - 40} ${H / 2})`}>R-R n+1 (ms)</text>
            </svg>
            {hover && (
              <div className="dx-tip" style={{ opacity: 1, left: `${(hover.x / W) * 100}%`, top: `${(hover.y / H) * 100}%` }}>
                <div className="dx-k"><em>R-R n</em>{(hover.a * 1000).toFixed(0)} ms</div>
                <div className="dx-k"><em>R-R n+1</em>{(hover.b * 1000).toFixed(0)} ms</div>
              </div>
            )}
          </div>
          <div className="dx-legend">
            <span className="dx-mono">SD1 {sd1.toFixed(0)} ms<InfoTip text="SD1 = ความรวนของจังหวะแบบเต้น-ต่อ-เต้น (ระยะสั้น), SD2 = ระยะยาว ยิ่งสูงยิ่งไม่สม่ำเสมอ — AF สูงทั้งคู่" /></span>
            <span className="dx-mono">SD2 {sd2.toFixed(0)} ms</span>
            <span className="dx-mono">n = {rr.length + 1} beats</span>
          </div>
        </>
      )}
    </div>
  );
}
