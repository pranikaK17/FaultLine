"use client";

import { AlertSummary } from "@/types";
import { formatRupees } from "@/lib/utils";

interface AlertCardProps {
  alert: AlertSummary;
  onClick: () => void;
}

export default function AlertCard({ alert, onClick }: AlertCardProps) {
  return (
    <button type="button" className="queue-row" onClick={onClick} style={{ width: "100%", textAlign: "left" }}>
      <div>
        <div style={{ fontWeight: 700 }}>{alert.tx_id}</div>
        <div className="muted">
          {formatRupees(alert.amount_rupees)} · {alert.tx_type} · {new Date(alert.created_at).toLocaleString("en-IN")}
        </div>
      </div>
      <div style={{ display: "grid", justifyItems: "end", gap: "0.25rem" }}>
        <span className="chip">{alert.severity}</span>
        <div style={{ width: 130 }} className="progress">
          <span style={{ width: `${alert.final_score}%` }} />
        </div>
      </div>
    </button>
  );
}
