"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { approveComplianceReport, getComplianceDrafts } from "@/lib/api";

export default function CompliancePage() {
  const [tab, setTab] = useState<"CTR" | "STR" | "CCR">("STR");
  const { data, refetch, isLoading } = useQuery({
    queryKey: ["compliance", tab],
    queryFn: () => getComplianceDrafts(tab),
  });

  const approve = async (id: string) => {
    await approveComplianceReport(id);
    await refetch();
  };

  return (
    <>
      <div className="topbar">
        <div className="title">Compliance Queue - FIU-IND Filings</div>
        <span className="chip">Draft reports pending approval</span>
      </div>
      <section className="card" style={{ marginBottom: "0.75rem" }}>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          {(["CTR", "STR", "CCR"] as const).map((k) => (
            <button
              key={k}
              className={`btn ${tab === k ? "" : "secondary"}`}
              style={{ padding: "0.35rem 0.8rem" }}
              onClick={() => setTab(k)}
            >
              {k}
            </button>
          ))}
        </div>
      </section>

      <section className="card">
        {isLoading && <div className="muted">Loading drafts...</div>}
        {!isLoading && !(data?.length ?? 0) && <div className="muted">No pending drafts in this queue.</div>}
        {(data ?? []).map((item) => (
          <div className="queue-row" key={item.report_id}>
            <div>
              <div style={{ fontWeight: 700 }}>
                {item.report_type} · {item.report_id}
              </div>
              <div className="muted">Transaction ID: {item.tx_id}</div>
              <div className="muted">{item.trigger_reason}</div>
              <div className="muted">SLA deadline: {new Date(item.sla_deadline).toLocaleString("en-IN")}</div>
            </div>
            <div style={{ display: "grid", gap: "0.5rem", justifyItems: "end" }}>
              <span className="chip">{item.status}</span>
              <button className="btn" onClick={() => approve(item.report_id)}>
                Approve &amp; Submit
              </button>
            </div>
          </div>
        ))}
      </section>
    </>
  );
}
