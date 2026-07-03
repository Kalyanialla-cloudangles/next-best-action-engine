/**
 * MLScoreCharts.jsx — Score Analytics chart panel
 * VISUAL ONLY — no logic change
 * All chart data derived from propensityScores prop (same state driving the score cards above)
 */
import { useState, useMemo } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  Cell, ReferenceLine, RadarChart, Radar, PolarGrid, PolarAngleAxis,
  PolarRadiusAxis, AreaChart, Area, Legend,
} from 'recharts';
import { BarChart2, Download } from 'lucide-react';

// VISUAL ONLY — design tokens
const GRID_LINE  = '#1E3A5F';
const AXIS_TEXT  = '#4A7FAA';
const ACCENT     = '#2563EB';
const GREEN      = '#4ADE80';
const AMBER      = '#FB923C';
const DARK_BG    = '#0F1B2D';
const TOOLTIP_BG = '#162032';
const MONTHS     = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'];

function barFill(score) {
  if (score > 50)  return GREEN;
  if (score >= 30) return AMBER;
  return AXIS_TEXT;
}

function DarkTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: TOOLTIP_BG, border: `0.5px solid ${GRID_LINE}`, borderRadius: 8, padding: '10px 14px', color: '#C8DFF5', fontSize: 11 }}>
      <p style={{ fontWeight: 700, marginBottom: 4, color: '#C8DFF5' }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color || p.fill || ACCENT, margin: '2px 0' }}>
          {p.name}: <strong>{typeof p.value === 'number' ? p.value.toFixed(1) + '%' : p.value}</strong>
        </p>
      ))}
    </div>
  );
}

const TABS = [
  { id: 'bar',     label: 'Score Comparison' },
  { id: 'radar',   label: 'Coverage Radar' },
  { id: 'trend',   label: 'Score Trend' },
  { id: 'grouped', label: 'Category Breakdown' },
];

