import React, { useEffect, useState } from 'react';
import { getSessionBeats } from '../services/api';
import { X, HeartPulse, CheckCircle2, AlertCircle } from 'lucide-react';
import './BeatDrillDown.css';

const BeatDrillDown = ({ sessionId, selectedWindow, selectedWindowInfo, onBeatClick, onClose }) => {
  const [beats, setBeats] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!sessionId) return;
    const fetchBeats = async () => {
      setLoading(true);
      try {
        const data = await getSessionBeats(sessionId);
        setBeats(data || []);
      } catch (e) {
        console.error('Failed to fetch beats:', e);
        setBeats([]);
      } finally {
        setLoading(false);
      }
    };

    // Only fetch beats if we are in "View All Beats" mode (no specific window selected)
    if (!selectedWindow) {
      fetchBeats();
    } else {
      setLoading(false);
    }
  }, [sessionId, selectedWindow]);

  return (
    <div className="beat-overlay" onClick={onClose}>
      <div className="beat-panel glass-card" onClick={e => e.stopPropagation()}>
        <div className="beat-panel-header">
          <div className="beat-panel-title">
            <HeartPulse size={22} />
            <h3>
              {selectedWindowInfo
                ? `Window ${selectedWindowInfo.index} Rhythm Classification`
                : 'Beat-Level Morphology Analysis'}
            </h3>
          </div>
          <button className="close-btn" onClick={onClose} aria-label="Close beat drill-down" title="Close"><X size={20} /></button>
        </div>

        {loading && <div className="beat-loading">Loading data...</div>}

        {!loading && (
          selectedWindowInfo ? (
            /* Rhythm Detail View */
            <div className="model2-drilldown-content">
              {/* 1. Rhythm Probabilities */}
              <div className="model2-section">
                <h4>📊 Rhythm Probability Distribution</h4>
                <div className="probs-container">
                  {[
                    { label: 'Normal', val: selectedWindowInfo.ai_analysis?.normal_prob_cal, class: 'rhythm-normal' },
                    { label: 'AFib', val: selectedWindowInfo.ai_analysis?.af_prob_cal, class: 'rhythm-af' },
                    { label: 'PAC', val: selectedWindowInfo.ai_analysis?.pac_prob_cal, class: 'rhythm-pac' },
                    { label: 'PVC', val: selectedWindowInfo.ai_analysis?.pvc_prob_cal, class: 'rhythm-pvc' },
                  ].map((p, idx) => {
                    const pct = ((p.val || 0) * 100).toFixed(1);
                    return (
                      <div key={idx} className="prob-row">
                        <span className="prob-label-text">{p.label}</span>
                        <div className="prob-bar-wrapper">
                          <div className={`prob-bar-fill ${p.class}`} style={{ width: `${pct}%` }}></div>
                        </div>
                        <span className="prob-pct-text">{pct}%</span>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* 2. Rhythm & HRV Features */}
              <div className="model2-section">
                <h4>🩺 Rhythm & HRV Features</h4>
                <div className="features-grid">
                  <div className="feature-item">
                    <span className="feat-label">Average HR</span>
                    <span className="feat-val">{(selectedWindowInfo.rr_feature?.hr_avg || 0).toFixed(1)} bpm</span>
                  </div>
                  <div className="feature-item">
                    <span className="feat-label">Mean R-R</span>
                    <span className="feat-val">{((selectedWindowInfo.rr_feature?.rr_mean || 0) * 1000).toFixed(0)} ms</span>
                  </div>
                  <div className="feature-item">
                    <span className="feat-label">R-R Deviation (SDNN)</span>
                    <span className="feat-val">{((selectedWindowInfo.rr_feature?.rr_std || 0) * 1000).toFixed(1)} ms</span>
                  </div>
                  <div className="feature-item">
                    <span className="feat-label">RMSSD (AFib Marker)</span>
                    <span className="feat-val">{((selectedWindowInfo.rr_feature?.rmssd || 0) * 1000).toFixed(1)} ms</span>
                  </div>
                  <div className="feature-item">
                    <span className="feat-label">CV-RR</span>
                    <span className="feat-val">{(selectedWindowInfo.rr_feature?.cv_rr || 0).toFixed(3)}</span>
                  </div>
                  <div className="feature-item">
                    <span className="feat-label">Rhythm Entropy</span>
                    <span className="feat-val">{(selectedWindowInfo.ai_analysis?.entropy_score || 0).toFixed(3)}</span>
                  </div>
                </div>
              </div>

              {/* 3. Decision Observability */}
              <div className="model2-section">
                <h4>🧠 AI Decision & Safety Observability</h4>
                <div className="observability-row">
                  <div className="obs-card">
                    <span className="obs-label">Confidence</span>
                    <span className="obs-val">{(selectedWindowInfo.confidence_score * 100).toFixed(1)}%</span>
                  </div>
                  <div className="obs-card">
                    <span className="obs-label">Uncertainty</span>
                    <span className="obs-val">{((selectedWindowInfo.ai_analysis?.uncertainty_score || 0) * 100).toFixed(1)}%</span>
                  </div>
                  <div className="obs-card">
                    <span className="obs-label">Consistency</span>
                    <span className="obs-val">{((selectedWindowInfo.ai_analysis?.consistency_score || 0) * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>

              {/* 4. AI Clinical Reasoning */}
              {selectedWindowInfo.ai_analysis?.reasoning_message && (
                <div className="model2-reasoning-box">
                  <strong>AI Clinical Reasoning:</strong>
                  <p>{selectedWindowInfo.ai_analysis.reasoning_message}</p>
                </div>
              )}
            </div>
          ) : (
            /* View All Beats (Morphological Waveform Analysis) */
            <>
              {beats.length === 0 ? (
                <div className="beat-no-data">
                  <AlertCircle size={32} />
                  <p>No morphology data available for this session.</p>
                  <span>Beat analysis is only available for sessions recorded after the latest AI pipeline update.</span>
                </div>
              ) : (
                <>
                  <div className="beat-summary-row">
                    <span className="beat-count-badge">{beats.length} beats analyzed</span>
                  </div>

                  <div className="beat-table-wrapper">
                    <table className="beat-table">
                      <thead>
                        <tr>
                          <th>#</th>
                          <th>Time (ms)</th>
                          <th><span className="dot-p"></span> P Wave</th>
                          <th><span className="dot-qrs"></span> QRS</th>
                          <th><span className="dot-t"></span> T Wave</th>
                          <th>Label</th>
                          <th>Quality</th>
                        </tr>
                      </thead>
                      <tbody>
                        {beats.map((beat, idx) => {
                          const isAbn = beat.beat_label === 'Abnormal';
                          return (
                            <tr
                              key={beat.beat_id}
                              className={`beat-row-clickable ${isAbn ? 'row-abnormal' : ''}`}
                              onClick={() => {
                                if (onBeatClick) onBeatClick(beat.r_peak_index);
                                onClose();
                              }}
                            >
                              <td className="beat-num">{idx + 1}</td>
                              <td className="beat-time">{(beat.r_peak_index * 10).toFixed(0)}</td>
                              <td>
                                <div className="prob-cell">
                                  <span className="prob-val">
                                    {beat.p_abnormality !== null ? `${(beat.p_abnormality * 100).toFixed(1)}%` : '—'}
                                  </span>
                                  <div className="mini-bar">
                                    <div className="mini-fill mini-fill-p" style={{ width: `${(beat.p_abnormality || 0) * 100}%` }}></div>
                                  </div>
                                </div>
                              </td>
                              <td>
                                <div className="prob-cell">
                                  <span className="prob-val">
                                    {beat.qrs_abnormality !== null ? `${(beat.qrs_abnormality * 100).toFixed(1)}%` : '—'}
                                  </span>
                                  <div className="mini-bar">
                                    <div className="mini-fill mini-fill-qrs" style={{ width: `${(beat.qrs_abnormality || 0) * 100}%` }}></div>
                                  </div>
                                </div>
                              </td>
                              <td>
                                <div className="prob-cell">
                                  <span className="prob-val">
                                    {beat.t_abnormality !== null ? `${(beat.t_abnormality * 100).toFixed(1)}%` : '—'}
                                  </span>
                                  <div className="mini-bar">
                                    <div className="mini-fill mini-fill-t" style={{ width: `${(beat.t_abnormality || 0) * 100}%` }}></div>
                                  </div>
                                </div>
                              </td>
                              <td>
                                <span className={`beat-badge ${isAbn ? 'badge-abn' : 'badge-normal'}`}>
                                  {isAbn
                                    ? <><AlertCircle size={12} /> Abnormal</>
                                    : <><CheckCircle2 size={12} /> Normal</>
                                  }
                                </span>
                              </td>
                              <td>
                                <div className="quality-bar">
                                  <div className="quality-fill" style={{ width: `${(beat.beat_quality || 0) * 100}%` }}></div>
                                </div>
                                <span className="quality-val">{beat.beat_quality ? `${(beat.beat_quality * 100).toFixed(0)}%` : '—'}</span>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>

                  <div className="beat-legend">
                    <span><span className="dot-p"></span> P Wave = Atrial Depolarization</span>
                    <span><span className="dot-qrs"></span> QRS = Ventricular Depolarization</span>
                    <span><span className="dot-t"></span> T Wave = Ventricular Repolarization</span>
                  </div>
                </>
              )}
            </>
          )
        )}
      </div>
    </div>
  );
};

export default BeatDrillDown;
