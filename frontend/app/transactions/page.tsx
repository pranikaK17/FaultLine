"use client";

import React, { useMemo, useState } from "react";

type Row = {
  tx_id: string;
  account_id: string;
  bank: string;
  amount: number;
  type: string;
  score: number;
  level: "low" | "medium" | "high" | "critical";
  flagged: boolean;
  time: string;
};

const MOCK: Row[] = Array.from({ length: 40 }).map((_, i) => ({
  tx_id: `TX-${1000 + i}`,
  account_id: `ACC-${i % 8}`,
  bank: i % 2 ? "HDFC" : "SBI",
  amount: 1000 + i * 700,
  type: i % 3 ? "UPI" : "NEFT",
  score: (i * 7) % 100,
  level: ((i * 7) % 100 >= 75 ? "critical" : (i * 7) % 100 >= 50 ? "high" : (i * 7) % 100 >= 25 ? "medium" : "low"),
  flagged: (i * 7) % 100 >= 25,
  time: new Date(Date.now() - i * 1000 * 60 * 10).toISOString(),
}));

function downloadCsv(rows: Row[]) {
  const header = ["tx_id", "account_id", "bank", "amount", "type", "score", "level", "flagged", "time"];
  const lines = rows.map((r) =>
    [r.tx_id, r.account_id, r.bank, r.amount, r.type, r.score, r.level, r.flagged, r.time].join(","),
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
  const [sort, setSort] = useState("score_desc");
  const [page, setPage] = useState(1);

  const filtered = useMemo(() => {
    let rows = MOCK.filter(
      (r) => r.tx_id.toLowerCase().includes(query.toLowerCase()) || r.account_id.toLowerCase().includes(query.toLowerCase()),
    );
    if (risk !== "all") rows = rows.filter((r) => r.level === risk);
    if (flaggedOnly) rows = rows.filter((r) => r.flagged);
    if (sort === "score_desc") rows = [...rows].sort((a, b) => b.score - a.score);
    if (sort === "amount_desc") rows = [...rows].sort((a, b) => b.amount - a.amount);
    if (sort === "time_desc") rows = [...rows].sort((a, b) => +new Date(b.time) - +new Date(a.time));
    return rows;
  }, [query, risk, flaggedOnly, sort]);

  const pageSize = 25;
  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const paged = filtered.slice((page - 1) * pageSize, page * pageSize);

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">Transactions</h1>
      <div className="flex flex-wrap gap-2">
        <input className="rounded border p-2 text-sm" placeholder="Search tx_id or account_id" value={query} onChange={(e) => setQuery(e.target.value)} />
        <select className="rounded border p-2 text-sm" value={risk} onChange={(e) => setRisk(e.target.value)}>
          <option value="all">All levels</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option>
        </select>
        <select className="rounded border p-2 text-sm" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="score_desc">Sort by score</option><option value="time_desc">Sort by time</option><option value="amount_desc">Sort by amount</option>
        </select>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={flaggedOnly} onChange={(e) => setFlaggedOnly(e.target.checked)} /> Flagged only</label>
        <button type="button" className="rounded bg-slate-900 px-3 py-2 text-sm text-white" onClick={() => downloadCsv(filtered)}>Export CSV</button>
      </div>

      <div className="overflow-x-auto rounded border">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50"><tr><th className="p-2 text-left">tx_id</th><th className="p-2 text-left">bank</th><th className="p-2 text-left">amount</th><th className="p-2 text-left">type</th><th className="p-2 text-left">score</th><th className="p-2 text-left">level</th><th className="p-2 text-left">flagged</th><th className="p-2 text-left">time</th></tr></thead>
          <tbody>{paged.map((r) => <tr key={r.tx_id} className="border-t"><td className="p-2">{r.tx_id}</td><td className="p-2">{r.bank}</td><td className="p-2">{r.amount}</td><td className="p-2">{r.type}</td><td className="p-2">{r.score}</td><td className="p-2">{r.level}</td><td className="p-2">{r.flagged ? "yes" : "no"}</td><td className="p-2">{new Date(r.time).toLocaleString()}</td></tr>)}</tbody>
        </table>
      </div>

      <div className="flex items-center gap-2">
        <button type="button" className="rounded border px-2 py-1 text-sm disabled:opacity-50" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Prev</button>
        <span className="text-sm">Page {page} / {totalPages}</span>
        <button type="button" className="rounded border px-2 py-1 text-sm disabled:opacity-50" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</button>
      </div>
    </main>
  );
}
