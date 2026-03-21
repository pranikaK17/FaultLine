"use client";

import { useState } from "react";
import { scoreTransaction } from "@/lib/api";

export default function AnalyzePage() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [amount, setAmount] = useState(25000);

  const submit = async () => {
    setLoading(true);
    try {
      const now = new Date();
      const res = await scoreTransaction({
        tx_id: `MANUAL-${Date.now()}`,
        bank_id: "0000001",
        account_id: "ACC-MANUAL-001",
        recipient_id: "RCP-MANUAL-001",
        amount_paise: amount * 100,
        tx_type: "UPI",
        upi_category: "transfer",
        tx_timestamp: now.toISOString(),
        hour_of_day: now.getHours(),
        ip_country: "IN",
        device_fingerprint: "manual-console",
        note: "",
        account_balance_paise: 5000000,
        is_international: false,
      });
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <div className="topbar">
        <div className="title">Manual Transaction Analysis</div>
      </div>
      <section className="card">
        <div className="muted">Amount (INR)</div>
        <input
          type="number"
          value={amount}
          onChange={(e) => setAmount(Number(e.target.value))}
          style={{ marginTop: 8, padding: 8, background: "#0e1a2b", color: "#d4e2ff", border: "1px solid #2a3f60", borderRadius: 8 }}
        />
        <div style={{ marginTop: 12 }}>
          <button className="btn" onClick={submit} disabled={loading}>
            {loading ? "Scoring..." : "Score Transaction"}
          </button>
        </div>
      </section>
      {result && (
        <section className="card" style={{ marginTop: "0.75rem" }}>
          <div className="section-title">Score Result</div>
          <div className="metric">{result.final_score}</div>
          <div className="muted">{result.risk_level}</div>
        </section>
      )}
    </>
  );
}
