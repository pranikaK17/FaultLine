"use client";

import React, { useMemo, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type BankRow = {
  bank_id: string;
  bank_name: string;
  bank_type: string;
  outward_vol_mean: number;
  outward_vol_std: number;
  seasonal_multipliers: number[];
  inward_outward_ratio_p95: number;
  last_updated: string;
};

const MOCK: BankRow[] = [
  {
    bank_id: "B001",
    bank_name: "State Bank of India",
    bank_type: "PSU",
    outward_vol_mean: 1250000,
    outward_vol_std: 110000,
    seasonal_multipliers: [0.82, 0.84, 0.89, 0.93, 0.96, 1.01, 1.05, 1.1, 1.14, 1.08, 1.02, 1.16],
    inward_outward_ratio_p95: 1.34,
    last_updated: new Date().toISOString(),
  },
];

function peakMonth(values: number[]): number {
  let idx = 0;
  values.forEach((v, i) => {
    if (v > values[idx]) idx = i;
  });
  return idx + 1;
}

export default function BankBaselinesPage() {
  const [q, setQ] = useState("");
  const [type, setType] = useState("all");
  const [expanded, setExpanded] = useState<string | null>(null);

  const rows = useMemo(
    () =>
      MOCK.filter(
        (r) =>
          (type === "all" || r.bank_type === type) &&
          r.bank_name.toLowerCase().includes(q.toLowerCase()),
      ),
    [q, type],
  );

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">Bank Baselines</h1>
      <div className="flex gap-2">
        <input className="rounded border p-2 text-sm" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search bank name" />
        <select className="rounded border p-2 text-sm" value={type} onChange={(e) => setType(e.target.value)}>
          <option value="all">All types</option><option value="PSU">PSU</option><option value="Private">Private</option><option value="Cooperative">Cooperative</option><option value="RRB">RRB</option><option value="Foreign">Foreign</option>
        </select>
      </div>

      <div className="space-y-3">
        {rows.map((r) => (
          <article key={r.bank_id} className="rounded border bg-white p-4">
            <button type="button" className="flex w-full items-center justify-between text-left" onClick={() => setExpanded(expanded === r.bank_id ? null : r.bank_id)}>
              <div>
                <p className="font-semibold">{r.bank_name}</p>
                <p className="text-sm text-slate-600">
                  {r.bank_type} • Range {Math.round(r.outward_vol_mean - r.outward_vol_std)} - {Math.round(r.outward_vol_mean + r.outward_vol_std)} • Peak month {peakMonth(r.seasonal_multipliers)}
                </p>
              </div>
              <span className="text-sm text-slate-500">{expanded === r.bank_id ? "Hide" : "Show"}</span>
            </button>

            {expanded === r.bank_id ? (
              <div className="mt-4 space-y-3">
                <p className="text-sm text-slate-700">Inward/Outward ratio P95: {r.inward_outward_ratio_p95.toFixed(2)}</p>
                <div className="h-52 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={r.seasonal_multipliers.map((v, i) => ({ month: i + 1, value: v }))}>
                      <XAxis dataKey="month" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="value" fill="#334155" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            ) : null}
          </article>
        ))}
      </div>
    </main>
  );
}
