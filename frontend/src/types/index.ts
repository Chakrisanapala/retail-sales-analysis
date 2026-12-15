export type ModuleId =
  | 'executive'
  | 'sales'
  | 'customers'
  | 'products'
  | 'pricing'
  | 'statistics'
  | 'forecasting'
  | 'loss-risk'
  | 'sql'
  | 'ai-analyst'
  | 'data-quality'
  | 'reports';

export interface GlobalFilters {
  startDate: string;
  endDate: string;
  categories: string[];
  regions: string[];
  segments: string[];
}

export interface DatasetInfo {
  dataset_id: string;
  dataset_name: string;
  dataset_type: string;
  is_synthetic: boolean;
  currency_symbol: string;
  real_dataset_available: boolean;
  capabilities: Record<string, boolean>;
  filter_options: {
    min_date: string | null;
    max_date: string | null;
    categories: string[];
    regions: string[];
    segments: string[];
  };
  row_count: number;
}

export interface KpiSummary {
  total_revenue: number;
  total_profit: number | null;
  weighted_profit_margin: number | null;
  unweighted_transaction_margin: number | null;
  total_orders: number;
  line_items: number;
  average_order_value: number;
  unique_customers: number;
  units_sold: number;
  loss_making_lines: number;
  loss_making_rate: number | null;
  return_lines: number;
  avg_discount_pct: number | null;
}
