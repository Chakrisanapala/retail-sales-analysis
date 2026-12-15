import React, { useEffect, useState } from 'react';
import { FilterBar } from './components/FilterBar';
import { Sidebar } from './components/Sidebar';
import { ErrorBanner } from './components/States';
import { AiAnalystPage } from './pages/AiAnalystPage';
import { CustomersPage } from './pages/CustomersPage';
import { DataQualityPage } from './pages/DataQualityPage';
import { ExecutivePage } from './pages/ExecutivePage';
import { ForecastingPage } from './pages/ForecastingPage';
import { LossRiskPage } from './pages/LossRiskPage';
import { PricingPage } from './pages/PricingPage';
import { ProductsPage } from './pages/ProductsPage';
import { ReportsPage } from './pages/ReportsPage';
import { SalesPage } from './pages/SalesPage';
import { SqlWorkspacePage } from './pages/SqlWorkspacePage';
import { StatisticsPage } from './pages/StatisticsPage';
import { api } from './services/api';
import type { DatasetInfo, GlobalFilters, ModuleId } from './types';

export default function App() {
  const [activeModule, setActiveModule] = useState<ModuleId>('executive');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [darkMode, setDarkMode] = useState(true);
  const [datasetInfo, setDatasetInfo] = useState<DatasetInfo | null>(null);
  const [globalError, setGlobalError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const [filters, setFilters] = useState<GlobalFilters>({
    startDate: '',
    endDate: '',
    categories: [],
    regions: [],
    segments: [],
  });

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
  }, [darkMode]);

  const syncDatasetInfo = (info: DatasetInfo) => {
    setDatasetInfo(info);
    setFilters({
      startDate: info.filter_options.min_date || '',
      endDate: info.filter_options.max_date || '',
      categories: [],
      regions: [],
      segments: [],
    });
  };

  const loadInitial = async () => {
    setGlobalError(null);
    try {
      const info = await api.getDatasetInfo();
      syncDatasetInfo(info);
    } catch (e: any) {
      setGlobalError(e.message || 'Unable to connect to RetailIQ backend API');
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  const handleSwitchDataset = async (id: string) => {
    setGlobalError(null);
    try {
      const info = await api.switchDataset(id);
      syncDatasetInfo(info);
    } catch (e: any) {
      setGlobalError(e.message || 'Failed to switch dataset');
    }
  };

  const handleUploadFile = async (file: File) => {
    setUploading(true);
    setGlobalError(null);
    try {
      await api.uploadDataset(file);
      const info = await api.getDatasetInfo();
      syncDatasetInfo(info);
    } catch (e: any) {
      setGlobalError(e.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleResetFilters = () => {
    setFilters({
      startDate: datasetInfo?.filter_options.min_date || '',
      endDate: datasetInfo?.filter_options.max_date || '',
      categories: [],
      regions: [],
      segments: [],
    });
  };

  const currency = datasetInfo?.currency_symbol || '$';

  const renderModule = () => {
    switch (activeModule) {
      case 'executive':
        return <ExecutivePage filters={filters} currency={currency} />;
      case 'sales':
        return <SalesPage filters={filters} currency={currency} />;
      case 'customers':
        return <CustomersPage filters={filters} currency={currency} />;
      case 'products':
        return <ProductsPage filters={filters} currency={currency} />;
      case 'pricing':
        return <PricingPage filters={filters} currency={currency} datasetInfo={datasetInfo} />;
      case 'statistics':
        return <StatisticsPage filters={filters} />;
      case 'forecasting':
        return <ForecastingPage datasetInfo={datasetInfo} currency={currency} />;
      case 'loss-risk':
        return <LossRiskPage datasetInfo={datasetInfo} />;
      case 'sql':
        return <SqlWorkspacePage />;
      case 'ai-analyst':
        return <AiAnalystPage filters={filters} />;
      case 'data-quality':
        return <DataQualityPage datasetId={datasetInfo?.dataset_id} />;
      case 'reports':
        return <ReportsPage filters={filters} datasetInfo={datasetInfo} />;
    }
  };

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <Sidebar
        active={activeModule}
        onSelect={setActiveModule}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        darkMode={darkMode}
        onToggleTheme={() => setDarkMode((d) => !d)}
        datasetInfo={datasetInfo}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <FilterBar
          datasetInfo={datasetInfo}
          filters={filters}
          onChangeFilters={setFilters}
          onResetFilters={handleResetFilters}
          onSwitchDataset={handleSwitchDataset}
          onUploadFile={handleUploadFile}
          uploading={uploading}
        />

        <main className="flex-1 p-5 lg:p-6 overflow-y-auto">
          {globalError && (
            <div className="mb-4">
              <ErrorBanner message={globalError} onRetry={loadInitial} />
            </div>
          )}
          {renderModule()}
        </main>
      </div>
    </div>
  );
}
