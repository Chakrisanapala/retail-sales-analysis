import React, { useEffect, useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { EmptyState, ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { GlobalFilters } from '../types';

export function StatisticsPage({ filters }: { filters: GlobalFilters }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getStatistics(filters));
    } catch (e: any) {
      setError(e.message || 'Failed to load statistical lab');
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
    return <EmptyState title="Statistical Lab Unavailable" description={data?.reason || 'No records.'} />;
  }

  const decompSeries = data.decomposition?.available
    ? data.decomposition.periods.map((p: string, idx: number) => ({
        period: p,
        observed: data.decomposition.observed[idx],
        trend: data.decomposition.trend[idx],
        seasonal: data.decomposition.seasonal[idx],
      }))
    : [];

  return (
    <div className="space-y-6">
      {/* Descriptive Statistics */}
      <SectionCard title="Descriptive Statistics & 95% Confidence Intervals" subtitle="Distribution profile of numeric transaction metrics">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="py-2 pr-3">Metric</th>
                <th className="py-2 px-3 text-right">N</th>
                <th className="py-2 px-3 text-right">Mean</th>
                <th className="py-2 px-3 text-right">95% CI</th>
                <th className="py-2 px-3 text-right">Median</th>
                <th className="py-2 px-3 text-right">IQR</th>
                <th className="py-2 px-3 text-right">Std Dev</th>
                <th className="py-2 pl-3 text-right">Skewness</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {data.descriptives.map((d: any) => (
                <tr key={d.metric}>
                  <td className="py-2 pr-3 font-medium">{d.metric}</td>
                  <td className="py-2 px-3 text-right">{d.count.toLocaleString()}</td>
                  <td className="py-2 px-3 text-right">{d.mean.toFixed(2)}</td>
                  <td className="py-2 px-3 text-right text-slate-500">
                    {d.ci_95 ? `[${d.ci_95.lower}, ${d.ci_95.upper}]` : 'N/A'}
                  </td>
                  <td className="py-2 px-3 text-right">{d.median.toFixed(2)}</td>
                  <td className="py-2 px-3 text-right">{d.iqr.toFixed(2)}</td>
                  <td className="py-2 px-3 text-right">{d.std.toFixed(2)}</td>
                  <td className="py-2 pl-3 text-right">{d.skewness}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      {/* Correlations */}
      <SectionCard title="Parametric & Nonparametric Correlations" subtitle="Pearson (linear) vs Spearman (monotonic rank) correlation">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="py-2 pr-3">Variable Pair</th>
                <th className="py-2 px-3 text-right">N</th>
                <th className="py-2 px-3 text-right">Pearson r</th>
                <th className="py-2 px-3 text-right">Pearson p-value</th>
                <th className="py-2 px-3 text-right">Spearman rho</th>
                <th className="py-2 pl-3 text-right">Spearman p-value</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {data.correlations.map((c: any) => (
                <tr key={c.pair}>
                  <td className="py-2 pr-3 font-medium">{c.pair}</td>
                  <td className="py-2 px-3 text-right">{c.n.toLocaleString()}</td>
                  <td className="py-2 px-3 text-right font-semibold">{c.pearson_r}</td>
                  <td className="py-2 px-3 text-right">{c.pearson_p}</td>
                  <td className="py-2 px-3 text-right font-semibold">{c.spearman_rho}</td>
                  <td className="py-2 pl-3 text-right">{c.spearman_p}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>

      {/* Hypothesis Tests */}
      <div className="space-y-4">
        {data.hypothesis_tests.map((t: any) => (
          <SectionCard key={t.id} title={t.test_name} subtitle={t.business_question}>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div><strong>Null Hypothesis (H0):</strong> {t.null_hypothesis}</div>
              <div><strong>Alternative Hypothesis (H1):</strong> {t.alternative_hypothesis}</div>
              <div><strong>Sample Size:</strong> {t.sample_size}</div>
              <div><strong>Test Statistic:</strong> {t.test_statistic}</div>
              <div><strong>P-value:</strong> <span className="font-semibold text-sky-500">{t.p_value}</span></div>
              <div><strong>Effect Size:</strong> <span className="font-semibold text-teal-500">{t.effect_size}</span></div>
              <div className="md:col-span-2"><strong>Assumptions:</strong> {t.assumptions}</div>
              <div className="md:col-span-2 rounded-lg bg-slate-100 dark:bg-slate-800/70 p-2.5">
                <strong>Plain-English Interpretation:</strong> {t.interpretation}
              </div>
              <div className="md:col-span-2 text-slate-500">
                <strong>Limitations:</strong> {t.limitations}
              </div>
            </div>
          </SectionCard>
        ))}
      </div>

      {/* Seasonal Decomposition */}
      {data.decomposition?.available && (
        <SectionCard title="Additive Time-Series Decomposition (Trend vs Observed)" subtitle="12-month seasonal decomposition of monthly sales">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={decompSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} minTickGap={24} />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }} />
                <Line type="monotone" dataKey="observed" name="Observed Sales" stroke="#64748b" dot={false} strokeWidth={1.5} />
                <Line type="monotone" dataKey="trend" name="Underlying Trend" stroke="#0284c7" dot={false} strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>
      )}
    </div>
  );
}
