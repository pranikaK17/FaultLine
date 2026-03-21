"use client";

import { useState } from "react";
import { resolveAlert } from "@/lib/api";
import { AlertStatus, AlertResolution } from "@/types";

interface AlertDetailProps {
  alertId: string;
  currentStatus: AlertStatus;
  onResolved: () => void;
}

export default function AlertDetail({ alertId, currentStatus, onResolved }: AlertDetailProps) {
  const [resolution, setResolution] = useState<AlertResolution>("under_investigation");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const submit = async () => {
    setSaving(true);
    try {
      await resolveAlert(alertId, resolution, notes);
      onResolved();
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="card">
      <div className="section-title">Analyst Action Module</div>
      <div className="muted">Current status: {currentStatus}</div>
      <div style={{ marginTop: "0.5rem", display: "grid", gap: "0.5rem" }}>
        <select className="chip" value={resolution} onChange={(e) => setResolution(e.target.value as AlertResolution)}>
          <option value="confirmed_fraud">Confirmed fraud</option>
          <option value="false_positive">False positive</option>
          <option value="under_investigation">Under investigation</option>
          <option value="escalated_str">Escalated STR</option>
        </select>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Investigation notes"
          style={{ minHeight: 90, background: "#0f1b2d", color: "#d4e2ff", border: "1px solid #2a3f60", borderRadius: 10 }}
        />
        <button className="btn" onClick={submit} disabled={saving}>
          {saving ? "Saving..." : "Submit Action"}
        </button>
      </div>
    </section>
  );
}
