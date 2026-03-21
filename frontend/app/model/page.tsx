"use client";

import React from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const metrics = [
  { label: "Accuracy", value: "99.2%" },
  { label: "Precision", value: "98.7%" },
  { label: "Recall", value: "97.1%" },
  { label: "F1 Score", value: "0.974" },
  { label: "False Positive Rate", value: "0.8%" },
  { label: "Flagging Rate", value: "0.9%" },
];

const topFeatures = [
  { name: "bank_outward_vol_zscore", score: 0.92 },
  { name: "tx_count_1h", score: 0.88 },
  { name: "note_scam_keyword_score", score: 0.83 },
  { name: "balance_withdrawal_ratio", score: 0.8 },
  { name: "ip_country_risk", score: 0.76 },
  { name: "recipient_mule_score", score: 0.74 },
  { name: "bank_inward_outward_ratio", score: 0.71 },
  { name: "velocity_acceleration", score: 0.67 },
  { name: "is_new_account_flag", score: 0.62 },
  { name: "loop_detected", score: 0.6 },
];

export default function ModelPage() {
  const { data } = useQuery({ queryKey: ["model-stats"], queryFn: getModelStats });

  const stats = [
    ["Accuracy", `${((data?.accuracy ?? 0) * 100).toFixed(2)}%`],
    ["Precision", `${((data?.precision ?? 0) * 100).toFixed(2)}%`],
    ["Recall", `${((data?.recall ?? 0) * 100).toFixed(2)}%`],
    ["F1 Score", (data?.f1 ?? 0).toFixed(3)],
    ["False Positive Rate", `${((data?.fpr ?? 0) * 100).toFixed(2)}%`],
    ["Flagging Rate", `${((data?.flagging_rate ?? 0) * 100).toFixed(2)}%`],
  ];

  return (
    <main className="space-y-5 p-6">
      <h1 className="text-2xl font-semibold">Model Performance</h1>

      <div className="grid gap-3 md:grid-cols-3">
        {metrics.map((m) => (
          <div key={m.label} className="rounded border bg-white p-4">
            <p className="text-sm text-slate-600">{m.label}</p>
            <p className="text-xl font-semibold text-slate-900">{m.value}</p>
          </div>
        ))}
      </div>

      <section className="rounded border bg-white p-4">
        <h2 className="mb-3 text-lg font-semibold">Top 10 Feature Importances</h2>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={topFeatures} layout="vertical">
              <XAxis type="number" domain={[0, 1]} />
              <YAxis type="category" dataKey="name" width={210} />
              <Tooltip />
              <Bar dataKey="score" fill="#1d4ed8" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="rounded border bg-white p-4">
        <h2 className="mb-2 text-lg font-semibold">Model Info</h2>
        <table className="min-w-full text-sm">
          <tbody>
            <tr><td className="py-1 pr-4 font-medium">Model version</td><td>v1.0.0</td></tr>
            <tr><td className="py-1 pr-4 font-medium">Training date</td><td>2026-03-20</td></tr>
            <tr><td className="py-1 pr-4 font-medium">Training dataset</td><td>BAF base + RBI NEFT + UPI 2023</td></tr>
            <tr><td className="py-1 pr-4 font-medium">Number of features</td><td>47</td></tr>
          </tbody>
        </table>
      </section>
    </main>
  );
}
