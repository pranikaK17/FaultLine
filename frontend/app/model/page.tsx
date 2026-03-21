"use client";

import { useQuery } from "@tanstack/react-query";
import { getModelStats } from "@/lib/api";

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
    <>
      <div className="topbar">
        <div className="title">Model Statistics</div>
        <span className="chip">{data?.model_version ?? "unavailable"}</span>
      </div>
      <section className="grid-3">
        {stats.map(([k, v]) => (
          <div key={k} className="card">
            <div className="muted">{k}</div>
            <div className="metric">{v}</div>
          </div>
        ))}
      </section>
    </>
  );
}
