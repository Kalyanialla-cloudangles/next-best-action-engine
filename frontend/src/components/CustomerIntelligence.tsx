/**
 * CustomerIntelligence.tsx — LIGHT THEME
 * Data flow, field names, logic, and props unchanged.
 * Visual: light theme cards, badge chips, live dot, sparkline bars,
 * circular arc progress for %, horizontal gauge for Credit/Risk.
 */
import { useAnimatedCounter } from '../hooks/useAnimatedCounter';
import type { CustomerIntelligence as CI } from '../types/workspace';

interface Props {
  intelligence: CI;
}

// ── Helpers — logic unchanged ─────────────────────────────────────────────────
function parseNumeric(val: string): number {
  let s = val
    .replace(/^Rs\./, '')
    .replace(/^₹/, '')
    .replace(/,/g, '');
  if (/L$/i.test(s)) { const n = parseFloat(s.replace(/L$/i, '')); return isNaN(n) ? 0 : n * 100_000; }
  if (/Cr$/i.test(s)) { const n = parseFloat(s.replace(/Cr$/i, '')); return isNaN(n) ? 0 : n * 10_000_000; }
  const n = parseFloat(s);
  return isNaN(n) ? 0 : n;
}

function formatAnimated(original: string, isPercent: boolean, animated: number): string {
  if (isPercent) return `${Math.round(animated)}%`;
  if (/Rs\.|₹/.test(original)) {
    const prefix = original.startsWith('₹') ? '₹' : 'Rs.';
    return `${prefix}${Math.round(animated).toLocaleString('en-IN')}`;
  }
  return String(Math.round(animated));
}

function statusBadge(label: string, numericValue: number): { label: string; cls: string } | null {
  switch (label) {
    case 'Digital Engagement':
      return numericValue > 60  ? { label: 'High',   cls: 'bg-emerald-50 text-emerald-700 border-emerald-200' }
           : numericValue > 40  ? { label: 'Medium', cls: 'bg-amber-50 text-amber-700 border-amber-200' }
                                : { label: 'Low',    cls: 'bg-red-50 text-red-700 border-red-200' };
    case 'Product Holding':
      return numericValue > 50  ? { label: 'High',   cls: 'bg-emerald-50 text-emerald-700 border-emerald-200' }
           : numericValue > 30  ? { label: 'Medium', cls: 'bg-amber-50 text-amber-700 border-amber-200' }
                                : { label: 'Low',    cls: 'bg-red-50 text-red-700 border-red-200' };
    case 'Credit Score':
      return numericValue > 700 ? { label: 'Good',   cls: 'bg-emerald-50 text-emerald-700 border-emerald-200' }
           : numericValue > 600 ? { label: 'Fair',   cls: 'bg-amber-50 text-amber-700 border-amber-200' }
                                : { label: 'Poor',   cls: 'bg-red-50 text-red-700 border-red-200' };
    case 'Risk Score':
      return numericValue < 30  ? { label: 'Low',    cls: 'bg-emerald-50 text-emerald-700 border-emerald-200' }
           : numericValue < 60  ? { label: 'Medium', cls: 'bg-amber-50 text-amber-700 border-amber-200' }
                                : { label: 'High',   cls: 'bg-red-50 text-red-700 border-red-200' };
    default: return null;
  }
}

// ── Mini static sparkline bars ─────────────────────────────────────────────────
function SparklineBars({ pct }: { pct: number }) {
  const heights = [30, 45, 35, 55, 100].map((h) => Math.round((h / 100) * pct * 0.6 + 8));
  return (
    <div className="flex items-end gap-[2px] mt-2 mb-0.5 h-6">
      {heights.map((h, i) => (
        <div
          key={i}
          className="w-[5px] rounded-sm bg-blue-300"
          style={{ height: `${Math.min(h, 24)}px` }}
        />
      ))}
    </div>
  );
}

// ── Circular arc progress for percentage metrics ───────────────────────────────
function CircularProgress({ pct, color }: { pct: number; color: string }) {
  const r    = 18;
  const circ = 2 * Math.PI * r;
  const dash = (pct / 100) * circ;
  return (
    <svg width="44" height="44" className="mx-auto -mb-1 mt-0.5" viewBox="0 0 44 44">
      <circle cx="22" cy="22" r={r} fill="none" stroke="#E2E8F0" strokeWidth="3.5" />
      <circle
        cx="22" cy="22" r={r}
        fill="none"
        stroke={color}
        strokeWidth="3.5"
        strokeDasharray={`${dash} ${circ - dash}`}
        strokeLinecap="round"
        transform="rotate(-90 22 22)"
        style={{ transition: 'stroke-dasharray 0.8s ease-out' }}
      />
    </svg>
  );
}

