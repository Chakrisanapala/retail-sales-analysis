import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, CheckCircle2, Info } from 'lucide-react';
import { KpiCard } from '../components/KpiCard';
import { EmptyState, ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { GlobalFilters } from '../types';
import { formatCurrency, formatNumber, formatPercent } from '../utils/format';

export function ExecutivePage({ filters, currency }: { filters: GlobalFilters; currency: string }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getExecutive(filters);
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Failed to load executive overview');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filters]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data || data.kpis.line_items === 0) {
    return (
      <EmptyState
        title="No transactions match your filters"
        description="Try broadening the date range or clearing Category, Region, or Segment filters."
      />
    );
  }

  const { kpis, growth, monthly_trend, category_performance, regional_performance, top_products, loss_making_products, alerts, insights } = data;

  return (
    <div className="space-y-6">
      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Total Revenue"
          value={formatCurrency(kpis.total_revenue, currency)}
          formula="SUM(Sales)"
          deltaPct={growth?.available ? growth.revenue_growth_pct : null}
          deltaLabel={growth?.available ? `${growth.current_period} vs ${growth.previous_period}` : undefined}
        />
        <KpiCard
          label="Total Profit"
          value={kpis.total_profit !== null ? formatCurrency(kpis.total_profit, currency) : 'N/A'}
          formula="SUM(Profit)"
          deltaPct={growth?.available ? growth.profit_growth_pct : null}
          sublabel={kpis.loss_making_lines ? `${formatNumber(kpis.loss_making_lines)} loss-making lines` : undefined}
          tone={kpis.total_profit !== null && kpis.total_profit < 0 ? 'negative' : 'positive'}
        />
        <KpiCard
          label="Weighted Profit Margin"
          value={formatPercent(kpis.weighted_profit_margin)}
          formula="(SUM(Profit) / SUM(Sales)) * 100"
          sublabel={
            kpis.unweighted_transaction_margin !== null
              ? `Mean line margin: ${formatPercent(kpis.unweighted_transaction_margin)}`
              : undefined
          }
        />
        <KpiCard
          label="Unique Orders"
          value={formatNumber(kpis.total_orders)}
          formula="COUNT(DISTINCT Order_ID)"
          deltaPct={growth?.available ? growth.order_growth_pct : null}
          sublabel={`${formatNumber(kpis.line_items)} line items · AOV ${formatCurrency(kpis.average_order_value, currency)}`}
        />
      </div>

      {/* Secondary KPI strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KpiCard
          label="Unique Customers"
          value={formatNumber(kpis.unique_customers)}
          formula="COUNT(DISTINCT Customer_ID)"
        />
        <KpiCard
          label="Units Sold"
          value={formatNumber(kpis.units_sold)}
          formula="SUM(Quantity)"
        />
        <KpiCard
          label="Average Discount Rate"
          value={formatPercent(kpis.avg_discount_pct)}
          formula="MEAN(Discount) * 100"
          sublabel={
            kpis.loss_making_rate !== null ? `${formatPercent(kpis.loss_making_rate, 1)} of lines unprofitable` : undefined
          }
          tone={kpis.loss_making_rate && kpis.loss_making_rate > 25 ? 'warning' : 'default'}
        />
      </div>

      {growth?.available && growth.note && (
        <div className="flex items-center gap-2 rounded-lg border border-sky-500/20 bg-sky-500/5 px-3.5 py-2 text-xs text-slate-600 dark:text-slate-300">
          <Info className="h-4 w-4 text-sky-500 shrink-0" />
          <span>{growth.note}</span>
        </div>
      )}

      {/* Charts Row 1: Monthly Trend & Category Performance */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <SectionCard
          title="Revenue & Profit Trajectory"
          subtitle="Monthly aggregated performance across filtered period"
          className="lg:col-span-2"
        >
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={monthly_trend}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0284c7" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#0284c7" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} minTickGap={24} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(val: any) => formatCurrency(Number(val), currency)}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="revenue" name="Revenue" stroke="#0284c7" fill="url(#revGrad)" strokeWidth={2} />
                {kpis.total_profit !== null && (
                  <Area type="monotone" dataKey="profit" name="Profit" stroke="#10b981" fill="none" strokeWidth={2} />
                )}
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard
          title="Weighted Margin by Region"
          subtitle="Regional profitability comparison"
          tooltip="Weighted Margin = Total Region Profit / Total Region Sales * 100"
        >
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={regional_performance} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis type="number" tick={{ fontSize: 11 }} unit="%" />
                <YAxis type="category" dataKey="region" tick={{ fontSize: 11 }} width={70} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(v: any) => `${Number(v).toFixed(2)}%`}
                />
                <Bar dataKey="weighted_margin_pct" name="Weighted Margin %" radius={[0, 6, 6, 0]}>
                  {regional_performance.map((entry: any, idx: number) => (
                    <Cell
                      key={idx}
                      fill={entry.weighted_margin_pct >= (kpis.weighted_profit_margin || 0) ? '#0d9488' : '#0284c7'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      {/* Category Table + Insights & Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Category Performance" subtitle="Revenue contribution and weighted margin">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Category</th>
                  <th className="py-2 px-3 text-right">Revenue</th>
                  <th className="py-2 px-3 text-right">Share</th>
                  <th className="py-2 px-3 text-right">Profit</th>
                  <th className="py-2 pl-3 text-right">Margin</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {category_performance.map((c: any) => (
                  <tr key={c.category}>
                    <td className="py-2.5 pr-3 font-medium">{c.category}</td>
                    <td className="py-2.5 px-3 text-right">{formatCurrency(c.revenue, currency)}</td>
                    <td className="py-2.5 px-3 text-right">{formatPercent(c.revenue_share_pct, 1)}</td>
                    <td className="py-2.5 px-3 text-right">{formatCurrency(c.profit, currency)}</td>
                    <td className="py-2.5 pl-3 text-right font-semibold text-teal-600 dark:text-teal-400">
                      {formatPercent(c.weighted_margin_pct)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <SectionCard title="Evidence-Based Insights & Business Alerts" subtitle="Generated strictly from active filtered data">
          <div className="space-y-3">
            {alerts.map((a: any, idx: number) => (
              <div
                key={idx}
                className={`flex items-start gap-2.5 rounded-lg border p-3 text-xs ${
                  a.severity === 'critical'
                    ? 'border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-300'
                    : 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300'
                }`}
              >
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold">{a.title}</div>
                  <div className="opacity-90 mt-0.5">{a.detail}</div>
                </div>
              </div>
            ))}
            <ul className="space-y-2 pt-1">
              {insights.map((ins: string, idx: number) => (
                <li key={idx} className="flex items-start gap-2 text-xs text-slate-600 dark:text-slate-300">
                  <CheckCircle2 className="h-4 w-4 text-sky-500 shrink-0 mt-0.5" />
                  <span>{ins}</span>
                </li>
              ))}
            </ul>
          </div>
        </SectionCard>
      </div>

      {/* Top vs Loss-Making Products */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Top Revenue Products" subtitle="Highest gross sales contributors">
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Product</th>
                  <th className="py-2 px-3 text-right">Revenue</th>
                  <th className="py-2 pl-3 text-right">Margin</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {top_products.slice(0, 6).map((p: any) => (
                  <tr key={p.product}>
                    <td className="py-2 pr-3 truncate max-w-[240px]" title={p.product}>
                      {p.product}
                    </td>
                    <td className="py-2 px-3 text-right">{formatCurrency(p.revenue, currency)}</td>
                    <td className="py-2 pl-3 text-right">{formatPercent(p.weighted_margin_pct)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <SectionCard title="Top Loss-Making Products" subtitle="Products destroying net profit">
          {loss_making_products.length === 0 ? (
            <p className="text-xs text-slate-500">No loss-making products in the current selection.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">Product</th>
                    <th className="py-2 px-3 text-right">Revenue</th>
                    <th className="py-2 pl-3 text-right">Net Loss</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {loss_making_products.slice(0, 6).map((p: any) => (
                    <tr key={p.product}>
                      <td className="py-2 pr-3 truncate max-w-[240px]" title={p.product}>
                        {p.product}
                      </td>
                      <td className="py-2 px-3 text-right">{formatCurrency(p.revenue, currency)}</td>
                      <td className="py-2 pl-3 text-right font-semibold text-rose-500">
                        {formatCurrency(p.profit, currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </SectionCard>
      </div>
    </div>
  );
}
