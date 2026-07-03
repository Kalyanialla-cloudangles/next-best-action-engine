import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import {
  RefreshCw, AlertCircle, Loader2, CheckCircle, Bot, Zap,
  ChevronRight,
  ShieldCheck, Package, Clock as ClockIcon, TrendingUp,
} from 'lucide-react';
import { useWorkspace } from '../hooks/useWorkspace';
import { fetchCustomerFeatures, createAction, fetchCustomerOutcomes } from '../services/nbaApi';
import { runAgentAnalysis } from '../services/langflowService';
import type { AgentResponse } from '../types/agent';
import type { OutcomeEntry } from '../types/workspace';
import CustomerProfile from '../components/CustomerProfile';
import CustomerIntelligence from '../components/CustomerIntelligence';
import MLScores from '../components/MLScores';
import MLAnalytics from '../components/MLAnalytics';
import ActionHistory from '../components/ActionHistory';
import RecommendationOutcomes from '../components/RecommendationOutcomes';


// ─────────────────────────────────────────────────────────────────────────────
// Progress steps for AI generation animation
// ─────────────────────────────────────────────────────────────────────────────
const PROGRESS_STEPS = [
  { id: 'profile',      label: 'Analyzing Customer Profile...' },
  { id: 'intelligence', label: 'Generating Customer Intelligence...' },
  { id: 'strategy',     label: 'Building Recommendation Strategy...' },
  { id: 'guide',        label: 'Preparing RM Conversation Guide...' },
  { id: 'finalize',     label: 'Finalizing Analysis...' },
];

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────
function avatarBg(name: string): string {
  const palette = ['#2F4BF6','#7A5AF8','#12B76A','#F79009','#F04438','#0BA5EC','#DD2590'];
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

// Outcome status color map (reusing project conventions from RecommendationOutcomes)
const outcomeStatusStyles: Record<string, { dot: string; text: string }> = {
  PENDING:     { dot: 'bg-warning',    text: 'text-warning' },
  CONTACTED:   { dot: 'bg-brand',      text: 'text-brand' },
  INTERESTED:  { dot: 'bg-violet',     text: 'text-violet' },
  REJECTED:    { dot: 'bg-danger',     text: 'text-danger' },
  NO_RESPONSE: { dot: 'bg-ink-faint',  text: 'text-ink-faint' },
  CONVERTED:   { dot: 'bg-success',    text: 'text-success' },
};

// ─────────────────────────────────────────────────────────────────────────────
// Tab type — workspace page has only 2 tabs; AI content lives at /analysis
// ─────────────────────────────────────────────────────────────────────────────
type Tab = 'profile' | 'analytics' | 'history';

// ─────────────────────────────────────────────────────────────────────────────
// Main page component
// ─────────────────────────────────────────────────────────────────────────────
export default function RMWorkspace() {
  const { customerId } = useParams<{ customerId: string }>();
  const navigate = useNavigate();
  const { data, loading, error, refetch } = useWorkspace(customerId ?? null);

  // ── Customer feature extras ─────────────────────────────────────────────
  const [age, setAge]     = useState<number | null>(null);
  const [gender, setGender] = useState<string | null>(null);

  // ── AI analysis state ────────────────────────────────────────────────────
  // AI analysis state kept for backward-compat but generation now lives in /analysis route
  const [analysisGenerated, setAnalysisGenerated] = useState(false);
  const [generatedAt,       setGeneratedAt]       = useState<string | null>(null);
  const [agentResponse,     setAgentResponse]     = useState<AgentResponse | null>(null);
  const [agentError,        setAgentError]        = useState<string | null>(null);
  const [isGenerating,      setIsGenerating]      = useState(false);
  const [currentStep,       setCurrentStep]       = useState(0);
  const [executionTime,     setExecutionTime]     = useState<number | null>(null);

  // ── UI state — default to profile tab on landing
  const [activeTab, setActiveTab] = useState<Tab>('profile');

  // ── Outcome sidebar ──────────────────────────────────────────────────────
  const [outcomes,        setOutcomes]        = useState<OutcomeEntry[]>([]);
  const [outcomesLoading, setOutcomesLoading] = useState(false);

  // ── Action center ────────────────────────────────────────────────────────
  const [actionSaving,  setActionSaving]  = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // ─────────────────────────────────────────────────────────────────────────
  // Effects
  // ─────────────────────────────────────────────────────────────────────────
  useEffect(() => {
    if (!customerId) return;
    fetchCustomerFeatures(customerId)
      .then((res: any) => {
        const feat = res?.customer_features;
        if (feat) {
          if (feat.age) setAge(feat.age);
          if (feat.gender === 1)      setGender('Male');
          else if (feat.gender === 0) setGender('Female');
          else if (feat.gender)       setGender(String(feat.gender));
        }
      })
      .catch(() => {});
  }, [customerId]);

  useEffect(() => {
    if (!customerId) return;
    setOutcomesLoading(true);
    fetchCustomerOutcomes(customerId)
      .then(setOutcomes)
      .catch(() => setOutcomes([]))
      .finally(() => setOutcomesLoading(false));
  }, [customerId]);

  // ─────────────────────────────────────────────────────────────────────────
  // AI analysis helpers (logic unchanged)
  // ─────────────────────────────────────────────────────────────────────────
  const stampGeneratedAt = () => {
    const now = new Date();
    const dd   = String(now.getDate()).padStart(2, '0');
    const mm   = String(now.getMonth() + 1).padStart(2, '0');
    const yyyy = now.getFullYear();
    const hh   = String(now.getHours()).padStart(2, '0');
    const min  = String(now.getMinutes()).padStart(2, '0');
    setGeneratedAt(`${dd}/${mm}/${yyyy} ${hh}:${min}`);
  };

  const runAnalysis = useCallback(async (cid: string) => {
    setAgentError(null);
    setIsGenerating(true);
    setCurrentStep(0);
    const stepTimer = setInterval(() => {
      setCurrentStep((prev) => Math.min(prev + 1, PROGRESS_STEPS.length - 1));
    }, 1200);
    try {
      const { response, executionTime: execTime } = await runAgentAnalysis(cid);
      clearInterval(stepTimer);
      setCurrentStep(PROGRESS_STEPS.length);
      setAgentResponse(response);
      setExecutionTime(execTime);
      setAnalysisGenerated(true);
      setIsGenerating(false);
      stampGeneratedAt();
    } catch (err) {
      clearInterval(stepTimer);
      setIsGenerating(false);
      setAgentError(err instanceof Error ? err.message : 'Agent analysis failed');
    }
  }, []);

  // Both buttons navigate to the dedicated analysis route; generation runs there
  const handleGenerate   = useCallback(() => { if (customerId) navigate(`/workspace/${customerId}/analysis`); }, [customerId, navigate]);
  const handleRegenerate = useCallback(() => { if (customerId) navigate(`/workspace/${customerId}/analysis`); }, [customerId, navigate]);

  // ─────────────────────────────────────────────────────────────────────────
  // Action center handler (reuses existing createAction)
  // ─────────────────────────────────────────────────────────────────────────
  const handleAction = async (type: string, label: string) => {
    if (!customerId) return;
    setActionSaving(type);
    setActionMessage(null);
    try {
      await createAction(customerId, type, `${label} initiated`);
      setActionMessage({ type: 'success', text: `${label} logged successfully` });
    } catch (err) {
      setActionMessage({ type: 'error', text: err instanceof Error ? err.message : 'Failed to log action' });
    } finally {
      setActionSaving(null);
    }
  };

  // ─────────────────────────────────────────────────────────────────────────
  // Page-level loading / error
  // ─────────────────────────────────────────────────────────────────────────
  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-4">
          <Loader2 size={36} className="animate-spin text-brand mx-auto" />
          <p className="text-sm text-ink-soft font-medium">Loading customer workspace…</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-4 max-w-md">
          <AlertCircle size={40} className="text-danger mx-auto" />
          <h2 className="text-lg font-bold text-ink">Failed to Load Workspace</h2>
          <p className="text-sm text-ink-soft">{error}</p>
          <div className="flex gap-3 justify-center">
            <button onClick={() => navigate('/customers')} className="px-4 py-2 bg-card border border-line rounded-lg text-sm font-semibold text-ink hover:bg-surface transition-colors">
              Back to Customers
            </button>
            <button onClick={refetch} className="px-4 py-2 bg-brand text-white rounded-lg text-sm font-semibold hover:bg-brand/90 transition-colors">
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!data) return null;

  const { customer } = data;
  const tenure = tenureLabel(customer.customer_since);

  // Outcome counts for sidebar
  const outcomeCounts = outcomes.reduce<Record<string, number>>((acc, o) => {
    acc[o.outcome_status] = (acc[o.outcome_status] ?? 0) + 1;
    return acc;
  }, {});

  // Tab definitions — two tabs only; AI content lives at /workspace/:id/analysis
  const TABS: { id: Tab; label: string }[] = [
    { id: 'profile',   label: 'Customer Profile' },
    { id: 'analytics', label: 'Analytics' },
    { id: 'history',   label: 'History' },
  ];

  // ─────────────────────────────────────────────────────────────────────────
  // Render
  // ─────────────────────────────────────────────────────────────────────────
  return (
    <div className="space-y-0">

      {/* ── Workspace Header ──────────────────────────────────────────────── */}
      <div className="bg-card border-b border-line px-6 py-5 space-y-4">

        {/* Breadcrumb */}
        <nav className="flex items-center gap-1.5 text-xs text-ink-faint">
          <Link to="/customers" className="hover:text-brand transition-colors font-medium">Customers</Link>
          <ChevronRight size={12} />
          <span className="text-ink-soft font-medium">RM Workspace</span>
          <ChevronRight size={12} />
          <span className="text-ink font-semibold truncate max-w-[180px]">{customer.name}</span>
        </nav>

        {/* Customer identity + stat strip */}
        <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-5">

          {/* Left: avatar + identity */}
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
                <span>Relationship Since: <strong className="text-ink">{customer.customer_since}</strong> ({tenure})</span>
              </p>
            </div>
          </div>

          {/* Right: stat strip */}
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
                  customer.risk_category === 'Low'    ? 'text-success' :
                  customer.risk_category === 'High'   ? 'text-danger'  : 'text-warning'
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

      {/* ── Tab bar ───────────────────────────────────────────────────────── */}
      <div className="bg-card border-b border-line px-6">
        <div className="flex items-end justify-between">
          {/* Tabs */}
          <div className="flex items-end gap-0 overflow-x-auto">
            {TABS.map((tab) => (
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

          {/* Generated timestamp + regenerate — visible when analysis exists */}
          {analysisGenerated && generatedAt && (
            <div className="flex items-center gap-3 pb-2 shrink-0 pl-4">
              <span className="text-xs text-ink-faint hidden sm:inline">Generated on: {generatedAt}</span>
              <button
                onClick={handleRegenerate}
                disabled={isGenerating}
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand hover:underline disabled:opacity-50"
              >
                <RefreshCw size={12} className={isGenerating ? 'animate-spin' : ''} />
                Regenerate Analysis
              </button>
            </div>
          )}
        </div>
      </div>

      {/* ── Main content area ─────────────────────────────────────────────── */}
      <div className="p-6">

        <div className="min-w-0 space-y-6">

          {/* ── Profile tab ─────────────────────────────────────────────────── */}
          {activeTab === 'profile' && (
            <div className="space-y-6">
              {/* VISUAL ONLY — AI Copilot banner: gradient card + Refresh Data moved here + shimmer button */}
              <div
                className="flex items-center justify-between rounded-2xl px-5 py-4 animate-fade-slide-up"
                style={{
                  background: 'linear-gradient(135deg, #0F1B2D 0%, #162040 50%, #0F1B2D 100%)',
                  border: '1px solid rgba(37,99,235,0.25)',
                  boxShadow: '0 4px 24px rgba(37,99,235,0.08)',
                  animationDelay: '0ms',
                }}
              >
                <div className="flex items-center gap-3">
                  {/* Animated AI spark icon */}
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                    style={{ background: 'linear-gradient(135deg,#2563EB,#7C3AED)' }}
                  >
                    <Bot size={19} className="text-white animate-pulse" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-bold text-white">AI Relationship Manager Copilot</p>
                      {/* AI Ready badge — visual only */}
                      <span
                        className="text-[9px] font-bold px-1.5 py-0.5 rounded-full"
                        style={{ background: 'rgba(74,222,128,0.15)', color: '#4ADE80', border: '1px solid rgba(74,222,128,0.25)' }}
                      >
                        AI Ready
                      </span>
                    </div>
                    <p className="text-xs mt-0.5" style={{ color: 'rgba(255,255,255,0.5)' }}>
                      Generate AI-powered insights and recommendations for this customer.
                    </p>
                  </div>
                </div>
                {/* CHANGE 1: Refresh Data moved into banner, left of Generate button */}
                <div className="flex items-center gap-2 shrink-0 ml-4">
                  <button
                    onClick={refetch}
                    className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold transition-all focus-visible:ring-2 focus-visible:ring-white"
                    style={{ background: 'rgba(255,255,255,0.08)', color: 'rgba(255,255,255,0.7)', border: '1px solid rgba(255,255,255,0.12)' }}
                  >
                    <RefreshCw size={13} />
                    Refresh Data
                  </button>
                  {/* Shimmer button — onClick handler preserved exactly */}
                  <button
                    onClick={handleGenerate}
                    className="btn-ai-shimmer inline-flex items-center gap-2 px-4 py-2 text-white rounded-xl text-sm font-bold transition-all focus-visible:ring-2 focus-visible:ring-white"
                    style={{ background: 'linear-gradient(135deg,#2563EB,#1D4ED8)', boxShadow: '0 2px 12px rgba(37,99,235,0.35)' }}
                  >
                    <Zap size={15} />
                    Generate AI Analysis
                  </button>
                </div>
              </div>

              {/* Row 1 — Customer Profile cards */}
              <div className="animate-fade-slide-up" style={{ animationDelay: '0ms' }}>
                <CustomerProfile
                  age={age}
                  gender={gender}
                  customerIntelligence={data.customer_intelligence}
                  customer={data.customer}
                />
              </div>

              {/* Row 2 — Customer Intelligence (header now inside component; visual upgrade) */}
              <div className="animate-fade-slide-up" style={{ animationDelay: '80ms' }}>
                <CustomerIntelligence intelligence={data.customer_intelligence} />
              </div>

            </div>
          )}

          {/* ── Analytics tab ───────────────────────────────────────────────── */}
          {activeTab === 'analytics' && (
            <div className="space-y-6">
              <div className="flex items-center gap-2 mb-3">
                <h2 className="text-sm font-semibold text-white">ML Model Scores</h2>
                <span
                  className="text-[10px] font-semibold px-2.5 py-0.5 rounded-full"
                  style={{ background: 'rgba(37,99,235,0.15)', color: '#93C5FD', border: '1px solid rgba(37,99,235,0.25)' }}
                >
                  Product Propensity
                </span>
              </div>
              <MLScores scores={data.scores} />
              <MLAnalytics
                scores={data.scores}
                reasonCodes={data.reason_codes}
                customerIntelligence={data.customer_intelligence}
                customer={data.customer}
              />
            </div>
          )}

          {/* ── History tab ─────────────────────────────────────────────────── */}
          {activeTab === 'history' && (
            <div className="space-y-6">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-sm font-semibold text-ink">Action History</h2>
                  <div className="flex items-center gap-4 text-xs text-ink-soft">
                    {data.last_contact_date && (
                      <span>Last contact: <strong className="text-ink">{data.last_contact_date}</strong></span>
                    )}
                    {data.last_action_taken && (
                      <span>Last action: <strong className="text-ink">{data.last_action_taken}</strong></span>
                    )}
                  </div>
                </div>
                <ActionHistory customerId={data.customer.id} />
              </div>
            </div>
          )}
        </div>



      </div>
    </div>
  );
}