// ── Horizontal gauge for Credit Score & Risk Score ─────────────────────────────
function HorizontalGauge({ value, min, max, color }: { value: number; min: number; max: number; color: string }) {
  const pct = Math.min(100, ((value - min) / (max - min)) * 100);
  return (
    <div className="mt-2 mb-0.5">
      <div className="flex justify-between text-[9px] text-slate-400 mb-0.5">
        <span>{min}</span><span>{max}</span>
      </div>
      <div className="w-full h-2 bg-slate-200 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
    </div>
  );
}

// ── Animated card ─────────────────────────────────────────────────────────────
function AnimatedIntelligenceCard({
  original, isPercent, label, color, delay,
}: {
  original: string; isPercent: boolean; label: string; color: string; delay: number;
}) {
  const target     = parseNumeric(original);
  const animated   = useAnimatedCounter(target, 820);
  const badge      = statusBadge(label, target);
  const isCurrency = /Rs\.|₹/.test(original);
  const isCredit   = label === 'Credit Score';
  const isRisk     = label === 'Risk Score';
  const isArcPct   = isPercent && (label === 'Digital Engagement' || label === 'Product Holding');

  const arcColor = color.includes('emerald') ? '#16A34A'
                 : color.includes('amber')   ? '#D97706'
                 : '#DC2626';

  return (
    <div
      className="rounded-xl border border-slate-200 bg-white px-4 py-3.5 text-center relative
        animate-fade-slide-up transition-all duration-200 cursor-default
        hover:border-blue-300 hover:shadow-md hover:-translate-y-0.5"
      style={{ animationDelay: `${delay}ms` }}
      title={label}
    >
      {/* Badge chip */}
      {badge && (
        <span className={`absolute top-2 right-2 text-[9px] font-semibold px-1.5 py-0.5 rounded-full border ${badge.cls}`}>
          {badge.label}
        </span>
      )}

      {/* Circular arc for % metrics */}
      {isArcPct && <CircularProgress pct={Math.min(animated, 100)} color={arcColor} />}

      {/* Animated value */}
      <p className={`text-xl font-bold font-mono leading-tight break-words ${color}`}>
        {formatAnimated(original, isPercent, animated)}
      </p>

      {/* Sparkline for currency */}
      {isCurrency && <SparklineBars pct={Math.min((target / 200000) * 100, 100)} />}

      {/* Gauge for Credit/Risk */}
      {isCredit && <HorizontalGauge value={Math.round(animated)} min={300} max={900} color="#16A34A" />}
      {isRisk    && <HorizontalGauge value={Math.round(animated)} min={0}   max={100} color="#D97706" />}

      {/* Label */}
      <p className="text-[10px] text-slate-500 uppercase tracking-wider font-medium mt-2">
        {label}
      </p>
    </div>
  );
}

// ── Main component ─────────────────────────────────────────────────────────────
export default function CustomerIntelligence({ intelligence }: Props) {
  const items: {
    original: string; isPercent: boolean; label: string; color: string;
  }[] = [
    { original: intelligence.avg_monthly_income,  isPercent: false, label: 'Avg Monthly Income', color: 'text-blue-600' },
    { original: intelligence.avg_monthly_spend,   isPercent: false, label: 'Avg Monthly Spend',  color: 'text-blue-600' },
    { original: intelligence.avg_monthly_savings, isPercent: false, label: 'Monthly Saving',     color: 'text-emerald-600' },
    {
      original: String(intelligence.digital_engagement_score), isPercent: true, label: 'Digital Engagement',
      color: intelligence.digital_engagement_score > 60 ? 'text-emerald-600' : 'text-amber-600',
    },
    {
      original: String(intelligence.product_holding_score), isPercent: true, label: 'Product Holding',
      color: intelligence.product_holding_score > 50 ? 'text-emerald-600' : 'text-amber-600',
    },
    {
      original: String(intelligence.credit_score), isPercent: false, label: 'Credit Score',
      color: intelligence.credit_score > 700 ? 'text-emerald-600' : intelligence.credit_score > 600 ? 'text-amber-600' : 'text-red-600',
    },
    {
      original: String(intelligence.risk_score), isPercent: false, label: 'Risk Score',
      color: intelligence.risk_score < 30 ? 'text-emerald-600' : intelligence.risk_score < 60 ? 'text-amber-600' : 'text-red-600',
    },
  ];

  return (
    <div>
      {/* ── Section header with live indicator ── */}
      <div className="flex items-center gap-2 mb-3">
        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
        </span>
        <span className="text-[11px] text-slate-500 font-medium">Live data · Last refreshed: {new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })}</span>
      </div>

      {/* ── Cards grid ── */}
      <div
        className="grid gap-3"
        style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))' }}
      >
        {items.map((item, i) => (
          <AnimatedIntelligenceCard
            key={item.label}
            original={item.original}
            isPercent={item.isPercent}
            label={item.label}
            color={item.color}
            delay={i * 70}
          />
        ))}
      </div>
    </div>
  );
}
