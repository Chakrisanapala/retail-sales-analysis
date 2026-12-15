import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, ShieldAlert } from 'lucide-react';
import { EmptyState, ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';
import type { DatasetInfo } from '../types';

export function LossRiskPage({ datasetInfo }: { datasetInfo: DatasetInfo | null }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Inference form
  const [category, setCategory] = useState('Furniture');
  const [subCategory, setSubCategory] = useState('Tables');
  const [segment, setSegment] = useState('Consumer');
  const [region, setRegion] = useState('Central');
  const [shipMode, setShipMode] = useState('Standard Class');
  const [sales, setSales] = useState(450);
  const [quantity, setQuantity] = useState(3);
  const [discount, setDiscount] = useState(0.3);
  const [orderMonth, setOrderMonth] = useState(11);
  const [pred, setPred] = useState<any>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getLossRiskSummary();
      setData(res);
      if (res?.options) {
        if (res.options.Category?.length) setCategory(res.options.Category[0]);
        if (res.options.Sub_Category?.length) setSubCategory(res.options.Sub_Category[0]);
        if (res.options.Segment?.length) setSegment(res.options.Segment[0]);
        if (res.options.Region?.length) setRegion(res.options.Region[0]);
        if (res.options.Ship_Mode?.length) setShipMode(res.options.Ship_Mode[0]);
      }
    } catch (e: any) {
      setError(e.message || 'Failed to load loss-risk ML module');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [datasetInfo?.dataset_id]);

  const runPredict = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.predictLossRisk({
      category,
      sub_category: subCategory,
      segment,
      region,
      ship_mode: shipMode,
      sales,
      quantity,
      discount,
      order_month: orderMonth,
    });
    setPred(res);
  };

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data?.available) {
    return <EmptyState title="Loss-Risk ML Unavailable" description={data?.reason || 'Missing Profit/Discount.'} />;
  }

  return (
    <div className="space-y-6">
      {data.is_synthetic_warning && (
        <div className="flex items-start gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-700 dark:text-amber-300">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{data.warning_message}</span>
        </div>
      )}

      <SectionCard
        title="Model Comparison (Chronological 80/20 Evaluation)"
        subtitle={`${data.split_info.strategy} · Train: ${data.split_info.train_rows.toLocaleString()} rows · Test: ${data.split_info.test_rows.toLocaleString()} rows`}
      >
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
              <tr>
                <th className="py-2 pr-3">Model</th>
                <th className="py-2 px-3 text-right">Threshold</th>
                <th className="py-2 px-3 text-right">Precision</th>
                <th className="py-2 px-3 text-right">Recall</th>
                <th className="py-2 px-3 text-right">F1</th>
                <th className="py-2 px-3 text-right">ROC-AUC</th>
                <th className="py-2 px-3 text-right">PR-AUC</th>
                <th className="py-2 pl-3 text-right">Brier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {data.models.map((m: any) => (
                <tr key={m.model}>
                  <td className="py-2 pr-3 font-medium">{m.model}</td>
                  <td className="py-2 px-3 text-right">{m.threshold}</td>
                  <td className="py-2 px-3 text-right">{m.precision}</td>
                  <td className="py-2 px-3 text-right">{m.recall}</td>
                  <td className="py-2 px-3 text-right font-semibold">{m.f1_score}</td>
                  <td className="py-2 px-3 text-right font-semibold text-sky-500">{m.roc_auc}</td>
                  <td className="py-2 px-3 text-right">{m.pr_auc}</td>
                  <td className="py-2 pl-3 text-right">{m.brier_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="mt-3 text-[11px] text-slate-500">
          <strong>Leakage Prevention:</strong> Excluded post-outcome columns ({data.excluded_leakage_columns.join(', ')}).
        </div>
      </SectionCard>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Permutation Feature Importance (Test Set ROC-AUC)" subtitle={`Best Model: ${data.best_model}`}>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.permutation_importance} layout="vertical" margin={{ left: 20, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" tick={{ fontSize: 11 }} width={100} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="importance" name="AUC Drop" fill="#0284c7" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard title="Interactive Pre-Order Loss-Risk Predictor" subtitle="Score a candidate order before approving discount">
          <form onSubmit={runPredict} className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-slate-500 mb-1">Category</label>
              <select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5">
                {(data.options.Category || []).map((o: string) => <option key={o} value={o}>{o}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Sub-Category</label>
              <select value={subCategory} onChange={(e) => setSubCategory(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5">
                {(data.options.Sub_Category || []).map((o: string) => <option key={o} value={o}>{o}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Region</label>
              <select value={region} onChange={(e) => setRegion(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5">
                {(data.options.Region || []).map((o: string) => <option key={o} value={o}>{o}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Segment</label>
              <select value={segment} onChange={(e) => setSegment(e.target.value)} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5">
                {(data.options.Segment || []).map((o: string) => <option key={o} value={o}>{o}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Sales ($)</label>
              <input type="number" min={1} step={10} value={sales} onChange={(e) => setSales(Number(e.target.value))} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5" />
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Discount (0.0 – 0.8)</label>
              <input type="number" min={0} max={0.8} step={0.05} value={discount} onChange={(e) => setDiscount(Number(e.target.value))} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5" />
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Quantity</label>
              <input type="number" min={1} max={100} value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5" />
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Order Month (1-12)</label>
              <input type="number" min={1} max={12} value={orderMonth} onChange={(e) => setOrderMonth(Number(e.target.value))} className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5" />
            </div>
            <div className="col-span-2 pt-1">
              <button type="submit" className="w-full rounded-lg bg-sky-600 hover:bg-sky-500 text-white py-2 font-medium cursor-pointer">
                Predict Order Loss Risk
              </button>
            </div>
          </form>

          {pred?.available && (
            <div className="mt-4 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 p-3 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <ShieldAlert className={`h-5 w-5 ${pred.predicted_loss ? 'text-rose-500' : 'text-emerald-500'}`} />
                <div>
                  <div className="text-xs font-semibold">
                    Risk Band: <span className={pred.predicted_loss ? 'text-rose-500' : 'text-emerald-500'}>{pred.risk_band}</span>
                  </div>
                  <div className="text-[11px] text-slate-500">Model: {pred.model_used} (threshold {pred.threshold_used})</div>
                </div>
              </div>
              <div className="text-lg font-bold">{pred.loss_probability_pct}%</div>
            </div>
          )}
        </SectionCard>
      </div>
    </div>
  );
}
