import type { DatasetInfo, GlobalFilters } from '../types';

const BASE = import.meta.env.VITE_API_BASE_URL || '';

function buildFilterQuery(filters?: GlobalFilters, extra?: Record<string, string>): string {
  const params = new URLSearchParams();
  if (filters?.startDate) params.set('start_date', filters.startDate);
  if (filters?.endDate) params.set('end_date', filters.endDate);
  if (filters?.categories.length) params.set('categories', filters.categories.join(','));
  if (filters?.regions.length) params.set('regions', filters.regions.join(','));
  if (filters?.segments.length) params.set('segments', filters.segments.join(','));
  if (extra) {
    Object.entries(extra).forEach(([k, v]) => params.set(k, v));
  }
  const qs = params.toString();
  return qs ? `?${qs}` : '';
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {
      // ignore non-json error
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDatasetInfo: () => requestJson<DatasetInfo>('/api/dataset/info'),
  switchDataset: (datasetId: string) =>
    requestJson<DatasetInfo>('/api/dataset/switch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dataset_id: datasetId }),
    }),
  uploadDataset: async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return requestJson<any>('/api/dataset/upload', { method: 'POST', body: form });
  },
  getDataQuality: () => requestJson<any>('/api/dataset/quality'),
  getExecutive: (filters: GlobalFilters) =>
    requestJson<any>(`/api/analytics/executive${buildFilterQuery(filters)}`),
  getSales: (filters: GlobalFilters, granularity: string) =>
    requestJson<any>(`/api/analytics/sales${buildFilterQuery(filters, { granularity })}`),
  getCustomers: (filters: GlobalFilters) =>
    requestJson<any>(`/api/analytics/customers${buildFilterQuery(filters)}`),
  getProducts: (filters: GlobalFilters) =>
    requestJson<any>(`/api/analytics/products${buildFilterQuery(filters)}`),
  getPricing: (filters: GlobalFilters) =>
    requestJson<any>(`/api/analytics/pricing${buildFilterQuery(filters)}`),
  simulatePricing: (payload: {
    category: string | null;
    region: string | null;
    target_discount_pct: number;
    assumed_volume_change_pct: number;
  }) =>
    requestJson<any>('/api/analytics/pricing/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getStatistics: (filters: GlobalFilters) =>
    requestJson<any>(`/api/analytics/statistics${buildFilterQuery(filters)}`),
  runForecast: (payload: {
    horizon_months: number;
    test_months: number;
    category: string | null;
    region: string | null;
  }) =>
    requestJson<any>('/api/forecasting/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getLossRiskSummary: () => requestJson<any>('/api/ml/loss-risk/summary'),
  predictLossRisk: (payload: any) =>
    requestJson<any>('/api/ml/loss-risk/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getSqlSchema: () => requestJson<any>('/api/sql/schema'),
  getSqlExamples: () => requestJson<{ queries: any[] }>('/api/sql/examples'),
  executeSql: (query: string, limit = 500) =>
    requestJson<any>('/api/sql/execute', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, limit }),
    }),
  askAiAnalyst: (question: string, filters: GlobalFilters) =>
    requestJson<any>('/api/ai/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question,
        filters: {
          start_date: filters.startDate || null,
          end_date: filters.endDate || null,
          categories: filters.categories,
          regions: filters.regions,
          segments: filters.segments,
        },
      }),
    }),
  getReportDownloadUrl: (format: 'csv' | 'excel' | 'pdf', filters: GlobalFilters) =>
    `${BASE}/api/reports/export${buildFilterQuery(filters, { format })}`,
};
