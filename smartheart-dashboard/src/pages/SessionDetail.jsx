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

function translateRisk(risk) {
  if (!risk) return 'ไม่ระบุ';
  const r = risk.toLowerCase();
  if (r === 'low') return 'ต่ำ (Normal)';
  if (r === 'moderate') return 'ปานกลาง (Warning)';
  if (r === 'high') return 'สูง (Critical)';
  return risk;
}

function translateDiagnosis(label, isCaregiver) {
  if (!label) return '—';
  if (!isCaregiver) return label;
  const l = label.toLowerCase();
  if (l === 'normal') return 'ชีพจรเต้นปกติ';
  if (l === 'af') return 'พบภาวะหัวใจเต้นผิดจังหวะ (AFib)';
  if (l === 'pac') return 'พบชีพจรเต้นแทรกก่อนกำหนด (PAC)';
  if (l === 'pvc') return 'พบชีพจรเต้นแทรกก่อนกำหนด (PVC)';
  if (l === 'unknown') return 'ไม่สามารถสรุปผลได้ (เนื่องจากสัญญาณรบกวน)';
  return label;
}

function getCaregiverRecommendation(label, recommendation) {
  if (!label) return recommendation;
  const l = label.toLowerCase();
  if (l === 'normal') {
    return 'การทำงานของชีพจรหัวใจเป็นปกติ ไม่มีสัญญาณบ่งชี้ความผิดปกติ แนะนำให้ดูแลรักษาสุขภาพ ออกกำลังกายและนอนหลับพักผ่อนตามปกติค่ะ';
  }
  if (l === 'af') {
    return 'ระบบตรวจพบภาวะหัวใจเต้นพลิ้ว (AFib) แนะนำให้หลีกเลี่ยงเครื่องดื่มกระตุ้นหัวใจ (ชา กาแฟ น้ำอัดลม) พักผ่อนให้เพียงพอ หากผู้สูงอายุมีอาการใจสั่น หายใจหอบ หรือแน่นหน้าอก โปรดนำส่งโรงพยาบาลหรือปรึกษาแพทย์เฉพาะทางทันที';
  }
  if (l === 'pac' || l === 'pvc') {
    return 'ตรวจพบภาวะชีพจรเต้นแทรกก่อนกำหนด ซึ่งมักเกิดจากความเครียด พักผ่อนไม่พอ หรือคาเฟอีน แนะนำให้จำกัดชา กาแฟ และส่งเสริมให้ผู้สูงอายุนอนหลับอย่างสงบและเพียงพอ หากมีอาการเป็นบ่อยหรือต่อเนื่อง ควรนัดหมายแพทย์เพื่อปรึกษาเพิ่มเติม';
  }
  if (l === 'unknown') {
    return 'สัญญาณชีพจรมีคลื่นรบกวนสูงทำให้การประเมินไม่สมบูรณ์ กรุณาตรวจสอบการรัดสายคาด Movesense ให้กระชับพอดี และพยายามวัดซ้ำโดยให้ผู้สูงอายุนั่งนิ่งๆ ไม่พูดคุยหรือขยับตัวตลอด 5 นาที';
  }
  return recommendation;
}

function formatSignalQuality(quality, isCaregiver = false) {
  if (!quality) return 'N/A';
  if (!isCaregiver) return quality;
  const q = quality.toLowerCase();
  if (q === 'excellent') return 'ดีเยี่ยม';
  if (q === 'good') return 'ดี';
  if (q === 'poor') return 'รบกวนสูง';
  if (q === 'bad') return 'สัญญาณเสีย';
  return quality;
}

