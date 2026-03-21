"use client";

import { useQuery } from "@tanstack/react-query";
import { getBankBaselines } from "@/lib/api";

export default function BankBaselinesPage() {
  const { data, isLoading } = useQuery({ queryKey: ["bank-baselines"], queryFn: getBankBaselines });

  return (
    <>
      <div className="topbar">
        <div className="title">NEFT Bank Baseline Explorer</div>
        <span className="chip">{data?.length ?? 0} banks</span>
      </div>
      <section className="card">
        {isLoading && <div className="muted">Loading bank baselines...</div>}
        {(data ?? []).map((b) => (
          <div key={b.bank_id} className="queue-row">
            <div>
              <div style={{ fontWeight: 700 }}>{b.bank_name}</div>
              <div className="muted">{b.bank_type}</div>
              <div className="muted">
                Mean ± Std: {b.outward_vol_mean.toFixed(1)} ± {b.outward_vol_std.toFixed(1)}
              </div>
            </div>
            <span className="chip">Ratio p95 {b.inward_outward_ratio_p95.toFixed(2)}</span>
          </div>
        ))}
      </section>
    </>
  );
}
