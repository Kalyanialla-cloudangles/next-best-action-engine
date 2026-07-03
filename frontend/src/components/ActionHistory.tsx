import { useState, useEffect } from 'react';
import { Clock, Phone, Mail, Calendar, PlusCircle, CheckCircle } from 'lucide-react';
import { fetchActions } from '../services/nbaApi';
import type { ActionLogEntry } from '../types/workspace';

const actionIcons: Record<string, typeof Phone> = {
  CALL: Phone,
  EMAIL: Mail,
  MEETING: Calendar,
  OPPORTUNITY: PlusCircle,
  CONTACTED: CheckCircle,
};

const actionColors: Record<string, string> = {
  CALL: 'bg-blue-50 text-blue-700',
  EMAIL: 'bg-purple-50 text-purple-700',
  MEETING: 'bg-amber-50 text-amber-700',
  OPPORTUNITY: 'bg-emerald-50 text-emerald-700',
  CONTACTED: 'bg-slate-50 text-slate-700',
};

interface Props {
  customerId: string;
}

export default function ActionHistory({ customerId }: Props) {
  const [actions, setActions] = useState<ActionLogEntry[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const data = await fetchActions(customerId);
      setActions(data);
    } catch {
      setActions([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [customerId]);

  if (loading) {
    return (
      <div className="card p-6">
        <p className="text-sm text-surface-muted text-center">Loading actions...</p>
      </div>
    );
  }

  if (actions.length === 0) {
    return (
      <div className="card p-6">
        <p className="text-sm text-surface-muted text-center">No actions logged yet</p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-surface-border bg-white">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-surface-muted uppercase tracking-wider bg-surface-hover">
            <th className="px-5 py-3 font-medium">Date</th>
            <th className="px-5 py-3 font-medium">Action</th>
            <th className="px-5 py-3 font-medium">Status</th>
            <th className="px-5 py-3 font-medium">Notes</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-surface-border">
          {actions.map((act) => {
            const Icon = actionIcons[act.action_type] || Clock;
            const color = actionColors[act.action_type] || 'bg-slate-50 text-slate-700';
            return (
              <tr key={act.action_id} className="hover:bg-surface-hover transition-colors">
                <td className="px-5 py-3.5 text-xs text-surface-muted whitespace-nowrap">
                  {act.action_date}
                </td>
                <td className="px-5 py-3.5">
                  <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold ${color}`}>
                    <Icon size={12} />
                    {act.action_type}
                  </span>
                </td>
                <td className="px-5 py-3.5">
                  <span className={`inline-flex px-2 py-0.5 rounded text-xs font-semibold ${
                    act.status === 'Completed' ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'
                  }`}>
                    {act.status}
                  </span>
                </td>
                <td className="px-5 py-3.5 text-surface-muted text-xs max-w-xs truncate">
                  {act.notes || '—'}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
