"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import RiskGauge from "@/components/charts/RiskGauge";
import { getAlert, getBankBaseline, getUPIBaseline } from "@/lib/api";
import { formatRupees, getRiskBg, getRiskColor } from "@/lib/utils";

export default function AlertDetailPage({ params }: { params: { id: string } }) {
  const { data: alert, isLoading } = useQuery({
    queryKey: ["alert", params.id],
    queryFn: () => getAlert(params.id),
  });

  const { data: bankBaseline } = useQuery({
    queryKey: ["bank-baseline", alert?.bank_id],
    queryFn: () => getBankBaseline(alert?.bank_id ?? ""),
    enabled: Boolean(alert?.bank_id),
  });

  const { data: upiBaseline } = useQuery({
    queryKey: ["upi-baseline", alert?.upi_category],
    queryFn: () => getUPIBaseline(alert?.upi_category ?? "transfer"),
    enabled: Boolean(alert?.upi_category),
  });

  if (isLoading || !alert) {
    return <section className="card">Loading alert details...</section>;
  }

  return (
    <>
      <div className="topbar">
        <div className="title">Alert Review: {params.id.toUpperCase()}</div>
        <Link className="btn secondary" href="/alerts">
          Back to Alert Queue
        </Link>
      </div>

      <section className="card">
        <div style={{ display: "flex", gap: "1rem", alignItems: "center", flexWrap: "wrap" }}>
          <RiskGauge score={alert.final_score} level={alert.severity} />
          <div>
            <div className={`chip ${getRiskBg(alert.severity)} ${getRiskColor(alert.severity)}`}>
              Severity: {alert.severity.toUpperCase()}
            </div>
            <div className="metric">{formatRupees(alert.amount_rupees)}</div>
            <div className="muted">
              {alert.tx_type} · {new Date(alert.created_at).toLocaleString("en-IN")}
            </div>
            <div className="muted">Bank ID: {alert.bank_id}</div>
          </div>
        </div>
      </section>

      <section className="card" style={{ marginTop: "0.75rem" }}>
        <div className="section-title">Factor Breakdown</div>
        {alert.risk_result.factors.map((factor) => (
          <div key={factor.name} className="queue-row">
            <div>
              <div style={{ fontWeight: 600 }}>
                {factor.name} · {factor.layer}
              </div>
              <div className="muted">{factor.value}</div>
            </div>
            <div style={{ width: 160 }}>
              <div className="muted" style={{ textAlign: "right" }}>
                {factor.contribution}
              </div>
              <div className="progress">
                <span style={{ width: `${factor.contribution}%` }} />
              </div>
            </div>
          </div>
        ))}
      </section>

      <div className="grid-2" style={{ marginTop: "0.75rem" }}>
        <section className="card">
          <div className="section-title">Risk Explanations</div>
          <ul style={{ lineHeight: 1.8, marginBottom: 0 }}>
            {alert.risk_result.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </section>
        <section className="card">
          <div className="section-title">Analyst Actions</div>
          <div className="muted">
            The action module from `components/alerts/AlertDetail.tsx` will be mounted here.
          </div>
          <div style={{ display: "grid", gap: "0.5rem", marginTop: "0.8rem" }}>
            <button className="btn">Escalate to STR Workflow</button>
            <button className="btn secondary">Mark as Under Investigation</button>
            <button className="btn success">Resolve as False Positive</button>
          </div>
        </section>
      </div>

      <div className="grid-2" style={{ marginTop: "0.75rem" }}>
        <section className="card">
          <div className="section-title">NEFT Bank Baseline Panel</div>
          <div className="muted">12-year bank context derived from RBI NEFT data (2008-2020)</div>
          <div className="kpi">
            <span className="muted">Bank Name</span>
            <span>{bankBaseline?.bank_name ?? "-"}</span>
          </div>
          <div className="kpi">
            <span className="muted">Normal Monthly Volume Range</span>
            <span>
              {(bankBaseline?.outward_vol_mean ?? 0).toFixed(0)} ± {(bankBaseline?.outward_vol_std ?? 0).toFixed(0)}
            </span>
          </div>
          <div className="kpi">
            <span className="muted">Inward/Outward Ratio P95</span>
            <span>{(bankBaseline?.inward_outward_ratio_p95 ?? 0).toFixed(2)}x</span>
          </div>
        </section>
        <section className="card">
          <div className="section-title">UPI Category Context Panel</div>
          <div className="muted">Category distribution derived from the UPI 2023 dataset</div>
          <div className="kpi">
            <span className="muted">P95 / P99</span>
            <span>
              {formatRupees(upiBaseline?.amount_p95 ?? 0)} / {formatRupees(upiBaseline?.amount_p99 ?? 0)}
            </span>
          </div>
          <div className="kpi">
            <span className="muted">Median Category Balance Ratio</span>
            <span>{(upiBaseline?.median_balance_ratio ?? 0).toFixed(3)}</span>
          </div>
          <div className="kpi">
            <span className="muted">Velocity P99 per Hour</span>
            <span>{(upiBaseline?.velocity_p99_per_hour ?? 0).toFixed(1)}</span>
          </div>
        </section>
      </div>
    </>
  );
}
