import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Users, Target, RefreshCw, Award, BarChart3,
  ArrowRight,
} from 'lucide-react';
import type { DashboardStats } from '../types/workspace';
import * as nbaApi from '../services/nbaApi';
import KpiCard from '../components/KpiCard';

// Deterministic initials avatar colour from a string
function avatarColor(name: string): string {
  const palette = [
    '#2F4BF6', '#7A5AF8', '#12B76A', '#F79009', '#F04438',
    '#0BA5EC', '#DD2590', '#16B364',
  ];
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
  return palette[Math.abs(hash) % palette.length];
}

function Initials({ name, size = 32 }: { name: string; size?: number }) {
  const initials = name.split(' ').map((n) => n[0]).join('').toUpperCase().slice(0, 2);
  const bg = avatarColor(name);
  return (
    <div
      className="rounded-full flex items-center justify-center text-white text-xs font-bold shrink-0"
      style={{ width: size, height: size, backgroundColor: bg }}
    >
      {initials}
    </div>
  );
}

export default function Dashboard() {
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const statsData = await nbaApi.fetchDashboardStats();
      setStats(statsData);
    } catch {
      setStats(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // ── KPI card definitions (data untouched) ──────────────────────────────────
  const statCards = stats
    ? [
        {
          label: 'Total Customers',
          value: stats.total_customers,
          iconBg: '#EEF1FF',
          iconColor: '#2F4BF6',
          icon: <Users size={20} />,
        },
        {
          label: 'High Value Customers',
          value: stats.high_value_customers,
          iconBg: '#ECFDF3',
          iconColor: '#12B76A',
          icon: <Award size={20} />,
        },
        {
          label: 'Top Recommended Product',
          value: stats.top_recommended_product,
          iconBg: '#F4F3FF',
          iconColor: '#7A5AF8',
          icon: <Target size={20} />,
        },
        {
          label: 'Avg Opportunity Score',
          value: `${Math.round((stats.average_opportunity_score || 0) * 100)}%`,
          iconBg: '#FFFAEB',
          iconColor: '#F79009',
          icon: <BarChart3 size={20} />,
        },
      ]
    : [];


  const SkeletonCard = () => (
    <div className="bg-card rounded-2xl border border-line p-5 animate-pulse">
      <div className="absolute top-4 right-4 w-11 h-11 rounded-xl bg-line" />
      <div className="h-8 w-24 bg-line rounded mb-2" />
      <div className="h-3 w-16 bg-line rounded" />
    </div>
  );

  // ── Priority pill ──────────────────────────────────────────────────────────
  const PriorityPill = ({ priority }: { priority: string }) => {
    const map: Record<string, string> = {
      High: 'bg-[#FEF3F2] text-[#F04438]',
      Medium: 'bg-[#FFFAEB] text-[#F79009]',
      Low: 'bg-[#ECFDF3] text-[#12B76A]',
    };
    return (
      <span className={`inline-flex px-2.5 py-1 rounded-full text-xs font-semibold ${map[priority] ?? 'bg-line text-ink-soft'}`}>
        {priority}
      </span>
    );
  };

  // ── Probability pill ───────────────────────────────────────────────────────
  const ProbPill = ({ prob }: { prob: number }) => {
    const cls =
      prob >= 0.5 ? 'bg-[#ECFDF3] text-[#12B76A]' :
      prob >= 0.3 ? 'bg-[#FFFAEB] text-[#F79009]' :
      'bg-line text-ink-faint';
    return (
      <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold ${cls}`}>
        {Math.round(prob * 100)}%
      </span>
    );
  };

  return (
    <div className="space-y-8">

      {/* ── Top action bar ─────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-ink">Dashboard</h2>
          <p className="text-sm text-ink-soft mt-0.5">NBA System Overview</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => navigate('/customers')}
            className="inline-flex items-center gap-2 px-4 py-2 bg-card border border-line rounded-lg text-sm font-semibold text-ink hover:bg-surface transition-colors"
          >
            <Users size={15} />
            View Customers
          </button>
          <button
            onClick={loadData}
            className="inline-flex items-center gap-2 px-4 py-2 bg-brand text-white rounded-lg text-sm font-semibold hover:bg-brand/90 transition-colors"
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>
      </div>

      {/* ── KPI Row 1 — System Overview ────────────────────────────────────── */}
      <section className="space-y-3">
        <p className="text-xs font-semibold text-ink-faint uppercase tracking-wider">System Overview</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {loading
            ? Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="relative bg-card rounded-2xl border border-line p-5 animate-pulse">
                  <div className="absolute top-4 right-4 w-11 h-11 rounded-xl bg-line" />
                  <div className="h-8 w-24 bg-line rounded mb-2 mt-1" />
                  <div className="h-3 w-20 bg-line rounded mt-3" />
                </div>
              ))
            : statCards.map((card) => (
                <KpiCard
                  key={card.label}
                  value={card.value}
                  label={card.label}
                  icon={card.icon}
                  iconBg={card.iconBg}
                  iconColor={card.iconColor}
                />
              ))}
        </div>
      </section>

      {/* Conversion Analytics section removed */}
      {/* ── Top Actions table ──────────────────────────────────────────────── */}
      {stats && stats.recent_actions && stats.recent_actions.length > 0 && (
        <div className="bg-card rounded-2xl border border-line shadow-card overflow-hidden">
          <div className="px-6 py-4 flex items-center justify-between border-b border-line">
            <h2 className="text-base font-bold text-ink">Top Actions</h2>
            <button
              onClick={() => navigate('/customers')}
              className="text-sm font-medium text-brand hover:underline"
            >
              View All
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-surface text-left text-xs text-ink-faint uppercase tracking-wider">
                  <th className="px-6 py-3 font-medium">Customer</th>
                  <th className="px-6 py-3 font-medium">Action</th>
                  <th className="px-6 py-3 font-medium">Probability</th>
                  <th className="px-6 py-3 font-medium">Priority</th>
                  <th className="px-6 py-3 font-medium"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {stats.recent_actions.map((act, i) => (
                  <tr
                    key={`${act.customer_id}-${i}`}
                    className="hover:bg-brand-light/30 transition-colors"
                  >
                    <td className="px-6 py-3.5">
                      <div className="flex items-center gap-3">
                        <Initials name={act.customer_name} />
                        <div>
                          <p className="font-semibold text-ink">{act.customer_name}</p>
                          <p className="text-xs text-ink-faint">{act.customer_id}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-3.5 font-medium text-ink">{act.action}</td>
                    <td className="px-6 py-3.5">
                      <ProbPill prob={act.probability} />
                    </td>
                    <td className="px-6 py-3.5">
                      <PriorityPill priority={act.priority} />
                    </td>
                    <td className="px-6 py-3.5">
                      <button
                        onClick={() => navigate(`/workspace/${act.customer_id}`)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-brand text-white rounded-lg text-xs font-semibold hover:bg-brand/90 transition-colors"
                      >
                        Open <ArrowRight size={12} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Recent Recommendations section removed */}
    </div>
  );
}
