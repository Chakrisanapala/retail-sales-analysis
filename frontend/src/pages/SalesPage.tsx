import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download } from 'lucide-react';
import { ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { GlobalFilters } from '../types';
import { formatCurrency, formatPercent } from '../utils/format';

export function SalesPage({ filters, currency }: { filters: GlobalFilters; currency: string }) {
  const [granularity, setGranularity] = useState<'D' | 'W' | 'M' | 'Q'>('M');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getSales(filters, granularity));
    } catch (e: any) {
      setError(e.message || 'Failed to load sales intelligence');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filters, granularity]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <SectionCard
        title="Multi-Granularity Revenue Trend"
        subtitle="Switch between Daily, Weekly, Monthly, and Quarterly views"
        action={
          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-lg border border-slate-300 dark:border-slate-700 p-0.5">
              {(['D', 'W', 'M', 'Q'] as const).map((g) => (
                <button
                  key={g}
                  onClick={() => setGranularity(g)}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium cursor-pointer ${
                    granularity === g
                      ? 'bg-sky-600 text-white'
                      : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  {g}
                </button>
              ))}
            </div>
            <a
              href={api.getReportDownloadUrl('csv', filters)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <Download className="h-3.5 w-3.5" />
              CSV
            </a>
          </div>
        }
      >
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data.trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
              <XAxis dataKey="period" tick={{ fontSize: 11 }} minTickGap={25} />
              <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                formatter={(v: any) => formatCurrency(Number(v), currency)}
              />
              <Line type="monotone" dataKey="revenue" name="Revenue" stroke="#0284c7" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Calendar Month Seasonality" subtitle="Aggregated revenue by month across filtered years">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.seasonality}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(v: any) => formatCurrency(Number(v), currency)}
                />
                <Bar dataKey="revenue" name="Revenue" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Order Value Distribution" subtitle="Unique orders grouped by gross order size">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.order_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                />
                <Bar dataKey="orders" name="Orders" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      <SectionCard title="Sub-Category Performance Breakdown" subtitle="Revenue, profit, and weighted margin">
        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 sticky top-0 bg-white dark:bg-slate-900">
              <tr>
                <th className="py-2 pr-3">Category</th>
                <th className="py-2 px-3">Sub-Category</th>
                <th className="py-2 px-3 text-right">Revenue</th>
                <th className="py-2 px-3 text-right">Profit</th>
                <th className="py-2 px-3 text-right">Weighted Margin</th>
                <th className="py-2 pl-3 text-right">Units</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {data.subcategories.map((s: any) => (
                <tr key={`${s.category}-${s.sub_category}`}>
                  <td className="py-2 pr-3 text-slate-500">{s.category}</td>
                  <td className="py-2 px-3 font-medium">{s.sub_category}</td>
                  <td className="py-2 px-3 text-right">{formatCurrency(s.revenue, currency)}</td>
                  <td className={`py-2 px-3 text-right ${s.profit !== null && s.profit < 0 ? 'text-rose-500 font-semibold' : ''}`}>
                    {formatCurrency(s.profit, currency)}
                  </td>
                  <td className="py-2 px-3 text-right">{formatPercent(s.weighted_margin_pct)}</td>
                  <td className="py-2 pl-3 text-right">{s.units.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
