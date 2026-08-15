import React from 'react';
import InfoTip from './InfoTip';
import { CLASS_ORDER, CLASS_META, calibratedProbs, rawProbs, pct } from './explainUtils';

// Raw network output vs calibrated (final) probability, per class.
export default function RawVsCalibrated({ data }) {
  const raw = rawProbs(data);
  const cal = calibratedProbs(data);

  return (
    <div className="dx-card">
      <h4>Raw vs calibrated probabilities
        <InfoTip text="AI มักมั่นใจเกินจริง Calibration คือการปรับความมั่นใจให้ตรงกับความถูกต้องจริง — เวลาบอก 70% ควรถูกจริงราว 70 ครั้งใน 100 ค่าที่ใช้ตัดสินคือ calibrated" />
      </h4>
      <p className="dx-sub">Bar = calibrated probability (the value used for the decision) · tick = the raw network output it came from.</p>
      <div style={{ marginTop: 14 }}>
        {CLASS_ORDER.map((c) => {
          const color = CLASS_META[c].color;
          return (
            <div className="dx-prow" key={c}>
              <span className="dx-plab"><i className="dx-sw" style={{ background: color }} />{c}</span>
              {/* Bullet chart: the bar is the value that decides, the tick is the
                  reference it moved from. Drawing raw as a second filled bar hid it
                  completely whenever calibration raised the probability. */}
              <div className="dx-track">
                <i style={{ width: pct(cal[c]), background: color }} />
                <span className="dx-tick" style={{ left: `calc(${pct(raw[c])} - 1px)` }} title={`raw ${pct(raw[c])}`} />
              </div>
              <span className="dx-pval">raw {pct(raw[c])} · <b>cal {pct(cal[c])}</b></span>
            </div>
          );
        })}
      </div>
      <div className="dx-legend">
        <span><i style={{ background: 'var(--dx-muted)' }} />Calibrated (used)</span>
        <span><i style={{ background: 'var(--dx-ink)', width: 2, height: 11 }} />Raw output</span>
      </div>
    </div>
  );
}
