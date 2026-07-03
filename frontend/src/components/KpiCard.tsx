import { ReactNode } from 'react';

interface Props {
  value: string | number;
  label: string;
  subCaption?: string;
  icon: ReactNode;
  iconBg: string;
  iconColor: string;
  trend?: { value: string; positive: boolean };
}

export default function KpiCard({ value, label, subCaption, icon, iconBg, iconColor, trend }: Props) {
  return (
    <div className="bg-card rounded-2xl border border-line shadow-card p-5 relative hover:shadow-card-hover transition-shadow duration-200">
      {/* Icon chip — top-right */}
      <div
        className="absolute top-4 right-4 w-11 h-11 rounded-xl flex items-center justify-center"
        style={{ backgroundColor: iconBg }}
      >
        <span style={{ color: iconColor }}>{icon}</span>
      </div>

      {/* Content */}
      <div className="pr-14">
        <p className="text-3xl font-bold text-ink font-mono leading-tight">
          {typeof value === 'number' ? value.toLocaleString() : value}
        </p>
        {subCaption && (
          <p className="text-xs text-ink-faint mt-0.5">{subCaption}</p>
        )}
        <p className="text-xs text-ink-soft uppercase tracking-wider font-medium mt-2">
          {label}
        </p>
        {trend && (
          <div className="flex items-center gap-1 mt-2">
            <span className={`text-xs font-semibold ${trend.positive ? 'text-success' : 'text-danger'}`}>
              {trend.positive ? '↑' : '↓'} {trend.value}
            </span>
            <span className="text-xs text-ink-faint">vs last period</span>
          </div>
        )}
      </div>
    </div>
  );
}
