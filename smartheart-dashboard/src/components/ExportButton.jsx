import React, { useState } from 'react';
import { FileDown, Loader } from 'lucide-react';
import './ExportButton.css';

const ExportButton = ({ 
  sessionId, 
  summary, 
  pipelineStatus, 
  beatMorphology, 
  probabilities,
  lateFusion,
  windowDetails,
  avgHeartRate = null,
  durationSeconds = null,
  signalQuality = null,
  patientName = null,
  patientEmail = null,
  patientPhone = null,
  patientGender = null,
  patientAge = null
}) => {
  const [exporting, setExporting] = useState(false);

  const handleExport = async () => {
    setExporting(true);
    try {
      const { jsPDF } = await import('jspdf');
      const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });
      const pageW = doc.internal.pageSize.getWidth();
      const pageH = doc.internal.pageSize.getHeight();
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
      doc.text(`Full Name: ${patientName || 'N/A'}`, margin + 6, y + 10.5);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(51, 65, 85); // slate-700
      const displayAge = patientAge != null ? `${patientAge} yrs` : 'N/A';
      doc.text(`Age: ${displayAge}    |    Gender: ${patientGender || 'N/A'}`, margin + 6, y + 16.5);

      doc.setFontSize(7.5);
      doc.setTextColor(100, 116, 139); // slate-500
      doc.text(`Contact: ${patientPhone || 'N/A'}  /  ${patientEmail || 'N/A'}`, margin + 6, y + 22.5);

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
      doc.text(avgHeartRate != null ? `${avgHeartRate} bpm` : 'N/A', 130, y + 15.5);
      
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(100, 116, 139);
      doc.text('Duration:', 111, y + 20.5);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8.5);
      doc.setTextColor(15, 23, 42);
      doc.text(durationSeconds != null ? `${durationSeconds} sec` : 'N/A', 130, y + 20.5);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.setTextColor(100, 116, 139);
      doc.text('Quality:', 111, y + 25.5);
      
      // Draw colored quality badge (neutral grey when quality is unknown)
      const qualityText = signalQuality || 'N/A';
      const isGoodQuality = ['Excellent', 'Good', 'Normal'].includes(signalQuality);
      const isUnknownQuality = !signalQuality;
      const qBg = isUnknownQuality ? [226, 232, 240] : (isGoodQuality ? [209, 250, 229] : [254, 226, 226]); // slate-200 / green-100 / red-100
      const qText = isUnknownQuality ? [71, 85, 105] : (isGoodQuality ? [6, 95, 70] : [153, 27, 27]); // slate-600 / green-800 / red-800
      doc.setFillColor(qBg[0], qBg[1], qBg[2]);
      doc.roundedRect(130, y + 22.5, 18, 4, 1, 1, 'F');
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7);
      doc.setTextColor(qText[0], qText[1], qText[2]);
      doc.text(qualityText, 139, y + 25.4, { align: 'center' });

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
      const bottomSecH = 46; // increased height for threshold notes
      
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
      
      // Left Column Contents (Morphology) with threshold markers
      const morphItemsWithThreshold = [
        { label: 'P Wave Abnormality (Atrial)',        val: beatMorphology?.p_abnormality_avg,   threshold: 0.80 },
        { label: 'QRS Abnormality (Ventricular)',      val: beatMorphology?.qrs_abnormality_avg, threshold: 0.95 },
        { label: 'T Wave Abnormality (Repolarization)',val: beatMorphology?.t_abnormality_avg,   threshold: 0.95 },
      ];
      
      let leftY = y + 4;
      morphItemsWithThreshold.forEach(({ label, val, threshold }) => {
        const pct = val !== undefined && val !== null ? val : 0;
        const isAbn = pct > threshold;
        const barColor = isAbn ? [239, 68, 68] : [59, 130, 246]; // red-500 if abnormal, blue-500 if normal
        const barW = 58; // narrower to leave room for % label
        
        // Label
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(6.5);
        doc.setTextColor(100, 116, 139);
        doc.text(label, margin + 4, leftY);

        // Badge: Normal / Abnormal
        const badgeBg  = isAbn ? [254, 226, 226] : [209, 250, 229];
        const badgeTxt = isAbn ? [220, 38,  38]  : [6,  95,  70];
        doc.setFillColor(badgeBg[0], badgeBg[1], badgeBg[2]);
        doc.roundedRect(margin + 4 + barW + 4, leftY - 3.2, 14, 3.5, 0.8, 0.8, 'F');
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(5.5);
        doc.setTextColor(badgeTxt[0], badgeTxt[1], badgeTxt[2]);
        doc.text(isAbn ? 'ABNORMAL' : 'NORMAL', margin + 4 + barW + 11, leftY - 0.3, { align: 'center' });
        
        // Bar Background
        doc.setFillColor(241, 245, 249);
        doc.roundedRect(margin + 4, leftY + 1.2, barW, 3, 0.5, 0.5, 'F');
        
        // Bar Fill (color by status)
        doc.setFillColor(barColor[0], barColor[1], barColor[2]);
        doc.roundedRect(margin + 4, leftY + 1.2, barW * pct, 3, 0.5, 0.5, 'F');

        // Threshold dashed line
        doc.setDrawColor(239, 68, 68); // red
        doc.setLineWidth(0.35);
        doc.setLineDash([0.8, 0.8], 0);
        const thresholdX = margin + 4 + barW * threshold;
        doc.line(thresholdX, leftY + 0.8, thresholdX, leftY + 4.6);
        doc.setLineDash([], 0);

        // Threshold label above line
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(4.5);
        doc.setTextColor(239, 68, 68);
        doc.text(`${(threshold * 100).toFixed(0)}%`, thresholdX, leftY + 0.5, { align: 'center' });
        
        // Percentage Value
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(7.5);
        doc.setTextColor(isAbn ? 220 : 15, isAbn ? 38 : 23, isAbn ? 38 : 42);
        doc.text(`${(pct * 100).toFixed(1)}%`, margin + 4 + barW - 1, leftY + 4, { align: 'right' });

        // Threshold note
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(4.8);
        doc.setTextColor(148, 163, 184);
        doc.text(`Threshold: >${(threshold * 100).toFixed(0)}% = Abnormal`, margin + 4, leftY + 6.8);
        
        leftY += 11.5;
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

      // Lead description badge over the grid
      doc.setFillColor(255, 255, 255);
      doc.rect(gridX + 2, gridY + 2, 78, 4.5, 'F');
      doc.setDrawColor(226, 232, 240);
      doc.rect(gridX + 2, gridY + 2, 78, 4.5);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7);
      doc.setTextColor(71, 85, 105);
      doc.text('Lead I  •  Max-ECG Monitor (Movesense)  •  25 mm/s  •  10 mm/mV', gridX + 3, gridY + 5.2);

      // Illustrative note (bottom-right of ECG box)
      doc.setFillColor(255, 251, 235); // amber-50
      doc.roundedRect(gridX + gridW - 60, gridY + gridH - 5.5, 58, 4.5, 1, 1, 'F');
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(5.5);
      doc.setTextColor(180, 83, 9); // amber-700
      doc.text('* Waveform is AI-rendered for visual reference, not raw signal data', gridX + gridW - 59, gridY + gridH - 2.2);

      y += gridH + 6;

      // ── 10. CLINICAL INTERPRETATION & PHYSICIAN NOTES ──────────
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9.5);
      doc.setTextColor(15, 23, 42);
      doc.text('Clinical Interpretation & Physician Annotations', margin, y);
      y += 5;

      drawCard(margin, y, pageW - margin * 2, 46, [255, 255, 255], [226, 232, 240]);

      // Left section: Physician Notes
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(100, 116, 139);
      doc.text('PHYSICIAN NOTES & REMARKS', margin + 6, y + 6);

      // Dotted lines for handwritten comments
      doc.setLineDash([1, 1], 0);
      doc.setDrawColor(203, 213, 225);
      doc.setLineWidth(0.4);
      doc.line(margin + 6, y + 14, 108, y + 14);
      doc.line(margin + 6, y + 22, 108, y + 22);
      doc.line(margin + 6, y + 30, 108, y + 30);
      doc.line(margin + 6, y + 38, 108, y + 38);
      doc.setLineDash([], 0);

      // Middle separator
      doc.setDrawColor(226, 232, 240);
      doc.setLineWidth(0.4);
      doc.line(114, y + 4, 114, y + 42);

      // Right section: Signature block with stamp circle
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7);
      doc.setTextColor(100, 116, 139);
      doc.text('PHYSICIAN VERIFICATION', 117, y + 6);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(7.5);
      doc.setTextColor(51, 65, 85);
      doc.text('Signature:', 117, y + 13);
      doc.setLineDash([1, 1], 0);
      doc.setDrawColor(203, 213, 225);
      doc.line(130, y + 13, pageW - margin - 4, y + 13);
      doc.setLineDash([], 0);

      doc.setFontSize(6.5);
      doc.setTextColor(148, 163, 184);
      doc.text('Licensed Cardiologist / Qualified Clinical MD', 117, y + 17.5);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(7.5);
      doc.setTextColor(51, 65, 85);
      doc.text('Date:', 117, y + 25);
      doc.setLineDash([1, 1], 0);
      doc.setDrawColor(203, 213, 225);
      doc.line(128, y + 25, pageW - margin - 4, y + 25);
      doc.setLineDash([], 0);

      // Stamp circle (official seal look)
      const stampCx = pageW - margin - 12;
      const stampCy = y + 37;
      doc.setDrawColor(13, 148, 136); // teal-600
      doc.setLineWidth(0.5);
      doc.circle(stampCx, stampCy, 8, 'D');
      doc.setLineWidth(0.25);
      doc.circle(stampCx, stampCy, 6.5, 'D');
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(4);
      doc.setTextColor(13, 148, 136);
      doc.text('VERIFIED', stampCx, stampCy - 0.5, { align: 'center' });
      doc.setFontSize(3.5);
      doc.text('SMARTHEART AI', stampCx, stampCy + 2.5, { align: 'center' });

      y += 52;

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

      // Page 1 Footer
      doc.setFontSize(7);
      doc.setTextColor(148, 163, 184); // slate-400
      doc.text('SmartHeart Clinical AI Reasoning Platform  |  Confidential Medical Report  |  Page 1 of 2', pageW / 2, pageH - 8, { align: 'center' });

      // ── PAGE 2: DETAILED ANALYSIS ─────────────────────────────
      doc.addPage();
      
      // Page 2 Mini Header
      doc.setFillColor(15, 23, 42); // slate-900
      doc.rect(0, 0, pageW, 15, 'F');
      doc.setTextColor(255, 255, 255);
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(10);
      doc.text('SmartHeart Clinical AI Report - Detailed Analysis & Windows Timeline', margin, 9.5);
      doc.setTextColor(148, 163, 184); // slate-400
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(8);
      doc.text(`Session ID: ${sessionId}`, pageW - margin, 9.5, { align: 'right' });

      y = 22;

      // ── 12. LATE FUSION & DECISION SPACE ───────────────────────
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9.5);
      doc.setTextColor(15, 23, 42);
      doc.text('Late Fusion & Decision Space', margin, y);
      y += 4;

      // No fabricated split when late-fusion data is absent: all-zeros reads as "no data".
      const lf = lateFusion || {
        rhythm_features: [0.0, 0.0, 0.0, 0.0],
        morphology_features: Array(16).fill(0.0),
        rhythm_contribution: 0.0,
        morphology_contribution: 0.0
      };

      const lfCardH = 76;
      drawCard(margin, y, pageW - margin * 2, lfCardH, [255, 255, 255], [226, 232, 240]);

      // Left panel: Modality Contributions
      let leftX = margin + 4;
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8);
      doc.setTextColor(71, 85, 105);
      doc.text('Modality Contributions', leftX, y + 6);

      // Rhythm weight progress bar
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(7);
      doc.text(`Rhythm Modality Weight:`, leftX, y + 12);
      doc.setFillColor(241, 245, 249);
      doc.roundedRect(leftX, y + 14, 42, 3, 0.5, 0.5, 'F');
      doc.setFillColor(13, 148, 136); // teal-600
      doc.roundedRect(leftX, y + 14, 42 * lf.rhythm_contribution, 3, 0.5, 0.5, 'F');
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(15, 23, 42);
      doc.text(`${(lf.rhythm_contribution * 100).toFixed(0)}%`, leftX + 43, y + 16.5);

      // Morphology weight progress bar
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(7);
      doc.setTextColor(71, 85, 105);
      doc.text(`Morphology Modality Weight:`, leftX, y + 22);
      doc.setFillColor(241, 245, 249);
      doc.roundedRect(leftX, y + 24, 42, 3, 0.5, 0.5, 'F');
      doc.setFillColor(249, 115, 22); // orange-500
      doc.roundedRect(leftX, y + 24, 42 * lf.morphology_contribution, 3, 0.5, 0.5, 'F');
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(15, 23, 42);
      doc.text(`${(lf.morphology_contribution * 100).toFixed(0)}%`, leftX + 43, y + 26.5);

      // Dominant Badge
      const isRhythmDominant = lf.rhythm_contribution >= lf.morphology_contribution;
      const domBg = isRhythmDominant ? [204, 251, 241] : [255, 237, 213]; // teal-100 / orange-100
      const domText = isRhythmDominant ? [13, 148, 136] : [249, 115, 22];
      doc.setFillColor(domBg[0], domBg[1], domBg[2]);
      doc.roundedRect(leftX, y + 32, 42, 5, 1, 1, 'F');
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7);
      doc.setTextColor(domText[0], domText[1], domText[2]);
      doc.text(`Dominant Modality: ${isRhythmDominant ? 'Rhythm' : 'Morphology'}`, leftX + 21, y + 35.5, { align: 'center' });

      // Vertical Divider
      doc.setDrawColor(226, 232, 240);
      doc.setLineWidth(0.4);
      doc.line(margin + 52, y + 3, margin + 52, y + 42);

      // Right panel: 20-Dimensional Latent Activation Grid
      let rightX = margin + 55;
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8);
      doc.setTextColor(71, 85, 105);
      doc.text('Latent Activation Features (20D Vector)', rightX, y + 6);

      // Rhythm Features (4D)
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(6.5);
      doc.text('Rhythm Features (4D):', rightX, y + 11);
      
      const rhythmCellNames = ['R_Norm', 'R_AF', 'R_PVC', 'R_PAC'];
      rhythmCellNames.forEach((name, i) => {
        const val = lf.rhythm_features[i] || 0.0;
        const formatted = (val >= 0 ? '+' : '') + val.toFixed(2);
        const cellX = rightX + i * 29;
        
        // draw cell background
        const cellColor = name === 'R_Norm' ? [16, 185, 129] : [239, 68, 68];
        const opacity = 0.08 + Math.min(0.5, Math.abs(val) * 0.4);
        doc.setFillColor(
          Math.round(255 * (1 - opacity) + cellColor[0] * opacity),
          Math.round(255 * (1 - opacity) + cellColor[1] * opacity),
          Math.round(255 * (1 - opacity) + cellColor[2] * opacity)
        );
        doc.roundedRect(cellX, y + 12.5, 27, 5, 0.5, 0.5, 'F');
        doc.setDrawColor(cellColor[0], cellColor[1], cellColor[2]);
        doc.setLineWidth(0.15);
        doc.roundedRect(cellX, y + 12.5, 27, 5, 0.5, 0.5, 'D');

        doc.setFont('helvetica', 'bold');
        doc.setFontSize(5.5);
        doc.setTextColor(cellColor[0], cellColor[1], cellColor[2]);
        doc.text(name, cellX + 1.5, y + 16.0);
        
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(6.5);
        doc.setTextColor(15, 23, 42);
        doc.text(formatted, cellX + 25.5, y + 16.0, { align: 'right' });
      });

      // Morphology Features (15D Grouped)
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(6.5);
      doc.setTextColor(71, 85, 105);
      doc.text('Morphology Features (15D Grouped) & Beat Count:', rightX, y + 21);

      // P-Wave (5D)
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(5.5);
      doc.setTextColor(59, 130, 246); // blue-500
      doc.text('P-Wave (5D)', rightX, y + 26);
      const pNames = ['P_max', 'P_mean', 'P_top3', 'P_cnt', 'P_ratio'];
      pNames.forEach((name, i) => {
        const val = lf.morphology_features[1 + i] || 0.0;
        const formatted = (val >= 0 ? '+' : '') + val.toFixed(1);
        const cellX = rightX + i * 23;
        
        doc.setFillColor(250, 250, 250);
        doc.roundedRect(cellX, y + 27.5, 21, 4.5, 0.5, 0.5, 'F');
        doc.setDrawColor(226, 232, 240);
        doc.setLineWidth(0.1);
        doc.roundedRect(cellX, y + 27.5, 21, 4.5, 0.5, 0.5, 'D');

        doc.setFont('helvetica', 'normal');
        doc.setFontSize(4.8);
        doc.setTextColor(100, 116, 139);
        doc.text(name, cellX + 1.2, y + 31.0);
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(5.8);
        doc.setTextColor(15, 23, 42);
        doc.text(formatted, cellX + 19.8, y + 31.0, { align: 'right' });
      });

      // QRS (5D)
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(5.5);
      doc.setTextColor(16, 185, 129); // green-500
      doc.text('QRS Complex (5D)', rightX, y + 35.5);
      const qrsNames = ['Q_max', 'Q_mean', 'Q_top3', 'Q_cnt', 'Q_ratio'];
      qrsNames.forEach((name, i) => {
        const val = lf.morphology_features[6 + i] || 0.0;
        const formatted = (val >= 0 ? '+' : '') + val.toFixed(1);
        const cellX = rightX + i * 23;
        
        doc.setFillColor(250, 250, 250);
        doc.roundedRect(cellX, y + 37, 21, 4.5, 0.5, 0.5, 'F');
        doc.setDrawColor(226, 232, 240);
        doc.roundedRect(cellX, y + 37, 21, 4.5, 0.5, 0.5, 'D');

        doc.setFont('helvetica', 'normal');
        doc.setFontSize(4.8);
        doc.setTextColor(100, 116, 139);
        doc.text(name, cellX + 1.2, y + 40.5);
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(5.8);
        doc.setTextColor(15, 23, 42);
        doc.text(formatted, cellX + 19.8, y + 40.5, { align: 'right' });
      });

      // T-Wave (5D) & Beat Count (1D)
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(5.5);
      doc.setTextColor(245, 158, 11); // orange-500
      doc.text('T-Wave (5D) & B_Count', rightX, y + 45);
      const tNames = ['T_max', 'T_mean', 'T_top3', 'T_cnt', 'T_ratio'];
      tNames.forEach((name, i) => {
        const val = lf.morphology_features[11 + i] || 0.0;
        const formatted = (val >= 0 ? '+' : '') + val.toFixed(1);
        const cellX = rightX + i * 23;
        
        doc.setFillColor(250, 250, 250);
        doc.roundedRect(cellX, y + 46.5, 21, 4.5, 0.5, 0.5, 'F');
        doc.setDrawColor(226, 232, 240);
        doc.roundedRect(cellX, y + 46.5, 21, 4.5, 0.5, 0.5, 'D');

        doc.setFont('helvetica', 'normal');
        doc.setFontSize(4.8);
        doc.setTextColor(100, 116, 139);
        doc.text(name, cellX + 1.2, y + 50.0);
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(5.8);
        doc.setTextColor(15, 23, 42);
        doc.text(formatted, cellX + 19.8, y + 50.0, { align: 'right' });
      });

      // Draw Global Beat Stat (B_Count) cell in the empty space
      const bCountVal = lf.morphology_features[0] || 0.0;
      doc.setFillColor(243, 244, 246);
      doc.roundedRect(rightX + 115, y + 46.5, 15, 4.5, 0.5, 0.5, 'F');
      doc.setDrawColor(209, 213, 219);
      doc.roundedRect(rightX + 115, y + 46.5, 15, 4.5, 0.5, 0.5, 'D');
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(4.5);
      doc.setTextColor(107, 114, 128);
      doc.text('B_Count', rightX + 116.2, y + 50.0);
      doc.setFontSize(5.8);
      doc.setTextColor(99, 102, 241);
      doc.text(Math.round(bCountVal).toString(), rightX + 128.8, y + 50.0, { align: 'right' });

      // Horizontal separator inside Late Fusion card
      doc.setDrawColor(226, 232, 240);
      doc.line(margin + 4, y + 54, pageW - margin - 4, y + 54);

      // Heatmap Strip Vector
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(7.5);
      doc.setTextColor(71, 85, 105);
      doc.text('Machine-Eye Heatmap Vector (20-Dimensional Representation)', margin + 4, y + 59);

      // Draw 20 small squares
      const heatCells = [
        { name: 'R_Norm', val: lf.rhythm_features[0], type: 'r_norm' },
        { name: 'R_AF', val: lf.rhythm_features[1], type: 'r_abn' },
        { name: 'R_PVC', val: lf.rhythm_features[2], type: 'r_abn' },
        { name: 'R_PAC', val: lf.rhythm_features[3], type: 'r_abn' },
        { name: 'B_Count', val: lf.morphology_features[0] / 20.0, type: 'cnt' },
        ...Array.from({ length: 15 }, (_, k) => {
          const names = [
            'P_max', 'P_mean', 'P_top3', 'P_cnt', 'P_ratio',
            'Q_max', 'Q_mean', 'Q_top3', 'Q_cnt', 'Q_ratio',
            'T_max', 'T_mean', 'T_top3', 'T_cnt', 'T_ratio'
          ];
          return {
            name: names[k],
            val: lf.morphology_features[1 + k],
            type: names[k].includes('_cnt') ? 'cnt' : 'm_prob'
          };
        })
      ];

      const cellW = 8.1;
      const cellH = 5;
      const cellGap = 0.5;
      const startCellX = margin + 4;
      
      heatCells.forEach((cell, i) => {
        const cx = startCellX + i * (cellW + cellGap);
        const opacity = 0.15 + Math.abs(cell.val) * 0.75;
        
        let rgb = [249, 115, 22]; // morphology: orange
        if (cell.type === 'r_norm') rgb = [16, 185, 129]; // normal: green
        else if (cell.type === 'r_abn') rgb = [239, 68, 68]; // abnormal: red
        else if (cell.type === 'cnt') rgb = [99, 102, 241]; // count: indigo

        // fill cell background
        doc.setFillColor(
          Math.round(255 * (1 - opacity) + rgb[0] * opacity),
          Math.round(255 * (1 - opacity) + rgb[1] * opacity),
          Math.round(255 * (1 - opacity) + rgb[2] * opacity)
        );
        doc.roundedRect(cx, y + 61.5, cellW, cellH, 0.4, 0.4, 'F');
        doc.setDrawColor(rgb[0], rgb[1], rgb[2]);
        doc.roundedRect(cx, y + 61.5, cellW, cellH, 0.4, 0.4, 'D');

        // Draw small label text
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(3.2);
        doc.setTextColor(71, 85, 105);
        doc.text(cell.name.split('_')[0], cx + cellW / 2, y + 69.5, { align: 'center' });

        // Draw value inside cell
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(4.5);
        doc.setTextColor(opacity > 0.6 ? 255 : 15, opacity > 0.6 ? 255 : 23, opacity > 0.6 ? 255 : 42);
        const cellTextVal = cell.name === 'B_Count' ? Math.round(cell.val * 20).toString() : cell.val.toFixed(1);
        doc.text(cellTextVal, cx + cellW / 2, y + 65.2, { align: 'center' });
      });

      y += lfCardH + 7; // y becomes 22 + 76 + 7 = 105

      // ── 13. 10-SECOND WINDOWS ANALYSIS TIMELINE ─────────────
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(9.5);
      doc.setTextColor(15, 23, 42);
      doc.text('10-Second Windows Analysis Timeline', margin, y);
      y += 5;

      const wins = windowDetails || [];
      const colCount = 6;
      const rowCount = 5;
      const blockW = 27.5;
      const blockH = 10;
      const blockGapX = 3.0;
      const blockGapY = 2.2;
      const startGridX = margin;

      wins.slice(0, 30).forEach((win, i) => {
        const col = i % colCount;
        const row = Math.floor(i / colCount);
        const bx = startGridX + col * (blockW + blockGapX);
        const by = y + row * (blockH + blockGapY);

        const isAF = win.prediction_label === 'AF';
        const isNorm = win.prediction_label === 'Normal';
        
        let bgRgb = [255, 251, 235]; // orange-50
        let borderRgb = [253, 230, 138]; // orange-200
        let textRgb = [217, 119, 6]; // orange-600

        if (isNorm) {
          bgRgb = [240, 253, 250]; // teal-50
          borderRgb = [153, 246, 228]; // teal-200
          textRgb = [13, 148, 136]; // teal-600
        } else if (isAF) {
          bgRgb = [254, 242, 242]; // red-50
          borderRgb = [252, 165, 165]; // red-200
          textRgb = [220, 38, 38]; // red-600
        }

        // Draw block card
        drawCard(bx, by, blockW, blockH, bgRgb, borderRgb, 0.3);

        // Header: Win X and confidence
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(5.5);
        doc.setTextColor(100, 116, 139); // slate-500
        doc.text(`Win ${i + 1}`, bx + 2, by + 3.2);
        
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(5);
        const confText = win.confidence_score != null ? `${(win.confidence_score * 100).toFixed(0)}%` : '0%';
        doc.text(confText, bx + blockW - 2, by + 3.2, { align: 'right' });

        // Body: Prediction
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(6.5);
        doc.setTextColor(textRgb[0], textRgb[1], textRgb[2]);
        doc.text(win.prediction_label || 'Unknown', bx + 2, by + 6.2);

        // Beats count/abn
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(5);
        doc.setTextColor(100, 116, 139);
        doc.text(`${win.abnormal_beat_count || 0} abn beats`, bx + 2, by + 8.7);
      });

      y += rowCount * (blockH + blockGapY);

      // ── 14. CLINICAL AI INTERPRETATION GUIDE ───────────────────
      y += 2.5; // Gap from timeline grid
      const guideH = 26;
      drawCard(margin, y, pageW - margin * 2, guideH, [250, 252, 254], [219, 234, 254], 0.4); // light sky blue theme
      
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(8);
      doc.setTextColor(2, 132, 199); // sky-600
      doc.text('CLINICAL AI INTERPRETATION GUIDE', margin + 6, y + 5);

      // Left Column: Rhythm Modality Weight
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(6.5);
      doc.setTextColor(15, 23, 42); // slate-900
      doc.text('Rhythm Modality Weight', margin + 6, y + 10.5);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(6);
      doc.setTextColor(71, 85, 105); // slate-600
      const rhythmDesc = 'Evaluates global RR-interval variability, heart rate trends, and temporal complexity features (SDNN, RMSSD, CV-RR, Entropy) to detect sustained patterns of arrhythmia like Atrial Fibrillation (AF).';
      const rhythmDescLines = doc.splitTextToSize(rhythmDesc, 82);
      doc.text(rhythmDescLines, margin + 6, y + 14);

      // Vertical line inside guide card
      doc.setDrawColor(219, 234, 254); // sky-100
      doc.setLineWidth(0.35);
      doc.line(105, y + 8, 105, y + guideH - 3);

      // Right Column: Morphology Modality Weight
      doc.setFont('helvetica', 'bold');
      doc.setFontSize(6.5);
      doc.setTextColor(15, 23, 42);
      doc.text('Morphology Modality Weight', 111, y + 10.5);

      doc.setFont('helvetica', 'normal');
      doc.setFontSize(6);
      doc.setTextColor(71, 85, 105);
      const morphDesc = 'Analyzes localized structural features of individual P-waves (atrial), QRS complexes (ventricular), and T-waves (repolarization) beat-by-beat to identify ectopic beats, PVCs, or PACs.';
      const morphDescLines = doc.splitTextToSize(morphDesc, 82);
      doc.text(morphDescLines, 111, y + 14);

      // ── PAGE 2 FOOTER ──────────────────────────────────────────
      doc.setFontSize(7);
      doc.setTextColor(148, 163, 184); // slate-400
      doc.text('SmartHeart Clinical AI Reasoning Platform  |  Confidential Medical Report  |  Page 2 of 2', pageW / 2, pageH - 8, { align: 'center' });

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
