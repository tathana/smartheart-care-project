import React, { useEffect, useState } from 'react';
import { getSessionBeats } from '../../services/api';
import { windowToFocusSample } from './explainUtils';
import SmartFlags from './SmartFlags';
import DecisionTrace from './DecisionTrace';
import WindowTrend from './WindowTrend';
import PoincarePlot from './PoincarePlot';
import ModalityRing from './ModalityRing';
import RawVsCalibrated from './RawVsCalibrated';
import SafetyGatePanel from './SafetyGatePanel';
import MorphologyPanel from './MorphologyPanel';
import ModelCard from './ModelCard';
import './explain.css';

// Composes the whole explainable-AI doctor suite. Fetches beats once (for the
// Poincaré plot and beat count) and wires deep-links into the existing ECGViewer
// via onFocusSample.
export default function DoctorExplainSuite({ data, sessionId, primaryLabel, onFocusSample, onViewBeats }) {
  const [beats, setBeats] = useState([]);

  useEffect(() => {
    if (!sessionId) return;
    let ignore = false;
    getSessionBeats(sessionId)
      .then((b) => { if (!ignore) setBeats(Array.isArray(b) ? b : []); })
      .catch(() => { if (!ignore) setBeats([]); });
    return () => { ignore = true; };
  }, [sessionId]);

  const focusWindow = (win) => {
    if (onFocusSample) onFocusSample(windowToFocusSample(win, data));
    const ecg = document.getElementById('dx-ecg-anchor') || document.querySelector('.ecg-viewer-container');
    if (ecg) {
      ecg.scrollIntoView({ behavior: 'smooth', block: 'center' });
      ecg.classList.add('dx-hl');
      setTimeout(() => ecg.classList.remove('dx-hl'), 1400);
    }
  };

  const scrollToId = (id) => {
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      el.classList.add('dx-hl');
      setTimeout(() => el.classList.remove('dx-hl'), 1400);
    }
  };

  return (
    <div className="dx-explain">
      <SmartFlags data={data} primaryLabel={primaryLabel} onFocusWindow={focusWindow} scrollToId={scrollToId} />

      <DecisionTrace data={data} primaryLabel={primaryLabel} beatCount={beats.length || null} />

      <section className="dx-sec" id="dx-temporal">
        <div className="dx-sechead">
          <span className="dx-n">03</span>
          <h3>Temporal Evidence</h3>
          <p>How the call held up over the recording, and the beat-to-beat rhythm signature.</p>
        </div>
        <div className="dx-grid2">
          <WindowTrend data={data} onFocusWindow={focusWindow} primaryLabel={primaryLabel} />
          <PoincarePlot beats={beats} />
        </div>
      </section>

      <section className="dx-sec" id="dx-composition">
        <div className="dx-sechead">
          <span className="dx-n">04</span>
          <h3>Decision Composition &amp; Safety</h3>
          <p>What drove the call, the network's real output, and how the signal cleared the contract.</p>
        </div>
        <div className="dx-grid2">
          <ModalityRing data={data} />
          <RawVsCalibrated data={data} />
        </div>
        <div style={{ marginTop: 16 }}>
          <SafetyGatePanel data={data} />
        </div>
      </section>

      <MorphologyPanel data={data} onViewBeats={onViewBeats} />

      <ModelCard data={data} />
    </div>
  );
}
