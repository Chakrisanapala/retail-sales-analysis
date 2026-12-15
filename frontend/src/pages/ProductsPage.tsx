import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts';
import { KpiCard } from '../components/KpiCard';
import { EmptyState, ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { GlobalFilters } from '../types';
import { formatCurrency, formatNumber, formatPercent } from '../utils/format';

export function ProductsPage({ filters, currency }: { filters: GlobalFilters; currency: string }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getProducts(filters));
    } catch (e: any) {
      setError(e.message || 'Failed to load product intelligence');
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
    return <EmptyState title="Product Intelligence Unavailable" description={data?.reason || 'Insufficient data.'} />;
  }

  const { summary, top_by_revenue, loss_makers, matrix, discount_distribution, market_basket_rules } = data;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Unique Products" value={formatNumber(summary.unique_products)} />
        <KpiCard label="Top 10 Revenue Share" value={formatPercent(summary.top_10_revenue_share_pct)} />
        <KpiCard
          label="Loss-Making Products"
          value={formatNumber(summary.loss_making_product_count)}
          tone={summary.loss_making_product_count > 0 ? 'warning' : 'default'}
        />
        <KpiCard label="Return / Negative Sales Lines" value={formatNumber(summary.return_lines)} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Product Performance Matrix" subtitle="Revenue vs Weighted Margin % (top 60 products)">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis
                  type="number"
                  dataKey="revenue"
                  name="Revenue"
                  tick={{ fontSize: 11 }}
                  tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                />
                <YAxis type="number" dataKey="weighted_margin_pct" name="Margin %" unit="%" tick={{ fontSize: 11 }} />
                <ZAxis type="number" dataKey="units" range={[40, 260]} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(v: any, name: any) =>
                    name === 'Revenue' ? formatCurrency(Number(v), currency) : `${v}%`
                  }
                />
                <Scatter name="Products" data={matrix} fill="#0284c7" fillOpacity={0.7} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Discount Rate Distribution" subtitle="Transaction line items by discount tier">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={discount_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="band" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                />
                <Bar dataKey="line_items" name="Line Items" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      {/* Market Basket Rules */}
      <SectionCard
        title="Market-Basket Co-Occurrence Rules"
        subtitle="Sub-category pairs frequently purchased together in the same Order_ID"
      >
        {market_basket_rules.length === 0 ? (
          <p className="text-xs text-slate-500">Insufficient multi-item orders for market-basket association rules.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                <tr>
                  <th className="py-2 pr-3">Antecedent</th>
                  <th className="py-2 px-3">Consequent</th>
                  <th className="py-2 px-3 text-right">Co-Occurrences</th>
                  <th className="py-2 px-3 text-right">Support</th>
                  <th className="py-2 px-3 text-right">Confidence</th>
                  <th className="py-2 pl-3 text-right">Lift</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {market_basket_rules.map((r: any, idx: number) => (
                  <tr key={idx}>
                    <td className="py-2 pr-3 font-medium">{r.antecedent}</td>
                    <td className="py-2 px-3 font-medium">{r.consequent}</td>
                    <td className="py-2 px-3 text-right">{r.co_occurrences}</td>
                    <td className="py-2 px-3 text-right">{formatPercent(r.support_pct)}</td>
                    <td className="py-2 px-3 text-right">{formatPercent(r.confidence_pct)}</td>
                    <td className="py-2 pl-3 text-right font-semibold text-sky-500">{r.lift}x</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

      {/* Top & Loss Makers */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Top 15 Products by Revenue">
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 sticky top-0 bg-white dark:bg-slate-900">
                <tr>
                  <th className="py-2 pr-3">Product</th>
                  <th className="py-2 px-3 text-right">Revenue</th>
                  <th className="py-2 pl-3 text-right">Margin</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {top_by_revenue.map((p: any) => (
                  <tr key={p.product}>
                    <td className="py-2 pr-3 truncate max-w-[240px]" title={p.product}>{p.product}</td>
                    <td className="py-2 px-3 text-right">{formatCurrency(p.revenue, currency)}</td>
                    <td className="py-2 pl-3 text-right">{formatPercent(p.weighted_margin_pct)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        <SectionCard title="Top 15 Loss-Making Products">
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 sticky top-0 bg-white dark:bg-slate-900">
                <tr>
                  <th className="py-2 pr-3">Product</th>
                  <th className="py-2 px-3 text-right">Avg Disc</th>
                  <th className="py-2 pl-3 text-right">Net Loss</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {loss_makers.map((p: any) => (
                  <tr key={p.product}>
                    <td className="py-2 pr-3 truncate max-w-[240px]" title={p.product}>{p.product}</td>
                    <td className="py-2 px-3 text-right">{formatPercent(p.avg_discount_pct, 1)}</td>
                    <td className="py-2 pl-3 text-right font-semibold text-rose-500">{formatCurrency(p.profit, currency)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>
      </div>
    </div>
  );
}
