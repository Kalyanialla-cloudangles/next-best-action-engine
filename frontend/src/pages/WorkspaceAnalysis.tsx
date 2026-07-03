import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import {
  RefreshCw, AlertCircle, Loader2, CheckCircle, ChevronRight,
  ShieldCheck, Package, Clock as ClockIcon, TrendingUp,
} from 'lucide-react';
import { toast } from 'react-toastify';
import { useWorkspace } from '../hooks/useWorkspace';
import { createAction, fetchCustomerOutcomes } from '../services/nbaApi';
import { runAgentAnalysis } from '../services/langflowService';
import type { AgentResponse } from '../types/agent';
import type { OutcomeEntry } from '../types/workspace';
import ExecutiveIntelligence from '../components/ExecutiveIntelligence';
import RecommendedAction from '../components/RecommendedAction';
import RMConversationGuide from '../components/RMConversationGuide';


// ─────────────────────────────────────────────────────────────────────────────
// Progress steps (same as RMWorkspace)
// ─────────────────────────────────────────────────────────────────────────────
const PROGRESS_STEPS = [
  { id: 'profile',      label: 'Analyzing Customer Profile...' },
  { id: 'intelligence', label: 'Generating Customer Intelligence...' },
  { id: 'strategy',     label: 'Building Recommendation Strategy...' },
  { id: 'guide',        label: 'Preparing RM Conversation Guide...' },
  { id: 'finalize',     label: 'Finalizing Analysis...' },
];

// ─────────────────────────────────────────────────────────────────────────────
// Helpers (mirrors RMWorkspace — kept local)
// ─────────────────────────────────────────────────────────────────────────────
function avatarBg(name: string): string {
  const palette = ['#2F4BF6', '#7A5AF8', '#12B76A', '#F79009', '#F04438', '#0BA5EC', '#DD2590'];
  let h = 0;
  for (let i = 0; i < name.length; i++) h = name.charCodeAt(i) + ((h << 5) - h);
  return palette[Math.abs(h) % palette.length];
}

function Initials({ name, size = 48 }: { name: string; size?: number }) {
  const initials = name.split(' ').map((n) => n[0]).join('').toUpperCase().slice(0, 2);
  return (
    <div
      className="rounded-full flex items-center justify-center text-white font-bold shrink-0"
      style={{ width: size, height: size, backgroundColor: avatarBg(name), fontSize: size * 0.35 }}
    >
      {initials}
    </div>
  );
}

function tenureLabel(since: number): string {
  const years = new Date().getFullYear() - since;
  return years <= 0 ? 'New customer' : `${years} yr${years !== 1 ? 's' : ''}`;
}

const outcomeStatusStyles: Record<string, { dot: string; text: string }> = {
  PENDING:     { dot: 'bg-warning',   text: 'text-warning' },
  CONTACTED:   { dot: 'bg-brand',     text: 'text-brand' },
  INTERESTED:  { dot: 'bg-violet',    text: 'text-violet' },
  REJECTED:    { dot: 'bg-danger',    text: 'text-danger' },
  NO_RESPONSE: { dot: 'bg-ink-faint', text: 'text-ink-faint' },
  CONVERTED:   { dot: 'bg-success',   text: 'text-success' },
};

// ─────────────────────────────────────────────────────────────────────────────
// VISUAL ONLY — inline AI pipeline component (no logic change)
// ─────────────────────────────────────────────────────────────────────────────

const PIPELINE_META: Record<string, { subtitle: string; tickers: string[]; doneLine: string }> = {
  profile: {
    subtitle: 'Customer profile & demographics',
    tickers: ['› Loading customer record…', '› Matching city: resolving…', '› Age & occupation verified', '› Segment classification: done'],
    doneLine: 'Age, income, city matched to segment',
  },
  intelligence: {
    subtitle: 'Financial behaviour & scores',
    tickers: ['› Computing avg monthly income…', '› Analysing spend patterns…', '› Savings ratio calculated', '› Digital engagement scored'],
    doneLine: 'Income, spend, saving patterns computed',
  },
  strategy: {
    subtitle: 'Product propensity scoring',
    tickers: ['› Running Home Loan model…', '› Scoring Mutual Fund propensity…', '› Credit Card eligibility checked', '› Ranking by opportunity value'],
    doneLine: 'Top 3 products ranked by propensity score',
  },
  guide: {
    subtitle: 'RM conversation scripts',
    tickers: ['› Generating opening script…', '› Building objection handlers…', '› Mapping talking points…', '› Pitch scripts assembled'],
    doneLine: 'Objection handlers and pitch scripts ready',
  },
  finalize: {
    subtitle: 'Compiling RM action brief',
    tickers: ['› Aggregating insights…', '› Formatting executive summary…', '› Priority actions ranked', '› Brief ready for review'],
    doneLine: 'Insights compiled into RM action brief',
  },
};

