import React from 'react';
import { FileSpreadsheet, FileText, Table2 } from 'lucide-react';
import { SectionCard } from '../components/States';
import { api } from '../services/api';
import type { DatasetInfo, GlobalFilters } from '../types';

export function ReportsPage({ filters, datasetInfo }: { filters: GlobalFilters; datasetInfo: DatasetInfo | null }) {
  const cards = [
    {
      title: 'Filtered Dataset Export (CSV)',
      description: 'Raw cleaned transaction rows matching your active date, category, region, and segment filters.',
      format: 'csv' as const,
      icon: Table2,
      btn: 'Download CSV',
    },
    {
      title: 'Multi-Sheet Analytics Workbook (Excel)',
      description: 'Includes Executive KPIs, Category & Regional breakdown, Top/Loss Products, Discount Bands, and RFM Segments.',
      format: 'excel' as const,
      icon: FileSpreadsheet,
      btn: 'Download .xlsx',
    },
    {
      title: 'Executive Business Brief (PDF)',
      description: 'Formatted leadership report with KPI summary, Category table, evidence-based insights, and limitations.',
      format: 'pdf' as const,
      icon: FileText,
      btn: 'Download PDF',
    },
  ];

  return (
    <div className="space-y-6">
      <SectionCard
        title="Business Report Centre"
        subtitle={`Active Dataset: ${datasetInfo?.dataset_name || 'Loading...'} · Scope: ${filters.startDate || 'Start'} to ${filters.endDate || 'End'}`}
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {cards.map((c) => {
            const Icon = c.icon;
            return (
              <div
                key={c.format}
                className="rounded-xl border border-slate-200 dark:border-slate-800 p-4 flex flex-col justify-between bg-slate-50/50 dark:bg-slate-900/50"
              >
                <div>
                  <Icon className="h-6 w-6 text-sky-500 mb-3" />
                  <h3 className="text-sm font-semibold">{c.title}</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{c.description}</p>
                </div>
                <a
                  href={api.getReportDownloadUrl(c.format, filters)}
                  className="mt-4 inline-flex items-center justify-center rounded-lg bg-sky-600 hover:bg-sky-500 text-white py-2 text-xs font-medium"
                >
                  {c.btn}
                </a>
              </div>
            );
          })}
        </div>
      </SectionCard>
    </div>
  );
}
