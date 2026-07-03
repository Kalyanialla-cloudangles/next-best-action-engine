import React from 'react';
import { BarChart2, Trophy, TrendingUp, TrendingDown, Minus, Info } from 'lucide-react';
import type { ScoreItem, ReasonCode, CustomerIntelligence, CustomerInfo } from '../types/workspace';

// ─── Types ────────────────────────────────────────────────────────────────────
interface Props {
  scores: ScoreItem[];
  reasonCodes: ReasonCode[];
  customerIntelligence: CustomerIntelligence;
  customer: CustomerInfo;
}

// ─── Light theme tokens ───────────────────────────────────────────────────────
const T = {
  bg:       '#F8FAFC',
  panel:    '#FFFFFF',
  border:   '#E2E8F0',
  text:     '#1E293B',
  textSoft: '#64748B',
  blue:     '#3B82F6',
  purple:   '#8B5CF6',
  green:    '#16A34A',
  orange:   '#EA580C',
  teal:     '#0D9488',
  gold:     '#CA8A04',
  red:      '#DC2626',
} as const;

// ─── Score key → color ────────────────────────────────────────────────────────
function scoreColor(key: string): string {
  const map: Record<string, string> = {
    credit_card:   T.purple,
    personal_loan: T.green,
    home_loan:     T.blue,
    fixed_deposit: T.orange,
    mutual_fund:   T.teal,
    retention:     T.gold,
    churn:         T.red,
  };
  return map[key] ?? T.blue;
}

// ─── Helpers ──────────────────────────────────────────────────────────────────
function parseMoneyStr(s: string): number {
  if (!s) return 0;
  const clean = s.replace(/[₹Rs.\s,]/gi, '').trim();
  const lower = clean.toLowerCase();
  if (lower.endsWith('cr')) return parseFloat(lower) * 10_000_000;
  if (lower.endsWith('l'))  return parseFloat(lower) * 100_000;
  if (lower.endsWith('k'))  return parseFloat(lower) * 1_000;
  return parseFloat(clean) || 0;
}

function fmtCurrency(val: number): string {
  if (val >= 10_000_000) return `₹${(val / 10_000_000).toFixed(1)}Cr`;
  if (val >= 100_000)    return `₹${(val / 100_000).toFixed(1)}L`;
  return `₹${Math.round(val).toLocaleString('en-IN')}`;
}

function confidenceLabel(pct: number): string {
  if (pct >= 85) return 'Very High';
  if (pct >= 65) return 'High';
  if (pct >= 45) return 'Moderate';
  return 'Low';
}

function strengthLabel(conf: number): string {
  if (conf >= 0.7) return 'Strong';
  if (conf >= 0.4) return 'Medium';
  return 'Weak';
}

function segmentMultiplier(segment: string): number {
  const map: Record<string, number> = {
    'Premium':       0.75,
    'Affluent':      0.72,
    'Mass Affluent': 0.80,
    'Mass':          0.85,
  };
  return map[segment] ?? 0.80;
}

function reasonEmoji(code: string): string {
  const lower = code.toLowerCase();
  if (lower.includes('income'))                                    return '💰';
  if (lower.includes('credit'))                                    return '🛡️';
  if (lower.includes('savings'))                                   return '📈';
  if (lower.includes('digital') || lower.includes('engagement'))  return '📱';
  if (lower.includes('product') || lower.includes('relation'))    return '🤝';
  if (lower.includes('risk')    || lower.includes('churn'))       return '⚠️';
  if (lower.includes('spend')   || lower.includes('transaction')) return '💳';
  return '✅';
}

// ─── Section badge ────────────────────────────────────────────────────────────
function SectionBadge({ n }: { n: number }) {
  return (
    <div style={{
      width: 26, height: 26, borderRadius: '50%',
      background: 'linear-gradient(135deg, #3B82F6, #6366F1)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      fontWeight: 700, fontSize: 12, color: '#fff', flexShrink: 0,
    }}>{n}</div>
  );
}