const renderCaregiverCoachingPanel = (label, patientName) => {
  if (!label) return null;
  const l = label.toLowerCase();
  
  let cardTitle = '';
  let sections = [];
  
  if (l === 'normal') {
    cardTitle = 'แผงคำแนะนำการดูแลสุขภาพทั่วไป';
    sections = [
      {
        title: 'การปฏิบัติตนและไลฟ์สไตล์',
        items: [
          'ดูแลให้ดื่มน้ำสะอาด 1.5 - 2 ลิตรต่อวัน เพื่อรักษาการไหลเวียนโลหิตที่ดี',
          'ให้ผู้สูงอายุออกกำลังกายในระดับปานกลางอย่างปลอดภัย เช่น การเดินแกว่งแขน 20 นาที หรือเดินเล่นในสวนรอบบ้าน',
          'ดูแลให้รับประทานผักผลไม้ อาหารที่มีกากใยสูง และหลีกเลี่ยงอาหารที่เค็มจัดหรือหวานจัด'
        ]
      },
      {
        title: 'การตรวจวัดติดตามผล',
        items: [
          'ตรวจวัดชีพจรด้วยอุปกรณ์สวมใส่อย่างน้อยสัปดาห์ละ 2-3 ครั้งตามเวลาเดิมที่สะดวก',
          'บันทึกอาการทางร่างกายเบื้องต้น เช่น นอนหลับสบายดีหรือไม่ มีความเครียดสะสมหรือไม่'
        ]
      }
    ];
  } else if (l === 'af') {
    cardTitle = 'แผงคำแนะนำพิเศษสำหรับการเฝ้าระวังภาวะหัวใจเต้นผิดจังหวะ (AFib)';
    sections = [
      {
        title: 'การลดสิ่งกระตุ้นและการจัดสภาพแวดล้อม',
        items: [
          'งดกาแฟ ชา น้ำอัดลม ยาชูกำลัง หรือเครื่องดื่มแอลกอฮอล์โดยเด็ดขาด เนื่องจากเป็นสิ่งเร้าหลักต่อจังหวะหัวใจ',
          'จัดห้องนอนให้อากาศถ่ายเทสะดวก ไม่มีเสียงดังรบกวน เพื่อลดอัตราหัวใจเต้นเร็วช่วงกลางคืน',
          'หลีกเลี่ยงกิจกรรมที่เหนื่อยล้าหรือต้องออกแรงเบ่งกะทันหัน'
        ]
      },
      {
        title: 'จุดสังเกตอาการผิดปกติ (รีบพบแพทย์หากพบอาการเหล่านี้)',
        items: [
          'ผู้สูงอายุบ่นใจสั่น ใจหวิว หรือรู้สึกหัวใจสะดุดกะทันหัน',
          'มีอาการแน่นหน้าอก หายใจไม่อิ่ม รู้สึกเวียนหัว หน้ามืด หรือทรงตัวไม่ได้',
          'เหงื่อออกท่วมตัว แขนขาไม่มีแรง หรือจังหวะชีพจรที่ข้อมือสั่นเบาและไม่สม่ำเสมอ'
        ]
      },
      {
        title: 'การช่วยเหลือเบื้องต้นเมื่อมีอาการ',
        items: [
          'ให้ผู้สูงอายุนอนราบกับเตียงทันที ปลดกระดุมเสื้อให้สบาย หายใจเข้าลึก ๆ ช้า ๆ',
          'จัดเตรียมน้ํามะนาวหรือน้ําอุ่นให้จิบทีละน้อยเพื่อช่วยผ่อนคลายระบบประสาท',
          'หากนอนพักแล้ว 10 นาทีชีพจรยังไม่สม่ำเสมอและมีอาการแน่นหน้าอกร่วมด้วย โปรดโทรสายด่วน 1669 ทันที'
        ]
      }
    ];
  } else if (l === 'pac' || l === 'pvc') {
    cardTitle = 'แผงคำแนะนำสำหรับการดูแลผู้ป่วยที่มีภาวะชีพจรเต้นแทรกก่อนกำหนด (PAC/PVC)';
    sections = [
      {
        title: 'การปรับเปลี่ยนพฤติกรรมในชีวิตประจำวัน',
        items: [
          'ควบคุมการดื่มชาหรือกาแฟของผู้สูงอายุ ไม่ควรดื่มเกินวันละ 1 แก้วเล็กช่วงเช้า หรือดีที่สุดควรงดชั่วคราว',
          'ส่งเสริมให้เข้านอนเป็นเวลา (ไม่เกิน 21.00 - 22.00 น.) เพราะการอดนอนส่งผลต่อชีพจรเต้นแทรกโดยตรง',
          'ชวนทำกิจกรรมคลายเครียดเบาๆ เช่น การคุยเรื่องสนุกสนาน ฟังเพลงธรรมะ หรือรดน้ำต้นไม้'
        ]
      },
      {
        title: 'คำแนะนำการวัดและการสังเกตอาการ',
        items: [
          'หากวัดพบ PAC/PVC บ่อยขึ้นในช่วงสัปดาห์นี้ แต่อาการทั่วไปยังปกติ ให้เน้นเฝ้าระวังเรื่องการนอนหลับและการลดความเครียด',
          'หากผู้สูงอายุมีอาการเหนื่อยง่าย อ่อนเพลียต่อเนื่องหลายวัน ควรจดสถิติการเกิดแล้วนำไปปรึกษาแพทย์ประจำตัวในการตรวจครั้งถัดไป'
        ]
      }
    ];
  } else if (l === 'unknown' || l === 'refused') {
    cardTitle = 'แผงคู่มือการแก้ไขและเตรียมความพร้อมในการวัด (สัญญาณรบกวน SQI ต่ำ)';
    sections = [
      {
        title: 'ขั้นตอนการปรับตำแหน่งสายคาดอก',
        items: [
          'ตรวจเช็คขั้วเซนเซอร์ยางสีดำของ Movesense ว่าแนบสนิทกับผิวหนังบริเวณกลางอกใต้ราวนมหรือไม่',
          'ปรับสายคาดให้ตึงกระชับพอดี ไม่หลวมจนเลื่อนได้เวลาขยับตัว และไม่รัดแน่นจนหายใจลำบากเกินไป',
          'หากเป็นไปได้ ให้ใช้เจลสื่อสัญญาณหรือผ้าชุบน้ำเช็ดบริเวณขั้วเซนเซอร์ยางดำหมาดๆ ก่อนใส่ จะช่วยให้สัญญาณคลื่นไฟฟ้าวิ่งได้ดีขึ้น'
        ]
      },
      {
        title: 'คำแนะนำระหว่างการตรวจวัด 5 นาที',
        items: [
          'ให้ผู้สูงอายุนั่งเอนหลังบนเก้าอี้ที่มีพนักพิง ปล่อยไหล่ผ่อนคลาย ไม่เกร็งตัว',
          'งดการพูดคุย การหัวเราะ การสวมรองเท้าเดิน หรือการก้มตัวขยับเสื้อผ้าในระหว่างที่ระบบทำการบันทึกค่า',
          'หลีกเลี่ยงการวัดใกล้เครื่องใช้ไฟฟ้าขนาดใหญ่ที่มีกระแสไฟรั่ว เช่น ตู้เย็นเก่า หรือมอเตอร์พัดลมหมุนสั่นสะเทือน'
        ]
      }
    ];
  }
  
  return (
    <div className="caregiver-detailed-coaching glass-card mt-top">
      <div className="coaching-main-header">
        <HeartPulse size={24} className="icon-pink" />
        <h3>{cardTitle}</h3>
      </div>
      <div className="coaching-sections-grid">
        {sections.map((sec, idx) => (
          <div key={idx} className="coaching-section-box">
            <h5>{sec.title}</h5>
            <ul className="coaching-item-bullets">
              {sec.items.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
};

const SessionDetail = () => {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showBeats, setShowBeats] = useState(false);
  const [selectedWindow, setSelectedWindow] = useState(null);
  const [focusSampleIndex, setFocusSampleIndex] = useState(null);

  const userRole = localStorage.getItem('smartheart_role') || 'role_doctor';
  const isCaregiver = userRole === 'role_caregiver';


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
      <p>{isCaregiver ? 'กำลังโหลดรายงานผลประเมิน...' : 'Loading Clinical Assessment…'}</p>
    </div>
  );
  if (!data) return <div className="error-state">{isCaregiver ? 'ไม่สามารถโหลดรายงานประเมินผลได้' : 'Failed to load session analysis.'}</div>;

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
        <Link to="/" className="back-btn">
          <ArrowLeft size={20} /> {isCaregiver ? 'กลับสู่หน้าหลัก' : 'Back to Sessions'}
        </Link>
        <div className="header-title-row">
          <h2>{isCaregiver ? 'รายงานผลการประเมินชีพจรด้วยปัญญาประดิษฐ์' : 'Clinical AI Assessment'}</h2>
          <div className="header-actions">
            <span className="session-id-large">ID: {id}</span>
            {!isCaregiver && (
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
            )}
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
          <span className="assessment-label">
            {isCaregiver ? 'สรุปผลการประเมินหัวใจโดย AI' : 'FINAL AI ASSESSMENT'}
          </span>
          <span className="assessment-risk">
            {isCaregiver 
              ? `ระดับความเสี่ยง: ${translateRisk(summary.risk_level)}` 
              : `${summary.risk_level} Risk`
            }
          </span>
        </div>
        <div className="assessment-main">
          <h1 className="diagnosis-huge">{translateDiagnosis(summary.prediction_label, isCaregiver)}</h1>
          <div className="assessment-certainty">
            <span className="certainty-value">{certaintyValue}%</span>
            <span className="certainty-label">{isCaregiver ? 'ระดับความน่าเชื่อถือ' : 'AI Certainty'}</span>
          </div>
        </div>
        <div className="assessment-footer">
          <Info size={18} />
          <span>{getCaregiverRecommendation(summary.prediction_label, summary.recommendation)}</span>
        </div>
      </div>

      {/* ── ECG Signal Viewer (always shown) ── */}
      <div className="section-title mt-top">
        <Activity size={24} className="icon-cyan" />
        <h3>{isCaregiver ? 'กราฟแสดงจังหวะคลื่นหัวใจ 5 นาที' : 'ECG Signal Preview'}</h3>
      </div>
      <ECGViewer
        sessionId={id}
        windowDetails={window_details}
        focusSampleIndex={focusSampleIndex}
        sessionInfo={{
          status: translateDiagnosis(summary?.prediction_label || status, isCaregiver),
          heartRate: window_details?.length > 0 ? (window_details.reduce((acc, w) => acc + (w.rr_feature?.hr_avg || 0), 0) / window_details.length) : null,
          signalQuality: formatSignalQuality(pipeline_status?.signal_quality, isCaregiver),
          reliability: summary?.confidence_score
        }}
      />
      {isCaregiver && (
        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '8px' }}>
          * หมายเหตุสำหรับญาติผู้ดูแล: กราฟเส้นชีพจรหัวใจนี้ใช้แสดงการตรวจวิเคราะห์จังหวะการเต้นเบื้องต้น หากจุดใดมีสัญญาณกระตุกขึ้นสูงคือจังหวะการเต้นปกติ
        </p>
      )}

      {/* ── Caregiver Daily Care & Guidance Panel (Caregiver Only) ── */}
      {isCaregiver && renderCaregiverCoachingPanel(summary?.prediction_label || status, data.patient_name)}

      {/* ── Pipeline Observability (Doctor Only) ── */}
      {!isCaregiver && (
        <>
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
        </>
      )}

      {/* ── Beat-Level Morphology + 10s Rhythm Classifiers (Doctor Only) ── */}
      {!isRefused && !isCaregiver && (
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

      {/* ── Beat Drill-Down Panel (Doctor Only) ── */}
      {!isCaregiver && showBeats && (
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
