import {
  AlertDetail,
  AlertFilters,
  AlertResolution,
  AlertSummary,
  BankBaseline,
  ComplianceDraft,
  ComplianceHistoryItem,
  ModelFeatureImportance,
  ModelVersion,
  ModelStats,
  RiskResult,
  TransactionExplorerFilters,
  TransactionExplorerRow,
  TransactionInput,
  UPICategoryBaseline,
} from "@/types";
import { authHeaders } from "./auth";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK === "true";

const MOCK_RISK_RESULT: RiskResult = {
  tx_id: "TX-MOCK-001",
  final_score: 87,
  risk_level: "critical",
  rule_score: 82,
  iso_score: 78,
  xgb_probability: 0.91,
  graph_bonus: 12,
  factors: [
    { name: "off_hours_high_value", contribution: 40, value: "03:17", layer: "rule" },
    { name: "balance_drain_ratio", contribution: 50, value: "0.82", layer: "rule" },
  ],
  reasons: [
    "Transaction happened in off-hours with high value.",
    "Amount exceeds 80% of current account balance.",
  ],
  model_version: "v1.0-mock",
  scored_at: new Date().toISOString(),
};

const MOCK_ALERTS: AlertSummary[] = [
  {
    alert_id: "ALT-2847",
    tx_id: "UPI23012400493241",
    severity: "critical",
    status: "open",
    final_score: 87,
    amount_rupees: 485000,
    tx_type: "UPI",
    bank_id: "BANK-001",
    created_at: new Date().toISOString(),
    assigned_to: null,
  },
  {
    alert_id: "ALT-2841",
    tx_id: "NEFT22093174512020",
    severity: "high",
    status: "assigned",
    final_score: 68,
    amount_rupees: 1260000,
    tx_type: "NEFT",
    bank_id: "BANK-001",
    created_at: new Date().toISOString(),
    assigned_to: "analyst@faultline.ai",
  },
];

const MOCK_BANK_BASELINES: BankBaseline[] = [
  {
    bank_id: "BANK-001",
    bank_name: "Sample PSU Bank",
    bank_type: "PSU",
    outward_vol_mean: 1850000,
    outward_vol_std: 410000,
    outward_val_mean: 32500,
    outward_val_std: 6200,
    seasonal_multipliers: [0.92, 0.94, 1.12, 0.98, 1.01, 0.96, 0.91, 0.95, 1.02, 1.08, 1.11, 1.0],
    inward_outward_ratio_p95: 1.96,
    last_updated: new Date().toISOString(),
  },
];

const MOCK_UPI_BASELINES: UPICategoryBaseline[] = [
  {
    category: "transfer",
    amount_p25: 500,
    amount_p50: 1200,
    amount_p75: 4800,
    amount_p95: 45000,
    amount_p99: 95000,
    hourly_distribution: Array.from({ length: 24 }, (_, i) => (i >= 9 && i <= 21 ? 0.055 : 0.01)),
    daily_distribution: [0.14, 0.14, 0.14, 0.15, 0.15, 0.14, 0.14],
    median_balance_ratio: 0.038,
    velocity_median_per_hour: 1.2,
    velocity_p99_per_hour: 8.4,
    scam_note_keywords: ["kyc update", "verify account"],
  },
];

const MOCK_MODEL_STATS: ModelStats = {
  accuracy: 0.992,
  precision: 0.987,
  recall: 0.971,
  f1: 0.974,
  auc_roc: 0.991,
  fpr: 0.008,
  flagging_rate: 0.009,
  model_version: "faultline-v1.0",
  runtime_config: {
    feature_count: 56,
    thresholds: {
      medium: 25,
      high: 50,
      critical: 75,
      str: 75,
    },
    weights: {
      rule: 0.35,
      iso: 0.25,
      xgb: 0.4,
    },
  },
};

