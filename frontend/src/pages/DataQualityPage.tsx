import React, { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { KpiCard } from '../components/KpiCard';
import { ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';

export function DataQualityPage({ datasetId }: { datasetId?: string }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getDataQuality());
    } catch (e: any) {
      setError(e.message || 'Failed to load data quality report');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [datasetId]);

  const downloadReport = () => {
    if (!data) return;
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'retailiq_data_quality_report.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingSkeleton />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Raw Records" value={data.raw_records.toLocaleString()} sublabel={data.dataset_type} />
        <KpiCard label="Clean Records" value={data.clean_records.toLocaleString()} sublabel={`${data.date_coverage.min_date} to ${data.date_coverage.max_date}`} />
        <KpiCard label="Duplicate Rows" value={data.duplicate_rows.toLocaleString()} />
        <KpiCard
          label="Negative Sales (Returns)"
          value={data.negative_sales_records.toLocaleString()}
          sublabel={`${data.negative_profit_records.toLocaleString()} negative profit lines`}
        />
      </div>

      <SectionCard
        title="Data Quality & Validation Summary"
        subtitle={`Source: ${data.source}`}
        action={
          <button
            onClick={downloadReport}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
          >
            <Download className="h-3.5 w-3.5" />
            Download Quality JSON
          </button>
        }
      >
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 text-xs">
          <div>
            <h3 className="font-semibold mb-2">Cleaning Operations Applied</h3>
            <ul className="space-y-1.5 text-slate-600 dark:text-slate-300">
              {data.cleaning_operations.map((op: string, i: number) => (
                <li key={i}>• {op}</li>
              ))}
            </ul>
            {data.unsupported_capabilities.length > 0 && (
              <div className="mt-4">
                <h3 className="font-semibold text-amber-500 mb-1">Unsupported Capabilities</h3>
                <p className="text-slate-500">{data.unsupported_capabilities.join(', ')}</p>
              </div>
            )}
          </div>

          <div>
            <h3 className="font-semibold mb-2">IQR Outlier Diagnostics</h3>
            <div className="space-y-2">
              {Object.entries(data.outliers_iqr || {}).map(([col, info]: [string, any]) => (
                <div key={col} className="rounded-lg bg-slate-100 dark:bg-slate-800/60 p-2.5 flex justify-between">
                  <span><strong>{col}</strong> (bounds [{info.iqr_lower}, {info.iqr_upper}])</span>
                  <span>{info.outlier_count.toLocaleString()} ({info.outlier_pct}%)</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </SectionCard>

      <SectionCard title="Column Completeness & Detected Data Types">
        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500 sticky top-0 bg-white dark:bg-slate-900">
              <tr>
                <th className="py-2 pr-3">Column</th>
                <th className="py-2 px-3">Detected Type</th>
                <th className="py-2 pl-3 text-right">Completeness %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
              {Object.keys(data.detected_dtypes).map((col) => (
                <tr key={col}>
                  <td className="py-2 pr-3 font-mono font-medium">{col}</td>
                  <td className="py-2 px-3 text-slate-500">{data.detected_dtypes[col]}</td>
                  <td className="py-2 pl-3 text-right font-semibold">{data.column_completeness_pct[col]}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SectionCard>
    </div>
  );
}