const STEPS_LIST = [
  { id: 'profile',      label: 'Analyzing Customer Profile' },
  { id: 'intelligence', label: 'Generating Customer Intelligence' },
  { id: 'strategy',     label: 'Building Recommendation Strategy' },
  { id: 'guide',        label: 'Preparing RM Conversation Guide' },
  { id: 'finalize',     label: 'Finalizing Analysis' },
];

// VISUAL ONLY — TickerLine: live terminal-style streaming text on active step
function TickerLine({ tickers }: { tickers: string[] }) {
  const [idx, setIdx] = React.useState(0);
  React.useEffect(() => {
    const t = setInterval(() => setIdx(p => (p + 1) % tickers.length), 900);
    return () => clearInterval(t);
  }, [tickers]);
  return (
    <span style={{
      color: '#3B82F6', fontSize: 11, fontFamily: '"JetBrains Mono", "Fira Mono", "Courier New", monospace',
      display: 'block', marginTop: 5, minHeight: 17,
      overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
      letterSpacing: '0.01em',
    }}>
      {tickers[idx]}
    </span>
  );
}

// VISUAL ONLY — per-step mini progress bar along bottom of active card
function StepMiniBar({ isDone, isActive, stepPct }: { isDone: boolean; isActive: boolean; stepPct: number }) {
  if (!isDone && !isActive) return null;
  const pct = isDone ? 100 : stepPct;
  return (
    <div style={{ height: 3, borderRadius: 2, background: isDone ? '#DCFCE7' : '#DBEAFE', overflow: 'hidden', marginTop: 10 }}>
      <div style={{
        height: '100%', borderRadius: 2,
        background: isDone ? '#16A34A' : 'linear-gradient(90deg, #2563EB, #60A5FA)',
        width: `${pct}%`, transition: 'width 0.4s ease',
      }} />
    </div>
  );
}

