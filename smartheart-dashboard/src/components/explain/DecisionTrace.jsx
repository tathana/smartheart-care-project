import React, { useMemo, useState } from 'react';
import InfoTip from './InfoTip';
import { calibratedProbs, rawProbs, pct, CLASS_ORDER } from './explainUtils';

// End-to-end provenance of the decision. Each node carries a real number from the
// analysis payload; clicking it reveals that stage's detail plus a plain-language line.
export default function DecisionTrace({ data, primaryLabel, beatCount }) {
  const [sel, setSel] = useState(null);

  const stages = useMemo(() => {
    const cal = calibratedProbs(data);
    const raw = rawProbs(data);
    const s = data?.summary || {};
    const lf = data?.late_fusion;
    const ps = data?.pipeline_status || {};
    const bm = data?.beat_morphology || {};
    const dec = data?.decision || {};
    const windows = (data?.window_details || []).length || '—';
    const primary = primaryLabel || s.prediction_label || 'AF';
    const probRows = (obj) => CLASS_ORDER.map((c) => [c, pct(obj[c], 1)]);

    return [
      {
        st: 'Raw ECG', tv: `${windows}`, tl: 'windows (10s)',
        plain: 'สัญญาณดิบถูกจัดระเบียบก่อนเข้า AI — แปลงเป็น 100 ครั้ง/วินาที, กรองคลื่นรบกวน, ตัดเป็นท่อนละ 10 วินาที',
        rows: [['Windows', `${windows}`], ['Signal quality', ps.signal_quality || '—'], ['Preprocessing', 'smartheart-preprocessing-v1.0.0']],
      },
      {
        st: 'R-peaks', tv: beatCount != null ? `${beatCount}` : '—', tl: 'beats detected',
        plain: 'หาตำแหน่ง “การเต้น” แต่ละครั้งจากยอดคลื่น R',
        rows: [['Beats detected', beatCount != null ? `${beatCount}` : '—'], ['Beat detection', ps.beat_detection || '—']],
      },
      {
        st: 'Morphology', tv: pct(bm.qrs_abnormality_avg), tl: 'QRS abn (avg)',
        plain: 'ตรวจรูปร่างของแต่ละการเต้น (คลื่น P/QRS/T) ว่าผิดรูปไหม',
        rows: [['P abnormality', pct(bm.p_abnormality_avg, 1)], ['QRS abnormality', pct(bm.qrs_abnormality_avg, 1)], ['T abnormality', pct(bm.t_abnormality_avg, 1)], ['Consistency', ps.morphology_consistency || '—']],
      },
      {
        st: 'Rhythm', tv: pct(raw[primary]), tl: `${primary} · raw`,
        plain: 'โมเดล “จังหวะ” ให้ความน่าจะเป็นดิบของแต่ละภาวะ ก่อนรวมกับรูปคลื่น',
        rows: probRows(raw),
      },
      {
        st: 'Fusion', tv: '20-D', tl: '4 + 16 → combine',
        plain: 'รวมหลักฐาน 2 ชุด (จังหวะ 4 ตัว + รูปคลื่น 16 ตัว) แล้วให้ตัวตัดสินรวมประมวลผล',
        rows: [['Rhythm block', '4-D'], ['Morphology block', '16-D'], ['Rhythm contribution', lf ? pct(lf.rhythm_contribution) : '—'], ['Morphology contribution', lf ? pct(lf.morphology_contribution) : '—']],
      },
      {
        st: 'Calibrated', tv: pct(cal[primary]), tl: 'final prob',
        plain: 'ปรับความมั่นใจให้ตรงความจริง (AI มักมั่นใจเกิน) — นี่คือค่าที่ใช้ตัดสินจริง',
        rows: probRows(cal),
      },
      {
        st: 'Decision', tv: primary, tl: 'session argmax',
        plain: 'สรุปผลหลักจากค่าเฉลี่ยทั้ง session — ยิ่ง margin น้อยยิ่งก้ำกึ่ง ควรดูหลักฐานเพิ่ม',
        rows: [['Primary', s.display_primary_label || primary], ['Margin (top1−top2)', s.margin != null ? s.margin.toFixed(2) : '—'], ['Uncertainty', s.uncertainty_score != null ? s.uncertainty_score.toFixed(2) : '—'], ['Contract', dec.contract_version || '—']],
      },
      {
        st: 'Safety', tv: (ps.safety_gate === 'Passed' || ps.safety_gate === 'PASSED') ? 'PASS' : 'REFUSE',
        tl: `${(ps.failed_safety_gates || []).length} failed`,
        plain: 'ตรวจคุณภาพสัญญาณ 4 ด่าน — ผ่านครบแปลว่าผลตั้งบนสัญญาณที่ดีพอจะเชื่อถือได้',
        rows: [['Safety gate', ps.safety_gate || '—'], ['Failed gates', (ps.failed_safety_gates || []).join(', ') || 'none'], ['Gate version', ps.safety_gate_version || '—'], ['Uncertainty', 'indicator only'] ],
      },
    ];
  }, [data, primaryLabel, beatCount]);

  const active = sel != null ? stages[sel] : null;

  return (
    <section className="dx-sec" id="dx-trace">
      <div className="dx-sechead">
        <span className="dx-n">03</span>
        <h3>Decision Trace <InfoTip text="ที่มาของการตัดสินใจครบทุกขั้น ตั้งแต่สัญญาณดิบจนถึงผลสุดท้าย — คลิกแต่ละขั้นเพื่อดูตัวเลขจริงของขั้นนั้น" /></h3>
        <p>Every stage from raw signal to final label — click any node to see the real numbers behind it.</p>
      </div>
      <div className="dx-card">
        <div className="dx-trace">
          <div className="dx-trace-row">
            {stages.map((s, i) => (
              <button key={s.st} className={`dx-tnode${sel === i ? ' active' : ''}`} onClick={() => setSel(sel === i ? null : i)}>
                <div className="dx-box">
                  <div className="dx-st">{s.st}</div>
                  <div className="dx-tv" style={i === 6 ? { color: 'var(--dx-c-af)' } : (i === 7 ? { color: 'var(--dx-good)' } : null)}>{s.tv}</div>
                  <div className="dx-tl">{s.tl}</div>
                </div>
                <span className="dx-arr">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M5 12h14m0 0l-5-5m5 5l-5 5" /></svg>
                </span>
              </button>
            ))}
          </div>
        </div>
        {active && (
          <div className="dx-tracedet">
            <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: '.05em', textTransform: 'uppercase', color: 'var(--dx-accent-ink)' }}>{active.st} — stage detail</div>
            <div className="dx-plain"><b>คำอธิบายประกอบ</b> — {active.plain}</div>
            <div className="dx-tdgrid">
              {active.rows.map((r, k) => (
                <div className="dx-tdnum" key={k}><span>{r[0]}</span><b>{r[1]}</b></div>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
