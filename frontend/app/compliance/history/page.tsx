const history = [
  {
    id: "STR-2026-031",
    source: "ALT-2847",
    status: "Submitted",
    ack: "FIU-ACK-8F13A",
    submittedAt: "2026-03-20 16:14 IST",
  },
  {
    id: "CTR-2026-018",
    source: "ALT-2841",
    status: "Submitted",
    ack: "FIU-ACK-A211D",
    submittedAt: "2026-03-18 11:02 IST",
  },
  {
    id: "CCR-2026-007",
    source: "ALT-2838",
    status: "Pending ack",
    ack: "-",
    submittedAt: "2026-03-17 09:41 IST",
  },
];

export default function ComplianceHistoryPage() {
  return (
    <>
      <div className="topbar">
        <div className="title">Compliance history</div>
        <span className="chip">FIU-IND status log</span>
      </div>
      <section className="card">
        {history.map((row) => (
          <div className="queue-row" key={row.id}>
            <div>
              <div style={{ fontWeight: 700 }}>{row.id}</div>
              <div className="muted">Origin alert: {row.source}</div>
              <div className="muted">Submitted: {row.submittedAt}</div>
            </div>
            <div style={{ textAlign: "right" }}>
              <div>{row.status}</div>
              <div className="muted">{row.ack}</div>
            </div>
          </div>
        ))}
      </section>
    </>
  );
}
