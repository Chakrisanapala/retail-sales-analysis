import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { KpiCard } from '../components/KpiCard';
import { EmptyState, ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { DatasetInfo, GlobalFilters } from '../types';
import { formatCurrency, formatNumber, formatPercent } from '../utils/format';

export function PricingPage({
  filters,
  currency,
  datasetInfo,
}: {
  filters: GlobalFilters;
  currency: string;
  datasetInfo: DatasetInfo | null;
}) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Simulator state
  const [simCategory, setSimCategory] = useState<string>('');
  const [simRegion, setSimRegion] = useState<string>('');
  const [targetDiscount, setTargetDiscount] = useState<number>(15);
  const [volumeChange, setVolumeChange] = useState<number>(0);
  const [simResult, setSimResult] = useState<any>(null);
  const [simLoading, setSimLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getPricing(filters));
    } catch (e: any) {
      setError(e.message || 'Failed to load pricing intelligence');
    } finally {
      setLoading(false);
    }
  };

  const runSim = async () => {
    setSimLoading(true);
    try {
      const res = await api.simulatePricing({
        category: simCategory || null,
        region: simRegion || null,
        target_discount_pct: targetDiscount,
        assumed_volume_change_pct: volumeChange,
      });
      setSimResult(res);
    } finally {
      setSimLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filters]);

  useEffect(() => {
    runSim();
  }, [simCategory, simRegion, targetDiscount, volumeChange]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data?.available) {
    return <EmptyState title="Pricing Intelligence Unavailable" description={data?.reason || 'Insufficient data.'} />;
  }

  const { summary, discount_bands, category_profitability, methodology_note } = data;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Average Discount" value={formatPercent(summary.avg_discount_pct)} />
        <KpiCard
          label="Loss-Making Line Items"
          value={formatNumber(summary.total_loss_lines)}
          tone="warning"
        />
        <KpiCard
          label="Total Negative Profit"
          value={formatCurrency(summary.total_loss_amount, currency)}
          tone="negative"
        />
        <KpiCard
          label="Discounted Loss Leakage"
          value={formatCurrency(summary.discounted_loss_amount, currency)}
          sublabel={`${formatNumber(summary.discounted_loss_lines)} discounted loss lines`}
          tone="negative"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Weighted Margin % by Discount Band" subtitle="Clear margin erosion at higher discount tiers">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={discount_bands}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="band" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} unit="%" />
                <ReferenceLine y={0} stroke="#64748b" />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(v: any) => `${Number(v).toFixed(2)}%`}
                />
                <Bar dataKey="weighted_margin_pct" name="Weighted Margin %" radius={[4, 4, 0, 0]}>
                  {discount_bands.map((b: any, i: number) => (
                    <Cell key={i} fill={(b.weighted_margin_pct || 0) >= 0 ? '#0d9488' : '#e11d48'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Discount Band Loss Rate (%)" subtitle="Share of transactions generating negative profit">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={discount_bands}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="band" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} unit="%" domain={[0, 100]} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                  formatter={(v: any) => `${Number(v).toFixed(1)}%`}
                />
                <Bar dataKey="loss_rate_pct" name="Loss Rate %" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      </div>

      {/* What-If Simulator */}
      <SectionCard
        title="Interactive What-If Pricing & Break-Even Simulator"
        subtitle="Explore profit impact under alternative discount caps and user-assumed volume changes"
      >
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-5">
          <div>
            <label className="block text-xs text-slate-500 mb-1">Category Scope</label>
            <select
              value={simCategory}
              onChange={(e) => setSimCategory(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs"
            >
              <option value="">All Categories</option>
              {datasetInfo?.filter_options.categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-500 mb-1">Region Scope</label>
            <select
              value={simRegion}
              onChange={(e) => setSimRegion(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs"
            >
              <option value="">All Regions</option>
              {datasetInfo?.filter_options.regions.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-500 mb-1">
              Target Avg Discount: <strong>{targetDiscount}%</strong>
            </label>
            <input
              type="range"
              min={0}
              max={60}
              step={1}
              value={targetDiscount}
              onChange={(e) => setTargetDiscount(Number(e.target.value))}
              className="w-full accent-sky-600"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-500 mb-1">
              Assumed Volume Change: <strong>{volumeChange > 0 ? `+${volumeChange}` : volumeChange}%</strong>
            </label>
            <input
              type="range"
              min={-30}
              max={40}
              step={2}
              value={volumeChange}
              onChange={(e) => setVolumeChange(Number(e.target.value))}
              className="w-full accent-sky-600"
            />
          </div>
        </div>

        {simResult?.available && (
          <div className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
              <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">
                <div className="text-[11px] text-slate-500">Current Profit</div>
                <div className="text-base font-bold">{formatCurrency(simResult.current.profit, currency)}</div>
                <div className="text-[11px] text-slate-500">Margin {formatPercent(simResult.current.weighted_margin_pct)}</div>
              </div>
              <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">
                <div className="text-[11px] text-slate-500">Simulated Profit</div>
                <div className="text-base font-bold">{formatCurrency(simResult.simulated.profit, currency)}</div>
                <div className="text-[11px] text-slate-500">Margin {formatPercent(simResult.simulated.weighted_margin_pct)}</div>
              </div>
              <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">
                <div className="text-[11px] text-slate-500">Net Profit Delta</div>
                <div
                  className={`text-base font-bold ${
                    simResult.simulated.profit_delta >= 0 ? 'text-emerald-500' : 'text-rose-500'
                  }`}
                >
                  {simResult.simulated.profit_delta >= 0 ? '+' : ''}
                  {formatCurrency(simResult.simulated.profit_delta, currency)}
                </div>
              </div>
              <div className="rounded-lg bg-slate-100 dark:bg-slate-800/70 p-3">
                <div className="text-[11px] text-slate-500">Implied Break-Even Discount</div>
                <div className="text-base font-bold text-sky-500">
                  {formatPercent(simResult.break_even_discount_pct)}
                </div>
              </div>
            </div>
            <p className="text-[11px] text-slate-500">
              {simLoading ? 'Updating...' : simResult.assumptions.join(' ')} {methodology_note}
            </p>
          </div>
        )}
      </SectionCard>

      {/* Category Margin Comparison Table */}
      <SectionCard title="Category Margin: Full-Price vs High-Discount (>=20%)">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="py-2 pr-3">Category</th>
                <th className="py-2 px-3 text-right">Avg Discount</th>
                <th className="py-2 px-3 text-right">Overall Margin</th>
                <th className="py-2 px-3 text-right">0%-Discount Margin</th>
                <th className="py-2 pl-3 text-right">&gt;=20%-Discount Margin</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {category_profitability.map((c: any) => (
                <tr key={c.category}>
                  <td className="py-2 pr-3 font-medium">{c.category}</td>
                  <td className="py-2 px-3 text-right">{formatPercent(c.avg_discount_pct)}</td>
                  <td className="py-2 px-3 text-right">{formatPercent(c.weighted_margin_pct)}</td>
                  <td className="py-2 px-3 text-right text-emerald-500 font-medium">
                    {formatPercent(c.zero_disc_margin_pct)}
                  </td>
                  <td className="py-2 pl-3 text-right text-rose-500 font-medium">
                    {formatPercent(c.high_disc_margin_pct)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
