import React, { useEffect, useState, useCallback, useMemo } from 'react';
import {
  AreaChart, Area, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine
} from 'recharts';
import { getSessionSignal } from '../services/api';
import { ChevronLeft, ChevronRight, ZoomIn, ZoomOut, Maximize2, Heart } from 'lucide-react';
import './ECGViewer.css';

const DEFAULT_WINDOW = 600;
const MIN_WINDOW     = 30;
const MAX_WINDOW     = 1500;

function statusBadgeClass(status) {
  if (!status) return 'badge-unknown';
  const s = status.toLowerCase();
  if (s === 'normal' || s === 'completed') return 'badge-normal';
  if (s === 'refused') return 'badge-refused';
  if (s === 'af' || s === 'abnormal' || s === 'critical') return 'badge-critical';
  if (s === 'pac' || s === 'pvc') return 'badge-warning';
  return 'badge-unknown';
}

function formatStatus(status) {
  if (!status) return 'Unknown';
  const s = status.toLowerCase();
  if (s === 'normal') return 'Normal';
  if (s === 'completed') return 'Completed';
  if (s === 'refused') return 'Refused';
  if (s === 'af') return 'AFib';
  if (s === 'pac') return 'PAC';
  if (s === 'pvc') return 'PVC';
  return status;
}

function signalColor(quality) {
  if (!quality) return 'var(--text-secondary)';
  const q = quality.toLowerCase();
  if (q === 'good' || q === 'excellent') return 'var(--status-normal)';
  if (q === 'poor' || q === 'bad') return 'var(--status-critical)';
  return 'var(--accent-blue)';
}

/* ── Custom Tooltip ───────────────────────────────── */
const ECGTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const d = payload[0]?.payload;
  return (
    <div className="ecg-tooltip">
      <div className="ecg-tooltip-row">
        <span className="ecg-tooltip-label">Sample</span>
        <span className="ecg-tooltip-value">#{d?.index?.toLocaleString()}</span>
      </div>
      <div className="ecg-tooltip-row">
        <span className="ecg-tooltip-label">Amplitude</span>
        <span className="ecg-tooltip-value">{Number(d?.value).toFixed(4)}</span>
      </div>
    </div>
  );
};

/* ══════════════════════════════════════════════════════
   ECGViewer — Scrollable Window View with Markers & Sync
   ══════════════════════════════════════════════════════ */