const MOCK_TRANSACTIONS: TransactionExplorerRow[] = Array.from({ length: 40 }).map((_, i) => {
  const score = (i * 7) % 100;
  const level = score >= 75 ? "critical" : score >= 50 ? "high" : score >= 25 ? "medium" : "low";
  return {
    tx_id: `TX-${1000 + i}`,
    account_id: `ACC-${i % 8}`,
    bank_id: i % 2 ? "HDFC" : "SBI",
    amount_rupees: 1000 + i * 700,
    tx_type: i % 3 ? "UPI" : "NEFT",
    final_score: score,
    risk_level: level,
    flagged: score >= 50,
    tx_timestamp: new Date(Date.now() - i * 1000 * 60 * 10).toISOString(),
  };
});

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(init?.headers ?? {}),
    },
  });

  if (!res.ok) {
    throw new Error(`API request failed: ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function scoreTransaction(tx: Partial<TransactionInput>): Promise<RiskResult> {
  if (USE_MOCK) {
    return { ...MOCK_RISK_RESULT, tx_id: tx.tx_id ?? MOCK_RISK_RESULT.tx_id };
  }
  return request<RiskResult>(`${API}/score`, {
    method: "POST",
    body: JSON.stringify(tx),
  });
}

export async function getAlerts(filters?: AlertFilters): Promise<AlertSummary[]> {
  if (USE_MOCK) {
    return MOCK_ALERTS;
  }
  const qs = new URLSearchParams();
  if (filters?.severity && filters.severity !== "all") qs.set("severity", filters.severity);
  if (filters?.status && filters.status !== "all") qs.set("status", filters.status);
  if (filters?.date_from) qs.set("date_from", filters.date_from);
  if (filters?.date_to) qs.set("date_to", filters.date_to);
  if (filters?.page) qs.set("page", String(filters.page));
  if (filters?.page_size) qs.set("page_size", String(filters.page_size));
  return request<AlertSummary[]>(`${API}/alerts?${qs.toString()}`);
}

export async function getTransactions(filters?: TransactionExplorerFilters): Promise<TransactionExplorerRow[]> {
  if (USE_MOCK) {
    return MOCK_TRANSACTIONS;
  }
  const qs = new URLSearchParams();
  if (filters?.query) qs.set("query", filters.query);
  if (filters?.risk_level && filters.risk_level !== "all") qs.set("risk_level", filters.risk_level);
  if (filters?.flagged_only) qs.set("flagged_only", "true");
  if (filters?.page) qs.set("page", String(filters.page));
  if (filters?.page_size) qs.set("page_size", String(filters.page_size));
  return request<TransactionExplorerRow[]>(`${API}/transactions?${qs.toString()}`);
}

export async function getAlert(id: string): Promise<AlertDetail> {
  if (USE_MOCK) {
    return {
      ...MOCK_ALERTS[0],
      alert_id: id,
      risk_result: { ...MOCK_RISK_RESULT, tx_id: MOCK_ALERTS[0].tx_id },
      audit_trail: [
        {
          log_id: "LOG-001",
          action: "alert_created",
          actor_id: "system",
          actor_type: "service",
          created_at: new Date().toISOString(),
        },
      ],
      upi_category: "transfer",
    };
  }
  return request<AlertDetail>(`${API}/alerts/${id}`);
}

export async function resolveAlert(id: string, resolution: AlertResolution, notes?: string): Promise<void> {
  if (USE_MOCK) {
    return;
  }
  await request<void>(`${API}/alerts/${id}/resolve`, {
    method: "POST",
    body: JSON.stringify({ resolution, notes }),
  });
}

export async function escalateAlert(id: string): Promise<void> {
  if (USE_MOCK) {
    return;
  }
  await request<void>(`${API}/alerts/${id}/escalate`, { method: "POST" });
}

export async function assignAlert(id: string): Promise<void> {
  if (USE_MOCK) {
    return;
  }
  await request<void>(`${API}/alerts/${id}/assign`, { method: "POST" });
}

export async function getBankBaselines(): Promise<BankBaseline[]> {
  if (USE_MOCK) {
    return MOCK_BANK_BASELINES;
  }
  return request<BankBaseline[]>(`${API}/baselines/banks`);
}

export async function getBankBaseline(bankId: string): Promise<BankBaseline> {
  if (USE_MOCK) {
    return MOCK_BANK_BASELINES[0];
  }
  return request<BankBaseline>(`${API}/baselines/banks/${bankId}`);
}

export async function getUPIBaselines(): Promise<UPICategoryBaseline[]> {
  if (USE_MOCK) {
    return MOCK_UPI_BASELINES;
  }
  return request<UPICategoryBaseline[]>(`${API}/baselines/upi`);
}

export async function getUPIBaseline(category: string): Promise<UPICategoryBaseline> {
  if (USE_MOCK) {
    return MOCK_UPI_BASELINES[0];
  }
  return request<UPICategoryBaseline>(`${API}/baselines/upi/${category}`);
}

export async function getModelStats(): Promise<ModelStats> {
  if (USE_MOCK) {
    return MOCK_MODEL_STATS;
  }
  return request<ModelStats>(`${API}/model/stats`);
}

export async function getModelFeatures(): Promise<ModelFeatureImportance[]> {
  if (USE_MOCK) {
    return [
      { name: "bank_outward_vol_zscore", importance: 0.92 },
      { name: "tx_count_1h", importance: 0.88 },
      { name: "note_scam_keyword_score", importance: 0.83 },
    ];
  }
  const response = await request<{ features: ModelFeatureImportance[] }>(`${API}/model/features`);
  return response.features;
}

export async function getModelVersions(): Promise<ModelVersion[]> {
  if (USE_MOCK) {
    return [{ version: "v1.0.0", status: "active" }];
  }
  const response = await request<{ versions: ModelVersion[] }>(`${API}/model/versions`);
  return response.versions;
}

export async function getComplianceDrafts(type: "CTR" | "STR" | "CCR"): Promise<ComplianceDraft[]> {
  if (USE_MOCK) {
    return [
      {
        report_id: "RPT-001",
        report_type: type,
        status: "draft",
        tx_id: "TX-MOCK-001",
        trigger_reason: "Auto-drafted by threshold trigger",
        sla_deadline: new Date(Date.now() + 2 * 24 * 3600 * 1000).toISOString(),
        created_at: new Date().toISOString(),
      },
    ];
  }
  const route = type.toLowerCase();
  return request<ComplianceDraft[]>(`${API}/compliance/${route}`);
}

export async function getComplianceHistory(): Promise<ComplianceHistoryItem[]> {
  if (USE_MOCK) {
    return [
      {
        report_id: "RPT-001",
        report_type: "STR",
        status: "submitted",
        tx_id: "TX-MOCK-001",
        trigger_reason: "Auto-drafted by threshold trigger",
        sla_deadline: new Date(Date.now() + 2 * 24 * 3600 * 1000).toISOString(),
        created_at: new Date().toISOString(),
        submitted_at: new Date().toISOString(),
        fiu_acknowledgement_id: "FIU-ACK-MOCK",
      },
    ];
  }
  return request<ComplianceHistoryItem[]>(`${API}/compliance/history`);
}

export async function approveComplianceReport(reportId: string): Promise<{ acknowledgement_id?: string }> {
  if (USE_MOCK) {
    return { acknowledgement_id: "FIU-ACK-MOCK" };
  }
  return request<{ acknowledgement_id?: string }>(`${API}/compliance/${reportId}/approve`, { method: "POST" });
}
