"use client";

import { useQuery } from "@tanstack/react-query";
import { getAlerts } from "@/lib/api";
import { formatRupees } from "@/lib/utils";

export default function TransactionsPage() {
  const { data, isLoading } = useQuery({ queryKey: ["transactions-proxy"], queryFn: () => getAlerts() });

  return (
    <>
      <div className="topbar">
        <div className="title">Scored Transactions</div>
      </div>
      <section className="card">
        {isLoading && <div className="muted">Loading transaction list...</div>}
        {(data ?? []).map((row) => (
          <div key={row.tx_id} className="queue-row">
            <div>
              <div style={{ fontWeight: 700 }}>{row.tx_id}</div>
              <div className="muted">
                {formatRupees(row.amount_rupees)} · {row.tx_type}
              </div>
            </div>
            <span className="chip">{row.final_score}</span>
          </div>
        ))}
      </section>
    </>
  );
}
