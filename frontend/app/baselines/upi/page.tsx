"use client";

import React, { useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type UpiBaseline = {
  category: string;
  amount_p25: number;
  amount_p50: number;
  amount_p75: number;
  amount_p95: number;
  amount_p99: number;
  median_balance_ratio: number;
  velocity_median_per_hour: number;
  velocity_p99_per_hour: number;
  hourly_distribution: number[];
};

const MOCK: UpiBaseline[] = [
  {
    category: "groceries",
    amount_p25: 120,
    amount_p50: 320,
    amount_p75: 760,
    amount_p95: 2100,
    amount_p99: 5000,
    median_balance_ratio: 0.08,
    velocity_median_per_hour: 2,
    velocity_p99_per_hour: 8,
    hourly_distribution: [0, 0, 0, 0, 0, 0.01, 0.02, 0.03, 0.07, 0.08, 0.08, 0.07, 0.06, 0.06, 0.07, 0.08, 0.09, 0.1, 0.08, 0.06, 0.03, 0.01, 0, 0],
  },
];

export default function UpiBaselinesPage() {
  const [expanded, setExpanded] = useState<string | null>(null);

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">UPI Category Baselines</h1>
      <div className="grid gap-4 md:grid-cols-2">
        {MOCK.map((row) => (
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
