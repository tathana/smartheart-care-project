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
import DoctorExplainSuite from '../components/explain/DoctorExplainSuite';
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
  const [activeFusionWindowId, setActiveFusionWindowId] = useState(null);
  const [focusSampleIndex, setFocusSampleIndex] = useState(null);
  const [showAdvancedRefused, setShowAdvancedRefused] = useState(false);

  const userRole = localStorage.getItem('smartheart_role') || 'role_doctor';
  const isCaregiver = userRole === 'role_caregiver';
  // Legacy doctor analytics (pipeline observability, old morphology/rhythm/late-fusion
  // grids) are superseded by DoctorExplainSuite. Kept in the file but disabled to
  // avoid duplication; flip to true to restore the previous panels.
  const SHOW_LEGACY_PANELS = false;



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

  const { summary, probabilities, pipeline_status, beat_morphology, status, decision, attention_alert: attentionAlert } = data;
  if (!summary) return <div className="error-state">{isCaregiver ? 'ไม่สามารถโหลดรายงานประเมินผลได้' : 'Assessment data unavailable.'}</div>;
  const window_details = data.window_details || [];
  const isRefused = decision?.result_valid === false || status === 'refused' || summary?.prediction_label === 'Unknown';

  const activeLateFusion = activeFusionWindowId 
    ? (window_details.find(w => w.window_id === activeFusionWindowId)?.late_fusion || data.late_fusion)
    : data.late_fusion;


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
            {!isCaregiver && !isRefused && (
              <ExportButton
                sessionId={id}
                summary={summary}
                pipelineStatus={pipeline_status}
                beatMorphology={beat_morphology}
                probabilities={probabilities}
                lateFusion={data.late_fusion}
                windowDetails={window_details}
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

      {/* ── [Doctor Only] Advanced Toggle for Refused Sessions ── */}
      {!isCaregiver && isRefused && probabilities && (
        <div className="advanced-toggle-container glass-card" style={{ padding: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '1.25rem', marginBottom: '1.25rem', border: '1.5px solid var(--accent-blue)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <ShieldAlert style={{ color: '#F59E0B' }} size={24} />
            <div>
              <span style={{ fontWeight: '600', display: 'block', fontSize: '0.95rem' }}>[โหมดแพทย์] แสดงผลประเมินดิบของโมเดล (Advanced Reference Mode)</span>
              <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>ใช้เพื่อตรวจสอบลักษณะคลื่นและความสับสนของโมเดลเท่านั้น ห้ามใช้เพื่อวินิจฉัยรักษาคนไข้</span>
            </div>
          </div>
          <button
            className="btn-toggle-advanced"
            onClick={() => setShowAdvancedRefused(!showAdvancedRefused)}
            style={{
              background: showAdvancedRefused ? '#EF4444' : '#06B6D4',
              color: '#fff',
              border: 'none',
              padding: '0.5rem 1rem',
              borderRadius: '6px',
              cursor: 'pointer',
              fontWeight: '600',
              fontSize: '0.85rem',
              transition: 'all 0.2s ease',
              boxShadow: '0 2px 4px rgba(0,0,0,0.1)'
            }}
          >
            {showAdvancedRefused ? '✕ ปิดข้อมูลดิบ' : '🔓 เปิดข้อมูลดิบ'}
          </button>
        </div>
      )}

      {attentionAlert && !isRefused && (
        <div className="glass-card" style={{ border: '1px solid #F59E0B', background: '#FFFBEB', marginBottom: '1rem', padding: '1rem' }}>
          <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'flex-start' }}>
            <AlertTriangle size={24} color="#B45309" />
            <div>
              <strong>{attentionAlert.title}</strong>
              <p style={{ margin: '0.35rem 0' }}>{attentionAlert.message}</p>
              <small>This is a review notice generated from a valid High-risk safety result. It is not a diagnosis or emergency notification.</small>
            </div>
          </div>
        </div>
      )}

      {/* ── Final Assessment Card ── */}
      <div className={`final-assessment-card glass-card risk-${summary.risk_level?.toLowerCase()}`}>
        <div className="assessment-top">
          <span className="assessment-label">
            {isCaregiver ? 'สรุปผลการประเมินหัวใจโดย AI' : 'FINAL AI ASSESSMENT'}
          </span>
          <span className="assessment-risk">
            {isRefused
              ? (isCaregiver ? 'ผล AI ไม่พร้อมใช้งาน' : 'AI RESULT REFUSED')
              : isCaregiver
              ? `ระดับความเสี่ยง: ${translateRisk(summary.risk_level)}` 
              : `${summary.risk_level} Risk`
            }
          </span>
        </div>
        <div className="assessment-main">
          <h1 className="diagnosis-huge">
            {isRefused
              ? (isCaregiver ? 'กรุณาวัดคลื่นหัวใจใหม่' : 'No valid primary label')
              : translateDiagnosis(summary.display_primary_label || summary.prediction_label, isCaregiver)}
          </h1>
          {!isRefused && (
            <div className="assessment-certainty">
              <span className="certainty-value">{certaintyValue}%</span>
              <span className="certainty-label">{isCaregiver ? 'คะแนนของผลหลัก' : 'Primary model score'}</span>
            </div>
          )}
        </div>
        <div className="assessment-footer">
          <Info size={18} />
          <span>{isCaregiver ? getCaregiverRecommendation(summary.prediction_label, summary.recommendation) : summary.recommendation}</span>
        </div>
      </div>


      {/* ── ECG Signal Viewer (always shown) ── */}
      <div className="section-title mt-top" id="dx-ecg-anchor">
        <Activity size={24} className="icon-cyan" />
        <h3>{isCaregiver ? 'กราฟแสดงจังหวะคลื่นหัวใจ 5 นาที' : 'ECG Signal Preview'}</h3>
      </div>
      <ECGViewer
        sessionId={id}
        windowDetails={window_details}
        focusSampleIndex={focusSampleIndex}
        sessionInfo={{
          status: isRefused ? 'AI result unavailable' : translateDiagnosis(summary?.display_primary_label || summary?.prediction_label || status, isCaregiver),
          heartRate: window_details?.length > 0 ? (window_details.reduce((acc, w) => acc + (w.rr_feature?.hr_avg || 0), 0) / window_details.length) : null,
          signalQuality: formatSignalQuality(pipeline_status?.signal_quality, isCaregiver),
          // Confidence is an AI-derived metric; withhold it on refused sessions
          // (raw ECG stays visible, but no AI reliability figure).
          reliability: isRefused ? null : summary?.confidence_score
        }}
      />
      {isCaregiver && (
        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '8px' }}>
          * หมายเหตุสำหรับญาติผู้ดูแล: กราฟเส้นชีพจรหัวใจนี้ใช้แสดงการตรวจวิเคราะห์จังหวะการเต้นเบื้องต้น หากจุดใดมีสัญญาณกระตุกขึ้นสูงคือจังหวะการเต้นปกติ
        </p>
      )}

      {/* ── Explainable-AI Suite (Doctor Only) ── */}
      {!isCaregiver && (!isRefused || showAdvancedRefused) && (
        <DoctorExplainSuite
          data={data}
          sessionId={id}
          primaryLabel={summary?.display_primary_label || summary?.prediction_label}
          onFocusSample={setFocusSampleIndex}
          onViewBeats={() => { setSelectedWindow(null); setShowBeats(true); }}
        />
      )}

      {/* ── Caregiver Daily Care & Guidance Panel (Caregiver Only) ── */}
      {isCaregiver && !isRefused && renderCaregiverCoachingPanel(summary?.display_primary_label || summary?.prediction_label || status, data.patient_name)}

      {/* ── Pipeline Observability (Doctor Only) — legacy, superseded by suite ── */}
      {SHOW_LEGACY_PANELS && !isCaregiver && (
        <>
          <div className="section-title mt-top">
            <ActivitySquare size={24} className="icon-cyan" />
            <h3>Pipeline Observability</h3>
          </div>
          <div className="pipeline-grid">
            <div className="pipeline-card glass-card">
              <span className="pipe-label">Signal Quality (SQI)</span>
              <span className={`pipe-value quality-${pipeline_status?.signal_quality?.toLowerCase()}`}>{pipeline_status?.signal_quality}</span>
            </div>
            <div className="pipeline-card glass-card">
              <span className="pipe-label">Beat Detection</span>
              <span className="pipe-value">{pipeline_status?.beat_detection}</span>
            </div>
            <div className="pipeline-card glass-card">
              <span className="pipe-label">Morphology Consistency</span>
              <span className="pipe-value">{pipeline_status?.morphology_consistency}</span>
            </div>
            <div className="pipeline-card glass-card">
              <span className="pipe-label">Safety Gate</span>
              <span className={`pipe-value ${pipeline_status?.safety_gate === 'Passed' ? 'text-green' : 'text-red'}`}>
                {pipeline_status?.safety_gate}
              </span>
            </div>
          </div>
        </>
      )}

      {/* ── Beat-Level Morphology + 10s Rhythm Classifiers (Doctor Only) — legacy ── */}
      {SHOW_LEGACY_PANELS && (!isRefused || showAdvancedRefused) && !isCaregiver && (
        <>
          {isRefused && (
            <div className="warning-banner-red glass-card" style={{ background: 'rgba(239, 68, 68, 0.08)', border: '1.5px solid #EF4444', color: '#EF4444', padding: '1rem', borderRadius: '8px', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <AlertTriangle size={24} />
              <div>
                <strong style={{ display: 'block', fontSize: '0.95rem' }}>คำเตือนเรื่องความปลอดภัยทางคลินิก (Safety Warning)</strong>
                <span style={{ fontSize: '0.85rem', opacity: 0.9 }}>สัญญาณนี้ไม่ผ่านเกณฑ์ทดสอบความน่าเชื่อถือของ AI (Safety Gate 5) ข้อมูลวิเคราะห์ด้านล่างแสดงผลสำหรับทดสอบเครื่องมือเท่านั้น ห้ามนำไปอ้างอิงเพื่อรักษาเด็ดขาด</span>
              </div>
            </div>
          )}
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
              <div className="progress-bar morph-bar mt-4" style={{ position: 'relative' }}>
                <div className="progress-fill fill-p" style={{ width: `${beat_morphology.p_abnormality_avg * 100}%` }}></div>
                <div className="morph-threshold-line" style={{ left: '90%' }}>
                  <span className="threshold-label">90%</span>
                </div>
              </div>
              <div className="morph-threshold-note">Threshold: &gt;90% = Abnormal</div>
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
              <div className="progress-bar morph-bar mt-4" style={{ position: 'relative' }}>
                <div className="progress-fill fill-qrs" style={{ width: `${beat_morphology.qrs_abnormality_avg * 100}%` }}></div>
                <div className="morph-threshold-line" style={{ left: '77.5%' }}>
                  <span className="threshold-label">77.5%</span>
                </div>
              </div>
              <div className="morph-threshold-note">Threshold: &gt;77.5% = Abnormal</div>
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
              <div className="progress-bar morph-bar mt-4" style={{ position: 'relative' }}>
                <div className="progress-fill fill-t" style={{ width: `${beat_morphology.t_abnormality_avg * 100}%` }}></div>
                <div className="morph-threshold-line" style={{ left: '77.5%' }}>
                  <span className="threshold-label">77.5%</span>
                </div>
              </div>
              <div className="morph-threshold-note">Threshold: &gt;77.5% = Abnormal</div>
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
              <p className="card-subtitle">Session-level final output from Late Fusion model</p>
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
              <p className="card-subtitle">Per-window rhythm snapshot — click any block to drill into individual beats ↓</p>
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

          {/* ── Late Fusion Analysis (Doctor Only) ── */}
          {(!isRefused || showAdvancedRefused) && !isCaregiver && activeLateFusion && (
            <>
              {isRefused && (
                <div className="warning-banner-red glass-card" style={{ background: 'rgba(239, 68, 68, 0.08)', border: '1.5px solid #EF4444', color: '#EF4444', padding: '1rem', borderRadius: '8px', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.75rem', marginTop: '1.5rem' }}>
                  <AlertTriangle size={24} />
                  <div>
                    <strong style={{ display: 'block', fontSize: '0.95rem' }}>คำเตือนเรื่องความปลอดภัยทางคลินิก (Safety Warning)</strong>
                    <span style={{ fontSize: '0.85rem', opacity: 0.9 }}>ข้อมูล Late Fusion นี้ประมวลผลจากสัญญาณที่มีความไม่แน่นอนสูงมาก ไม่เหมาะแก่การนำไปวินิจฉัยทางคลินิก</span>
                  </div>
                </div>
              )}
              <div className="section-title mt-top">
                <Zap size={24} className="icon-cyan" />
                <h3>Late Fusion & Decision Space</h3>
              </div>

              {/* Dedicated Selector Bar */}
              <div className="glass-card mb-4" style={{ padding: '1rem', overflowX: 'auto', whiteSpace: 'nowrap', display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem' }}>
                <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}>
                  เลือกหน้าต่างควบคุมวิเคราะห์ (Late Fusion & ECG):
                </span>
                <div style={{ display: 'inline-flex', gap: '0.5rem' }}>
                  <button
                    style={{
                      background: activeFusionWindowId === null ? 'var(--accent-blue)' : 'transparent',
                      color: activeFusionWindowId === null ? '#fff' : 'var(--accent-blue)',
                      border: '1.5px solid var(--accent-blue)',
                      cursor: 'pointer',
                      padding: '0.35rem 0.85rem',
                      borderRadius: '6px',
                      fontWeight: 600,
                      fontSize: '0.8rem',
                      transition: 'all 0.15s ease'
                    }}
                    onClick={() => setActiveFusionWindowId(null)}
                  >
                    ค่าเฉลี่ยเซสชัน (Average)
                  </button>
                  {window_details.map((win, idx) => {
                    const isSelected = activeFusionWindowId === win.window_id;
                    return (
                      <button
                        key={`pill-${win.window_id}`}
                        style={{
                          background: isSelected ? 'var(--accent-blue)' : 'transparent',
                          color: isSelected ? '#fff' : 'var(--text-primary)',
                          border: isSelected ? '1.5px solid var(--accent-blue)' : '1px solid #cbd5e1',
                          cursor: 'pointer',
                          padding: '0.35rem 0.85rem',
                          borderRadius: '6px',
                          fontWeight: isSelected ? 700 : 500,
                          fontSize: '0.8rem',
                          transition: 'all 0.15s ease'
                        }}
                        onClick={() => {
                          setActiveFusionWindowId(win.window_id);
                          // Jump to this window's middle in ECGViewer
                          const ds_scale = 3000 / (data.original_sample_count || 37504);
                          const windowMidRaw = idx * 1250 + 625;
                          const windowMidDs = Math.floor(windowMidRaw * ds_scale);
                          setFocusSampleIndex(windowMidDs);
                        }}
                      >
                        Win {idx + 1}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Selected Window Info Banner */}
              {activeFusionWindowId ? (
                <div className="selected-window-banner">
                  <span>
                    กำลังแสดงผลจำลองคุณลักษณะของ: 🧠 <strong>หน้าต่างที่ {window_details.findIndex(w => w.window_id === activeFusionWindowId) + 1} (Win {window_details.findIndex(w => w.window_id === activeFusionWindowId) + 1})</strong>
                  </span>
                  <button className="clear-selection-btn" onClick={() => setActiveFusionWindowId(null)}>
                    ดูค่าเฉลี่ยเซสชัน
                  </button>
                </div>
              ) : (
                <div className="selected-window-banner" style={{ background: 'rgba(16, 185, 129, 0.05)', borderColor: 'rgba(16, 185, 129, 0.15)' }}>
                  <span>📊 กำลังแสดงผล: <strong>ค่าเฉลี่ยของทั้งเซสชัน (Session Average)</strong></span>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>เลือกปุ่ม Win ด้านบนเพื่อเลื่อนคลื่น ECG และดูคุณลักษณะรายหน้าต่าง</span>
                </div>
              )}

              <div className="late-fusion-grid">
                {/* Left Column: Contributions */}
                <div className="fusion-circle-card glass-card">
                  <h4 className="card-title">Modality Contributions</h4>
                  <div className="contribution-container">
                    <div className="svg-ring-container">
                      <svg className="contribution-svg" viewBox="0 0 120 120">
                        <circle className="bg-ring" cx="60" cy="60" r="50" />
                        <circle
                          className="rhythm-ring"
                          cx="60"
                          cy="60"
                          r="50"
                          strokeDasharray={`${2 * Math.PI * 50}`}
                          strokeDashoffset={`${2 * Math.PI * 50 * (1 - activeLateFusion.rhythm_contribution)}`}
                        />
                        <circle
                          className="morphology-ring"
                          cx="60"
                          cy="60"
                          r="50"
                          strokeDasharray={`${2 * Math.PI * 50}`}
                          strokeDashoffset={`${2 * Math.PI * 50 * (1 - activeLateFusion.morphology_contribution)}`}
                          style={{
                            transform: `rotate(${activeLateFusion.rhythm_contribution * 360}deg)`,
                            transformOrigin: '50% 50%'
                          }}
                        />
                      </svg>
                      <div className="ring-label">
                        <span className="ring-percentage">
                          {Math.round(activeLateFusion.rhythm_contribution * 100)}%
                        </span>
                        <span className="ring-subtext">Rhythm</span>
                      </div>
                    </div>
                    <div className="contribution-legend">
                      <div className="legend-item">
                        <span className="legend-dot rhythm-dot"></span>
                        <span className="legend-label">Rhythm: {Math.round(activeLateFusion.rhythm_contribution * 100)}%</span>
                      </div>
                      <div className="legend-item">
                        <span className="legend-dot morphology-dot"></span>
                        <span className="legend-label">Morphology: {Math.round(activeLateFusion.morphology_contribution * 100)}%</span>
                      </div>
                      <div className="dominant-badge mt-4">
                        Dominant: {activeLateFusion.rhythm_contribution >= activeLateFusion.morphology_contribution ? 'Rhythm' : 'Morphology'}
                      </div>
                      <p className="fusion-insight-note">
                        {activeLateFusion.rhythm_contribution >= activeLateFusion.morphology_contribution
                          ? `Rhythm patterns drove ${Math.round(activeLateFusion.rhythm_contribution * 100)}% of the final AI decision — temporal beat regularity was the key discriminator.`
                          : `Wave morphology drove ${Math.round(activeLateFusion.morphology_contribution * 100)}% of the final AI decision — P/QRS/T shape features were the key discriminator.`
                        }
                      </p>
                    </div>
                  </div>
                </div>

                {/* Right Column: Grouped Feature Activations */}
                <div className="vector-grid-card glass-card">
                  <h4 className="card-title">20-Dimensional Latent Activation Grid</h4>
                  <p className="section-subtitle-small">จำแนกคุณลักษณะนำเข้าจริงของโมเดล (Rhythm 4D + Morphology 16D)</p>
                  
                  <div className="grouped-vector-container">
                    {/* Row 1: Rhythm (4D) and Beat Count (1D) */}
                    <div className="vector-group-row">
                      <div className="vector-group-card">
                        <span className="vector-group-title">Rhythm Features (4D)</span>
                        <div className="vector-group-cells">
                          {[
                            { name: 'R_Norm', val: activeLateFusion.rhythm_features[0] },
                            { name: 'R_AF', val: activeLateFusion.rhythm_features[1] },
                            { name: 'R_PVC', val: activeLateFusion.rhythm_features[2] },
                            { name: 'R_PAC', val: activeLateFusion.rhythm_features[3] }
                          ].map((item, idx) => {
                            const formatted = (item.val >= 0 ? '+' : '') + item.val.toFixed(2);
                            const opacity = 0.1 + Math.abs(item.val) * 0.7;
                            return (
                              <div
                                key={`rhythm-group-${idx}`}
                                className="vector-cell rhythm-cell"
                                style={{
                                  backgroundColor: item.name === 'R_Norm' ? `rgba(16, 185, 129, ${opacity})` : `rgba(239, 68, 68, ${opacity})`,
                                  borderColor: item.name === 'R_Norm' ? `rgba(16, 185, 129, ${opacity + 0.2})` : `rgba(239, 68, 68, ${opacity + 0.2})`
                                }}
                                title={`${item.name} Probability: ${formatted}`}
                              >
                                <span className="cell-index">{item.name}</span>
                                <span className="cell-value">{formatted}</span>
                              </div>
                            );
                          })}
                        </div>
                      </div>

                      <div className="vector-group-card">
                        <span className="vector-group-title">Global Beat Stat (1D)</span>
                        <div className="vector-group-cells">
                          <div
                            className="vector-cell"
                            style={{
                              backgroundColor: 'rgba(99, 102, 241, 0.15)',
                              borderColor: 'rgba(99, 102, 241, 0.35)',
                              gridColumn: 'span 2'
                            }}
                            title={`Beat Count: ${activeLateFusion.morphology_features[0]} beats detected in 10 seconds`}
                          >
                            <span className="cell-index">B_Count (Beats)</span>
                            <span className="cell-value">{Math.round(activeLateFusion.morphology_features[0])}</span>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Row 2: Morphology Features (15D Grouped) */}
                    <div className="vector-group-card mt-2">
                      <span className="vector-group-title">Morphology Features (15D Grouped)</span>
                      <div className="vector-group-row" style={{ gap: '0.75rem' }}>
                        
                        {/* P-Wave Features */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                          <span className="vector-row-label" style={{ fontSize: '0.75rem', color: '#3B82F6' }}>P-Wave (5D)</span>
                          <div className="vector-group-cells" style={{ gridTemplateColumns: 'repeat(5, 1fr)' }}>
                            {['P_max', 'P_mean', 'P_top3', 'P_cnt', 'P_ratio'].map((name, i) => {
                              const val = activeLateFusion.morphology_features[1 + i];
                              const formatted = (val >= 0 ? '+' : '') + val.toFixed(2);
                              const opacity = 0.1 + Math.abs(val) * 0.7;
                              return (
                                <div
                                  key={`p-wave-${i}`}
                                  className="vector-cell morphology-cell"
                                  style={{
                                    backgroundColor: name === 'P_cnt' ? 'rgba(99,102,241,0.1)' : `rgba(249, 115, 22, ${opacity})`,
                                    borderColor: name === 'P_cnt' ? 'rgba(99,102,241,0.2)' : `rgba(249, 115, 22, ${opacity + 0.2})`
                                  }}
                                  title={`${name}: ${formatted}`}
                                >
                                  <span className="cell-index" style={{ fontSize: '0.55rem' }}>{name}</span>
                                  <span className="cell-value" style={{ fontSize: '0.75rem' }}>{formatted}</span>
                                </div>
                              );
                            })}
                          </div>
                        </div>

                        {/* QRS Complex Features */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                          <span className="vector-row-label" style={{ fontSize: '0.75rem', color: '#10B981' }}>QRS Complex (5D)</span>
                          <div className="vector-group-cells" style={{ gridTemplateColumns: 'repeat(5, 1fr)' }}>
                            {['Q_max', 'Q_mean', 'Q_top3', 'Q_cnt', 'Q_ratio'].map((name, i) => {
                              const val = activeLateFusion.morphology_features[6 + i];
                              const formatted = (val >= 0 ? '+' : '') + val.toFixed(2);
                              const opacity = 0.1 + Math.abs(val) * 0.7;
                              return (
                                <div
                                  key={`qrs-wave-${i}`}
                                  className="vector-cell morphology-cell"
                                  style={{
                                    backgroundColor: name === 'Q_cnt' ? 'rgba(99,102,241,0.1)' : `rgba(249, 115, 22, ${opacity})`,
                                    borderColor: name === 'Q_cnt' ? 'rgba(99,102,241,0.2)' : `rgba(249, 115, 22, ${opacity + 0.2})`
                                  }}
                                  title={`${name}: ${formatted}`}
                                >
                                  <span className="cell-index" style={{ fontSize: '0.55rem' }}>{name}</span>
                                  <span className="cell-value" style={{ fontSize: '0.75rem' }}>{formatted}</span>
                                </div>
                              );
                            })}
                          </div>
                        </div>

                        {/* T-Wave Features */}
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', gridColumn: 'span 2' }}>
                          <span className="vector-row-label" style={{ fontSize: '0.75rem', color: '#F59E0B' }}>T-Wave (5D)</span>
                          <div className="vector-group-cells" style={{ gridTemplateColumns: 'repeat(5, 1fr)' }}>
                            {['T_max', 'T_mean', 'T_top3', 'T_cnt', 'T_ratio'].map((name, i) => {
                              const val = activeLateFusion.morphology_features[11 + i];
                              const formatted = (val >= 0 ? '+' : '') + val.toFixed(2);
                              const opacity = 0.1 + Math.abs(val) * 0.7;
                              return (
                                <div
                                  key={`t-wave-${i}`}
                                  className="vector-cell morphology-cell"
                                  style={{
                                    backgroundColor: name === 'T_cnt' ? 'rgba(99,102,241,0.1)' : `rgba(249, 115, 22, ${opacity})`,
                                    borderColor: name === 'T_cnt' ? 'rgba(99,102,241,0.2)' : `rgba(249, 115, 22, ${opacity + 0.2})`
                                  }}
                                  title={`${name}: ${formatted}`}
                                >
                                  <span className="cell-index" style={{ fontSize: '0.55rem' }}>{name}</span>
                                  <span className="cell-value" style={{ fontSize: '0.75rem' }}>{formatted}</span>
                                </div>
                              );
                            })}
                          </div>
                        </div>

                      </div>
                    </div>

                  </div>



              {/* 1x20 Mini-Heatmap strip at the bottom */}
              <div className="heatmap-strip-container">
                <span className="vector-row-label" style={{ fontSize: '0.8rem' }}>Machine-Eye Heatmap Vector (20-Dimensional View)</span>
                {/* Color Legend */}
                <div className="heatmap-legend-row">
                  <span className="heatmap-legend-item">
                    <span className="heatmap-legend-dot" style={{ background: 'rgba(16,185,129,0.75)' }}></span>
                    Rhythm Normal
                  </span>
                  <span className="heatmap-legend-item">
                    <span className="heatmap-legend-dot" style={{ background: 'rgba(239,68,68,0.75)' }}></span>
                    Rhythm Abnormal
                  </span>
                  <span className="heatmap-legend-item">
                    <span className="heatmap-legend-dot" style={{ background: 'rgba(249,115,22,0.75)' }}></span>
                    Morphology Feature
                  </span>
                  <span className="heatmap-legend-item">
                    <span className="heatmap-legend-dot" style={{ background: 'rgba(99,102,241,0.65)' }}></span>
                    Count Feature
                  </span>
                </div>
                <div className="heatmap-strip-row">
                  {[
                    { name: 'R_Norm', val: activeLateFusion.rhythm_features[0], type: 'r_norm' },
                    { name: 'R_AF', val: activeLateFusion.rhythm_features[1], type: 'r_abn' },
                    { name: 'R_PVC', val: activeLateFusion.rhythm_features[2], type: 'r_abn' },
                    { name: 'R_PAC', val: activeLateFusion.rhythm_features[3], type: 'r_abn' },
                    { name: 'B_Count', val: activeLateFusion.morphology_features[0] / 20.0, type: 'cnt' },
                    ...Array.from({ length: 15 }, (_, k) => {
                      const names = [
                        'P_max', 'P_mean', 'P_top3', 'P_cnt', 'P_ratio',
                        'Q_max', 'Q_mean', 'Q_top3', 'Q_cnt', 'Q_ratio',
                        'T_max', 'T_mean', 'T_top3', 'T_cnt', 'T_ratio'
                      ];
                      return {
                        name: names[k],
                        val: activeLateFusion.morphology_features[1 + k],
                        type: names[k].includes('_cnt') ? 'cnt' : 'm_prob'
                      };
                    })
                  ].map((cell, idx) => {
                    const opacity = 0.15 + Math.abs(cell.val) * 0.75;
                    let bgColor = `rgba(249, 115, 22, ${opacity})`;
                    let bdColor = `rgba(249, 115, 22, ${opacity + 0.1})`;
                    
                    if (cell.type === 'r_norm') {
                      bgColor = `rgba(16, 185, 129, ${opacity})`;
                      bdColor = `rgba(16, 185, 129, ${opacity + 0.1})`;
                    } else if (cell.type === 'r_abn') {
                      bgColor = `rgba(239, 68, 68, ${opacity})`;
                      bdColor = `rgba(239, 68, 68, ${opacity + 0.1})`;
                    } else if (cell.type === 'cnt') {
                      bgColor = `rgba(99, 102, 241, 0.45)`;
                      bdColor = `rgba(99, 102, 241, 0.65)`;
                    }

                    return (
                      <div
                        key={`heatmap-strip-${idx}`}
                        className="heatmap-strip-cell"
                        style={{ backgroundColor: bgColor, borderColor: bdColor }}
                        title={`${cell.name}: ${cell.val.toFixed(2)}`}
                      >
                        <span className="heatmap-cell-value" style={{ color: opacity > 0.6 ? '#fff' : '#1e293b' }}>
                          {(cell.val > 1 ? cell.val.toFixed(0) : cell.val.toFixed(1))}
                        </span>
                        <span className="heatmap-cell-label">{cell.name}</span>
                      </div>
                    );
                  })}
                </div>
              </div>

            </div>
          </div>
        </>
      )}
      {/* Empty State: Late Fusion not available */}
      {!isCaregiver && !activeLateFusion && (
        <div className="fusion-empty-state glass-card mt-top">
          <Zap size={32} style={{ color: 'var(--text-secondary)', opacity: 0.35 }} />
          <p className="fusion-empty-title">Late Fusion data not available</p>
          <span className="fusion-empty-desc">This session may have been analyzed before the Late Fusion pipeline was deployed.</span>
        </div>
      )}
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
