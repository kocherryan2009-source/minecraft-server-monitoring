/** Mirrors backend/app/schemas.py. */

export type AssetClass = "stock" | "etf" | "crypto" | "commodity" | "forex" | "index";
export type DataQuality = "synthetic" | "historical" | "delayed" | "live";
export type PriceAdjustment = "not_applicable" | "adjusted" | "unadjusted" | "unknown";
export type ChartRange = "1M" | "3M" | "6M" | "1Y" | "ALL";

export interface Provenance {
  source: string;
  source_label: string;
  quality: DataQuality;
  adjustment: PriceAdjustment;
  as_of: string;
  retrieved_at: string | null;
  is_stale: boolean;
  notes: string[];
}

export interface AssetSummary {
  id: string;
  symbol: string;
  name: string;
  asset_class: AssetClass;
  currency: string;
  last: number;
  change: number;
  change_pct: number;
  change_1m_pct: number | null;
  volume: number | null;
  sparkline: number[];
  in_watchlist: boolean;
  provenance: Provenance;
}

export interface AssetDetail extends AssetSummary {
  open: number;
  high: number;
  low: number;
  previous_close: number;
  high_52w: number;
  low_52w: number;
  average_volume_30d: number | null;
  first_date: string;
  bar_count: number;
  performance: { label: string; change_pct: number | null }[];
}

export interface Bar {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number | null;
}

export interface BarsResponse {
  asset_id: string;
  range: ChartRange;
  bars: Bar[];
  provenance: Provenance;
}

export interface MarketOverview {
  source: string;
  sources: { id: string; label: string; quality: DataQuality; asset_count: number }[];
  as_of: string | null;
  advancers: number;
  decliners: number;
  unchanged: number;
  outdated: number;
  classes: {
    asset_class: AssetClass;
    count: number;
    change_pct: number;
    change_1m_pct: number | null;
  }[];
  assets: AssetSummary[];
}

export interface CsvDataset {
  symbol: string;
  name: string;
  asset_class: AssetClass;
  currency: string;
  filename: string;
  adjusted: boolean;
  imported_at: string;
}

export interface ImportResult {
  asset_id: string;
  rows: number;
  skipped_rows: number;
  first_date: string;
  last_date: string;
  adjusted: boolean;
}

export interface Instrument {
  symbol: string;
  name: string;
  asset_class: AssetClass;
  currency: string;
}

export interface ProviderStatus {
  id: string;
  label: string;
  quality: DataQuality;
  configured: boolean;
  description: string;
  requests_used: number | null;
  requests_limit: number | null;
}

export interface SystemStatus {
  version: string;
  database: string;
  providers: ProviderStatus[];
}
