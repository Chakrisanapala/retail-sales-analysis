import React from 'react';
import {
  Activity,
  BarChart3,
  Bot,
  ChevronLeft,
  ChevronRight,
  Database,
  FileSpreadsheet,
  FlaskConical,
  LayoutDashboard,
  Moon,
  Package,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Sun,
  TrendingUp,
  Users,
} from 'lucide-react';
import type { DatasetInfo, ModuleId } from '../types';

interface NavGroup {
  label: string;
  items: { id: ModuleId; label: string; icon: React.ComponentType<{ className?: string }> }[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    label: 'Core Analytics',
    items: [
      { id: 'executive', label: 'Executive Overview', icon: LayoutDashboard },
      { id: 'sales', label: 'Sales Intelligence', icon: BarChart3 },
      { id: 'customers', label: 'Customer Intelligence', icon: Users },
      { id: 'products', label: 'Product Intelligence', icon: Package },
    ],
  },
  {
    label: 'Profit & Science',
    items: [
      { id: 'pricing', label: 'Pricing & Margin', icon: Sliders },
      { id: 'statistics', label: 'Statistical Lab', icon: FlaskConical },
      { id: 'forecasting', label: 'Sales Forecasting', icon: TrendingUp },
      { id: 'loss-risk', label: 'Loss-Risk ML', icon: ShieldAlert },
    ],
  },
  {
    label: 'Workspace & Governance',
    items: [
      { id: 'sql', label: 'SQL Workspace', icon: Database },
      { id: 'ai-analyst', label: 'AI Business Analyst', icon: Bot },
      { id: 'data-quality', label: 'Data Quality Centre', icon: ShieldCheck },
      { id: 'reports', label: 'Report Centre', icon: FileSpreadsheet },
    ],
  },
];

interface SidebarProps {
  active: ModuleId;
  onSelect: (id: ModuleId) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  darkMode: boolean;
  onToggleTheme: () => void;
  datasetInfo: DatasetInfo | null;
}

export function Sidebar({
  active,
  onSelect,
  collapsed,
  onToggleCollapse,
  darkMode,
  onToggleTheme,
  datasetInfo,
}: SidebarProps) {
  return (
    <aside
      className={`${
        collapsed ? 'w-16' : 'w-64'
      } shrink-0 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950 flex flex-col transition-all duration-200`}
    >
      {/* Brand header */}
      <div className="h-14 px-3.5 flex items-center justify-between border-b border-slate-200 dark:border-slate-800">
        {!collapsed && (
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="h-8 w-8 rounded-lg bg-sky-600 flex items-center justify-center text-white shrink-0">
              <Activity className="h-4 w-4" />
            </div>
            <div className="truncate">
              <div className="text-sm font-bold tracking-tight text-slate-900 dark:text-white">
                RetailIQ
              </div>
              <div className="text-[10px] text-slate-500 dark:text-slate-400">
                Decision Intelligence
              </div>
            </div>
          </div>
        )}
        <button
          onClick={onToggleCollapse}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto py-3 px-2 space-y-5">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            {!collapsed && (
              <div className="px-2.5 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                {group.label}
              </div>
            )}
            <div className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon;
                const isActive = active === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => onSelect(item.id)}
                    title={collapsed ? item.label : undefined}
                    className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs font-medium transition cursor-pointer ${
                      isActive
                        ? 'bg-sky-500/15 text-sky-600 dark:text-sky-400'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-900 hover:text-slate-900 dark:hover:text-slate-200'
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Footer: Dataset status + Theme toggle */}
      <div className="p-3 border-t border-slate-200 dark:border-slate-800 space-y-2.5">
        {!collapsed && datasetInfo && (
          <div className="rounded-lg bg-slate-100 dark:bg-slate-900 px-2.5 py-2 text-[11px]">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-700 dark:text-slate-200 truncate">
                {datasetInfo.is_synthetic ? 'Synthetic Demo' : 'Real Benchmark'}
              </span>
              <span
                className={`h-2 w-2 rounded-full ${
                  datasetInfo.is_synthetic ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
              />
            </div>
            <div className="text-slate-500 dark:text-slate-400 mt-0.5 truncate">
              {datasetInfo.row_count.toLocaleString()} records
            </div>
          </div>
        )}
        <button
          onClick={onToggleTheme}
          className="w-full flex items-center justify-center gap-2 rounded-lg border border-slate-200 dark:border-slate-800 py-1.5 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-900 cursor-pointer"
        >
          {darkMode ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
          {!collapsed && <span>{darkMode ? 'Light Theme' : 'Dark Theme'}</span>}
        </button>
      </div>
    </aside>
  );
}
