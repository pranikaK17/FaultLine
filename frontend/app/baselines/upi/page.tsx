"use client";

import { useQuery } from "@tanstack/react-query";
import { getUPIBaselines } from "@/lib/api";
import { formatRupees } from "@/lib/utils";

export default function UpiBaselinesPage() {
  const { data, isLoading } = useQuery({ queryKey: ["upi-baselines"], queryFn: getUPIBaselines });

  return (
    <>
      <div className="topbar">
        <div className="title">UPI Category Baseline Explorer</div>
        <span className="chip">{data?.length ?? 0} categories</span>
      </div>
      <section className="card">
        {isLoading && <div className="muted">Loading category baselines...</div>}
        {(data ?? []).map((u) => (
          <div key={u.category} className="queue-row">
            <div>
              <div style={{ fontWeight: 700 }}>{u.category}</div>
              <div className="muted">
                P25/P50/P75: {formatRupees(u.amount_p25)} / {formatRupees(u.amount_p50)} / {formatRupees(u.amount_p75)}
              </div>
              <div className="muted">
                P95/P99: {formatRupees(u.amount_p95)} / {formatRupees(u.amount_p99)}
              </div>
            </div>
            <span className="chip">P99/hr {u.velocity_p99_per_hour.toFixed(2)}</span>
          </div>
        ))}
      </section>
    </>
  );
}
