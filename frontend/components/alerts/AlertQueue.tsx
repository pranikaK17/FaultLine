import React from "react";

import AlertCard, { type AlertSummary } from "./AlertCard";

interface AlertQueueProps {
  alerts: AlertSummary[];
  isLoading: boolean;
  onAlertClick: (id: string) => void;
}

function LoadingRows() {
  return (
    <div className="space-y-3">
      {[...Array(4)].map((_, idx) => (
        <div
          key={idx}
          className="h-20 animate-pulse rounded-md border border-slate-200 bg-slate-100"
        />
      ))}
    </div>
  );
}

export default function AlertQueue({ alerts, isLoading, onAlertClick }: AlertQueueProps) {
  if (isLoading) {
    return <LoadingRows />;
  }

  if (alerts.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-600">
        No alerts matching your filters
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {alerts.map((alert) => (
        <AlertCard key={alert.alert_id} alert={alert} onClick={() => onAlertClick(alert.alert_id)} />
      ))}
    </div>
  );
}
