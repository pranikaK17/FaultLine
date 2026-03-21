"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { useAlerts } from "@/hooks/useAlerts";
import { AlertFilters } from "@/types";
import { formatRupees } from "@/lib/utils";

export default function AlertsPage() {
  const [filters, setFilters] = useState<AlertFilters>({
    severity: "all",
    status: "all",
    page: 1,
    page_size: 10,
  });
  const { data, isLoading } = useAlerts(filters);
  const alerts = useMemo(() => data ?? [], [data]);

  return (
    <>
      <div className="topbar">
        <div className="title">Alert Queue</div>
        <span className="chip">{alerts.length} Active Alerts</span>
      </div>
      <section className="card" style={{ marginBottom: "0.75rem" }}>
        <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
          <select
            className="chip"
            value={filters.severity}
            onChange={(e) =>
              setFilters((prev) => ({ ...prev, severity: e.target.value as AlertFilters["severity"] }))
            }
          >
            <option value="all">All Severities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
          <select
            className="chip"
            value={filters.status}
            onChange={(e) =>
              setFilters((prev) => ({ ...prev, status: e.target.value as AlertFilters["status"] }))
            }
          >
            <option value="all">All Statuses</option>
            <option value="open">Open</option>
            <option value="assigned">Assigned</option>
            <option value="resolved">Resolved</option>
            <option value="escalated">Escalated</option>
          </select>
        </div>
      </section>
      <section className="card">
        {isLoading && <div className="muted">Loading alerts...</div>}
        {!isLoading && alerts.length === 0 && <div className="muted">No alerts match the selected filters.</div>}
        {!isLoading &&
          alerts.map((alert) => (
            <div className="queue-row" key={alert.alert_id}>
              <div>
                <div style={{ fontWeight: 700 }}>{alert.alert_id}</div>
                <div className="muted">
                  {formatRupees(alert.amount_rupees)} · {alert.tx_type} · Score {alert.final_score}
                </div>
              </div>
              <Link className="btn" href={`/alerts/${alert.alert_id}`}>
                View Details
              </Link>
            </div>
          ))}
      </section>
      <section className="card" style={{ marginTop: "0.75rem" }}>
        <div className="queue-row" style={{ borderTop: "none", paddingTop: 0 }}>
          <button
            className="btn secondary"
            disabled={(filters.page ?? 1) <= 1}
            onClick={() => setFilters((prev) => ({ ...prev, page: Math.max(1, (prev.page ?? 1) - 1) }))}
          >
            Previous Page
          </button>
          <div>
            Page {filters.page}
            {" · "}
            {(filters.page_size ?? 10)} rows per page
          </div>
          <button
            className="btn"
            onClick={() => setFilters((prev) => ({ ...prev, page: (prev.page ?? 1) + 1 }))}
          >
            Next Page
          </button>
        </div>
      </section>
    </>
  );
}
