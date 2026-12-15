import React, { useEffect, useState } from 'react';
import { Download, Play } from 'lucide-react';
import { ErrorBanner, LoadingSkeleton, SectionCard } from '../components/States';
import { api } from '../services/api';

export function SqlWorkspacePage() {
  const [schema, setSchema] = useState<any>(null);
  const [examples, setExamples] = useState<any[]>([]);
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<any>(null);
  const [sqlError, setSqlError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [s, ex] = await Promise.all([api.getSqlSchema(), api.getSqlExamples()]);
        setSchema(s);
        setExamples(ex.queries || []);
        if (ex.queries?.length) {
          setQuery(ex.queries[0].sql);
        }
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const runQuery = async (sqlText = query) => {
    setRunning(true);
    setSqlError(null);
    try {
      const res = await api.executeSql(sqlText, 500);
      setResult(res);
    } catch (e: any) {
      setSqlError(e.message || 'SQL execution failed');
      setResult(null);
    } finally {
      setRunning(false);
    }
  };

  const downloadCsv = () => {
    if (!result?.rows?.length) return;
    const cols = result.columns;
    const lines = [
      cols.join(','),
      ...result.rows.map((r: any) =>
        cols.map((c: string) => JSON.stringify(r[c] ?? '')).join(',')
      ),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'retailiq_sql_result.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingSkeleton />;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Schema & Saved Queries */}
        <SectionCard
          title="DuckDB Schema & 20 Saved Queries"
          subtitle={`Table: ${schema?.table_name} (${schema?.row_count?.toLocaleString()} rows)`}
          className="lg:col-span-1"
        >
          <div className="space-y-4">
            <div>
              <div className="text-[11px] font-semibold uppercase text-slate-400 mb-1.5">Saved Analytical Queries</div>
              <select
                aria-label="Saved SQL queries"
                onChange={(e) => {
                  const q = examples.find((x) => x.id === e.target.value);
                  if (q) {
                    setQuery(q.sql);
                    runQuery(q.sql);
                  }
                }}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1.5 text-xs"
              >
                {examples.map((q) => (
                  <option key={q.id} value={q.id}>{q.title}</option>
                ))}
              </select>
            </div>

            <div>
              <div className="text-[11px] font-semibold uppercase text-slate-400 mb-1.5">Columns</div>
              <div className="max-h-72 overflow-y-auto space-y-1 text-[11px]">
                {schema?.columns?.map((c: any) => (
                  <div key={c.name} className="flex justify-between rounded px-2 py-1 bg-slate-100 dark:bg-slate-800/60">
                    <span className="font-mono font-medium">{c.name}</span>
                    <span className="text-slate-400">{c.dtype}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </SectionCard>

        {/* Editor & Results */}
        <SectionCard
          title="Read-Only SQL Query Editor (DuckDB)"
          subtitle="Sandboxed SELECT / CTE execution · External file/network access disabled · Max 1,000 rows"
          className="lg:col-span-3"
          action={
            <div className="flex items-center gap-2">
              {result?.rows?.length > 0 && (
                <button
                  onClick={downloadCsv}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                >
                  <Download className="h-3.5 w-3.5" />
                  Export CSV
                </button>
              )}
              <button
                onClick={() => runQuery()}
                disabled={running}
                className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-white px-3 py-1.5 text-xs font-medium disabled:opacity-50 cursor-pointer"
              >
                <Play className="h-3.5 w-3.5" />
                {running ? 'Running...' : 'Run Query'}
              </button>
            </div>
          }
        >
          <textarea
            aria-label="SQL query editor"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            rows={8}
            spellCheck={false}
            className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-950 text-slate-100 font-mono text-xs p-3 focus:outline-none focus:ring-2 focus:ring-sky-500"
          />

          {sqlError && <div className="mt-3"><ErrorBanner message={sqlError} /></div>}

          {result && (
            <div className="mt-4 space-y-2">
              <div className="text-xs text-slate-500">
                Returned <strong>{result.row_count}</strong> rows in <strong>{result.execution_time_ms} ms</strong>
              </div>
              <div className="overflow-x-auto max-h-80 border border-slate-200 dark:border-slate-800 rounded-lg">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-300 sticky top-0">
                    <tr>
                      {result.columns.map((c: string) => (
                        <th key={c} className="py-2 px-3 font-mono">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                    {result.rows.map((row: any, i: number) => (
                      <tr key={i}>
                        {result.columns.map((c: string) => (
                          <td key={c} className="py-1.5 px-3 whitespace-nowrap">
                            {row[c] !== null && row[c] !== undefined ? String(row[c]) : '—'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </SectionCard>
      </div>
    </div>
  );
}
