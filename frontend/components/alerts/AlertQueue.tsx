"use client";

import { AlertSummary } from "@/types";
import AlertCard from "./AlertCard";

interface AlertQueueProps {
  alerts: AlertSummary[];
  isLoading: boolean;
  onAlertClick: (id: string) => void;
}

export default function AlertQueue({ alerts, isLoading, onAlertClick }: AlertQueueProps) {
  if (isLoading) {
    return <div className="muted">Loading alerts...</div>;
  }
  if (!alerts.length) {
    return <div className="muted">No alerts matching your filters.</div>;
  }
  return (
    <>
      {alerts.map((alert) => (
        <AlertCard key={alert.alert_id} alert={alert} onClick={() => onAlertClick(alert.alert_id)} />
      ))}
    </>
  );
}
