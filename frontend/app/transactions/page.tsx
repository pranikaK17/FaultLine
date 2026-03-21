"use client";

import React, { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getTransactions } from "@/lib/api";
import { TransactionExplorerRow } from "@/types";

function downloadCsv(rows: TransactionExplorerRow[]) {
  const header = ["tx_id", "account_id", "bank", "amount", "type", "score", "level", "flagged", "time"];
  const lines = rows.map((r) =>
    [r.tx_id, r.account_id, r.bank_id, r.amount_rupees, r.tx_type, r.final_score, r.risk_level, r.flagged, r.tx_timestamp].join(","),
  );
  const blob = new Blob([`${header.join(",")}\n${lines.join("\n")}`], { type: "text/csv" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "transactions.csv";
  a.click();
  URL.revokeObjectURL(url);
}

export default function TransactionsPage() {
  const [query, setQuery] = useState("");
  const [risk, setRisk] = useState("all");
  const [flaggedOnly, setFlaggedOnly] = useState(false);
  const [sort, setSort] = useState("final_score_desc");
  const pageSize = 1000;

  const { data = [], isLoading } = useQuery({
    queryKey: ["transactions", query, risk, flaggedOnly],
    queryFn: () =>
      getTransactions({
        query,
        risk_level: risk as "all" | "low" | "medium" | "high" | "critical",
        flagged_only: flaggedOnly,
        page: 1,
        page_size: pageSize,
      }),
  });

  const filtered = useMemo(() => {
    let rows = [...data];
    if (sort === "final_score_desc") rows = rows.sort((a, b) => b.final_score - a.final_score);
    if (sort === "amount_desc") rows = rows.sort((a, b) => b.amount_rupees - a.amount_rupees);
    if (sort === "time_desc") rows = rows.sort((a, b) => +new Date(b.tx_timestamp) - +new Date(a.tx_timestamp));
    return rows;
  }, [data, sort]);

  return (
    <div className="flex flex-col gap-4 flex-1" style={{ minHeight: 0 }}>
      <h1 className="text-2xl font-semibold shrink-0">Transactions</h1>
      <div className="flex flex-wrap shrink-0 items-center">
        <input className="chip" style={{ outline: 'none', minWidth: '200px', marginRight: '1.2rem', marginBottom: '0.5rem' }} placeholder="Search tx_id or account_id" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className="chip" style={{ outline: 'none', marginRight: '1.2rem', marginBottom: '0.5rem' }} value={risk} onChange={(e) => setRisk(e.target.value)}>
          <option value="all">All levels</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option>
        </select>
        <select className="chip" style={{ outline: 'none', marginRight: '1.2rem', marginBottom: '0.5rem' }} value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="final_score_desc">Sort by score</option><option value="time_desc">Sort by time</option><option value="amount_desc">Sort by amount</option>
        </select>
        <label className="chip flex items-center gap-2 cursor-pointer" style={{ margin: 0, marginRight: '1.2rem', marginBottom: '0.5rem' }}>
          <input type="checkbox" checked={flaggedOnly} onChange={(e) => setFlaggedOnly(e.target.checked)} /> Flagged only
        </label>
        <button type="button" className="btn mb-2" style={{ marginLeft: 'auto' }} onClick={() => downloadCsv(filtered)}>Export CSV</button>
      </div>
      {isLoading ? <p className="text-sm text-slate-600 shrink-0">Loading transactions...</p> : null}

      <div className="overflow-auto rounded border flex-1 bg-white" style={{ minHeight: 0 }}>
        <table className="min-w-full text-sm relative">
          <thead className="bg-slate-50 sticky top-0 z-10" style={{ boxShadow: "0 1px 2px rgba(0,0,0,0.05)" }}>
            <tr><th className="p-2 text-left">tx_id</th><th className="p-2 text-left">bank</th><th className="p-2 text-left">amount</th><th className="p-2 text-left">type</th><th className="p-2 text-left">score</th><th className="p-2 text-left">level</th><th className="p-2 text-left">flagged</th><th className="p-2 text-left">time</th></tr>
          </thead>
          <tbody>{filtered.map((r) => <tr key={r.tx_id} className="border-t"><td className="p-2">{r.tx_id}</td><td className="p-2">{r.bank_id}</td><td className="p-2">{r.amount_rupees}</td><td className="p-2">{r.tx_type}</td><td className="p-2">{r.final_score}</td><td className="p-2">{r.risk_level}</td><td className="p-2">{r.flagged ? "yes" : "no"}</td><td className="p-2">{new Date(r.tx_timestamp).toLocaleString()}</td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}
