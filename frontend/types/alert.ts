import { RiskLevel, RiskResult, TxType } from "./transaction";

export type AlertStatus = "open" | "assigned" | "resolved" | "escalated";
export type AlertResolution =
  | "confirmed_fraud"
  | "false_positive"
  | "under_investigation"
  | "escalated_str";

export interface AuditEntry {
  log_id: string;
  action: string;
  actor_id: string;
  actor_type: string;
  created_at: string;
  metadata?: Record<string, unknown>;
}

export interface AlertSummary {
  alert_id: string;
  tx_id: string;
  severity: RiskLevel;
  status: AlertStatus;
  final_score: number;
  amount_rupees: number;
  tx_type: TxType;
  bank_id: string;
  created_at: string;
  assigned_to: string | null;
}

export interface AlertDetail extends AlertSummary {
  risk_result: RiskResult;
  audit_trail: AuditEntry[];
  upi_category?: string;
}

export interface AlertFilters {
  severity?: "all" | RiskLevel;
  status?: "all" | AlertStatus;
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
}
