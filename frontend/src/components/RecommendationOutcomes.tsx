import { useState, useEffect } from 'react';
import {
  Clock,
  CheckCircle2,
  XCircle,
  Phone,
  ThumbsUp,
  Loader2,
  TrendingUp,
} from 'lucide-react';
import { fetchCustomerOutcomes, updateOutcome } from '../services/nbaApi';
import type { OutcomeEntry } from '../types/workspace';

interface Props {
  customerId: string;
  onUpdated?: () => void;
}

const statusStyles: Record<string, string> = {
  PENDING: 'bg-amber-50 text-amber-700 border-amber-200',
  CONTACTED: 'bg-blue-50 text-blue-700 border-blue-200',
  INTERESTED: 'bg-purple-50 text-purple-700 border-purple-200',
  REJECTED: 'bg-red-50 text-red-700 border-red-200',
  NO_RESPONSE: 'bg-slate-50 text-slate-600 border-slate-200',
  CONVERTED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
};

function formatCurrency(value: number): string {
  if (value >= 100000) return `₹${(value / 100000).toFixed(1)}L`;
  if (value >= 1000) return `₹${(value / 1000).toFixed(0)}K`;
  return `₹${value}`;
}

export default function RecommendationOutcomes({ customerId, onUpdated }: Props) {
  const [outcomes, setOutcomes] = useState<OutcomeEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await fetchCustomerOutcomes(customerId);
      setOutcomes(data);
    } catch {
      setOutcomes([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [customerId]);

  const handleUpdate = async (outcomeId: string, status: string) => {
    setUpdating(outcomeId);
    try {
      await updateOutcome(outcomeId, status);
      await load();
      onUpdated?.();
    } catch {
    } finally {
      setUpdating(null);
    }
  };

  if (loading) {
    return (
      <div className="card p-6">
        <p className="text-sm text-surface-muted text-center">Loading outcomes...</p>
      </div>
    );
  }

  if (outcomes.length === 0) {
    return (
      <div className="card p-6">
        <p className="text-sm text-surface-muted text-center">No recommendations tracked yet</p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-surface-border bg-white">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-surface-muted uppercase tracking-wider bg-surface-hover">
            <th className="px-5 py-3 font-medium">Product</th>
                <th className="px-5 py-3 font-medium">RM</th>
                <th className="px-5 py-3 font-medium">Status</th>
            <th className="px-5 py-3 font-medium">Score</th>
            <th className="px-5 py-3 font-medium">Revenue</th>
            <th className="px-5 py-3 font-medium">Recommended</th>
            <th className="px-5 py-3 font-medium">Last Updated</th>
            <th className="px-5 py-3 font-medium">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-surface-border">
          {outcomes.map((oc) => {
            const isConverting = updating === oc.outcome_id;
            const statusClass = statusStyles[oc.outcome_status] || 'bg-slate-50 text-slate-600 border-slate-200';

            return (
              <tr key={oc.outcome_id} className="hover:bg-surface-hover transition-colors">
                <td className="px-5 py-3.5 font-semibold text-[#1a1d23]">
                  {oc.product}
                </td>
                <td className="px-5 py-3.5 text-xs text-surface-muted">
                  {oc.rm_name || '—'}
                </td>
                <td className="px-5 py-3.5">
                  <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold border ${statusClass}`}>
                    <Clock size={11} />
                    {oc.outcome_status}
                  </span>
                </td>
                <td className="px-5 py-3.5">
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-semibold bg-nba-50 text-nba-600">
                    {Math.round(oc.recommended_score * 100)}%
                  </span>
                </td>
                <td className="px-5 py-3.5 text-surface-muted text-xs">
                  {oc.revenue_generated > 0 ? formatCurrency(oc.revenue_generated) : '-'}
                </td>
                <td className="px-5 py-3.5 text-surface-muted text-xs">
                  {oc.recommended_date.split(' ')[0]}
                </td>
                <td className="px-5 py-3.5 text-surface-muted text-xs">
                  {oc.last_updated.split(' ')[0]}
                </td>
                <td className="px-5 py-3.5">
                  <div className="flex gap-1.5">
                    {oc.outcome_status === 'PENDING' && (
                      <>
                        <button
                          onClick={() => handleUpdate(oc.outcome_id, 'CONTACTED')}
                          disabled={isConverting}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-semibold bg-blue-50 text-blue-700 hover:bg-blue-100 transition-colors disabled:opacity-50"
                          title="Mark Contacted"
                        >
                          {isConverting ? <Loader2 size={11} className="animate-spin" /> : <Phone size={11} />}
                          Contact
                        </button>
                        <button
                          onClick={() => handleUpdate(oc.outcome_id, 'INTERESTED')}
                          disabled={isConverting}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-semibold bg-purple-50 text-purple-700 hover:bg-purple-100 transition-colors disabled:opacity-50"
                          title="Mark Interested"
                        >
                          <ThumbsUp size={11} />
                          Interested
                        </button>
                        <button
                          onClick={() => handleUpdate(oc.outcome_id, 'REJECTED')}
                          disabled={isConverting}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-semibold bg-red-50 text-red-700 hover:bg-red-100 transition-colors disabled:opacity-50"
                          title="Mark Rejected"
                        >
                          <XCircle size={11} />
                          Rejected
                        </button>
                      </>
                    )}
                    {oc.outcome_status === 'CONTACTED' && (
                      <>
                        <button
                          onClick={() => handleUpdate(oc.outcome_id, 'INTERESTED')}
                          disabled={isConverting}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-semibold bg-purple-50 text-purple-700 hover:bg-purple-100 transition-colors disabled:opacity-50"
                        >
                          <ThumbsUp size={11} />
                          Interested
                        </button>
                        <button
                          onClick={() => handleUpdate(oc.outcome_id, 'NO_RESPONSE')}
                          disabled={isConverting}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-semibold bg-slate-50 text-slate-600 hover:bg-slate-100 transition-colors disabled:opacity-50"
                        >
                          <XCircle size={11} />
                          No Response
                        </button>
                      </>
                    )}
                    {(oc.outcome_status === 'INTERESTED' || oc.outcome_status === 'CONTACTED') && (
                      <button
                        onClick={() => handleUpdate(oc.outcome_id, 'CONVERTED')}
                        disabled={isConverting}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-semibold bg-emerald-50 text-emerald-700 hover:bg-emerald-100 transition-colors disabled:opacity-50"
                        title="Mark Converted"
                      >
                        <CheckCircle2 size={11} />
                        Converted
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
