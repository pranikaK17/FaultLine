"use client";

import React, { useMemo, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useQuery } from "@tanstack/react-query";
import { getBankBaselines } from "@/lib/api";
import { BankBaseline } from "@/types";

type BankRow = BankBaseline;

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
  const { data: allRows = [], isLoading } = useQuery({
    queryKey: ["bank-baselines"],
    queryFn: getBankBaselines,
  });

  const rows = useMemo(
    () =>
      allRows.filter(
        (r) =>
          (type === "all" || r.bank_type === type) &&
          r.bank_name.toLowerCase().includes(q.toLowerCase()),
      ),
    [allRows, q, type],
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
        {isLoading ? <div className="muted">Loading bank baselines...</div> : null}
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
