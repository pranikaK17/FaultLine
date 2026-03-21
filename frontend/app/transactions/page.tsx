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
  const [page, setPage] = useState(1);
  const pageSize = 25;

  const { data = [], isLoading } = useQuery({
    queryKey: ["transactions", query, risk, flaggedOnly, page],
    queryFn: () =>
      getTransactions({
        query,
        risk_level: risk as "all" | "low" | "medium" | "high" | "critical",
        flagged_only: flaggedOnly,
        page,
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
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">Transactions</h1>
      <div className="flex flex-wrap gap-2">
        <input className="rounded border p-2 text-sm" placeholder="Search tx_id or account_id" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className="rounded border p-2 text-sm" value={risk} onChange={(e) => setRisk(e.target.value)}>
          <option value="all">All levels</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option>
        </select>
        <select className="rounded border p-2 text-sm" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="final_score_desc">Sort by score</option><option value="time_desc">Sort by time</option><option value="amount_desc">Sort by amount</option>
        </select>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={flaggedOnly} onChange={(e) => setFlaggedOnly(e.target.checked)} /> Flagged only</label>
        <button type="button" className="rounded bg-slate-900 px-3 py-2 text-sm text-white" onClick={() => downloadCsv(filtered)}>Export CSV</button>
      </div>
      {isLoading ? <p className="text-sm text-slate-600">Loading transactions...</p> : null}

      <div className="overflow-x-auto rounded border">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50"><tr><th className="p-2 text-left">tx_id</th><th className="p-2 text-left">bank</th><th className="p-2 text-left">amount</th><th className="p-2 text-left">type</th><th className="p-2 text-left">score</th><th className="p-2 text-left">level</th><th className="p-2 text-left">flagged</th><th className="p-2 text-left">time</th></tr></thead>
          <tbody>{filtered.map((r) => <tr key={r.tx_id} className="border-t"><td className="p-2">{r.tx_id}</td><td className="p-2">{r.bank_id}</td><td className="p-2">{r.amount_rupees}</td><td className="p-2">{r.tx_type}</td><td className="p-2">{r.final_score}</td><td className="p-2">{r.risk_level}</td><td className="p-2">{r.flagged ? "yes" : "no"}</td><td className="p-2">{new Date(r.tx_timestamp).toLocaleString()}</td></tr>)}</tbody>
        </table>
      </div>

      <div className="flex items-center gap-2">
        <button type="button" className="rounded border px-2 py-1 text-sm disabled:opacity-50" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Prev</button>
        <span className="text-sm">Page {page}</span>
        <button type="button" className="rounded border px-2 py-1 text-sm" onClick={() => setPage((p) => p + 1)}>Next</button>
      </div>
    </main>
  );
}
