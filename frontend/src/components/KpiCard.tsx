import React from 'react';
import { HelpCircle, TrendingDown, TrendingUp } from 'lucide-react';

interface KpiCardProps {
  label: string;
  value: string;
  sublabel?: string;
  formula?: string;
  deltaPct?: number | null;
  deltaLabel?: string;
  tone?: 'default' | 'positive' | 'negative' | 'warning';
}

export function KpiCard({
  label,
  value,
  sublabel,
  formula,
  deltaPct,
  deltaLabel,
  tone = 'default',
}: KpiCardProps) {
  const toneBorder =
    tone === 'positive'
      ? 'border-emerald-500/30'
      : tone === 'negative'
      ? 'border-rose-500/30'
      : tone === 'warning'
      ? 'border-amber-500/30'
      : 'border-slate-200 dark:border-slate-800';

  return (
    <div
      className={`rounded-xl border ${toneBorder} bg-white dark:bg-slate-900/80 p-4 shadow-xs flex flex-col justify-between`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</span>
        {formula && (
          <span title={`Formula: ${formula}`} className="text-slate-400 hover:text-sky-500 cursor-help">
            <HelpCircle className="h-3.5 w-3.5" />
          </span>
        )}
      </div>
      <div className="mt-2 flex items-baseline justify-between gap-2">
        <span className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
          {value}
        </span>
        {deltaPct !== undefined && deltaPct !== null && (
          <span
            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
              deltaPct >= 0
                ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
                : 'bg-rose-500/15 text-rose-600 dark:text-rose-400'
            }`}
          >
            {deltaPct >= 0 ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
            {deltaPct >= 0 ? '+' : ''}
            {deltaPct.toFixed(1)}%
          </span>
        )}
      </div>
      {(sublabel || deltaLabel) && (
        <p className="mt-1.5 text-[11px] text-slate-500 dark:text-slate-400 truncate">
          {deltaLabel || sublabel}
        </p>
      )}
    </div>
  );
}