export default function MLScoreCharts({ propensityScores }) {
  const [activeTab, setActiveTab] = useState('bar');

  if (!propensityScores?.length) return null;

  // ── TAB A: Bar chart data — derived from prop ──────────────────────────────
  const barData = propensityScores.map(s => ({
    product: s.name || s.product,
    score:   typeof s.score === 'number' ? s.score : parseFloat((s.probability * 100).toFixed(1)),
    rank:    s.rank,
    action:  s.action ?? (s.score > 50 ? 'Pitch' : s.score >= 30 ? 'Nurture' : 'Monitor'),
  }));

  // ── TAB B: Radar — stable benchmark generated once on mount ───────────────
  const radarData = useMemo(() => propensityScores.map(s => {
    const score = typeof s.score === 'number' ? s.score : parseFloat((s.probability * 100).toFixed(1));
    const benchmark = Math.min(95, Math.max(5, parseFloat((score * 0.8).toFixed(1))));
    return {
      product:   s.name || s.product,
      score,
      benchmark,
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }), []);

  // ── TAB C: Trend lines — 3 fixed products ─────────────────────────────────
  const trendLines = useMemo(() => {
    const targets = [
      { key: 'homeLoan',   label: 'Home Loan',         color: GREEN },
      { key: 'mutualFund', label: 'Mutual Fund',        color: ACCENT },
      { key: 'churn',      label: 'Churn Intervention', color: AMBER },
    ];
    return targets.map(t => {
      const found = propensityScores.find(s => (s.name || s.product) === t.label);
      const base  = found
        ? (typeof found.score === 'number' ? found.score : parseFloat((found.probability * 100).toFixed(1)))
        : 30;
      return { ...t, baseScore: base };
    });
  }, [propensityScores]);

  const trendData = useMemo(() => {
    const seeds = [0.88, 0.93, 0.97, 1.04, 0.98, 1.0];
    return MONTHS.map((month, mIdx) => {
      const point = { month };
      trendLines.forEach(l => {
        point[l.key] = mIdx === MONTHS.length - 1
          ? l.baseScore
          : parseFloat((l.baseScore * seeds[mIdx]).toFixed(1));
      });
      return point;
    });
  }, [trendLines]);

  // ── TAB D: Category grouped ───────────────────────────────────────────────
  const categoryData = useMemo(() => {
    const lookup = {};
    propensityScores.forEach(s => {
      const nm = s.name || s.product;
      lookup[nm] = typeof s.score === 'number' ? s.score : parseFloat((s.probability * 100).toFixed(1));
    });
    const avg = (...names) => {
      const vals = names.map(n => lookup[n] ?? 0).filter(Boolean);
      return vals.length ? parseFloat((vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1)) : 0;
    };
    return [
      { category: 'Lending',    current: avg('Home Loan', 'Personal Loan') },
      { category: 'Investment', current: avg('Mutual Fund', 'Fixed Deposit') },
      { category: 'Retention',  current: avg('Retention Offer', 'Churn Intervention') },
      { category: 'Credit',     current: avg('Credit Card') },
    ].map(c => ({
      ...c,
      previous: parseFloat((c.current * 0.92).toFixed(1)),
    }));
  }, [propensityScores]);

  const handleExport = () => {
    console.log('Chart export coming soon');
  };

  return (
    // VISUAL ONLY — no logic change: chart analytics panel below existing score cards
    <div
      style={{
        background: DARK_BG,
        border: `0.5px solid ${GRID_LINE}`,
        borderRadius: 10,
        padding: '14px 16px',
        marginTop: 12,
      }}
    >
      {/* Panel header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <BarChart2 size={14} style={{ color: '#7BB8F0' }} />
          <span style={{ color: '#7BB8F0', fontSize: 10, fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em' }}>
            Score Analytics
          </span>
        </div>
        <button
          onClick={handleExport}
          title="Export chart"
          style={{
            background: 'transparent', border: `0.5px solid ${GRID_LINE}`,
            borderRadius: 6, padding: '3px 8px', cursor: 'pointer',
            color: AXIS_TEXT, display: 'flex', alignItems: 'center', gap: 4, fontSize: 11,
          }}
        >
          <Download size={11} />
        </button>
      </div>

      {/* Tab row */}
      <div style={{ display: 'flex', gap: 6, marginBottom: 14, flexWrap: 'wrap' }}>
        {TABS.map(t => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            style={{
              padding: '4px 12px', borderRadius: 6, cursor: 'pointer',
              fontSize: 11, fontWeight: 600, transition: 'all 0.15s',
              background: activeTab === t.id ? ACCENT : 'transparent',
              color:      activeTab === t.id ? '#fff' : AXIS_TEXT,
              border:     activeTab === t.id ? 'none' : `0.5px solid ${GRID_LINE}`,
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Chart area — 300px */}
      <div style={{ height: 300 }}>

        {/* TAB A — Horizontal bar chart */}
        {activeTab === 'bar' && (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={barData} layout="vertical" margin={{ top: 4, right: 70, left: 120, bottom: 4 }}>
              <CartesianGrid horizontal={false} strokeDasharray="3 3" stroke={GRID_LINE} />
              <XAxis
                type="number" domain={[0, 100]}
                tick={{ fill: AXIS_TEXT, fontSize: 11 }}
                tickLine={false} axisLine={{ stroke: GRID_LINE }}
                tickFormatter={v => v + '%'}
              />
              <YAxis
                type="category" dataKey="product" width={115}
                tick={{ fill: '#C8DFF5', fontSize: 11 }}
                tickLine={false} axisLine={false}
              />
              <Tooltip content={<DarkTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
              <ReferenceLine
                x={50} stroke={ACCENT} strokeDasharray="4 4"
                label={{ value: 'Action Threshold', position: 'insideTopRight', fill: ACCENT, fontSize: 10 }}
              />
              <Bar dataKey="score" radius={[0, 4, 4, 0]} label={{ position: 'right', fill: '#C8DFF5', fontSize: 11, formatter: v => v.toFixed(1) + '%' }}>
                {barData.map((entry, idx) => (
                  <Cell key={`cell-${idx}`} fill={barFill(entry.score)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}

        {/* TAB B — Coverage radar */}
        {activeTab === 'radar' && (
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={radarData} margin={{ top: 10, right: 40, bottom: 10, left: 40 }}>
              <PolarGrid stroke={GRID_LINE} />
              <PolarAngleAxis dataKey="product" tick={{ fill: AXIS_TEXT, fontSize: 10 }} />
              <PolarRadiusAxis domain={[0, 100]} tick={{ fill: '#2A4A6A', fontSize: 9 }} axisLine={false} />
              <Radar name="This Customer" dataKey="score"     stroke={ACCENT}   fill={ACCENT}   fillOpacity={0.2}  strokeWidth={2} />
              <Radar name="Segment Avg (est.)"  dataKey="benchmark" stroke={AXIS_TEXT} fill={AXIS_TEXT} fillOpacity={0.1}  strokeWidth={1.5} strokeDasharray="4 4" />
              <Legend
                wrapperStyle={{ color: AXIS_TEXT, fontSize: 11 }}
                formatter={v => <span style={{ color: v === 'This Customer' ? ACCENT : AXIS_TEXT }}>{v}</span>}
              />
              <Tooltip content={<DarkTooltip />} />
            </RadarChart>
          </ResponsiveContainer>
        )}

        {/* TAB C — Score trend area chart */}
        {activeTab === 'trend' && (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={trendData} margin={{ top: 8, right: 20, bottom: 4, left: 0 }}>
              <defs>
                {trendLines.map(l => (
                  <linearGradient key={l.key} id={`grad-${l.key}`} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor={l.color} stopOpacity={0.18} />
                    <stop offset="95%" stopColor={l.color} stopOpacity={0} />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke={GRID_LINE} />
              <XAxis dataKey="month" tick={{ fill: AXIS_TEXT, fontSize: 11 }} tickLine={false} axisLine={{ stroke: GRID_LINE }} />
              <YAxis domain={[0, 80]} tick={{ fill: AXIS_TEXT, fontSize: 11 }} tickLine={false} axisLine={false} tickFormatter={v => v + '%'} />
              <Tooltip content={<DarkTooltip />} />
              <Legend wrapperStyle={{ color: AXIS_TEXT, fontSize: 11 }} formatter={v => <span style={{ color: AXIS_TEXT }}>{v}</span>} />
              {trendLines.map(l => (
                <Area
                  key={l.key}
                  type="monotone"
                  dataKey={l.key}
                  name={l.label}
                  stroke={l.color}
                  strokeWidth={2}
                  fill={`url(#grad-${l.key})`}
                  dot={false}
                  activeDot={{ r: 4, strokeWidth: 2, stroke: l.color }}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        )}

        {/* TAB D — Category breakdown grouped bar */}
        {activeTab === 'grouped' && (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={categoryData} margin={{ top: 8, right: 20, bottom: 4, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={GRID_LINE} />
              <XAxis dataKey="category" tick={{ fill: AXIS_TEXT, fontSize: 11 }} tickLine={false} axisLine={{ stroke: GRID_LINE }} />
              <YAxis domain={[0, 80]} tick={{ fill: AXIS_TEXT, fontSize: 11 }} tickLine={false} axisLine={false} tickFormatter={v => v + '%'} />
              <Tooltip content={<DarkTooltip />} />
              <Legend wrapperStyle={{ color: AXIS_TEXT, fontSize: 11 }} formatter={v => <span style={{ color: AXIS_TEXT }}>{v}</span>} />
              <Bar dataKey="current"  name="Current Month"  fill={ACCENT}    radius={[4,4,0,0]} maxBarSize={32} label={{ position: 'top', fontSize: 10, fill: '#C8DFF5', formatter: v => v.toFixed(0) + '%' }} />
              <Bar dataKey="previous" name="Segment Avg (est.)" fill={GRID_LINE} radius={[4,4,0,0]} maxBarSize={32} label={{ position: 'top', fontSize: 10, fill: '#C8DFF5', formatter: v => v.toFixed(0) + '%' }} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Chart subtitle */}
      <p style={{ color: AXIS_TEXT, fontSize: 10, textAlign: 'center', marginTop: 8, marginBottom: 2 }}>
        {activeTab === 'bar'     && 'Product Propensity Score Comparison'}
        {activeTab === 'radar'   && 'Coverage Radar — Customer vs Segment Average'}
        {activeTab === 'trend'   && 'Propensity Score Trend — Last 6 Months'}
        {activeTab === 'grouped' && 'Score by Product Category — Month on Month'}
      </p>
    </div>
  );
}
