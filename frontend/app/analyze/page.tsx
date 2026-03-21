"use client";

import React, { useState } from "react";

import RiskGauge from "../../components/charts/RiskGauge";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK !== "false";

type TxType =
  | "IMPS"
  | "NEFT"
  | "RTGS"
  | "UPI"
  | "CASH_DEPOSIT"
  | "CASH_WITHDRAWAL"
  | "INTERNATIONAL_WIRE";

type RiskLevel = "low" | "medium" | "high" | "critical";

interface RiskResult {
  final_score: number;
  risk_level: RiskLevel;
  reasons: string[];
  factors: Array<{ name: string; layer: string; value: string; contribution: number }>;
}

export default function AnalyzePage() {
  const [txType, setTxType] = useState<TxType>("UPI");
  const [amount, setAmount] = useState(50000);
  const [category, setCategory] = useState("transfer");
  const [hour, setHour] = useState(2);
  const [ipCountry, setIpCountry] = useState("IN");
  const [note, setNote] = useState("");
  const [balance, setBalance] = useState(150000);
  const [isInternational, setIsInternational] = useState(false);
  const [result, setResult] = useState<RiskResult | null>(null);

  const loadPreset = (kind: "smurf" | "normal") => {
    if (kind === "smurf") {
      setTxType("CASH_DEPOSIT");
      setAmount(980000);
      setCategory("others");
      setHour(1);
      setIpCountry("IN");
      setNote("kyc update urgent");
      setBalance(1000000);
      setIsInternational(false);
    } else {
      setTxType("UPI");
      setAmount(850);
      setCategory("groceries");
      setHour(18);
      setIpCountry("IN");
      setNote("milk and veggies");
      setBalance(30000);
      setIsInternational(false);
    }
  };

  const submit = async () => {
    if (USE_MOCK) {
      setResult({
        final_score: amount > 500000 ? 82 : 12,
        risk_level: amount > 500000 ? "critical" : "low",
        reasons: amount > 500000 ? ["Near-CTR smurfing pattern", "Off-hours high value"] : ["Routine payment"],
        factors: [
          { name: "rule_score", layer: "rules", value: String(amount), contribution: amount > 500000 ? 75 : 5 },
        ],
      });
      return;
    }

    const payload = {
      tx_id: crypto.randomUUID(),
      bank_id: "BANK-001",
      account_id: "ACC-001",
      recipient_id: "RCPT-001",
      amount_paise: Math.round(amount * 100),
      tx_type: txType,
      upi_category: txType === "UPI" ? category : "others",
      tx_timestamp: new Date().toISOString(),
      hour_of_day: hour,
      ip_country: ipCountry,
      device_fingerprint: "web-manual",
      note,
      account_balance_paise: Math.round(balance * 100),
      is_international: isInternational,
    };

    const res = await fetch(`${API}/score`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setResult(await res.json());
  };

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">Analyze Transaction</h1>
      <div className="grid gap-3 md:grid-cols-2">
        <input type="number" className="rounded border p-2" value={amount} onChange={(e) => setAmount(Number(e.target.value))} placeholder="Amount (INR)" />
        <select className="rounded border p-2" value={txType} onChange={(e) => setTxType(e.target.value as TxType)}>
          <option>IMPS</option><option>NEFT</option><option>RTGS</option><option>UPI</option><option>CASH_DEPOSIT</option><option>CASH_WITHDRAWAL</option><option>INTERNATIONAL_WIRE</option>
        </select>
        {txType === "UPI" ? <input className="rounded border p-2" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="UPI category" /> : null}
        <input type="number" min={0} max={23} className="rounded border p-2" value={hour} onChange={(e) => setHour(Number(e.target.value))} placeholder="Hour" />
        <input className="rounded border p-2" value={ipCountry} onChange={(e) => setIpCountry(e.target.value.toUpperCase())} placeholder="IP country" />
        <input type="number" className="rounded border p-2" value={balance} onChange={(e) => setBalance(Number(e.target.value))} placeholder="Account balance (INR)" />
        <input className="rounded border p-2 md:col-span-2" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Note" />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={isInternational} onChange={(e) => setIsInternational(e.target.checked)} />
          Is international
        </label>
      </div>
      <div className="flex gap-2">
        <button className="rounded bg-slate-100 px-3 py-2 text-sm" onClick={() => loadPreset("smurf")} type="button">Load smurfing scenario</button>
        <button className="rounded bg-slate-100 px-3 py-2 text-sm" onClick={() => loadPreset("normal")} type="button">Load normal transaction</button>
        <button className="rounded bg-slate-900 px-4 py-2 text-sm text-white" onClick={submit} type="button">Score</button>
      </div>

      {result ? (
        <section className="space-y-3 rounded border p-4">
          <RiskGauge score={result.final_score} level={result.risk_level} />
          <h2 className="text-lg font-semibold">Reasons</h2>
          <ul className="list-disc pl-5 text-sm">{result.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
          <h2 className="text-lg font-semibold">Factors</h2>
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead><tr><th className="text-left">Name</th><th className="text-left">Layer</th><th className="text-left">Value</th><th className="text-left">Contribution</th></tr></thead>
              <tbody>{result.factors.map((f) => <tr key={f.name}><td>{f.name}</td><td>{f.layer}</td><td>{f.value}</td><td>{f.contribution}</td></tr>)}</tbody>
            </table>
          </div>
        </section>
      ) : null}
    </main>
  );
}
