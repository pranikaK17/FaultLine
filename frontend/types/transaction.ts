export type TxType =
  | "IMPS"
  | "NEFT"
  | "RTGS"
  | "UPI"
  | "CASH_DEPOSIT"
  | "CASH_WITHDRAWAL"
  | "INTERNATIONAL_WIRE";

export type UPICategory =
  | "groceries"
  | "utilities"
  | "transportation"
  | "entertainment"
  | "healthcare"
  | "education"
  | "transfer"
  | "others";

export type RiskLevel = "low" | "medium" | "high" | "critical";

export interface TransactionInput {
  tx_id: string;
  bank_id: string;
  account_id: string;
  recipient_id: string;
  amount_paise: number;
  tx_type: TxType;
  upi_category?: UPICategory;
  tx_timestamp: string;
  hour_of_day: number;
  ip_country: string;
  device_fingerprint: string;
  note?: string;
  account_balance_paise: number;
  is_international: boolean;
}

export interface TransactionExplorerRow {
  tx_id: string;
  account_id: string;
  bank_id: string;
  amount_rupees: number;
  tx_type: TxType;
  final_score: number;
  risk_level: RiskLevel;
  flagged: boolean;
  tx_timestamp: string;
}

export interface TransactionExplorerFilters {
  query?: string;
  risk_level?: RiskLevel | "all";
  flagged_only?: boolean;
  page?: number;
  page_size?: number;
}

export interface FactorContribution {
  name: string;
  contribution: number;
  value: string;
  layer: string;
}

export interface RiskResult {
  tx_id: string;
  final_score: number;
  risk_level: RiskLevel;
  rule_score: number;
  iso_score: number;
  xgb_probability: number;
  graph_bonus: number;
  factors: FactorContribution[];
  reasons: string[];
  model_version: string;
  scored_at: string;
}

export interface BankBaseline {
  bank_id: string;
  bank_name: string;
  bank_type: string;
  outward_vol_mean: number;
  outward_vol_std: number;
  outward_val_mean: number;
  outward_val_std: number;
  seasonal_multipliers: number[];
  inward_outward_ratio_p95: number;
  last_updated: string;
}

export interface UPICategoryBaseline {
  category: string;
  amount_p25: number;
  amount_p50: number;
  amount_p75: number;
  amount_p95: number;
  amount_p99: number;
  hourly_distribution: number[];
  daily_distribution: number[];
  median_balance_ratio: number;
  velocity_median_per_hour: number;
  velocity_p99_per_hour: number;
  scam_note_keywords: string[];
}

export interface ModelStats {
  accuracy?: number;
  precision?: number;
  recall?: number;
  f1?: number;
  auc_roc?: number;
  fpr?: number;
  flagging_rate?: number;
  model_version: string;
  status?: string;
  runtime_config?: {
    feature_count: number;
    thresholds: {
      medium: number;
      high: number;
      critical: number;
      str: number;
    };
    weights: {
      rule: number;
      iso: number;
      xgb: number;
    };
  };
}

export interface ModelFeatureImportance {
  name: string;
  importance: number;
}

export interface ModelVersion {
  version: string;
  status: string;
}