const ECGViewer = ({ sessionId, focusSampleIndex, sessionInfo }) => {
  const [signalData, setSignalData] = useState(null);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState(false);
  const [viewStart, setViewStart]   = useState(0);
  const [windowSize, setWindowSize] = useState(DEFAULT_WINDOW);

  const [windowSignalData, setWindowSignalData] = useState(null);
  const [windowLoading, setWindowLoading]       = useState(false);

  useEffect(() => {
    if (!sessionId) { setLoading(false); setError(true); return; }
    let ignore = false;
    setLoading(true); setError(false);
    getSessionSignal(sessionId)
      .then(data => {
        if (ignore) return;
        if (data?.signal?.length > 0) { setSignalData(data); setViewStart(0); }
        else setError(true);
      })
      .catch(() => { if (!ignore) setError(true); })
      .finally(() => { if (!ignore) setLoading(false); });
    return () => { ignore = true; };
  }, [sessionId]);

  const totalPoints = signalData?.signal?.length ?? 0;
  const viewEnd     = Math.min(viewStart + windowSize, totalPoints);

  const originalCount = signalData?.original_sample_count ?? 37504;
  const ds_scale = totalPoints / originalCount;
  const startSample = Math.floor(viewStart / (ds_scale || 1));
  const endSample = Math.min(originalCount, Math.ceil(viewEnd / (ds_scale || 1)));

  // Fetch high-resolution raw slice on-demand when viewStart/windowSize changes
  useEffect(() => {
    if (!sessionId || !signalData) return;

    // Guard against overlapping slice requests: only the latest effect run may
    // commit its result, so a slow earlier response cannot overwrite a newer view.
    let ignore = false;
    setWindowLoading(true);
    getSessionSignal(sessionId, startSample, endSample)
      .then(data => {
        if (ignore) return;
        if (data?.signal?.length > 0) {
          setWindowSignalData(data);
        } else {
          setWindowSignalData(null);
        }
      })
      .catch((err) => {
        if (ignore) return;
        console.error("Failed to load high-resolution ECG slice, falling back to downsampled view", err);
        setWindowSignalData(null);
      })
      .finally(() => {
        if (!ignore) setWindowLoading(false);
      });
    return () => { ignore = true; };
  }, [sessionId, signalData, startSample, endSample]);

  // Focus sample effect (Jump to Beat)
  useEffect(() => {
    if (focusSampleIndex !== null && focusSampleIndex !== undefined && totalPoints > 0) {
      const target = focusSampleIndex;
      setViewStart(Math.max(0, Math.min(target - Math.floor(windowSize / 2), totalPoints - windowSize)));
    }
  }, [focusSampleIndex, totalPoints, windowSize]);

  const isSlicedView = windowSignalData !== null && windowSignalData.signal !== undefined;

  const chartData = useMemo(() => {
    if (isSlicedView) {
      return windowSignalData.signal.map((value, i) => ({
        index: startSample + i,
        value,
      }));
    }
    return signalData
      ? signalData.signal.slice(viewStart, viewEnd).map((value, i) => ({
          index: viewStart + i,
          value,
        }))
      : [];
  }, [isSlicedView, windowSignalData, signalData, viewStart, viewEnd, startSample]);

  const visibleRPeaksSet = useMemo(() => {
    if (isSlicedView) {
      return new Set((windowSignalData.r_peaks ?? []).map(p => startSample + p));
    }
    const visibleRPeaks = signalData?.r_peaks?.filter(
      (peak) => peak >= viewStart && peak <= viewEnd
    ) ?? [];
    return new Set(visibleRPeaks);
  }, [isSlicedView, windowSignalData, signalData, viewStart, viewEnd, startSample]);

  const visibleWindowBoundaries = useMemo(() => {
    if (isSlicedView) {
      return (windowSignalData.window_boundaries ?? []).map(boundary => ({
        ...boundary,
        chart_x: startSample + boundary.start_idx
      }));
    }
    return (signalData?.window_boundaries?.filter(
      (win) => win.start_idx >= viewStart && win.start_idx <= viewEnd
    ) ?? []).map(boundary => ({
      ...boundary,
      chart_x: boundary.start_idx
    }));
  }, [isSlicedView, windowSignalData, signalData, viewStart, viewEnd, startSample]);


  /* Navigation */
  const dynamicStep = useMemo(() => Math.max(10, Math.floor(windowSize / 4)), [windowSize]);

  const scrollLeft  = useCallback(() => setViewStart(s => Math.max(0, s - dynamicStep)), [dynamicStep]);
  const scrollRight = useCallback(() =>
    setViewStart(s => Math.min(totalPoints - windowSize, s + dynamicStep)), [totalPoints, windowSize, dynamicStep]);

  const zoomIn    = useCallback(() => setWindowSize(w => {
    const nextW = w > 300 ? w - 150 : Math.max(MIN_WINDOW, w - 30);
    return nextW;
  }), []);

  const zoomOut   = useCallback(() => setWindowSize(w => {
    const nextW = w < 300 ? w + 30 : Math.min(MAX_WINDOW, Math.min(w + 150, totalPoints));
    return nextW;
  }), [totalPoints]);

  const resetView = useCallback(() => { setViewStart(0); setWindowSize(DEFAULT_WINDOW); }, []);

  const jumpTo = useCallback((frac) => {
    const target = Math.floor(frac * totalPoints);
    setViewStart(Math.max(0, Math.min(target - Math.floor(windowSize / 2), totalPoints - windowSize)));
  }, [totalPoints, windowSize]);

  const thumbLeft  = totalPoints > 0 ? (viewStart / totalPoints) * 100 : 0;
  const thumbWidth = totalPoints > 0 ? (windowSize / totalPoints) * 100 : 100;
  const progressPct = totalPoints > 0
    ? Math.round((viewStart / Math.max(1, totalPoints - windowSize)) * 100) : 0;

  // Custom Dot renderer for R-Peaks directly on the line
  const renderCustomDot = useCallback((props) => {
    const { cx, cy, payload } = props;
    if (!cx || !cy || !payload) return null;
    if (visibleRPeaksSet.has(payload.index)) {
      return (
        <circle
          key={`rpeak-dot-${payload.index}`}
          cx={cx}
          cy={cy}
          r={3.5}
          fill="#EF4444"
          stroke="#FFFFFF"
          strokeWidth={1}
        />
      );
    }
    return null;
  }, [visibleRPeaksSet]);

  /* ── Render ──────────────────────────────────────── */
  return (
    <div className="glass-card ecg-viewer">

      {/* Header */}
      <div className="ecg-viewer__header">
        <div className="ecg-viewer__title-group">
          <h3 className="ecg-viewer__title">ECG Signal Preview</h3>
          {signalData && (
            <span className="ecg-meta-badge">
              {signalData.original_sample_count?.toLocaleString()} samples
              &nbsp;·&nbsp;
              {signalData.source_fs ?? 125} Hz
            </span>
          )}
          {sessionInfo && (
            <div className="ecg-header-badges">
              {sessionInfo.status && (
                <span className={`status-badge ${statusBadgeClass(sessionInfo.status)}`}>
                  {formatStatus(sessionInfo.status)}
                </span>
              )}
              {sessionInfo.heartRate && (
                <span className="ecg-badge-hr">
                  <Heart size={12} style={{ color: 'var(--status-critical)' }} />
                  {Number(sessionInfo.heartRate).toFixed(1)} bpm
                </span>
              )}
              {sessionInfo.signalQuality && (
                <span className="ecg-badge-sqi" style={{ color: signalColor(sessionInfo.signalQuality), borderColor: signalColor(sessionInfo.signalQuality) }}>
                  Quality: {sessionInfo.signalQuality}
                </span>
              )}
              {sessionInfo.reliability && (
                <span className="ecg-badge-rel">
                  Confidence: {(sessionInfo.reliability * 100).toFixed(0)}%
                </span>
              )}
            </div>
          )}
        </div>

        {signalData && (
          <div className="ecg-controls">
            <button className="ecg-ctrl-btn" onClick={zoomIn}    title="Zoom In — ดู Beat ชัดขึ้น">
              <ZoomIn size={16} />
            </button>
            <button className="ecg-ctrl-btn" onClick={zoomOut}   title="Zoom Out — เห็นภาพรวม">
              <ZoomOut size={16} />
            </button>
            <button className="ecg-ctrl-btn" onClick={resetView} title="Reset">
              <Maximize2 size={16} />
            </button>
            <span className="ecg-window-label">
              ~{(((endSample - startSample) / (signalData?.source_fs ?? 125))).toFixed(1)}s / view
            </span>
          </div>
        )}
      </div>

      {/* Body */}
      <div className="ecg-viewer__body">

        {/* Loading */}
        {loading && (
          <div className="ecg-viewer__loading">
            <div className="ecg-pulse-ring" />
            <span>Loading ECG signal…</span>
          </div>
        )}

        {/* Error */}
        {!loading && error && (
          <div className="ecg-viewer__error">
            <svg className="ecg-viewer__error-icon" xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24" fill="none" stroke="currentColor"
              strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="10"/>
              <line x1="12" y1="8" x2="12" y2="12"/>
              <line x1="12" y1="16" x2="12.01" y2="16"/>
            </svg>
            <p>ECG signal data not available for this session</p>
          </div>
        )}

        {/* Chart */}
        {!loading && !error && signalData && (
          <>
            {/* Info bar */}
            <div className="ecg-window-info">
              <span className="ecg-window-range">
                Samples {startSample.toLocaleString()}–{endSample.toLocaleString()}
                &nbsp;of {originalCount.toLocaleString()}
                &nbsp;({(startSample / (signalData?.source_fs ?? 125)).toFixed(1)}s – {(endSample / (signalData?.source_fs ?? 125)).toFixed(1)}s of {((originalCount) / (signalData?.source_fs ?? 125)).toFixed(1)}s)
              </span>
              <span className="ecg-progress-label">{progressPct}% through recording</span>
            </div>

            {/* Waveform */}
            <div className={`ecg-viewer__chart ${windowLoading ? 'chart-loading-opacity' : ''}`}>
              <ResponsiveContainer width="100%" height={230}>
                <AreaChart key={`${viewStart}-${windowSize}`} data={chartData} margin={{ top: 15, right: 12, left: -30, bottom: 5 }}>
                  <defs>
                    <linearGradient id="ecgGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#2563EB" stopOpacity={0.13} />
                      <stop offset="95%" stopColor="#2563EB" stopOpacity={0}    />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="4 3" stroke="rgba(203,213,225,0.4)" vertical={false} />
                  <XAxis dataKey="index" hide />
                  <YAxis hide domain={['auto', 'auto']} />
                  <Tooltip content={<ECGTooltip />} />

                  {/* Render 10s Window Boundaries */}
                  {visibleWindowBoundaries.map((boundary) => (
                    <ReferenceLine
                      key={boundary.window_id}
                      x={boundary.chart_x}
                      stroke="#2563EB"
                      strokeWidth={1.5}
                      strokeDasharray="4 4"
                      label={{ value: `| Win ${boundary.window_num}`, fill: '#2563EB', fontSize: 10, position: 'insideTopLeft', fontWeight: 600 }}
                    />
                  ))}

                  <Area
                    type="monotone"
                    dataKey="value"
                    stroke="#1D4ED8"
                    strokeWidth={1.8}
                    fill="url(#ecgGrad)"
                    dot={renderCustomDot}
                    activeDot={{ r: 4, fill: '#EF4444', strokeWidth: 1, stroke: '#FFFFFF' }}
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            {/* Legend */}
            <div className="ecg-viewer__legend">
              <span className="ecg-legend-item ecg-legend-item--signal">
                ── ECG Waveform
              </span>
              <span className="ecg-legend-item ecg-legend-item--rpeak">
                <span style={{ display: 'inline-block', width: 7, height: 7, borderRadius: '50%', background: '#EF4444', marginRight: 4 }}></span> R-Peak Marker
              </span>
              <span className="ecg-legend-item ecg-legend-item--boundary">
                <span style={{ color: '#2563EB', fontWeight: 'bold', letterSpacing: '-1px' }}>- -</span> Window Boundary (10s)
              </span>
            </div>

            {/* Navigation + Minimap */}
            <div className="ecg-nav-row">
              <button className="ecg-nav-btn" onClick={scrollLeft} disabled={viewStart === 0}>
                <ChevronLeft size={18} /> Earlier
              </button>

              <div
                className="ecg-minimap"
                onClick={e => {
                  const rect = e.currentTarget.getBoundingClientRect();
                  jumpTo((e.clientX - rect.left) / rect.width);
                }}
                title="คลิกเพื่อ jump ไปส่วนนั้น"
              >
                {/* Render R-peak ticks on minimap */}
                {signalData?.r_peaks?.map((peakIdx, idx) => {
                  const pct = (peakIdx / totalPoints) * 100;
                  return (
                    <div
                      key={idx}
                      className="ecg-minimap-peak"
                      style={{ left: `${pct}%` }}
                    />
                  );
                })}
                <div className="ecg-minimap-thumb"
                  style={{ left: `${thumbLeft}%`, width: `${thumbWidth}%` }} />
              </div>

              <button className="ecg-nav-btn" onClick={scrollRight} disabled={viewEnd >= totalPoints}>
                Later <ChevronRight size={18} />
              </button>
            </div>

            <div className="ecg-hint-bar">
              💡 Earlier / Later เลื่อนสัญญาณ (ความเร็วปรับตามระดับการซูม) &nbsp;·&nbsp; ＋/－ Zoom เข้า-ออก &nbsp;·&nbsp; คลิก minimap เพื่อ jump
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default ECGViewer;
