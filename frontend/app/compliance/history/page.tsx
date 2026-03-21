"use client";

import { useQuery } from "@tanstack/react-query";
import { getComplianceHistory } from "@/lib/api";

export default function ComplianceHistoryPage() {
  const { data: history = [], isLoading } = useQuery({
    queryKey: ["compliance-history"],
    queryFn: getComplianceHistory,
  });

  return (
    <>
      <div className="topbar">
        <div className="title">Compliance history</div>
        <span className="chip">FIU-IND status log</span>
      </div>
      <section className="card">
        {isLoading ? <div className="muted">Loading compliance history...</div> : null}
        {history.map((row) => (
          <div className="queue-row" key={row.report_id}>
            <div>
              <div style={{ fontWeight: 700 }}>{row.report_id}</div>
              <div className="muted">Origin transaction: {row.tx_id}</div>
              <div className="muted">Submitted: {row.submitted_at ?? "N/A"}</div>
            </div>
            <div style={{ textAlign: "right" }}>
              <div>{row.status}</div>
              <div className="muted">{row.fiu_acknowledgement_id ?? "-"}</div>
            </div>
          </div>
        ))}
      </section>
    </>
  );
}
