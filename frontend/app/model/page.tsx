"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { getModelFeatures, getModelStats, getModelVersions } from "@/lib/api";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function ModelPage() {
  const { data } = useQuery({ queryKey: ["model-stats"], queryFn: getModelStats });
  const { data: features = [] } = useQuery({ queryKey: ["model-features"], queryFn: getModelFeatures });
  const { data: versions = [] } = useQuery({ queryKey: ["model-versions"], queryFn: getModelVersions });
  const topFeatures = features.slice(0, 10);

  const metrics = React.useMemo(() => [
    { label: "Accuracy", value: `${((data?.accuracy ?? 0) * 100).toFixed(2)}%` },
    { label: "Precision", value: `${((data?.precision ?? 0) * 100).toFixed(2)}%` },
    { label: "Recall", value: `${((data?.recall ?? 0) * 100).toFixed(2)}%` },
    { label: "F1 Score", value: (data?.f1 ?? 0).toFixed(3) },
    { label: "False Positive Rate", value: `${((data?.fpr ?? 0) * 100).toFixed(2)}%` },
    { label: "Flagging Rate", value: `${((data?.flagging_rate ?? 0) * 100).toFixed(2)}%` },
  ], [data]);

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
              <Bar dataKey="importance" fill="#1d4ed8" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="rounded border bg-white p-4">
        <h2 className="mb-2 text-lg font-semibold">Model Info</h2>
        <table className="min-w-full text-sm">
          <tbody>
            <tr><td className="py-1 pr-4 font-medium">Model version</td><td>{versions[0]?.version ?? data?.model_version ?? "unknown"}</td></tr>
            <tr><td className="py-1 pr-4 font-medium">Model status</td><td>{versions[0]?.status ?? "active"}</td></tr>
            <tr><td className="py-1 pr-4 font-medium">Training dataset</td><td>BAF base + RBI NEFT + UPI 2023</td></tr>
            <tr><td className="py-1 pr-4 font-medium">Number of features</td><td>{features.length || "unknown"}</td></tr>
          </tbody>
        </table>
      </section>
    </main>
  );
}
