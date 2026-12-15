import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { KpiCard } from '../components/KpiCard';
import { EmptyState, ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { GlobalFilters } from '../types';
import { formatCurrency, formatNumber, formatPercent } from '../utils/format';

export function CustomersPage({ filters, currency }: { filters: GlobalFilters; currency: string }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getCustomers(filters));
    } catch (e: any) {
      setError(e.message || 'Failed to load customer intelligence');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filters]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data?.available) {
    return <EmptyState title="Customer Intelligence Unavailable" description={data?.reason || 'Insufficient data.'} />;
  }

  const { summary, segments, pareto_curve, top_customers, cohort_retention, segmentation_rules } = data;
  const cohortCols = cohort_retention.length ? Object.keys(cohort_retention[0].retention) : [];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Unique Customers" value={formatNumber(summary.unique_customers)} />
        <KpiCard
          label="Repeat Purchase Rate"
          value={formatPercent(summary.repeat_purchase_rate_pct)}
          sublabel={`${formatNumber(summary.repeat_customers)} repeat buyers`}
        />
        <KpiCard label="Avg Purchase Frequency" value={`${summary.avg_purchase_frequency} orders`} />
        <KpiCard
          label="Top 20% Revenue Share"
          value={formatPercent(summary.top_20_pct_revenue_share)}
          sublabel="Pareto concentration"
        />
      </div>

      <div className="rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 px-3.5 py-2.5 text-xs text-slate-600 dark:text-slate-300">
        <strong>RFM Methodology:</strong> {segmentation_rules}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="RFM Customer Segments" subtitle="Revenue and customer count by behavioral segment">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={segments} layout="vertical" margin={{ left: 20, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis type="number" tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                <YAxis type="category" dataKey="segment" tick={{ fontSize: 11 }} width={135} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(v: any) => formatCurrency(Number(v), currency)}
                />
                <Bar dataKey="total_revenue" name="Revenue" fill="#0284c7" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Pareto Revenue Concentration" subtitle="Cumulative revenue share across ranked customers">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={pareto_curve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="customer_pct" tick={{ fontSize: 11 }} unit="%" />
                <YAxis tick={{ fontSize: 11 }} unit="%" domain={[0, 100]} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(v: any) => `${v}%`}
                />
                <Area type="monotone" dataKey="revenue_pct" name="Cumulative Revenue %" stroke="#0d9488" fill="#0d9488" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      {/* Cohort Retention Matrix */}
      {cohort_retention.length > 0 && (
        <SectionCard title="Quarterly Customer Retention Cohorts (%)" subtitle="Share of cohort customers active in subsequent quarters">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-center">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2 pr-3 text-left">Cohort</th>
                  <th className="py-2 px-3">Size</th>
                  {cohortCols.map((c) => (
                    <th key={c} className="py-2 px-2">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {cohort_retention.map((row: any) => (
                  <tr key={row.cohort}>
                    <td className="py-2 pr-3 text-left font-medium">{row.cohort}</td>
                    <td className="py-2 px-3">{row.size}</td>
                    {cohortCols.map((c) => {
                      const val = row.retention[c];
                      const alpha = Math.min(0.65, Math.max(0.05, val / 100));
                      return (
                        <td
                          key={c}
                          style={{ backgroundColor: `rgba(2, 132, 199, ${alpha})` }}
                          className="py-2 px-2 font-medium text-slate-900 dark:text-slate-100"
                        >
                          {val.toFixed(1)}%
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>
      )}

      {/* Top Customers */}
      <SectionCard title="Top Value Customers" subtitle="Top 20 customers by gross revenue">
        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 sticky top-0 bg-white dark:bg-slate-900">
              <tr>
                <th className="py-2 pr-3">Customer</th>
                <th className="py-2 px-3">RFM Segment</th>
                <th className="py-2 px-3 text-right">Recency (d)</th>
                <th className="py-2 px-3 text-right">Orders</th>
                <th className="py-2 px-3 text-right">Revenue</th>
                <th className="py-2 pl-3 text-right">Profit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {top_customers.map((c: any) => (
                <tr key={c.customer_id}>
                  <td className="py-2 pr-3 font-medium">
                    {c.customer_name} <span className="text-slate-400">({c.customer_id})</span>
                  </td>
                  <td className="py-2 px-3">{c.rfm_segment}</td>
                  <td className="py-2 px-3 text-right">{c.recency_days}</td>
                  <td className="py-2 px-3 text-right">{c.frequency}</td>
                  <td className="py-2 px-3 text-right">{formatCurrency(c.monetary, currency)}</td>
                  <td className="py-2 pl-3 text-right">{formatCurrency(c.profit, currency)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