// VISUAL ONLY — full inline pipeline UI (all logic/state/data unchanged)
function AIPipelineView({ currentStep, customerId, totalSteps }: { currentStep: number; customerId: string; totalSteps: number }) {
  const [stepPct, setStepPct] = React.useState(0);
  const isAllDone = currentStep >= totalSteps;
  const overallPct = Math.round(Math.min((currentStep / totalSteps) * 100, 100));

  // Animate per-step mini bar for active step — logic unchanged
  React.useEffect(() => {
    setStepPct(0);
    if (isAllDone) return;
    const start = Date.now();
    const duration = 1100;
    const raf = () => {
      const elapsed = Date.now() - start;
      setStepPct(Math.min((elapsed / duration) * 100, 97));
      if (elapsed < duration) requestAnimationFrame(raf);
    };
    requestAnimationFrame(raf);
  }, [currentStep, isAllDone]);

  return (
    <div style={{ maxWidth: 680, margin: '0 auto' }}>
      <style>{`
        @keyframes pip-spin  { to { transform: rotate(360deg); } }
        @keyframes pip-pulse { 0%,100%{opacity:1} 50%{opacity:0.55} }
        @keyframes pip-fadein { from{opacity:0;transform:translateY(4px)} to{opacity:1;transform:translateY(0)} }
      `}</style>

      {/* Step cards */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {STEPS_LIST.map((step, i) => {
          const isDone    = i < currentStep;
          const isActive  = i === currentStep && !isAllDone;
          const isPending = !isDone && !isActive;
          const meta      = PIPELINE_META[step.id];

          // VISUAL ONLY — card surface tokens
          const cardBg     = isActive  ? '#EFF6FF' : '#FFFFFF';
          const cardBorder = isDone    ? '1.5px solid #BBF7D0'
                           : isActive  ? '1.5px solid #93C5FD'
                           :             '1px solid #E5E7EB';
          const cardShadow = isActive  ? '0 2px 12px rgba(37,99,235,0.10), 0 1px 3px rgba(0,0,0,0.06)'
                           : isDone    ? '0 1px 3px rgba(0,0,0,0.04)'
                           :             'none';
          const leftBar    = isDone    ? '3px solid #16A34A'
                           : isActive  ? '3px solid #2563EB'
                           :             '3px solid #E5E7EB';

          // Icon circle
          const iconBg     = isDone    ? '#F0FDF4' : isActive ? '#DBEAFE' : '#F9FAFB';
          const iconBorder = isDone    ? '1.5px solid #86EFAC' : isActive ? '1.5px solid #93C5FD' : '1.5px solid #D1D5DB';

          // Text colors
          const nameColor  = isDone    ? '#15803D' : isActive ? '#1D4ED8' : '#9CA3AF';
          const subColor   = isDone    ? '#4B7A5A' : isActive ? '#3B82F6' : '#D1D5DB';

          return (
            <div
              key={step.id}
              style={{
                borderRadius: 12,
                border: cardBorder,
                borderLeft: leftBar,
                background: cardBg,
                padding: '14px 16px 14px 14px',
                boxShadow: cardShadow,
                transition: 'box-shadow 0.25s ease, background 0.25s ease',
                animation: isActive ? 'pip-fadein 0.3s ease' : 'none',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12 }}>

                {/* Status icon circle */}
                <div style={{
                  width: 34, height: 34, borderRadius: '50%', flexShrink: 0,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  background: iconBg, border: iconBorder,
                }}>
                  {isDone ? (
                    <CheckCircle size={16} style={{ color: '#16A34A' }} />
                  ) : isActive ? (
                    <div style={{
                      width: 16, height: 16, borderRadius: '50%',
                      border: '2.5px solid #BFDBFE', borderTopColor: '#2563EB',
                      animation: 'pip-spin 0.8s linear infinite',
                    }} />
                  ) : (
                    <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#D1D5DB' }} />
                  )}
                </div>

                {/* Main content */}
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                    <div style={{ minWidth: 0 }}>
                      <p style={{ margin: 0, fontSize: 13, fontWeight: 600, color: nameColor, lineHeight: 1.3 }}>
                        {step.label}
                      </p>
                      <p style={{ margin: '3px 0 0 0', fontSize: 11, color: subColor, lineHeight: 1.4 }}>
                        {isDone ? meta.doneLine : meta.subtitle}
                      </p>
                    </div>

                    {/* Status pill — VISUAL ONLY */}
                    {isDone && (
                      <span style={{
                        flexShrink: 0, fontSize: 10, fontWeight: 700, color: '#fff',
                        background: '#16A34A', borderRadius: 20, padding: '3px 10px',
                      }}>Done</span>
                    )}
                    {isActive && (
                      <span style={{
                        flexShrink: 0, fontSize: 10, fontWeight: 600, color: '#fff',
                        background: '#2563EB', borderRadius: 20, padding: '3px 10px',
                        animation: 'pip-pulse 1.4s ease-in-out infinite',
                      }}>Running</span>
                    )}
                    {isPending && (
                      <span style={{
                        flexShrink: 0, fontSize: 10, color: '#9CA3AF',
                        background: '#F3F4F6', borderRadius: 20, padding: '3px 10px',
                        border: '1px solid #E5E7EB',
                      }}>Queued</span>
                    )}
                  </div>

                  {/* Live terminal ticker — active step only, logic unchanged */}
                  {isActive && <TickerLine tickers={meta.tickers} />}

                  {/* Per-step mini bar — logic unchanged */}
                  <StepMiniBar isDone={isDone} isActive={isActive} stepPct={stepPct} />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Overall progress card — VISUAL ONLY */}
      <div style={{
        marginTop: 14,
        background: '#FFFFFF',
        border: '1px solid #E5E7EB',
        borderRadius: 12,
        padding: '14px 18px',
        boxShadow: '0 1px 4px rgba(0,0,0,0.06)',
        display: 'flex',
        alignItems: 'center',
        gap: 16,
      }}>
        <span style={{ fontSize: 12, fontWeight: 600, color: '#374151', flexShrink: 0, minWidth: 110 }}>
          Overall progress
        </span>
        <div style={{ flex: 1, height: 8, borderRadius: 4, background: '#F3F4F6', overflow: 'hidden' }}>
          <div style={{
            height: '100%', borderRadius: 4,
            background: isAllDone ? '#16A34A' : 'linear-gradient(90deg, #2563EB 0%, #60A5FA 100%)',
            width: `${overallPct}%`,
            transition: 'width 0.6s ease',
          }} />
        </div>
        <span style={{ fontSize: 12, fontWeight: 700, color: isAllDone ? '#15803D' : '#1D4ED8', flexShrink: 0 }}>
          {overallPct}% · {currentStep}/{totalSteps} steps
        </span>
      </div>

      {/* Caption — VISUAL ONLY */}
      <p style={{ marginTop: 10, fontSize: 11, color: '#9CA3AF', textAlign: 'center' }}>
        AI Analysis · {customerId}
      </p>
    </div>
  );
}



// ─────────────────────────────────────────────────────────────────────────────
// Page component
// ─────────────────────────────────────────────────────────────────────────────
export default function WorkspaceAnalysis() {
  const { customerId } = useParams<{ customerId: string }>();
  const navigate = useNavigate();
  const { data, loading: workspaceLoading, error: workspaceError } = useWorkspace(customerId ?? null);

  // ── Active analysis tab ───────────────────────────────────────────────────
  type AnalysisTab = 'executive' | 'recommended' | 'copilot';
  const [activeTab, setActiveTab] = useState<AnalysisTab>('executive');

  // ── AI state ─────────────────────────────────────────────────────────────
  const [agentResponse, setAgentResponse] = useState<AgentResponse | null>(null);
  const [agentError,    setAgentError]    = useState<string | null>(null);
  const [isGenerating,  setIsGenerating]  = useState(false);
  const [currentStep,   setCurrentStep]   = useState(0);
  const [generatedAt,   setGeneratedAt]   = useState<string | null>(null);
  const [executionTime, setExecutionTime] = useState<number | null>(null);

  // ── Sidebar state ────────────────────────────────────────────────────────
  const [outcomes,        setOutcomes]        = useState<OutcomeEntry[]>([]);
  const [outcomesLoading, setOutcomesLoading] = useState(false);

  // ── Load outcomes ────────────────────────────────────────────────────────
  useEffect(() => {
    if (!customerId) return;
    setOutcomesLoading(true);
    fetchCustomerOutcomes(customerId)
      .then(setOutcomes)
      .catch(() => setOutcomes([]))
      .finally(() => setOutcomesLoading(false));
  }, [customerId]);

  // ── Timestamp helper ──────────────────────────────────────────────────────
  const stampGeneratedAt = () => {
    const now  = new Date();
    const dd   = String(now.getDate()).padStart(2, '0');
    const mm   = String(now.getMonth() + 1).padStart(2, '0');
    const yyyy = now.getFullYear();
    const hh   = String(now.getHours()).padStart(2, '0');
    const min  = String(now.getMinutes()).padStart(2, '0');
    setGeneratedAt(`${dd}/${mm}/${yyyy} ${hh}:${min}`);
  };

  // ── Core generation (same logic as RMWorkspace) ───────────────────────────
  const runAnalysis = useCallback(async (cid: string) => {
    setAgentError(null);
    setIsGenerating(true);
    setCurrentStep(0);
    const stepTimer = setInterval(() => {
      setCurrentStep((prev) => Math.min(prev + 1, PROGRESS_STEPS.length - 1));
    }, 12000);
    try {
      const { response, executionTime: execTime } = await runAgentAnalysis(cid);
      clearInterval(stepTimer);
      // Snap all steps to done, then immediately show data
      setCurrentStep(PROGRESS_STEPS.length);
      setAgentResponse(response);
      setExecutionTime(execTime);
      setIsGenerating(false);
      stampGeneratedAt();
    } catch (err) {
      clearInterval(stepTimer);
      setIsGenerating(false);
      setAgentError(err instanceof Error ? err.message : 'Agent analysis failed');
    }
  }, []);

  // Auto-trigger once workspace data is ready; never re-triggers automatically
  const hasStartedRef = React.useRef(false);
  useEffect(() => {
    if (customerId && data && !hasStartedRef.current) {
      hasStartedRef.current = true;
      runAnalysis(customerId);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [customerId, data]);

  const handleRegenerate = useCallback(() => {
    if (customerId) runAnalysis(customerId);
  }, [customerId, runAnalysis]);

  // ── Channel action handler — logs action and fires a toast with customer name ──
  const handleAction = async (type: string, label: string) => {
    if (!customerId) return;
    const customerName = data?.customer?.name ?? 'Customer';
    const toastMsg =
      type === 'CALL'  ? `Call logged for ${customerName}` :
      type === 'EMAIL' ? `Email sent to ${customerName}`   :
      `${label} logged for ${customerName}`;
    try {
      await createAction(customerId, type, `${label} initiated`);
      toast.success(toastMsg);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to log action');
    }
  };

  // ─────────────────────────────────────────────────────────────────────────
  // Workspace loading / error
  // ─────────────────────────────────────────────────────────────────────────
  if (workspaceLoading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-4">
          <Loader2 size={36} className="animate-spin text-brand mx-auto" />
          <p className="text-sm text-ink-soft font-medium">Loading customer workspace…</p>
        </div>
      </div>
    );
  }

  if (workspaceError || !data) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-4 max-w-md">
          <AlertCircle size={40} className="text-danger mx-auto" />
          <h2 className="text-lg font-bold text-ink">Failed to Load Workspace</h2>
          <p className="text-sm text-ink-soft">{workspaceError ?? 'No data found.'}</p>
          <button
            onClick={() => navigate(`/workspace/${customerId}`)}
            className="px-4 py-2 bg-card border border-line rounded-lg text-sm font-semibold text-ink hover:bg-surface transition-colors"
          >
            Back to Customer Profile
          </button>
        </div>
      </div>
    );
  }

  const { customer } = data;
  const tenure = tenureLabel(customer.customer_since);
  const outcomeCounts = outcomes.reduce<Record<string, number>>((acc, o) => {
    acc[o.outcome_status] = (acc[o.outcome_status] ?? 0) + 1;
    return acc;
  }, {});

  // ─────────────────────────────────────────────────────────────────────────
  // Render
  // ─────────────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-0">

      {/* ── Workspace Header ──────────────────────────────────────────────── */}
      <div className="bg-card border-b border-line px-6 py-5 space-y-4">

        {/* Breadcrumb: Customers > AI Analysis > {Name} */}
        <nav className="flex items-center gap-1.5 text-xs text-ink-faint flex-wrap">
          <Link to="/customers" className="hover:text-brand transition-colors font-medium">
            Customers
          </Link>
          <ChevronRight size={12} />
          <span className="text-ink-soft font-medium">AI Analysis</span>
          <ChevronRight size={12} />
          <span className="text-ink font-semibold truncate max-w-[180px]">{customer.name}</span>
        </nav>

        {/* Customer identity + stat strip */}
        <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-5">
          <div className="flex items-start gap-4">
            <Initials name={customer.name} size={52} />
            <div className="min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h1 className="text-xl font-bold text-ink">{customer.name}</h1>
                {customer.relationship_value && (
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-brand-light text-brand border border-brand/20">
                    {customer.relationship_value}
                  </span>
                )}
                {customer.segment && (
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-line text-ink-soft">
                    {customer.segment}
                  </span>
                )}
              </div>
              <p className="text-sm text-ink-soft mt-1">
                <span className="font-mono">{customer.id}</span>
                {customer.segment && <span className="mx-1.5 text-line">·</span>}
                {customer.segment}
                <span className="mx-1.5 text-line">·</span>
                <span>
                  Relationship Since: <strong className="text-ink">{customer.customer_since}</strong>{' '}
                  ({tenure})
                </span>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-4 lg:gap-6 shrink-0">
            {customer.avg_monthly_income && (
              <div className="text-center">
                <div className="flex items-center gap-1.5 justify-center text-ink-faint mb-0.5">
                  <TrendingUp size={13} />
                  <span className="text-[10px] uppercase tracking-wider font-semibold">Monthly Income</span>
                </div>
                <p className="text-base font-bold text-ink font-mono">{customer.avg_monthly_income}</p>
              </div>
            )}
            {customer.risk_category && (
              <div className="text-center">
                <div className="flex items-center gap-1.5 justify-center text-ink-faint mb-0.5">
                  <ShieldCheck size={13} />
                  <span className="text-[10px] uppercase tracking-wider font-semibold">Risk Grade</span>
                </div>
                <p className={`text-base font-bold font-mono ${
                  customer.risk_category === 'Low'  ? 'text-success' :
                  customer.risk_category === 'High' ? 'text-danger'  : 'text-warning'
                }`}>{customer.risk_category}</p>
              </div>
            )}
            {customer.product_count != null && (
              <div className="text-center">
                <div className="flex items-center gap-1.5 justify-center text-ink-faint mb-0.5">
                  <Package size={13} />
                  <span className="text-[10px] uppercase tracking-wider font-semibold">Products</span>
                </div>
                <p className="text-base font-bold text-ink font-mono">{customer.product_count}</p>
              </div>
            )}
            <div className="text-center">
              <div className="flex items-center gap-1.5 justify-center text-ink-faint mb-0.5">
                <ClockIcon size={13} />
                <span className="text-[10px] uppercase tracking-wider font-semibold">Tenure</span>
              </div>
              <p className="text-base font-bold text-ink font-mono">{tenure}</p>
            </div>
          </div>
        </div>
      </div>

      {/* ── Sub-header: back link + generated-on + regenerate ─────────────── */}
      <div className="bg-card border-b border-line px-6 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link
            to={`/workspace/${customerId}`}
            className="text-sm font-medium text-ink-soft hover:text-brand transition-colors"
          >
            ← Back to Customer Profile
          </Link>
          <span className="text-line hidden sm:inline">|</span>
          <h2 className="text-sm font-bold text-ink hidden sm:inline">AI Analysis</h2>
        </div>
        <div className="flex items-center gap-3">
          {generatedAt && (
            <span className="text-xs text-ink-faint hidden sm:inline">
              Generated on: {generatedAt}
            </span>
          )}
          {executionTime != null && (
            <span className="text-xs text-ink-faint hidden md:inline">
              ({executionTime}s)
            </span>
          )}
          <button
            onClick={handleRegenerate}
            disabled={isGenerating}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand hover:underline disabled:opacity-50"
          >
            <RefreshCw size={12} className={isGenerating ? 'animate-spin' : ''} />
            Regenerate Analysis
          </button>
        </div>
      </div>

      {/* ── Tab bar ───────────────────────────────────────────────────────── */}
      <div className="bg-card border-b border-line px-6">
        <div className="flex items-end gap-0 overflow-x-auto">
          {(
            [
              { id: 'executive'   as const, label: 'Executive Intelligence' },
              { id: 'recommended' as const, label: 'Recommended Action'     },
              { id: 'copilot'     as const, label: 'RM Copilot'             },
            ]
          ).map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-brand text-brand'
                  : 'border-transparent text-ink-soft hover:text-ink hover:border-line'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* ── Main content ─────────────────────────────────────────────────── */}
      <div className="p-6">

        {/* ── Analysis content ───────────────────────────────────────────── */}
        <div className="min-w-0 space-y-6">

          {/* VISUAL ONLY — no logic change: inline real-time pipeline UI */}
          {isGenerating && (
            <AIPipelineView currentStep={currentStep} customerId={customerId ?? ''} totalSteps={PROGRESS_STEPS.length} />
          )}

          {/* Error state */}
          {agentError && !isGenerating && (
            <div className="px-4 py-3 rounded-xl bg-danger-bg border border-danger/20 text-sm text-danger flex items-center gap-3">
              <AlertCircle size={15} />
              <span>{agentError}</span>
              <button
                onClick={handleRegenerate}
                className="font-semibold underline hover:no-underline ml-1"
              >
                Retry
              </button>
            </div>
          )}

          {/* Analysis output — split by active tab */}
          {agentResponse && !isGenerating && (
            <>
              {activeTab === 'executive' && (
                <ExecutiveIntelligence agent1={agentResponse.agent1} intelligence={data.customer_intelligence} customer={data.customer} />

              )}
              {activeTab === 'recommended' && (
                <RecommendedAction
                  agent2={agentResponse.agent2}
                  onChannelAction={handleAction}
                />
              )}
              {activeTab === 'copilot' && (
                <RMConversationGuide
                  openingScript={agentResponse.agent3.opening_script}
                  talkingPoints={agentResponse.agent3.talking_points}
                  objectionPairs={agentResponse.agent3.objection_pairs}
                  followUp={agentResponse.agent3.follow_up}
                />
              )}

            </>
          )}
        </div>


      </div>
    </div>
  );
}
