"use client";

import { useMemo } from "react";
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
  const thresholds = modelStats?.runtime_config?.thresholds;
  const mediumThreshold = thresholds?.medium ?? 25;
  const highThreshold = thresholds?.high ?? 50;
  const criticalThreshold = thresholds?.critical ?? 75;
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
  const highOrCriticalAlerts = useMemo(
    () => alerts.filter((a) => ["high", "critical"].includes(a.severity)),
    [alerts]
  );
  const criticalAlerts = useMemo(() => alerts.filter((a) => a.severity === "critical"), [alerts]);

  const chartData = useMemo(() => {
    const lowLabel = `0-${mediumThreshold - 1}`;
    const mediumLabel = `${mediumThreshold}-${highThreshold - 1}`;
    const highLabel = `${highThreshold}-${criticalThreshold - 1}`;
    const criticalLabel = `${criticalThreshold}-100`;
    const buckets: Record<string, number> = {
      [lowLabel]: 0,
      [mediumLabel]: 0,
      [highLabel]: 0,
      [criticalLabel]: 0,
    };

    for (const t of recentTx) {
      const s = t.final_score;
      if (s < mediumThreshold) buckets[lowLabel] += 1;
      else if (s < highThreshold) buckets[mediumLabel] += 1;
      else if (s < criticalThreshold) buckets[highLabel] += 1;
      else buckets[criticalLabel] += 1;
    }
    return Object.entries(buckets).map(([bucket, count]) => ({ bucket, count }));
  }, [recentTx, mediumThreshold, highThreshold, criticalThreshold]);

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
          <div className="metric">{highOrCriticalAlerts.length}</div>
          <div className="muted">High/Critical fraud alerts (score greater than or equal to {highThreshold})</div>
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
          <div className="section-title">Risk Analysis Summary</div>
          <div className="queue-row">
            <div>
              <div style={{ fontWeight: 700 }}>Critical Alerts</div>
              <div className="muted">Score {criticalThreshold}-100 · STR workflow</div>
            </div>
            <div className="metric" style={{ fontSize: "1.4rem" }}>{criticalAlerts.length}</div>
          </div>
          <div className="queue-row">
            <div>
              <div style={{ fontWeight: 700 }}>High Alerts</div>
              <div className="muted">Score {highThreshold}-{criticalThreshold - 1} · analyst action required</div>
            </div>
            <div className="metric" style={{ fontSize: "1.4rem" }}>{Math.max(highOrCriticalAlerts.length - criticalAlerts.length, 0)}</div>
          </div>
          <div className="queue-row">
            <div>
              <div style={{ fontWeight: 700 }}>Watchlist (Medium)</div>
              <div className="muted">Score {mediumThreshold}-{highThreshold - 1} · monitored only</div>
            </div>
            <div className="metric" style={{ fontSize: "1.4rem" }}>{chartData.find((c) => c.bucket === `${mediumThreshold}-${highThreshold - 1}`)?.count ?? 0}</div>
          </div>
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
