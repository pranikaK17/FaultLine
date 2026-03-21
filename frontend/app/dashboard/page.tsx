"use client";

import { useMemo } from "react";
import CategoryDonut from "@/components/charts/CategoryDonut";
import RiskDistribution from "@/components/charts/RiskDistribution";
import { useWebSocket } from "@/hooks/useWebSocket";
import { getModelStats } from "@/lib/api";
import { formatRupees } from "@/lib/utils";
import { useQuery } from "@tanstack/react-query";

type StreamItem = {
  tx_id: string;
  amount: number;
  type: string;
  score: number;
  level: string;
  time: string;
};

export default function DashboardPage() {
  const wsUrl = `${process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000"}/transactions/stream`;
  const { lastMessage, isConnected } = useWebSocket(wsUrl);
  const { data: modelStats } = useQuery({
    queryKey: ["model-stats"],
    queryFn: getModelStats,
  });

  const fallbackStream: StreamItem[] = [
    { tx_id: "UPI-01817", amount: 10546, type: "UPI", score: 82, level: "critical", time: "18:10" },
    { tx_id: "NEFT-19221", amount: 7019, type: "NEFT", score: 61, level: "high", time: "18:09" },
    { tx_id: "IMPS-11920", amount: 2845, type: "IMPS", score: 37, level: "medium", time: "18:08" },
  ];

  const stream = useMemo(() => {
    if (!lastMessage) return fallbackStream;
    try {
      const parsed = JSON.parse(lastMessage) as StreamItem;
      return [parsed, ...fallbackStream].slice(0, 12);
    } catch {
      return fallbackStream;
    }
  }, [lastMessage]);

  const chartData = [
    { bucket: "0-24", count: 240 },
    { bucket: "25-49", count: 110 },
    { bucket: "50-74", count: 54 },
    { bucket: "75-100", count: 22 },
  ];
  const donutData = [
    { name: "velocity", value: 33 },
    { name: "off-hours", value: 20 },
    { name: "balance-drain", value: 24 },
    { name: "FATF", value: 12 },
    { name: "other", value: 11 },
  ];

  return (
    <>
      <div className="grid-4">
        <section className="card">
          <div className="muted">Total Transactions (Last 24 Hours)</div>
          <div className="metric">18,402</div>
          <div className="muted">Across all monitored payment channels</div>
        </section>
        <section className="card">
          <div className="muted">Flagged Alerts</div>
          <div className="metric">143</div>
          <div className="muted">Risk score greater than or equal to 25 today</div>
        </section>
        <section className="card">
          <div className="muted">Alerts Under Review</div>
          <div className="metric">28</div>
          <div className="muted">Current status: Assigned</div>
        </section>
        <section className="card">
          <div className="muted">Model Accuracy</div>
          <div className="metric">{((modelStats?.accuracy ?? 0.992) * 100).toFixed(1)}%</div>
          <div className="muted">{isConnected ? "WebSocket connection active" : "Displaying fallback stream data"}</div>
        </section>
      </div>

      <div className="grid-2" style={{ marginTop: "0.75rem" }}>
        <section className="card">
          <div className="section-title">Risk Distribution</div>
          <RiskDistribution data={chartData} />
        </section>
        <section className="card">
          <div className="section-title">Alert Categories</div>
          <CategoryDonut data={donutData} />
        </section>
      </div>

      <section className="card" style={{ marginTop: "0.75rem" }}>
        <div className="section-title">Live Transaction Stream</div>
        <div className="muted">The latest 10-15 transactions are displayed first</div>
        {stream.map((row) => (
          <div className="queue-row" key={row.tx_id + row.time}>
            <div>
              <div style={{ fontWeight: 700 }}>{row.tx_id}</div>
              <div className="muted">
                {formatRupees(row.amount)} · {row.type} · {row.time}
              </div>
            </div>
            <div style={{ display: "grid", justifyItems: "end", gap: "0.25rem" }}>
              <span className="chip">{row.level}</span>
              <div style={{ width: 130 }} className="progress">
                <span style={{ width: `${row.score}%` }} />
              </div>
            </div>
          </div>
        ))}
      </section>
    </>
  );
}
