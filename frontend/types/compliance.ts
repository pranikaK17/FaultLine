export type ComplianceReportType = "CTR" | "STR" | "CCR";
export type ComplianceReportStatus =
  | "draft"
  | "pending_approval"
  | "submitted"
  | "acknowledged"
  | "rejected";

export interface ComplianceDraft {
  report_id: string;
  report_type: ComplianceReportType;
  status: ComplianceReportStatus;
  tx_id: string;
  trigger_reason: string;
  sla_deadline: string;
  created_at: string;
  submitted_at?: string;
  fiu_acknowledgement_id?: string;
}

export type ComplianceHistoryItem = ComplianceDraft;
