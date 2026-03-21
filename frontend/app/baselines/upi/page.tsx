"use client";

import React, { useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useQuery } from "@tanstack/react-query";
import { getUPIBaselines } from "@/lib/api";
import { UPICategoryBaseline } from "@/types";

type UpiBaseline = UPICategoryBaseline;

export default function UpiBaselinesPage() {
  const [expanded, setExpanded] = useState<string | null>(null);
  const { data: rows = [], isLoading } = useQuery({
    queryKey: ["upi-baselines"],
    queryFn: getUPIBaselines,
  });

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">UPI Category Baselines</h1>
      <div className="grid gap-4 md:grid-cols-2">
        {isLoading ? <div className="muted">Loading UPI baselines...</div> : null}
        {rows.map((row) => (
          <article key={row.category} className="rounded border bg-white p-4">
            <button type="button" className="w-full text-left" onClick={() => setExpanded(expanded === row.category ? null : row.category)}>
              <p className="text-lg font-semibold capitalize">{row.category}</p>
              <p className="text-sm text-slate-600">
                Velocity median/P99: {row.velocity_median_per_hour} / {row.velocity_p99_per_hour} per hour
              </p>
            </button>

            <div className="mt-3 overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead><tr><th className="text-left">P25</th><th className="text-left">P50</th><th className="text-left">P75</th><th className="text-left">P95</th><th className="text-left">P99</th></tr></thead>
                <tbody><tr><td>{row.amount_p25}</td><td>{row.amount_p50}</td><td>{row.amount_p75}</td><td>{row.amount_p95}</td><td>{row.amount_p99}</td></tr></tbody>
              </table>
              <p className="mt-2 text-sm text-slate-600">Median balance ratio: {row.median_balance_ratio.toFixed(2)}</p>
            </div>

            {expanded === row.category ? (
              <div className="mt-3 h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={row.hourly_distribution.map((value, hour) => ({ hour, value }))}>
                    <XAxis dataKey="hour" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="value" fill="#0f766e" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : null}
          </article>
        ))}
      </div>
    </main>
  );
}