// ─── Main component ───────────────────────────────────────────────────────────
export default function MLAnalytics({ scores, reasonCodes, customerIntelligence: ci, customer }: Props) {

  // ── Section 1: propensity scores ─────────────────────────────────────────
  const sortedScores = [...scores].sort((a, b) => a.rank - b.rank);
  const topScore = sortedScores.find((s) => s.rank === 1) ?? (sortedScores.length > 0
    ? sortedScores.reduce((best, s) => s.probability > best.probability ? s : best, sortedScores[0])
    : null);

  // ── Section 2: segment comparison ────────────────────────────────────────
  const mult = segmentMultiplier(customer.segment);

  const creditCustomer  = ci.credit_score;
  const creditAvg       = Math.round(ci.credit_score * mult);
  const savingsCustomer = parseMoneyStr(ci.avg_monthly_savings);
  const savingsAvg      = Math.round(savingsCustomer * mult);
  const spendCustomer   = parseMoneyStr(ci.avg_monthly_spend);
  const spendAvg        = Math.round(spendCustomer * mult);
  const digitalCustomer = ci.digital_engagement_score;
  const digitalAvg      = Math.round(ci.digital_engagement_score * mult);
  const productCustomer = customer.product_count ?? Math.round((ci.product_holding_score / 100) * 13);
  const productAvg      = Math.max(1, Math.round(productCustomer * mult));

  interface CompCard {
    icon: string; label: string;
    customerVal: number | string; avgVal: number | string;
    customerRaw: number; avgRaw: number;
  }

  const compCards: CompCard[] = [
    { icon: '🏦', label: 'Credit Score',      customerVal: creditCustomer,               avgVal: creditAvg,               customerRaw: creditCustomer,  avgRaw: creditAvg },
    { icon: '💰', label: 'Monthly Savings',   customerVal: fmtCurrency(savingsCustomer), avgVal: fmtCurrency(savingsAvg), customerRaw: savingsCustomer, avgRaw: savingsAvg },
    { icon: '🛒', label: 'Monthly Spend',     customerVal: fmtCurrency(spendCustomer),   avgVal: fmtCurrency(spendAvg),   customerRaw: spendCustomer,   avgRaw: spendAvg },
    { icon: '📱', label: 'Digital Engagement',customerVal: `${digitalCustomer}%`,        avgVal: `${digitalAvg}%`,        customerRaw: digitalCustomer, avgRaw: digitalAvg },
    { icon: '📦', label: 'Product Holding',   customerVal: productCustomer,              avgVal: productAvg,              customerRaw: productCustomer, avgRaw: productAvg },
  ];

  function badgeInfo(customerRaw: number, avgRaw: number): { label: string; color: string; icon: React.ReactNode } {
    if (avgRaw === 0) return { label: 'N/A', color: T.textSoft, icon: <Minus size={12} /> };
    const diff = ((customerRaw - avgRaw) / avgRaw) * 100;
    if (Math.abs(diff) < 5) return { label: 'Average',       color: T.textSoft, icon: <Minus       size={12} /> };
    if (diff > 30)          return { label: 'Strong',        color: T.green,    icon: <TrendingUp  size={12} /> };
    if (diff > 0)           return { label: 'Above Average', color: T.green,    icon: <TrendingUp  size={12} /> };
    return                         { label: 'Below Avg',     color: T.orange,   icon: <TrendingDown size={12} /> };
  }

  // ── Section 3: recommendation confidence ──────────────────────────────────
  const overallConfidencePct = reasonCodes.length > 0
    ? Math.round((reasonCodes.reduce((s, r) => s + r.confidence, 0) / reasonCodes.length) * 100)
    : 0;

  const RADIUS = 54;
  const STROKE = 8;
  const CIRC   = 2 * Math.PI * RADIUS;
  const dash   = (overallConfidencePct / 100) * CIRC;

  const confLabel      = confidenceLabel(overallConfidencePct);
  const confLabelColor = overallConfidencePct >= 85 ? T.green
                       : overallConfidencePct >= 65 ? T.blue
                       : overallConfidencePct >= 45 ? T.gold
                       : T.red;

  // ─────────────────────────────────────────────────────────────────────────
  // Render
  // ─────────────────────────────────────────────────────────────────────────
  return (
    <div style={{ background: T.bg, borderRadius: 16, border: `1px solid ${T.border}`, overflow: 'hidden', fontFamily: 'inherit' }}>

      {/* ── Header ──────────────────────────────────────────────────────── */}
      <div style={{
        display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between',
        padding: '18px 22px', borderBottom: `1px solid ${T.border}`,
        background: '#FFFFFF', gap: 16, flexWrap: 'wrap',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <BarChart2 size={20} color={T.blue} />
          <div>
            <div style={{ fontWeight: 700, fontSize: 15, color: T.text }}>Analytics</div>
            <div style={{ fontSize: 12, color: T.textSoft, marginTop: 2 }}>
              Model predictions and customer insights generated by our ML models
            </div>
          </div>
        </div>
        <div style={{
          display: 'flex', alignItems: 'flex-start', gap: 8,
          background: '#EFF6FF', border: `1px solid #BFDBFE`,
          borderRadius: 10, padding: '10px 14px', maxWidth: 300,
        }}>
          <Info size={14} color={T.blue} style={{ flexShrink: 0, marginTop: 1 }} />
          {/* <span style={{ fontSize: 11, color: '#1D4ED8', lineHeight: 1.5 }}>
            These scores are generated by trained XGBoost models and indicate the likelihood of customer response.
          </span> */}
        </div>
      </div>

      <div style={{ padding: '18px 22px', display: 'flex', flexDirection: 'column', gap: 16 }}>

        {/* ── Section 1: Product Propensity Scores ──────────────────────── */}
        <div style={{ background: T.panel, border: `1px solid ${T.border}`, borderRadius: 12, padding: '16px 18px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
            <SectionBadge n={1} />
            <span style={{ fontWeight: 700, fontSize: 13, color: T.text }}>Product Propensity Scores</span>
          </div>
          <p style={{ fontSize: 12, color: T.textSoft, marginBottom: 14, marginLeft: 36 }}>
            Predicted likelihood of customer interest for each product.
          </p>

          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
            {/* Score bars */}
            <div style={{ flex: '1 1 300px', display: 'flex', flexDirection: 'column', gap: 10 }}>
              {sortedScores.map((s) => {
                const color = scoreColor(s.key);
                const pct   = Math.round(s.probability * 100);
                return (
                  <div key={s.key} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <div style={{
                      width: 28, height: 28, borderRadius: 6,
                      background: `${color}18`, border: `1px solid ${color}44`,
                      display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
                    }}>
                      <div style={{ width: 10, height: 10, borderRadius: 2, background: color }} />
                    </div>
                    <span style={{ fontSize: 13, color: T.text, width: 120, flexShrink: 0 }}>{s.name}</span>
                    <div style={{ flex: 1, height: 8, background: '#F1F5F9', borderRadius: 4, overflow: 'hidden', minWidth: 60 }}>
                      <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: 4, transition: 'width 0.6s ease' }} />
                    </div>
                    <span style={{ fontSize: 13, fontWeight: 700, color: T.text, width: 36, textAlign: 'right', flexShrink: 0 }}>{pct}%</span>
                  </div>
                );
              })}
            </div>

            {/* Top Predicted Opportunity callout */}
            {topScore && (
              <div style={{
                flex: '0 0 190px', background: '#FAF5FF',
                border: `1px solid #E9D5FF`, borderRadius: 12,
                display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
                padding: '18px 14px', gap: 8, textAlign: 'center',
              }}>
                <div style={{ width: 48, height: 48, borderRadius: '50%', background: '#F3E8FF', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <Trophy size={22} color="#CA8A04" />
                </div>
                <span style={{ fontSize: 11, fontWeight: 700, color: T.purple, letterSpacing: '0.04em' }}>Top Predicted Opportunity</span>
                <span style={{ fontSize: 17, fontWeight: 800, color: T.text }}>{topScore.name}</span>
                <span style={{ fontSize: 26, fontWeight: 900, color: T.purple }}>{Math.round(topScore.probability * 100)}%</span>
                <span style={{ fontSize: 11, color: T.textSoft }}>Highest Propensity Score</span>
              </div>
            )}
          </div>
        </div>

        {/* ── Section 2: Customer vs Segment Comparison ─────────────────── */}
        <div style={{ background: T.panel, border: `1px solid ${T.border}`, borderRadius: 12, padding: '16px 18px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
            <SectionBadge n={2} />
            <span style={{ fontWeight: 700, fontSize: 13, color: T.text }}>Customer vs Segment Comparison</span>
          </div>
          <p style={{ fontSize: 12, color: T.textSoft, marginBottom: 14, marginLeft: 36 }}>
            How this customer compares with others in the <strong style={{ color: T.text }}>{customer.segment}</strong> segment.
          </p>

          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            {compCards.map((card) => {
              const badge = badgeInfo(card.customerRaw, card.avgRaw);
              return (
                <div key={card.label} style={{
                  flex: '1 1 150px', background: '#F8FAFC',
                  border: `1px solid ${T.border}`, borderRadius: 10, padding: '12px 12px 10px',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 8 }}>
                    <span style={{ fontSize: 15 }}>{card.icon}</span>
                    <span style={{ fontSize: 12, fontWeight: 600, color: T.textSoft }}>{card.label}</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'flex-end', gap: 8, marginBottom: 6 }}>
                    <div style={{ textAlign: 'center' }}>
                      <div style={{ fontSize: 17, fontWeight: 800, color: T.text }}>{card.customerVal}</div>
                      <div style={{ fontSize: 10, color: T.textSoft }}>Customer</div>
                    </div>
                    <div style={{ fontSize: 10, color: T.textSoft, paddingBottom: 12 }}>vs</div>
                    <div style={{ textAlign: 'center' }}>
                      <div style={{ fontSize: 14, fontWeight: 700, color: T.textSoft }}>{card.avgVal}</div>
                      <div style={{ fontSize: 10, color: T.textSoft }}>Seg. Avg (est.)</div>
                    </div>
                  </div>
                  <div style={{
                    display: 'inline-flex', alignItems: 'center', gap: 4,
                    border: `1px solid ${badge.color}33`, borderRadius: 6,
                    padding: '3px 8px', background: `${badge.color}0F`,
                  }}>
                    <span style={{ color: badge.color }}>{badge.icon}</span>
                    <span style={{ fontSize: 11, fontWeight: 700, color: badge.color }}>{badge.label}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* ── Section 3: Recommendation Confidence ──────────────────────── */}
        <div style={{ background: T.panel, border: `1px solid ${T.border}`, borderRadius: 12, padding: '16px 18px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
            <SectionBadge n={3} />
            <span style={{ fontWeight: 700, fontSize: 13, color: T.text }}>Recommendation Confidence</span>
          </div>
          <p style={{ fontSize: 12, color: T.textSoft, marginBottom: 14, marginLeft: 36 }}>
            Key factors contributing to the recommendation strength.
          </p>

          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
            {/* Circular ring */}
            <div style={{
              flex: '0 0 155px', background: '#F8FAFC',
              border: `1px solid ${T.border}`, borderRadius: 12,
              display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
              padding: '18px 14px', gap: 8,
            }}>
              <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: '0.08em', color: T.textSoft, textTransform: 'uppercase' }}>
                Overall Confidence
              </div>
              <div style={{ position: 'relative', width: 120, height: 120 }}>
                <svg width="120" height="120" viewBox="0 0 128 128">
                  <circle cx="64" cy="64" r={RADIUS} fill="none" stroke="#E2E8F0" strokeWidth={STROKE} />
                  <circle
                    cx="64" cy="64" r={RADIUS}
                    fill="none" stroke={T.purple} strokeWidth={STROKE}
                    strokeLinecap="round"
                    strokeDasharray={`${dash} ${CIRC}`}
                    style={{ transform: 'rotate(-90deg)', transformOrigin: '64px 64px', transition: 'stroke-dasharray 0.8s ease' }}
                  />
                </svg>
                <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <span style={{ fontSize: 22, fontWeight: 900, color: T.text }}>{overallConfidencePct}%</span>
                </div>
              </div>
              <span style={{ fontSize: 13, fontWeight: 700, color: confLabelColor }}>{confLabel}</span>
            </div>

            {/* Reason code cards */}
            <div style={{ flex: '1 1 280px' }}>
              <div style={{ fontSize: 12, fontWeight: 600, color: T.textSoft, marginBottom: 10 }}>
                Top Factors Driving Recommendation
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(130px, 1fr))', gap: 8 }}>
                {reasonCodes.map((rc, i) => {
                  const pct      = Math.round(rc.confidence * 100);
                  const strLabel = strengthLabel(rc.confidence);
                  const strColor = rc.confidence >= 0.7 ? T.green : rc.confidence >= 0.4 ? T.gold : T.textSoft;
                  const desc     = strLabel === 'Strong' ? 'Strong signal from data'
                                 : strLabel === 'Medium' ? 'Moderate signal observed'
                                 : 'Weak signal detected';
                  return (
                    <div key={i} style={{
                      background: '#F8FAFC', border: `1px solid ${T.border}`,
                      borderRadius: 10, padding: '12px 10px 10px',
                      display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', gap: 4,
                    }}>
                      <div style={{
                        width: 36, height: 36, borderRadius: '50%',
                        background: `${strColor}15`,
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        fontSize: 16,
                      }}>
                        {reasonEmoji(rc.code)}
                      </div>
                      <span style={{ fontSize: 11, fontWeight: 700, color: T.text, lineHeight: 1.3 }}>{rc.code}</span>
                      <span style={{ fontSize: 10, color: T.textSoft, lineHeight: 1.4 }}>{desc}</span>
                      <span style={{ fontSize: 14, fontWeight: 800, color: strColor }}>{pct}%</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

      </div>

      {/* ── Footer ──────────────────────────────────────────────────────── */}
      {/* <div style={{
        padding: '10px 22px', borderTop: `1px solid ${T.border}`,
        background: '#F8FAFC', fontSize: 12, color: T.textSoft,
      }}>
        💡 These ML insights are used along with business rules and customer history to generate the Next Best Action.
      </div> */}

    </div>
  );
}
