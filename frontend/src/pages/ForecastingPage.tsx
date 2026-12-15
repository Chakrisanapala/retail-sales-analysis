import React, { useEffect, useState } from 'react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Award } from 'lucide-react';
import { EmptyState, ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { DatasetInfo } from '../types';
import { formatCurrency } from '../utils/format';

export function ForecastingPage({ datasetInfo, currency }: { datasetInfo: DatasetInfo | null; currency: string }) {
  const [horizon, setHorizon] = useState(6);
  const [testMonths, setTestMonths] = useState(6);
  const [category, setCategory] = useState('');
  const [region, setRegion] = useState('');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const run = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.runForecast({
        horizon_months: horizon,
        test_months: testMonths,
        category: category || null,
        region: region || null,
      });
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Failed to run forecasting');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    run();
  }, [horizon, testMonths, category, region, datasetInfo?.dataset_id]);

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorBanner message={error} onRetry={run} />;
  if (!data?.available) {
    return <EmptyState title="Forecasting Unavailable" description={data?.reason || 'Need >=12 months.'} />;
  }

  const chartData = [
    ...data.historical.map((h: any) => ({
      period: h.period,
      actual: h.actual,
      backtest_pred: h.backtest_pred,
    })),
    ...data.forecast.map((f: any) => ({
      period: f.period,
      forecast: f.forecast,
      band_80: [f.lower_80, f.upper_80],
    })),
  ];

  return (
    <div className="space-y-6">
      <SectionCard
        title="Forecasting Configuration & Chronological Split"
        subtitle={`Train: ${data.split_summary.train_range} (${data.split_summary.train_months}m) · Test: ${data.split_summary.test_range} (${data.split_summary.test_months}m)`}
      >
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs text-slate-500 mb-1">Forecast Horizon (Months)</label>
            <select
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs"
            >
              {[3, 6, 9, 12].map((m) => (
                <option key={m} value={m}>{m} Months</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-500 mb-1">Backtest Window (Months)</label>
            <select
              value={testMonths}
              onChange={(e) => setTestMonths(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs"
            >
              {[3, 6, 9, 12].map((m) => (
                <option key={m} value={m}>{m} Months</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-500 mb-1">Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs"
            >
              <option value="">All Categories</option>
              {datasetInfo?.filter_options.categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-500 mb-1">Region</label>
            <select
              value={region}
              onChange={(e) => setRegion(e.target.value)}
              className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs"
            >
              <option value="">All Regions</option>
              {datasetInfo?.filter_options.regions.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>
        </div>
      </SectionCard>

      <SectionCard
        title={`Sales Forecast (${data.best_model} selected by lowest test WAPE)`}
        subtitle="Historical actuals, chronological backtest predictions, and future forecast with 80% uncertainty band"
      >
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
              <XAxis dataKey="period" tick={{ fontSize: 11 }} minTickGap={20} />
              <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }}
                formatter={(v: any) =>
                  Array.isArray(v)
                    ? `${formatCurrency(v[0], currency)} – ${formatCurrency(v[1], currency)}`
                    : formatCurrency(Number(v), currency)
                }
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Area type="monotone" dataKey="band_80" name="80% Uncertainty Band" stroke="none" fill="#0284c7" fillOpacity={0.18} />
              <Line type="monotone" dataKey="actual" name="Actual Sales" stroke="#94a3b8" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="backtest_pred" name="Backtest Prediction" stroke="#f59e0b" strokeWidth={2} strokeDasharray="4 4" dot={false} />
              <Line type="monotone" dataKey="forecast" name="Future Forecast" stroke="#0284c7" strokeWidth={2.5} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Model Backtesting Leaderboard" subtitle="Evaluated strictly on held-out chronological test window">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="py-2 pr-3">Model</th>
                <th className="py-2 px-3 text-right">MAE</th>
                <th className="py-2 px-3 text-right">RMSE</th>
                <th className="py-2 pl-3 text-right">WAPE %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {data.leaderboard.map((m: any) => (
                <tr key={m.model}>
                  <td className="py-2 pr-3 font-medium flex items-center gap-1.5">
                    {m.model === data.best_model && <Award className="h-3.5 w-3.5 text-emerald-500" />}
                    {m.model}
                  </td>
                  <td className="py-2 px-3 text-right">{formatCurrency(m.mae, currency)}</td>
                  <td className="py-2 px-3 text-right">{formatCurrency(m.rmse, currency)}</td>
                  <td className="py-2 pl-3 text-right font-semibold">{m.wape_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </SectionCard>

        <SectionCard title="Forecasted Monthly Values & Limitations">
          <table className="w-full text-xs text-left mb-4">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="py-2 pr-3">Period</th>
                <th className="py-2 px-3 text-right">Point Forecast</th>
                <th className="py-2 pl-3 text-right">80% Interval</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {data.forecast.map((f: any) => (
                <tr key={f.period}>
                  <td className="py-2 pr-3 font-medium">{f.period}</td>
                  <td className="py-2 px-3 text-right font-semibold">{formatCurrency(f.forecast, currency)}</td>
                  <td className="py-2 pl-3 text-right text-slate-500">
                    {formatCurrency(f.lower_80, currency)} – {formatCurrency(f.upper_80, currency)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <ul className="space-y-1 text-[11px] text-slate-500">
            {data.limitations.map((l: string, i: number) => (
              <li key={i}>• {l}</li>
            ))}
          </ul>
        </SectionCard>
      </div>
    </div>
  );
}
