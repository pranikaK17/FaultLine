"use client";

import React, { useEffect, useMemo, useState } from "react";
import { differenceInHours, formatDistanceToNow } from "date-fns";

type ComplianceType = "CTR" | "STR" | "CCR";

interface ComplianceDraft {
  report_id: string;
  report_type: ComplianceType;
  status: string;
  tx_id: string;
  amount_rupees?: number;
  trigger_reason: string;
  sla_deadline: string;
  created_at: string;
  submitted_at?: string;
  fiu_acknowledgement_id?: string;
}

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK !== "false";

const MOCK_DRAFTS: ComplianceDraft[] = [
  {
    report_id: "rpt-str-001",
    report_type: "STR",
    status: "draft",
    tx_id: "TX-STR-99210",
    amount_rupees: 980000,
    trigger_reason: "Risk score 87/100",
    sla_deadline: new Date(Date.now() + 1000 * 60 * 60 * 30).toISOString(),
    created_at: new Date().toISOString(),
  },
];

function countdownColor(deadline: string): string {
  const hours = differenceInHours(new Date(deadline), new Date());
  if (hours < 24) return "text-red-600";
  if (hours < 48) return "text-amber-600";
  return "text-slate-700";
}

export default function CompliancePage() {
  const [tab, setTab] = useState<"CTR" | "STR" | "CCR" | "HISTORY">("STR");
  const [rows, setRows] = useState<ComplianceDraft[]>([]);
  const [loading, setLoading] = useState(false);

  const endpoint = useMemo(() => {
    if (tab === "HISTORY") return "/compliance/history";
    return `/compliance/${tab.toLowerCase()}`;
  }, [tab]);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      try {
        if (USE_MOCK) {
          if (!active) return;
          setRows(tab === "HISTORY" ? [] : MOCK_DRAFTS.filter((d) => d.report_type === tab));
          return;
        }
        const res = await fetch(`${API}${endpoint}`);
        const data = await res.json();
        if (active) setRows(Array.isArray(data) ? data : []);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [endpoint, tab]);

  const approve = async (reportId: string) => {
    await fetch(`${API}/compliance/${reportId}/approve`, { method: "POST" });
    const res = await fetch(`${API}${endpoint}`);
    setRows(await res.json());
  };

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Compliance</h1>

      <div className="flex flex-wrap gap-2">
        {["CTR", "STR", "CCR", "HISTORY"].map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t as typeof tab)}
            className={`rounded px-3 py-1 text-sm ${
              tab === t ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700"
            }`}
          >
            {t}
          </button>
        ))}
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

      {loading ? <p className="text-sm text-slate-600">Loading drafts...</p> : null}

      <div className="space-y-3">
        {rows.map((row) => (
          <article key={row.report_id} className="rounded border border-slate-200 bg-white p-4">
            <div className="flex items-center justify-between gap-4">
              <div>
                <p className="text-sm font-semibold text-slate-900">
                  {row.report_type} • {row.tx_id}
                </p>
                <p className="text-sm text-slate-600">{row.trigger_reason}</p>
              </div>
              <p className="text-sm text-slate-700">#{row.report_id}</p>
            </div>

            {tab !== "HISTORY" ? (
              <p className={`mt-2 text-sm ${countdownColor(row.sla_deadline)}`}>
                Deadline {formatDistanceToNow(new Date(row.sla_deadline), { addSuffix: true })}
              </p>
            ) : (
              <p className="mt-2 text-sm text-slate-600">
                Submitted {row.submitted_at ? formatDistanceToNow(new Date(row.submitted_at), { addSuffix: true }) : "N/A"}{" "}
                • FIU Ack: {row.fiu_acknowledgement_id ?? "N/A"}
              </p>
            )}

            {tab !== "HISTORY" ? (
              <button
                type="button"
                className="mt-3 rounded bg-green-700 px-3 py-1.5 text-sm text-white"
                onClick={() => approve(row.report_id)}
              >
                Approve
              </button>
            ) : null}
          </article>
        ))}
      </div>
    </main>
  );
}
