"use client";

import React, { useMemo, useState } from "react";

type AlertStatus = "open" | "assigned" | "resolved" | "escalated";
type AlertResolution = "confirmed_fraud" | "false_positive" | "under_investigation";

interface AlertDetailProps {
  alertId: string;
  currentStatus: AlertStatus;
  onResolved: () => void;
}

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function postAction(path: string, body?: Record<string, unknown>) {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    throw new Error(`Request failed (${res.status})`);
  }
}

export default function AlertDetail({ alertId, currentStatus, onResolved }: AlertDetailProps) {
  const [notes, setNotes] = useState("");
  const [resolution, setResolution] = useState<AlertResolution>("under_investigation");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const disableActions = useMemo(
    () => isSubmitting || currentStatus === "resolved",
    [isSubmitting, currentStatus],
  );

  const runAction = async (action: "resolve" | "escalate" | "assign") => {
    setIsSubmitting(true);
    setMessage(null);
    try {
      if (action === "resolve") {
        await postAction(`/alerts/${alertId}/resolve`, { resolution, notes });
      } else if (action === "escalate") {
        await postAction(`/alerts/${alertId}/escalate`, { notes });
      } else {
        await postAction(`/alerts/${alertId}/assign`, {});
      }
      setMessage("Action saved successfully.");
      onResolved();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Failed to save action.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4">
      <h3 className="text-base font-semibold text-slate-900">Analyst Actions</h3>
      <p className="mt-1 text-sm text-slate-600">Current status: {currentStatus}</p>

      <div className="mt-4 grid gap-3 md:grid-cols-3">
        <button
          type="button"
          disabled={disableActions}
          className="rounded bg-slate-900 px-3 py-2 text-sm text-white disabled:opacity-50"
          onClick={() => runAction("assign")}
        >
          Assign to me
        </button>
        <button
          type="button"
          disabled={disableActions}
          className="rounded bg-amber-600 px-3 py-2 text-sm text-white disabled:opacity-50"
          onClick={() => runAction("escalate")}
        >
          Escalate to STR
        </button>
      </div>

      <div className="mt-4 space-y-2">
        <label className="block text-sm font-medium text-slate-700" htmlFor="resolution">
          Resolution
        </label>
        <select
          id="resolution"
          value={resolution}
          onChange={(e) => setResolution(e.target.value as AlertResolution)}
          className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="confirmed_fraud">Confirmed fraud</option>
          <option value="false_positive">False positive</option>
          <option value="under_investigation">Under investigation</option>
        </select>
      </div>

      <div className="mt-3 space-y-2">
        <label className="block text-sm font-medium text-slate-700" htmlFor="notes">
          Analyst notes
        </label>
        <textarea
          id="notes"
          rows={4}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Add notes for the audit trail..."
          className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
        />
      </div>

      <button
        type="button"
        disabled={disableActions}
        className="mt-3 rounded bg-green-700 px-4 py-2 text-sm text-white disabled:opacity-50"
        onClick={() => runAction("resolve")}
      >
        Submit resolution
      </button>

      {message ? <p className="mt-2 text-sm text-slate-600">{message}</p> : null}
    </section>
  );
}
