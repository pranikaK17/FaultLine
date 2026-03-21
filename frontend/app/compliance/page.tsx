const filings = [
  {
    id: "ALT-2847",
    amount: "₹4,85,000",
    account: "ACC-****4821",
    flag: "COD_HOUR · BALANCE_DRAIN",
    age: "1d",
    level: "STR",
  },
  {
    id: "ALT-2841",
    amount: "₹12,60,000",
    account: "NEFT Transfer",
    flag: "Cash + ₹10,00,000",
    age: "4d",
    level: "CTR",
  },
  {
    id: "ALT-2838",
    amount: "₹8,20,000",
    account: "UAE · FATF grey",
    flag: "Intl ≥ ₹5L + FATF",
    age: "5d",
    level: "CCR",
  },
  {
    id: "ALT-2829",
    amount: "₹2,85,000",
    account: "ACC-****7714",
    flag: "VELOCITY_EXTREME · SCAM_OX",
    age: "6d",
    level: "STR",
  },
];

export default function CompliancePage() {
  return (
    <>
      <div className="topbar">
        <div className="title">Compliance queue - FIU-IND filings</div>
        <span className="chip">December 2023</span>
      </div>

      <section className="card">
        {filings.map((item) => (
          <div className="queue-row" key={item.id}>
            <div>
              <div style={{ fontWeight: 700 }}>
                {item.level} · {item.id}
              </div>
              <div className="muted">{item.account}</div>
              <div style={{ marginTop: "0.2rem" }}>{item.amount}</div>
              <div className="muted">{item.flag}</div>
            </div>
            <div style={{ display: "grid", gap: "0.5rem", justifyItems: "end" }}>
              <span className="chip">{item.age}</span>
              <button className="btn">Approve &amp; Submit</button>
            </div>
          </div>
        ))}
      </section>
    </>
  );
}
