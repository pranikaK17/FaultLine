import { formatDistanceToNow } from "date-fns";
import React from "react";

type RiskLevel = "low" | "medium" | "high" | "critical";

export interface AlertSummary {
  alert_id: string;
  tx_id: string;
  severity: RiskLevel;
  status: "open" | "assigned" | "resolved" | "escalated";
  final_score: number;
  amount_rupees: number;
  tx_type: string;
  bank_id: string;
  created_at: string;
  assigned_to: string | null;
}

interface AlertCardProps {
  alert: AlertSummary;
  onClick: () => void;
}

const riskDot: Record<RiskLevel, string> = {
  low: "bg-green-500",
  medium: "bg-blue-500",
  high: "bg-amber-500",
  critical: "bg-red-500",
};

function formatRupees(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

export default function AlertCard({ alert, onClick }: AlertCardProps) {
  const score = Math.max(0, Math.min(100, alert.final_score ?? 0));

  return (
    <button
      type="button"
      onClick={onClick}
      className="w-full rounded-md border border-slate-200 bg-white px-4 py-3 text-left transition hover:bg-slate-50"
    >
      <div className="flex items-center gap-3">
        <div className={`h-2.5 w-2.5 rounded-full ${riskDot[alert.severity]}`} />
        <p className="max-w-[180px] truncate font-mono text-sm text-slate-700">{alert.tx_id}</p>
      </div>

      <div className="mt-2 flex items-center justify-between gap-4">
        <div className="min-w-0">
          <p className="text-sm font-semibold text-slate-900">{formatRupees(alert.amount_rupees)}</p>
          <span className="inline-flex rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
            {alert.tx_type}
          </span>
        </div>

        <div className="flex min-w-[190px] items-center gap-2">
          <div className="h-2 w-full rounded bg-slate-200">
            <div
              className={`h-2 rounded ${riskDot[alert.severity]}`}
              style={{ width: `${score}%` }}
            />
          </div>
          <span className="w-9 text-right text-xs font-medium text-slate-700">{score}</span>
        </div>
      </div>

      <p className="mt-1 text-xs text-slate-500">
        {formatDistanceToNow(new Date(alert.created_at), { addSuffix: true })}
      </p>
    </button>
  );
}
