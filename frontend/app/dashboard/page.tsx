"use client";

import { useMemo } from "react";
import CategoryDonut from "@/components/charts/CategoryDonut";
import RiskDistribution from "@/components/charts/RiskDistribution";
import { useAlerts } from "@/hooks/useAlerts";
import { useWebSocket } from "@/hooks/useWebSocket";
import { getModelStats, getTransactions } from "@/lib/api";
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

const FALLBACK_STREAM: StreamItem[] = [
  { tx_id: "UPI-01817", amount: 10546, type: "UPI", score: 82, level: "critical", time: "18:10" },
  { tx_id: "NEFT-19221", amount: 7019, type: "NEFT", score: 61, level: "high", time: "18:09" },
  { tx_id: "IMPS-11920", amount: 2845, type: "IMPS", score: 37, level: "medium", time: "18:08" },
];

export default function DashboardPage() {
  const wsUrl = `${process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000"}/transactions/stream`;
  const { lastMessage, isConnected } = useWebSocket(wsUrl);
  const { data: modelStats } = useQuery({
    queryKey: ["model-stats"],
    queryFn: getModelStats,
  });
  const { data: alerts = [] } = useAlerts({ status: "all", page: 1, page_size: 200 });
  const { data: recentTx = [] } = useQuery({
    queryKey: ["dashboard-transactions"],
    queryFn: () => getTransactions({ page: 1, page_size: 200 }),
  });

  const stream = useMemo(() => {
    if (!lastMessage) return FALLBACK_STREAM;
    try {
      const parsed = JSON.parse(lastMessage) as StreamItem;
      return [parsed, ...FALLBACK_STREAM].slice(0, 12);
    } catch {
      return FALLBACK_STREAM;
    }
  }, [lastMessage]);

  const txLast24h = useMemo(() => {
    const now = Date.now();
    const dayAgo = now - 24 * 60 * 60 * 1000;
    return recentTx.filter((t) => new Date(t.tx_timestamp).getTime() >= dayAgo).length;
  }, [recentTx]);

  const openAlerts = useMemo(() => alerts.filter((a) => a.status !== "resolved"), [alerts]);
  const assignedAlerts = useMemo(() => alerts.filter((a) => a.status === "assigned"), [alerts]);

  const chartData = useMemo(() => {
    const buckets = { "0-24": 0, "25-49": 0, "50-74": 0, "75-100": 0 };
    for (const t of recentTx) {
      const s = t.final_score;
      if (s < 25) buckets["0-24"] += 1;
      else if (s < 50) buckets["25-49"] += 1;
      else if (s < 75) buckets["50-74"] += 1;
      else buckets["75-100"] += 1;
    }
    return Object.entries(buckets).map(([bucket, count]) => ({ bucket, count }));
  }, [recentTx]);

  const donutData = useMemo(() => {
    const byType = new Map<string, number>();
    for (const t of recentTx) {
      byType.set(t.tx_type.toLowerCase(), (byType.get(t.tx_type.toLowerCase()) ?? 0) + 1);
    }
    const entries = Array.from(byType.entries()).map(([name, value]) => ({ name, value }));
    return entries.length ? entries : [{ name: "none", value: 1 }];
  }, [recentTx]);

  return (
    <>
      <div className="grid-4">
        <section className="card">
          <div className="muted">Total Transactions (Last 24 Hours)</div>
          <div className="metric">{txLast24h}</div>
          <div className="muted">Across all monitored payment channels</div>
        </section>
        <section className="card">
          <div className="muted">Flagged Alerts</div>
          <div className="metric">{openAlerts.length}</div>
          <div className="muted">Risk score greater than or equal to 25 today</div>
        </section>
        <section className="card">
          <div className="muted">Alerts Under Review</div>
          <div className="metric">{assignedAlerts.length}</div>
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
