export default function SettingsPage() {
  return (
    <>
      <div className="topbar">
        <div className="title">Settings</div>
      </div>
      <section className="card">
        <div className="section-title">Alert Thresholds</div>
        <div className="kpi">
          <span className="muted">Medium</span>
          <span>25</span>
        </div>
        <div className="kpi">
          <span className="muted">High</span>
          <span>50</span>
        </div>
        <div className="kpi">
          <span className="muted">Critical</span>
          <span>75</span>
        </div>
      </section>
    </>
  );
}
