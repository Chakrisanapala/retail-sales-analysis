import React, { useRef } from 'react';
import { Filter, RotateCcw, Upload } from 'lucide-react';
import type { DatasetInfo, GlobalFilters } from '../types';

interface FilterBarProps {
  datasetInfo: DatasetInfo | null;
  filters: GlobalFilters;
  onChangeFilters: (next: GlobalFilters) => void;
  onResetFilters: () => void;
  onSwitchDataset: (id: string) => void;
  onUploadFile: (file: File) => void;
  uploading: boolean;
}

export function FilterBar({
  datasetInfo,
  filters,
  onChangeFilters,
  onResetFilters,
  onSwitchDataset,
  onUploadFile,
  uploading,
}: FilterBarProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const opts = datasetInfo?.filter_options;

  const activeCount =
    filters.categories.length +
    filters.regions.length +
    filters.segments.length +
    (filters.startDate && filters.startDate !== opts?.min_date ? 1 : 0) +
    (filters.endDate && filters.endDate !== opts?.max_date ? 1 : 0);

  const toggleSingle = (key: 'categories' | 'regions' | 'segments', value: string) => {
    if (!value) {
      onChangeFilters({ ...filters, [key]: [] });
      return;
    }
    onChangeFilters({ ...filters, [key]: [value] });
  };

  return (
    <header className="border-b border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-950/90 backdrop-blur px-5 py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Left: Dataset selector & upload */}
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Active dataset"
            value={datasetInfo?.dataset_id || 'superstore_real'}
            onChange={(e) => onSwitchDataset(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-slate-800 dark:text-slate-200"
          >
            {datasetInfo?.real_dataset_available && (
              <option value="superstore_real">Sample Superstore (Real Benchmark)</option>
            )}
            <option value="synthetic_demo">Synthetic Retail Demo (5,000 rows)</option>
            {datasetInfo?.dataset_id === 'uploaded' && (
              <option value="uploaded">{datasetInfo.dataset_name}</option>
            )}
          </select>

          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) onUploadFile(f);
              e.currentTarget.value = '';
            }}
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-50 cursor-pointer"
          >
            <Upload className="h-3.5 w-3.5" />
            {uploading ? 'Uploading...' : 'Upload CSV/Excel'}
          </button>

          {datasetInfo?.is_synthetic && (
            <span className="rounded-full bg-amber-500/15 border border-amber-500/30 px-2.5 py-0.5 text-[11px] font-medium text-amber-600 dark:text-amber-400">
              Synthetic Demo Mode
            </span>
          )}
        </div>

        {/* Right: Global analytical filters */}
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400 mr-1">
            <Filter className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Filters</span>
            {activeCount > 0 && (
              <span className="rounded-full bg-sky-500 text-white px-1.5 py-0.2 text-[10px] font-bold">
                {activeCount}
              </span>
            )}
          </div>

          <input
            type="date"
            aria-label="Start date"
            value={filters.startDate}
            min={opts?.min_date || undefined}
            max={filters.endDate || opts?.max_date || undefined}
            onChange={(e) => onChangeFilters({ ...filters, startDate: e.target.value })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1 text-xs text-slate-800 dark:text-slate-200"
          />
          <span className="text-xs text-slate-400">to</span>
          <input
            type="date"
            aria-label="End date"
            value={filters.endDate}
            min={filters.startDate || opts?.min_date || undefined}
            max={opts?.max_date || undefined}
            onChange={(e) => onChangeFilters({ ...filters, endDate: e.target.value })}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1 text-xs text-slate-800 dark:text-slate-200"
          />

          {opts && opts.categories.length > 0 && (
            <select
              aria-label="Category filter"
              value={filters.categories[0] || ''}
              onChange={(e) => toggleSingle('categories', e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1 text-xs text-slate-800 dark:text-slate-200"
            >
              <option value="">All Categories</option>
              {opts.categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          )}

          {opts && opts.regions.length > 0 && (
            <select
              aria-label="Region filter"
              value={filters.regions[0] || ''}
              onChange={(e) => toggleSingle('regions', e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1 text-xs text-slate-800 dark:text-slate-200"
            >
              <option value="">All Regions</option>
              {opts.regions.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          )}

          {opts && opts.segments.length > 0 && (
            <select
              aria-label="Segment filter"
              value={filters.segments[0] || ''}
              onChange={(e) => toggleSingle('segments', e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 px-2 py-1 text-xs text-slate-800 dark:text-slate-200"
            >
              <option value="">All Segments</option>
              {opts.segments.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          )}

          {activeCount > 0 && (
            <button
              onClick={onResetFilters}
              title="Reset all filters"
              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
            >
              <RotateCcw className="h-3 w-3" />
              Reset
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
