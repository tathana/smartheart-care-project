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
      <p className="dx-sub">Faint bar = raw model output · solid bar = calibrated (the value used for the decision).</p>
      <div style={{ marginTop: 14 }}>
        {CLASS_ORDER.map((c) => {
          const color = CLASS_META[c].color;
          return (
            <div className="dx-prow" key={c}>
              <span className="dx-plab"><i className="dx-sw" style={{ background: color }} />{c}</span>
              <div className="dx-track">
                <i className="dx-raw" style={{ width: pct(raw[c]), background: color }} />
                <i style={{ width: pct(cal[c]), background: color }} />
              </div>
              <span className="dx-pval">raw {pct(raw[c])} · <b>cal {pct(cal[c])}</b></span>
            </div>
          );
        })}
      </div>
      <div className="dx-legend">
        <span><i style={{ background: 'var(--dx-muted)', opacity: 0.4 }} />Raw output</span>
        <span><i style={{ background: 'var(--dx-muted)' }} />Calibrated (used)</span>
      </div>
    </div>
  );
}
