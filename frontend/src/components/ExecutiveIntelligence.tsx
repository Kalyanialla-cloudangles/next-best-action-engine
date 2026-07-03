import { Shield, Lightbulb, TrendingUp, Wallet, ShoppingBag, Package, MapPin, Activity } from 'lucide-react';
import type { Agent1Output } from '../types/agent';
import type { CustomerIntelligence, CustomerInfo } from '../types/workspace';

interface Props {
  agent1: Agent1Output;
  intelligence?: CustomerIntelligence;
  customer?: CustomerInfo;
}

export default function ExecutiveIntelligence({ agent1, intelligence, customer }: Props) {
  const normaliseConf = (c: number) => c > 1 ? c / 100 : c;

  const strengthLabel = (confidence: number) => {
    const c = normaliseConf(confidence);
    if (c >= 0.7) return { label: 'Strong',   color: 'text-emerald-700 bg-emerald-50 border-emerald-200' };
    if (c >= 0.4) return { label: 'Medium',   color: 'text-amber-700 bg-amber-50 border-amber-200' };
    return              { label: 'Moderate', color: 'text-slate-600 bg-slate-50 border-slate-200' };
  };

  const rcLabel = (rc: { title?: string; code?: string; description?: string }) =>
    rc.title || rc.code || '';

  const reasonCodes = agent1.reason_codes    ?? [];

  // ── 5 fixed stat cards from real workspace data ──────────────────────────
  const statCards = [
    {
      Icon:  ShoppingBag,
      bg:    '#EFF6FF',
      color: '#2563EB',
      label: 'Monthly Spend',
      value: intelligence?.avg_monthly_spend || '—',
    },
    {
      Icon:  Wallet,
      bg:    '#F0FDF4',
      color: '#16A34A',
      label: 'Monthly Savings',
      value: intelligence?.avg_monthly_savings || '—',
    },
    {
      Icon:  Activity,
      bg:    '#F5F3FF',
      color: '#7C3AED',
      label: 'Digital Engagement',
      value: (() => {
        const s = intelligence?.digital_engagement_score;
        if (s == null) return '—';
        return s >= 61 ? 'High' : s >= 31 ? 'Moderate' : 'Low';
      })(),
    },
    {
      Icon:  Package,
      bg:    '#FFF7ED',
      color: '#EA580C',
      label: 'Products Held',
      value: customer?.product_count != null ? String(customer.product_count) : '—',
    },
    {
      Icon:  MapPin,
      bg:    '#FFF1F2',
      color: '#E11D48',
      label: 'City',
      value: customer?.city || '—',
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2">
        <Shield size={18} className="text-nba-500" />
        <h2 className="text-sm font-semibold text-[#1a1d23]">Executive Intelligence</h2>
      </div>

      {/* Executive Summary */}
      <div className="card p-6">
        <h3 className="text-xs font-semibold text-surface-muted uppercase tracking-wider mb-3">Executive Summary</h3>
        <p className="text-[15px] text-[#1a1d23] leading-relaxed">{agent1.executive_summary}</p>
      </div>

      {/* Why This Recommendation */}
      <div>
        <h3 className="text-xs font-semibold text-surface-muted uppercase tracking-wider mb-3">Why This Recommendation</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {reasonCodes.length > 0 ? (
            reasonCodes.map((rc, i) => {
              const s = strengthLabel(rc.confidence);
              return (
                <div key={i} className="flex items-start gap-3 p-4 rounded-xl bg-white border border-surface-border shadow-sm">
                  <div className="w-8 h-8 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="20 6 9 17 4 12" />
                    </svg>
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-semibold text-[#1a1d23]">{rcLabel(rc)}</p>
                    {rc.description && rc.description !== rcLabel(rc) && (
                      <p className="text-xs text-slate-500 mt-0.5 leading-relaxed">{rc.description}</p>
                    )}
                    <span className={`inline-flex items-center mt-1.5 px-2 py-0.5 rounded-md text-[11px] font-semibold border ${s.color}`}>
                      {s.label}
                    </span>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="col-span-full text-sm text-surface-muted p-4 bg-white rounded-xl border border-surface-border">
              No reason codes available.
            </div>
          )}
        </div>
      </div>

      {/* Customer Insights — 5 fixed stat cards */}
      <div>
        <h3 className="text-xs font-semibold text-surface-muted uppercase tracking-wider mb-3">Customer Insights</h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {statCards.map(({ Icon, bg, color, label, value }, i) => (
            <div key={i} className="flex flex-col gap-3 p-4 rounded-xl bg-white border border-surface-border shadow-sm">
              <div style={{ width: 36, height: 36, borderRadius: 10, backgroundColor: bg, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                <Icon size={18} color={color} />
              </div>
              <div>
                <p className="text-[10px] font-semibold text-surface-muted uppercase tracking-wider mb-1">{label}</p>
                <p className="text-sm font-bold text-[#1a1d23]">{value}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
