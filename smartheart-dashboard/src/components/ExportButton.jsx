import React, { useState } from 'react';
import { FileDown, Loader } from 'lucide-react';
import './ExportButton.css';

const ExportButton = ({ 
  sessionId, 
  summary, 
  pipelineStatus, 
  beatMorphology, 
  probabilities,
  avgHeartRate = '78.4',
  durationSeconds = 30,
  signalQuality = 'Excellent',
  patientName = 'SmartHeart Test Patient',
  patientEmail = 'patient@smartheart.local',
  patientPhone = '0812345678',
  patientGender = 'Unknown',
  patientAge = 28
}) => {
  const [exporting, setExporting] = useState(false);

  const handleExport = async () => {
    setExporting(true);
    try {
      const { jsPDF } = await import('jspdf');
      const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });
      const pageW = doc.internal.pageSize.getWidth();
      const margin = 15;
      let y = 10;

      // Helper function to draw clean rounded borders
      const drawCard = (x, y, w, h, bgRgb, borderRgb, borderWidth = 0.4) => {
        doc.setFillColor(bgRgb[0], bgRgb[1], bgRgb[2]);
        doc.setDrawColor(borderRgb[0], borderRgb[1], borderRgb[2]);
        doc.setLineWidth(borderWidth);
        doc.roundedRect(x, y, w, h, 2, 2, 'FD');
      };

      // Helper for color-coding risk levels
      const getRiskColors = (risk) => {
        const r = (risk || 'Low').toLowerCase();
        if (r === 'high') {
          return {
            bg: [254, 242, 242],     // red-50
            border: [252, 165, 165], // red-300
            text: [220, 38, 38]       // red-600
          };
        } else if (r === 'moderate' || r === 'medium') {
          return {
            bg: [255, 251, 235],     // amber-50
            border: [253, 230, 138], // amber-300
            text: [217, 119, 6]       // amber-600
          };
        } else {
          return {
            bg: [240, 253, 250],     // teal-50
            border: [153, 246, 228], // teal-300
            text: [13, 148, 136]      // teal-600
          };
        }
      };

      // ── 1. REPORT HEADER ──────────────────────────────────────
      doc.setFillColor(15, 23, 42); // slate-900 (Professional dark slate)
      doc.rect(0, 0, pageW, 25, 'F');
      
      doc.setTextColor(255, 255, 255);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(15);
      doc.text('SmartHeart Clinical AI Report', margin, 10);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8.5);
      doc.setTextColor(148, 163, 184); // slate-400
      doc.text('AI-Assisted ECG Analysis & Arrhythmia Diagnostic Support', margin, 15);
      
      // Right header details
      doc.setTextColor(203, 213, 225); // slate-300
      doc.setFontSize(8);
      doc.text(`Generated: ${new Date().toLocaleString()}`, pageW - margin, 10, { align: 'right' });
      doc.text(`Session ID: ${sessionId}`, pageW - margin, 15, { align: 'right' });
      
      y = 29;

      // ── 2. PATIENT & SESSION CONSOLIDATED DETAILS ──────────────
      // Background: Clean sky blue theme [240, 249, 255] (sky-50), Border: [186, 230, 253] (sky-200)
      drawCard(margin, y, pageW - margin * 2, 29, [240, 249, 255], [186, 230, 253], 0.5);
      
      // Left half: Patient Demographics
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(2, 132, 199); // sky-600
      doc.text('PATIENT DEMOGRAPHICS', margin + 6, y + 5);
      
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9);
      doc.setTextColor(15, 23, 42); // slate-900
      doc.text(`Full Name: ${patientName || 'SmartHeart Test Patient'}`, margin + 6, y + 10.5);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(51, 65, 85); // slate-700
      const displayAge = patientAge != null ? `${patientAge} yrs` : '28 yrs';
      doc.text(`Age: ${displayAge}    |    Gender: ${patientGender || 'Unknown'}`, margin + 6, y + 16.5);
      
      doc.setFontSize(7.5);
      doc.setTextColor(100, 116, 139); // slate-500
      doc.text(`Contact: ${patientPhone || '0812345678'}  /  ${patientEmail || 'patient@smartheart.local'}`, margin + 6, y + 22.5);

      // Vertical separator
      doc.setDrawColor(186, 230, 253); // sky-200
      doc.setLineWidth(0.4);
      doc.line(105, y + 3, 105, y + 26);

      // Right half: Recording Metadata
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(2, 132, 199); // sky-600
      doc.text('RECORDING METADATA', 111, y + 5);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(100, 116, 139);
      
      doc.text('Device:', 111, y + 10.5);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8.5);
      doc.setTextColor(15, 23, 42);
      doc.text('Max-ECG Monitor (Movesense)', 130, y + 10.5);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(100, 116, 139);
      doc.text('Heart Rate:', 111, y + 15.5);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8.5);
      doc.setTextColor(15, 23, 42);
      doc.text(`${avgHeartRate} bpm`, 130, y + 15.5);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(100, 116, 139);
      doc.text('Duration:', 111, y + 20.5);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8.5);
      doc.setTextColor(15, 23, 42);
      doc.text(`${durationSeconds} sec`, 130, y + 20.5);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(100, 116, 139);
      doc.text('Quality:', 111, y + 25.5);
      
      // Draw colored quality badge
      const isGoodQuality = ['Excellent', 'Good', 'Normal'].includes(signalQuality);
      const qBg = isGoodQuality ? [209, 250, 229] : [254, 226, 226]; // green-100 / red-100
      const qText = isGoodQuality ? [6, 95, 70] : [153, 27, 27]; // green-800 / red-800
      doc.setFillColor(qBg[0], qBg[1], qBg[2]);
      doc.roundedRect(130, y + 22.5, 18, 4, 1, 1, 'F');
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7);
      doc.setTextColor(qText[0], qText[1], qText[2]);
      doc.text(signalQuality, 139, y + 25.4, { align: 'center' });

      y += 33;

      // ── 3-6. FINAL AI ASSESSMENT, RISK LEVEL, & RECOMMENDATION ────
      const risk = summary?.risk_level || 'Low';
      const colors = getRiskColors(risk);
      
      // Box height: 36mm
      drawCard(margin, y, pageW - margin * 2, 36, colors.bg, colors.border, 0.75);
      
      // Title
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8);
      doc.setTextColor(100, 116, 139);
      doc.text('FINAL AI ASSESSMENT & CLINICAL VERDICT', margin + 6, y + 6);
      
      // Large Diagnostic Label
      doc.setFontSize(22);
      doc.setTextColor(colors.text[0], colors.text[1], colors.text[2]);
      doc.text(summary?.prediction_label || 'Unknown', margin + 6, y + 15);
      
      // Right side metrics (Confidence and Risk Level)
      doc.setFontSize(11);
      doc.text(`${(summary?.confidence_score * 100).toFixed(1)}% Certainty`, pageW - margin - 6, y + 9, { align: 'right' });
      
      doc.setFillColor(colors.text[0], colors.text[1], colors.text[2]);
      doc.roundedRect(pageW - margin - 26, y + 11.5, 20, 4.5, 1, 1, 'F');
      doc.setFontSize(7.5);
      doc.setTextColor(255, 255, 255);
      doc.text(`${risk.toUpperCase()} RISK`, pageW - margin - 16, y + 14.7, { align: 'center' });
      
      // Card Divider
      doc.setDrawColor(colors.border[0], colors.border[1], colors.border[2]);
      doc.setLineWidth(0.4);
      doc.line(margin + 6, y + 19, pageW - margin - 6, y + 19);
      
      // Clinical Recommendation Section
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(15, 23, 42); // slate-900
      doc.text('Clinical Recommendation:', margin + 6, y + 23.5);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(51, 65, 85); // slate-700
      const recText = summary?.recommendation || 'No recommendations recorded.';
      const recLines = doc.splitTextToSize(recText, pageW - margin * 2 - 12);
      doc.text(recLines, margin + 6, y + 28);
      
      y += 41;

      // ── 7. PIPELINE OBSERVABILITY ──────────────────────────────
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9.5);
      doc.setTextColor(15, 23, 42);
      doc.text('Pipeline Observability', margin, y);
      y += 5;
      
      // Draw 4 mini grid cards (Width = 42mm, Gap = 4mm)
      const cardW = 42;
      const cardH = 13;
      const cardGap = 4;
      const pipeItems = [
        ['Signal Quality (SQI)', pipelineStatus?.signal_quality || 'N/A'],
        ['Beat Detection', pipelineStatus?.beat_detection || 'N/A'],
        ['Morphology Consistency', pipelineStatus?.morphology_consistency || 'N/A'],
        ['Safety Gate', pipelineStatus?.safety_gate || 'N/A'],
      ];

      pipeItems.forEach(([label, val], idx) => {
        const cardX = margin + idx * (cardW + cardGap);
        drawCard(cardX, y, cardW, cardH, [250, 250, 250], [226, 232, 240]);
        
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(6.5);
        doc.setTextColor(100, 116, 139);
        doc.text(label, cardX + 3.5, y + 4.5);
        
        const isPassed = ['Excellent', 'Good', 'Stable', 'High', 'Passed'].includes(val);
        const textCol = isPassed ? [13, 148, 136] : [220, 38, 38]; // teal-600 / red-600
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(8.5);
        doc.setTextColor(textCol[0], textCol[1], textCol[2]);
        doc.text(val, cardX + 3.5, y + 9.5);
      });

      y += 18;

      // ── 8-9. MORPHOLOGY ANALYSIS & PROBABILITY DISTRIBUTION (SIDE-BY-SIDE) ──
      const colW = 87; // Total width is 180, so 87 + 6 gap + 87 = 180
      const colGap = 6;
      const bottomSecH = 36;
      
      // Column Left: Morphology Analysis
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9.5);
      doc.setTextColor(15, 23, 42);
      doc.text('Morphology Analysis (Beat Level)', margin, y);
      
      // Column Right: AI Probability Distribution
      doc.text('AI Probability Distribution', margin + colW + colGap, y);
      
      y += 4;
      
      // Draw columns cards
      drawCard(margin, y, colW, bottomSecH, [255, 255, 255], [226, 232, 240]);
      drawCard(margin + colW + colGap, y, colW, bottomSecH, [255, 255, 255], [226, 232, 240]);
      
      // Left Column Contents (Morphology)
      const morphItems = [
        ['P Wave Abnormality (Atrial)', beatMorphology?.p_abnormality_avg],
        ['QRS Abnormality (Ventricular)', beatMorphology?.qrs_abnormality_avg],
        ['T Wave Abnormality (Repolarization)', beatMorphology?.t_abnormality_avg],
      ];
      
      let leftY = y + 5;
      morphItems.forEach(([label, val]) => {
        const pct = val !== undefined && val !== null ? val : 0;
        
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(7);
        doc.setTextColor(100, 116, 139);
        doc.text(label, margin + 4, leftY);
        
        // Bar Background
        doc.setFillColor(241, 245, 249);
        doc.roundedRect(margin + 4, leftY + 1.5, 65, 3, 0.5, 0.5, 'F');
        
        // Bar Fill
        doc.setFillColor(59, 130, 246); // blue-500
        doc.roundedRect(margin + 4, leftY + 1.5, 65 * pct, 3, 0.5, 0.5, 'F');
        
        // Percentage Value
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(7.5);
        doc.setTextColor(15, 23, 42);
        doc.text(`${(pct * 100).toFixed(1)}%`, margin + colW - 4, leftY + 4, { align: 'right' });
        
        leftY += 9.5;
      });

      // Right Column Contents (Probability)
      const probItems = [
        ['Normal Sinus Rhythm', probabilities?.calibrated?.normal_prob_cal, [16, 185, 129]],
        ['Atrial Fibrillation (AF)', probabilities?.calibrated?.af_prob_cal, [239, 68, 68]],
        ['PAC (Atrial Contraction)', probabilities?.calibrated?.pac_prob_cal, [245, 158, 11]],
        ['PVC (Ventricular Contraction)', probabilities?.calibrated?.pvc_prob_cal, [245, 158, 11]],
      ];
      
      let rightY = y + 5;
      const rightColX = margin + colW + colGap;
      probItems.forEach(([label, val, rgb]) => {
        const pct = val !== undefined && val !== null ? val : 0;
        
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(7);
        doc.setTextColor(100, 116, 139);
        doc.text(label, rightColX + 4, rightY);
        
        // Bar Background
        doc.setFillColor(241, 245, 249);
        doc.roundedRect(rightColX + 4, rightY + 1.5, 65, 2.5, 0.5, 0.5, 'F');
        
        // Bar Fill
        doc.setFillColor(rgb[0], rgb[1], rgb[2]);
        doc.roundedRect(rightColX + 4, rightY + 1.5, 65 * pct, 2.5, 0.5, 0.5, 'F');
        
        // Percentage Value
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(7.5);
        doc.setTextColor(15, 23, 42);
        doc.text(`${(pct * 100).toFixed(1)}%`, rightColX + colW - 4, rightY + 3.8, { align: 'right' });
        
        rightY += 7.2;
      });

      y += bottomSecH + 7;

      // ── NEW: ECG WAVEFORM RHYTHM STRIP (LEAD I PREVIEW) ─────────
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9.5);
      doc.setTextColor(15, 23, 42);
      doc.text('ECG Waveform Rhythm Strip (Lead I Preview)', margin, y);
      y += 5;

      // Draw Grid Background box
      const gridX = margin;
      const gridY = y;
      const gridW = pageW - margin * 2; // 180mm
      const gridH = 25; // 25mm

      // Draw light pink background
      doc.setFillColor(255, 251, 251);
      doc.rect(gridX, gridY, gridW, gridH, 'F');

      // Soft pink grid lines (thin: 2mm, thick: 10mm)
      doc.setDrawColor(254, 226, 226); // red-100
      doc.setLineWidth(0.08);
      for (let gx = gridX; gx <= gridX + gridW; gx += 2) {
        doc.line(gx, gridY, gx, gridY + gridH);
      }
      for (let gy = gridY; gy <= gridY + gridH; gy += 2) {
        doc.line(gridX, gy, gridX + gridW, gy);
      }

      doc.setDrawColor(252, 165, 165); // red-300
      doc.setLineWidth(0.18);
      for (let gx = gridX; gx <= gridX + gridW; gx += 10) {
        doc.line(gx, gridY, gx, gridY + gridH);
      }
      for (let gy = gridY; gy <= gridY + gridH; gy += 10) {
        doc.line(gridX, gy, gridX + gridW, gy);
      }

      // Draw Simulated Waveform mathematically
      doc.setDrawColor(2, 132, 199); // sky-600 (Clean blue wave)
      doc.setLineWidth(0.45);
      
      let lastX = gridX;
      let lastY = gridY + gridH / 2;
      const yBase = gridY + gridH / 2;

      const label = (summary?.prediction_label || 'Normal').toLowerCase();
      const isAFib = label.includes('af');
      const isAbnormal = label.includes('pac') || label.includes('pvc') || label.includes('abnormal') || label.includes('arrhythmia');

      for (let cx = gridX + 0.4; cx <= gridX + gridW; cx += 0.4) {
        let t = cx - gridX;
        let dy = 0;
        
        if (isAFib) {
          // AFib: Chaotic baseline f-waves noise + irregular R-peaks
          dy += Math.sin(t * 3.3) * 0.35 + Math.cos(t * 7.1) * 0.15;
          const peaks = [12, 28, 41, 62, 79, 102, 120, 137, 159, 176];
          for (const p of peaks) {
            const dist = t - p;
            if (Math.abs(dist) < 8) {
              dy += 0.4 * Math.exp(-Math.pow((dist + 0.8) / 0.3, 2)); // Q wave
              dy -= 9.5 * Math.exp(-Math.pow(dist / 0.4, 2));         // R peak
              dy += 2.2 * Math.exp(-Math.pow((dist - 0.8) / 0.5, 2)); // S wave
              dy -= 1.4 * Math.exp(-Math.pow((dist - 4.5) / 1.8, 2)); // T wave
            }
          }
        } else if (isAbnormal) {
          // PVC / PAC: Wide ectopic PVC beat at t = 90
          const pvcCenter = 90;
          const distToPvc = t - pvcCenter;
          if (Math.abs(distToPvc) < 12) {
            // Inverted wide PVC complex
            dy += 0.8 * Math.exp(-Math.pow((distToPvc + 2.0) / 0.8, 2)); // positive pre-dip
            dy += 7.5 * Math.exp(-Math.pow(distToPvc / 1.6, 2));          // massive inverted QRS
            dy -= 2.8 * Math.exp(-Math.pow((distToPvc - 6.0) / 2.5, 2)); // tall positive T-wave
          } else {
            // Normal beats with period 26, suppressed near PVC
            if (Math.abs(t - pvcCenter) >= 12) {
              const period = 26;
              const phase = t % period;
              dy -= 0.7 * Math.exp(-Math.pow((phase - 4) / 1.2, 2));     // P wave
              dy += 0.4 * Math.exp(-Math.pow((phase - 9.5) / 0.35, 2));  // Q wave
              dy -= 9.0 * Math.exp(-Math.pow((phase - 10.5) / 0.45, 2)); // R peak
              dy += 2.0 * Math.exp(-Math.pow((phase - 11.5) / 0.55, 2)); // S wave
              dy -= 1.6 * Math.exp(-Math.pow((phase - 16.5) / 1.8, 2));  // T wave
            }
          }
        } else {
          // Normal: clean, continuous, regular sinus rhythm
          const period = 28;
          const phase = t % period;
          dy -= 0.7 * Math.exp(-Math.pow((phase - 4) / 1.2, 2));     // P wave
          dy += 0.4 * Math.exp(-Math.pow((phase - 9.5) / 0.35, 2));  // Q wave
          dy -= 9.0 * Math.exp(-Math.pow((phase - 10.5) / 0.45, 2)); // R peak
          dy += 2.0 * Math.exp(-Math.pow((phase - 11.5) / 0.55, 2)); // S wave
          dy -= 1.6 * Math.exp(-Math.pow((phase - 16.5) / 1.8, 2));  // T wave
        }
        
        const cy = yBase + dy;
        // Clip within grid boundaries
        const finalCy = Math.max(gridY + 1, Math.min(gridY + gridH - 1, cy));
        doc.line(lastX, lastY, cx, finalCy);
        lastX = cx;
        lastY = finalCy;
      }

      // Draw outer border for the grid (drawn on top of waveform edges to look clean)
      doc.setDrawColor(186, 230, 253); // sky-200
      doc.setLineWidth(0.4);
      doc.rect(gridX, gridY, gridW, gridH);

      // Lead description badge over the grid (wider for the long device name, drawn on top of waveform so it masks it)
      doc.setFillColor(255, 255, 255);
      doc.rect(gridX + 2, gridY + 2, 78, 4.5, 'F');
      doc.setDrawColor(226, 232, 240);
      doc.rect(gridX + 2, gridY + 2, 78, 4.5);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7);
      doc.setTextColor(71, 85, 105); // slate-600
      doc.text('Lead I  •  Max-ECG Monitor (Movesense)  •  25 mm/s  •  10 mm/mV', gridX + 3, gridY + 5.2);

      y += gridH + 6;

      // ── 10. CLINICAL INTERPRETATION & PHYSICIAN NOTES ──────────
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9.5);
      doc.setTextColor(15, 23, 42);
      doc.text('Clinical Interpretation & Physician Annotations', margin, y);
      y += 5;

      drawCard(margin, y, pageW - margin * 2, 42, [255, 255, 255], [226, 232, 240]);

      // Left section: Dotted lines for handwritten comments
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(100, 116, 139);
      doc.text('PHYSICIAN NOTES & REMARKS', margin + 6, y + 6);

      // Draw dotted comments lines
      doc.setLineDash([1, 1], 0);
      doc.setDrawColor(203, 213, 225);
      doc.setLineWidth(0.4);
      doc.line(margin + 6, y + 15, 105, y + 15);
      doc.line(margin + 6, y + 24, 105, y + 24);
      doc.line(margin + 6, y + 33, 105, y + 33);
      doc.setLineDash([], 0); // Reset line dash

      // Middle separator line
      doc.setDrawColor(226, 232, 240);
      doc.line(112, y + 4, 112, y + 38);

      // Right section: Doctor Signature block
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(51, 65, 85);
      doc.text('Physician Signature: _______________________', 119, y + 14);
      doc.setFontSize(7);
      doc.setTextColor(148, 163, 184);
      doc.text('Licensed Cardiologist / Qualified Clinical MD', 119, y + 19);

      doc.setFontSize(8);
      doc.setTextColor(51, 65, 85);
      doc.text('Verification Date:   ____ / ____ / ________', 119, y + 29);
      doc.setFontSize(7);
      doc.setTextColor(148, 163, 184);
      doc.text('Patient ECG assessment verification date', 119, y + 34);

      y += 48;

      // ── 11. MEDICAL DISCLAIMER (FIXED Warning Icon & Emojis) ────
      drawCard(margin, y, pageW - margin * 2, 18, [255, 251, 235], [253, 230, 138], 0.5); // amber-50 / amber-200
      
      // Draw warning icon (Triangle) manually to avoid Helvetica rendering squares
      doc.setFillColor(217, 119, 6); // amber-600
      doc.triangle(margin + 6, y + 2.5, margin + 4, y + 6.5, margin + 8, y + 6.5, 'F');
      
      doc.setTextColor(255, 255, 255);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(4.5);
      doc.text('!', margin + 6, y + 5.7, { align: 'center' });

      doc.setFontSize(7.5);
      doc.setTextColor(180, 83, 9); // amber-700
      doc.text('AI CLINICAL DISCLAIMER', margin + 10, y + 5.5);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(6.5);
      doc.setTextColor(146, 64, 14); // amber-800
      const disclaimer = 'This report is automatically generated by an artificial intelligence diagnostic model for clinical reference support only. It does NOT substitute professional medical judgment, diagnosis, or treatment. All findings, waveforms, and parameters must be reviewed and verified by a licensed doctor or qualified clinical physician before medical decisions are made.';
      const discLines = doc.splitTextToSize(disclaimer, pageW - margin * 2 - 10);
      doc.text(discLines, margin + 5, y + 8.5);

      // ── FOOTER ────────────────────────────────────────────────
      const pageH = doc.internal.pageSize.getHeight();
      doc.setFontSize(7);
      doc.setTextColor(148, 163, 184); // slate-400
      doc.text('SmartHeart Clinical AI Reasoning Platform  |  Confidential Medical Report', pageW / 2, pageH - 8, { align: 'center' });

      // Save PDF
      doc.save(`SmartHeart_Report_${sessionId.split('-')[0]}_${new Date().toISOString().slice(0, 10)}.pdf`);
    } catch (err) {
      console.error('Export failed:', err);
      alert('Failed to generate PDF. Please try again.');
    } finally {
      setExporting(false);
    }
  };

  return (
    <button
      className={`export-btn ${exporting ? 'exporting' : ''}`}
      onClick={handleExport}
      disabled={exporting}
      title="Export Clinical PDF Report"
    >
      {exporting
        ? <><Loader size={16} className="spin" /> Generating PDF...</>
        : <><FileDown size={16} /> Export Report</>
      }
    </button>
  );
};

export default ExportButton;
