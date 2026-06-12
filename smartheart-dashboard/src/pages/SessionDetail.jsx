import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { getSessionAnalysis } from '../services/api';
import {
  ArrowLeft, Activity, ShieldAlert, HeartPulse, Info,
  CheckCircle2, AlertTriangle, Zap, ActivitySquare, FileDown, List
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import ECGViewer from '../components/ECGViewer';
import SafetyAuditView from '../components/SafetyAuditView';
import BeatDrillDown from '../components/BeatDrillDown';
import ExportButton from '../components/ExportButton';
import './SessionDetail.css';

const SessionDetail = () => {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showBeats, setShowBeats] = useState(false);
  const [selectedWindow, setSelectedWindow] = useState(null);
  const [focusSampleIndex, setFocusSampleIndex] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const analysis = await getSessionAnalysis(id);
        setData(analysis);
      } catch (error) {
        console.error("Error fetching session analysis:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [id]);

  if (loading) return (
    <div className="loading-state">
      <div className="loading-pulse"><Activity size={32} /></div>
      <p>Loading Clinical Assessment…</p>
    </div>
  );
  if (!data) return <div className="error-state">Failed to load session analysis.</div>;

  const { summary, probabilities, pipeline_status, beat_morphology, window_details, status } = data;
  const isRefused = status === 'refused' || summary?.prediction_label === 'Unknown';

  const probData = probabilities?.calibrated ? [
    { name: 'Normal',  value: (probabilities.calibrated.normal_prob_cal || 0) * 100, color: '#10B981' },
    { name: 'AFib',   value: (probabilities.calibrated.af_prob_cal || 0) * 100,     color: '#EF4444' },
    { name: 'PAC',    value: (probabilities.calibrated.pac_prob_cal || 0) * 100,    color: '#F59E0B' },
    { name: 'PVC',    value: (probabilities.calibrated.pvc_prob_cal || 0) * 100,    color: '#F59E0B' },
  ] : [];

  const certaintyValue = ((summary?.confidence_score || 0) * 100).toFixed(1);

  return (
    <div className="session-detail">

      {/* ── Header ── */}
      <div className="detail-header">
        <Link to="/" className="back-btn"><ArrowLeft size={20} /> Back to Sessions</Link>
        <div className="header-title-row">
          <h2>Clinical AI Assessment</h2>
          <div className="header-actions">
            <span className="session-id-large">ID: {id}</span>
            <ExportButton
              sessionId={id}
              summary={summary}
              pipelineStatus={pipeline_status}
              beatMorphology={beat_morphology}
              probabilities={probabilities}
              avgHeartRate={window_details?.length > 0 ? (window_details.reduce((acc, w) => acc + (w.rr_feature?.hr_avg || 0), 0) / window_details.length).toFixed(1) : '78.4'}
              durationSeconds={window_details?.length > 0 ? window_details.length * 10 : 30}
              signalQuality={pipeline_status?.signal_quality || 'Excellent'}
              patientName={data.patient_name}
              patientEmail={data.patient_email}
              patientPhone={data.patient_phone}
              patientGender={data.patient_gender}
              patientAge={data.patient_age}
            />
          </div>
        </div>
      </div>

      {/* ── Safety Audit (Refused only) ── */}
      {isRefused && (
        <SafetyAuditView
          summary={summary}
          pipelineStatus={pipeline_status}
          isRefused={isRefused}
        />
      )}

      {/* ── Final Assessment Card ── */}
      <div className={`final-assessment-card glass-card risk-${summary.risk_level?.toLowerCase()}`}>
        <div className="assessment-top">
          <span className="assessment-label">FINAL AI ASSESSMENT</span>
          <span className="assessment-risk">{summary.risk_level} Risk</span>
        </div>
        <div className="assessment-main">
          <h1 className="diagnosis-huge">{summary.prediction_label}</h1>
          <div className="assessment-certainty">
            <span className="certainty-value">{certaintyValue}%</span>
            <span className="certainty-label">AI Certainty</span>
          </div>
        </div>
        <div className="assessment-footer">
          <Info size={18} />
          <span>{summary.recommendation}</span>
        </div>
      </div>

      {/* ── ECG Signal Viewer (always shown) ── */}
      <div className="section-title mt-top">
        <Activity size={24} className="icon-cyan" />
        <h3>ECG Signal Preview</h3>
      </div>
      <ECGViewer
        sessionId={id}
        windowDetails={window_details}
        focusSampleIndex={focusSampleIndex}
        sessionInfo={{
          status: summary?.prediction_label || status,
          heartRate: window_details?.length > 0 ? (window_details.reduce((acc, w) => acc + (w.rr_feature?.hr_avg || 0), 0) / window_details.length) : null,
          signalQuality: pipeline_status?.signal_quality,
          reliability: summary?.confidence_score
        }}
      />

      {/* ── Pipeline Observability ── */}
      <div className="section-title mt-top">
        <ActivitySquare size={24} className="icon-cyan" />
        <h3>Pipeline Observability</h3>
      </div>
      <div className="pipeline-grid">
        <div className="pipeline-card glass-card">
          <span className="pipe-label">Signal Quality (SQI)</span>
          <span className={`pipe-value quality-${pipeline_status.signal_quality?.toLowerCase()}`}>{pipeline_status.signal_quality}</span>
        </div>
        <div className="pipeline-card glass-card">
          <span className="pipe-label">Beat Detection</span>
          <span className="pipe-value">{pipeline_status.beat_detection}</span>
        </div>
        <div className="pipeline-card glass-card">
          <span className="pipe-label">Morphology Consistency</span>
          <span className="pipe-value">{pipeline_status.morphology_consistency}</span>
        </div>
        <div className="pipeline-card glass-card">
          <span className="pipe-label">Safety Gate</span>
          <span className={`pipe-value ${pipeline_status.safety_gate === 'Passed' ? 'text-green' : 'text-red'}`}>
            {pipeline_status.safety_gate}
          </span>
        </div>
      </div>

      {/* ── Beat-Level Morphology + 10s Rhythm Classifiers (not shown if refused) ── */}
      {!isRefused && (
        <>
          {/* Morphology Analysis */}
          <div className="section-title mt-top">
            <Zap size={24} className="icon-cyan" />
            <h3>Beat-Level Morphology Analysis</h3>
            <button className="beat-drill-btn" onClick={() => setShowBeats(true)}>
              <List size={15} /> View All Beats
            </button>
          </div>
          <div className="morphology-grid">
            {/* P-Wave */}
            <div className="morph-card glass-card">
              <div className="morph-header">
                <span className="morph-dot dot-p"></span>
                <h4>P Wave <span>(Atrial Depolarization)</span></h4>
                <div className={`morph-badge ${beat_morphology.p_abnormality_avg > 0.90 ? 'badge-abn' : 'badge-normal'}`}>
                  {beat_morphology.p_abnormality_avg > 0.90 ? 'Abnormal' : 'Normal'}
                </div>
              </div>
              <div className="morph-value">{(beat_morphology.p_abnormality_avg * 100).toFixed(1)}%</div>
              <div className="morph-label">Abnormality Probability</div>
              <div className="progress-bar morph-bar mt-4">
                <div className="progress-fill fill-p" style={{ width: `${beat_morphology.p_abnormality_avg * 100}%` }}></div>
              </div>
            </div>

            {/* QRS Complex */}
            <div className="morph-card glass-card">
              <div className="morph-header">
                <span className="morph-dot dot-qrs"></span>
                <h4>QRS Complex <span>(Ventricular Depolarization)</span></h4>
                <div className={`morph-badge ${beat_morphology.qrs_abnormality_avg > 0.775 ? 'badge-abn' : 'badge-normal'}`}>
                  {beat_morphology.qrs_abnormality_avg > 0.775 ? 'Abnormal' : 'Normal'}
                </div>
              </div>
              <div className="morph-value">{(beat_morphology.qrs_abnormality_avg * 100).toFixed(1)}%</div>
              <div className="morph-label">Abnormality Probability</div>
              <div className="progress-bar morph-bar mt-4">
                <div className="progress-fill fill-qrs" style={{ width: `${beat_morphology.qrs_abnormality_avg * 100}%` }}></div>
              </div>
            </div>

            {/* T-Wave */}
            <div className="morph-card glass-card">
              <div className="morph-header">
                <span className="morph-dot dot-t"></span>
                <h4>T Wave <span>(Ventricular Repolarization)</span></h4>
                <div className={`morph-badge ${beat_morphology.t_abnormality_avg > 0.775 ? 'badge-abn' : 'badge-normal'}`}>
                  {beat_morphology.t_abnormality_avg > 0.775 ? 'Abnormal' : 'Normal'}
                </div>
              </div>
              <div className="morph-value">{(beat_morphology.t_abnormality_avg * 100).toFixed(1)}%</div>
              <div className="morph-label">Abnormality Probability</div>
              <div className="progress-bar morph-bar mt-4">
                <div className="progress-fill fill-t" style={{ width: `${beat_morphology.t_abnormality_avg * 100}%` }}></div>
              </div>
            </div>
          </div>

          {/* Rhythm Reasoning */}
          <div className="section-title mt-top">
            <Activity size={24} className="icon-cyan" />
            <h3>Rhythm Classification & Reasoning</h3>
          </div>
          <div className="rhythm-grid">
            <div className="probability-card glass-card">
              <h4 className="card-title">Gated Fusion Probabilities</h4>
              <div className="chart-container">
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={probData} layout="vertical" margin={{ top: 5, right: 40, left: 20, bottom: 5 }}>
                    <XAxis type="number" hide domain={[0, 100]} />
                    <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} width={70} tick={{ fill: '#64748B', fontSize: 13 }} />
                    <Tooltip
                      formatter={(v) => [`${Number(v).toFixed(1)}%`, 'Probability']}
                      contentStyle={{ background: '#fff', border: '1px solid #E2E8F0', borderRadius: '8px', fontSize: '13px' }}
                    />
                    <Bar dataKey="value" radius={[0, 6, 6, 0]}>
                      {probData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="timeline-card glass-card">
              <h4 className="card-title">Analysis Timeline (10s Windows)</h4>
              <div className="timeline-blocks">
                {window_details.map((win, idx) => {
                  const riskClass = win.prediction_label === 'AF' ? 'risk-high' :
                                    win.prediction_label === 'Normal' ? 'risk-low' : 'risk-moderate';
                  return (
                    <div
                      key={idx}
                      className={`timeline-block ${riskClass} clickable-block`}
                      onClick={() => { setSelectedWindow(win.window_id); setShowBeats(true); }}
                      title="Click to view beat details"
                    >
                      <div className="block-header">
                        <span>Win {idx + 1}</span>
                        <span>{(win.confidence_score * 100).toFixed(0)}%</span>
                      </div>
                      <div className="block-label">{win.prediction_label}</div>
                      <div className="block-morph">
                        <HeartPulse size={12} /> {win.abnormal_beat_count} abn beats
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </>
      )}

      {/* ── Beat Drill-Down Panel ── */}
      {showBeats && (
        <BeatDrillDown
          sessionId={id}
          selectedWindow={selectedWindow}
          selectedWindowInfo={
            selectedWindow
              ? {
                  ...data.window_details.find(w => w.window_id === selectedWindow),
                  index: data.window_details.findIndex(w => w.window_id === selectedWindow) + 1
                }
              : null
          }
          onBeatClick={(idx) => setFocusSampleIndex(idx)}
          onClose={() => { setShowBeats(false); setSelectedWindow(null); }}
        />
      )}
    </div>
  );
};

export default SessionDetail;
