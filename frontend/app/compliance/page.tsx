"use client";

import React, { useEffect, useState } from "react";
import { differenceInHours, formatDistanceToNow } from "date-fns";
import { approveComplianceReport, getComplianceDrafts, getComplianceHistory } from "@/lib/api";
import { ComplianceDraft } from "@/types";

type ComplianceType = "CTR" | "STR" | "CCR";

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

  useEffect(() => {
    let active = true;

    const loadRows = async () => {
      if (tab === "HISTORY") {
        return getComplianceHistory();
      }
      return getComplianceDrafts(tab as ComplianceType);
    };

    (async () => {
      setLoading(true);
      try {
        const data = await loadRows();
        if (active) setRows(Array.isArray(data) ? data : []);
      } finally {
        if (active) setLoading(false);
      }
    })();

    return () => {
      active = false;
    };
  }, [tab]);

  const approve = async (reportId: string) => {
    await approveComplianceReport(reportId);
    const updatedRows = await getComplianceDrafts(tab as ComplianceType);
    setRows(updatedRows);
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
