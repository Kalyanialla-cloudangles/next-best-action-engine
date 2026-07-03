/**
 * MLScores.tsx — LIGHT THEME
 * All ranking logic, score values, and data flow are unchanged.
 * Visual: light-theme priority-ranked cards with progress bars, glow on top-3,
 * warning-amber for churn/retention.
 */
import { TrendingUp, Minus, AlertTriangle, Zap, Flag } from 'lucide-react';
import { useAnimatedCounter } from '../hooks/useAnimatedCounter';
import type { ScoreItem } from '../types/workspace';

interface Props {
  scores: ScoreItem[];
}

// ── Tier helpers — LOGIC UNCHANGED ────────────────────────────────────────────
function probabilityColor(p: number): string {
  if (p >= 0.5) return 'text-emerald-600';
  if (p >= 0.3) return 'text-amber-600';
  return 'text-slate-500';
}

function barColor(p: number): string {
  if (p >= 0.5) return 'bg-emerald-500';
  if (p >= 0.3) return 'bg-amber-500';
  return 'bg-slate-400';
}

function isRetentionProduct(name: string): boolean {
  return /churn|retention/i.test(name);
}

function ActionIcon({ name }: { name: string }) {
  if (/churn/i.test(name))       return <AlertTriangle size={12} className="text-amber-500" />;
  if (/retention/i.test(name))   return <Flag          size={12} className="text-amber-500" />;
  if (/loan|credit/i.test(name)) return <TrendingUp    size={12} className="text-emerald-500" />;
  return <Zap size={12} className="text-blue-500" />;
}

function RankIcon({ rank }: { rank: number }) {
  if (rank === 1) return <TrendingUp size={13} className="text-emerald-500" />;
  if (rank === 2) return <TrendingUp size={13} className="text-amber-500" />;
  if (rank === 3) return <TrendingUp size={13} className="text-orange-500" />;
  return <Minus size={13} className="text-slate-400" />;
}

// ── Animated score card ────────────────────────────────────────────────────────
function AnimatedScoreCard({ score, delay }: { score: ScoreItem; delay: number }) {
  const pctTarget   = score.probability * 100;
  const animatedPct = useAnimatedCounter(pctTarget, 820);
  const isTop3      = score.rank <= 3;
  const isWarning   = isRetentionProduct(score.name);

  const cardBase = isWarning
    ? 'bg-amber-50 border-amber-200'
    : isTop3
    ? 'bg-blue-50 border-blue-200'
    : 'bg-white border-slate-200';

  const glowStyle = isTop3 && !isWarning
    ? { boxShadow: '0 0 0 1px rgba(37,99,235,0.15), 0 4px 12px rgba(37,99,235,0.08)' }
    : isWarning
    ? { boxShadow: '0 0 0 1px rgba(245,158,11,0.15), 0 4px 12px rgba(245,158,11,0.08)' }
    : {};

  return (
    <div
      className={`rounded-xl border px-4 py-3.5 animate-fade-slide-up transition-all duration-200
        cursor-default hover:scale-[1.025] hover:shadow-md ${cardBase}`}
      style={{ animationDelay: `${delay}ms`, ...glowStyle }}
    >
      {/* Rank pill + action icon row */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1.5">
          <RankIcon rank={score.rank} />
          <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${
            isTop3 && !isWarning ? 'bg-blue-100 text-blue-700'
            : isWarning ? 'bg-amber-100 text-amber-700'
            : 'bg-slate-100 text-slate-500'
          }`}>
            #{score.rank}
          </span>
        </div>
        <ActionIcon name={score.name} />
      </div>

      {/* Score value */}
      <div className={`text-xl font-bold font-mono mb-1.5 ${probabilityColor(score.probability)}`}>
        {animatedPct.toFixed(1)}%
      </div>

      {/* Progress bar */}
      <div className="w-full h-1.5 bg-slate-200 rounded-full overflow-hidden mb-2">
        <div
          className={`h-full rounded-full transition-all duration-700 ${barColor(score.probability)}`}
          style={{ width: `${Math.min(animatedPct, 100)}%` }}
        />
      </div>

      {/* Product name */}
      <p className="text-[11px] text-slate-600 font-medium leading-tight">{score.name}</p>
    </div>
  );
}

// ── Main component ─────────────────────────────────────────────────────────────
export default function MLScores({ scores }: Props) {
  if (!scores || scores.length === 0) return null;

  return (
    <div
      className="grid gap-3"
      style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(148px, 1fr))' }}
    >
      {scores.map((s, i) => (
        <AnimatedScoreCard key={s.key} score={s} delay={i * 60} />
      ))}
    </div>
  );
}
