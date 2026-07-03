/**
 * CustomerProfile.tsx — LIGHT THEME
 * All data fields, props, and logic are unchanged.
 * Visual: light theme, unified profile header strip, icon+label+value layout,
 * subtle dividers, Last Updated timestamp, animated numeric values retained.
 */
import { User, Briefcase, MapPin, CreditCard, PiggyBank, TrendingUp, BarChart3, Clock } from 'lucide-react';
import { useAnimatedCounter } from '../hooks/useAnimatedCounter';
import type { CustomerInfo, CustomerIntelligence } from '../types/workspace';

interface Props {
  age: number | null;
  gender?: string | null;
  customerIntelligence: CustomerIntelligence;
  customer?: CustomerInfo;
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

function formatCurrency(original: string, animated: number): string {
  if (/Rs\.|₹/.test(original)) {
    const prefix = original.startsWith('₹') ? '₹' : 'Rs.';
    return `${prefix}${Math.round(animated).toLocaleString('en-IN')}`;
  }
  return String(Math.round(animated));
}

function AnimatedAge({ age }: { age: number }) {
  const v = useAnimatedCounter(age, 700);
  return <>{Math.round(v)} yrs</>;
}

function AnimatedCurrency({ original }: { original: string }) {
  const target = parseNumeric(original);
  const v      = useAnimatedCounter(target, 800);
  return <>{formatCurrency(original, v)}</>;
}

function AnimatedCreditScore({ score }: { score: number }) {
  const v = useAnimatedCounter(score, 800);
  return <>{Math.round(v)}</>;
}

// ── Individual profile field row ───────────────────────────────────────────────
function ProfileField({
  icon: Icon, label, value, numericType, numericRaw, divider,
}: {
  icon: typeof User;
  label: string;
  value: string | null;
  numericType?: 'age' | 'currency' | 'creditScore';
  numericRaw?: string | number;
  divider?: boolean;
}) {
  const rendered =
    numericType === 'age' && typeof numericRaw === 'number' ? <AnimatedAge age={numericRaw} />
    : numericType === 'currency' && typeof numericRaw === 'string' ? <AnimatedCurrency original={numericRaw} />
    : numericType === 'creditScore' && typeof numericRaw === 'number' ? <AnimatedCreditScore score={numericRaw} />
    : value;

  return (
    <div className={`flex items-center gap-3 py-2.5 px-1 ${divider ? 'border-b border-slate-200' : ''}`}>
      <div className="w-7 h-7 rounded-lg bg-slate-100 flex items-center justify-center shrink-0">
        <Icon size={13} className="text-blue-500" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-[10px] text-slate-400 font-medium uppercase tracking-wider">{label}</p>
        <p className="text-sm font-semibold text-slate-800 mt-0.5 truncate">{rendered ?? '—'}</p>
      </div>
    </div>
  );
}

// ── Main component ─────────────────────────────────────────────────────────────
export default function CustomerProfile({ age, gender, customerIntelligence, customer }: Props) {
  const fields = [
    { icon: User,      label: 'Age',         value: age ? `${age} years` : 'N/A',     numericType: age ? 'age' as const : undefined,         numericRaw: age ?? undefined },
    { icon: User,      label: 'Gender',      value: customer?.gender ?? gender ?? '—'  },
    { icon: Briefcase, label: 'Occupation',  value: customer?.occupation ?? '—'        },
    { icon: MapPin,    label: 'City',        value: customer?.city ?? '—'              },
    { icon: TrendingUp, label: 'Income',     value: customerIntelligence.avg_monthly_income, numericType: 'currency' as const, numericRaw: customerIntelligence.avg_monthly_income },
    { icon: BarChart3, label: 'Income Band', value: customer?.income_band ?? '—'       },
    { icon: CreditCard, label: 'Credit Score', value: String(customerIntelligence.credit_score), numericType: 'creditScore' as const, numericRaw: customerIntelligence.credit_score },
    { icon: PiggyBank, label: 'Savings',     value: customerIntelligence.savings_balance, numericType: 'currency' as const, numericRaw: customerIntelligence.savings_balance },
  ];

  return (
    <div
      className="rounded-xl border border-slate-200 bg-white px-5 py-4 animate-fade-slide-up"
      style={{ animationDelay: '0ms' }}
    >
      {/* Header row */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">Customer Profile</h3>
        {/* Last Updated — visual display field */}
        <div className="flex items-center gap-1.5 text-[10px] text-slate-400">
          <Clock size={10} />
          <span>Last updated: {new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })}</span>
        </div>
      </div>

      {/* VISUAL ONLY — full-width 6-col auto-fill grid, all fields in one row */}
      <div className="grid gap-x-4 gap-y-0" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))' }}>
        {fields.map((f) => (
          <ProfileField
            key={f.label}
            icon={f.icon}
            label={f.label}
            value={f.value ?? null}
            numericType={f.numericType}
            numericRaw={f.numericRaw}
            divider={false}
          />
        ))}
      </div>
    </div>
  );
}
