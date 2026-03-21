"use client";

import React, { useEffect, useState } from "react";

interface SettingsState {
  medium: number;
  high: number;
  critical: number;
  notifyEmailCritical: boolean;
  notifyPushHigh: boolean;
  notifyDailySummary: boolean;
  userName: string;
  role: string;
}

const initialState: SettingsState = {
  medium: 25,
  high: 50,
  critical: 75,
  notifyEmailCritical: true,
  notifyPushHigh: true,
  notifyDailySummary: true,
  userName: "Analyst D",
  role: "analyst",
};

export default function SettingsPage() {
  const [state, setState] = useState<SettingsState>(initialState);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const token =
      localStorage.getItem("faultline_access_token") ??
      localStorage.getItem("access_token") ??
      localStorage.getItem("token") ??
      localStorage.getItem("auth_token");
    const storedEmail =
      localStorage.getItem("user_email") ??
      localStorage.getItem("email") ??
      localStorage.getItem("user");
    const storedRole = localStorage.getItem("role");

    let tokenEmail = "";
    let tokenRole = "";

    if (token && token.split(".").length >= 2) {
      try {
        const payload = JSON.parse(atob(token.split(".")[1]));
        tokenEmail = payload.email ?? payload.sub ?? payload.username ?? "";
        tokenRole = payload.role ?? payload.user_role ?? "";
      } catch {
        // Ignore malformed token payload and keep fallbacks.
      }
    }

    const detectedUser = storedEmail || tokenEmail || "Unknown user";
    const detectedRole = storedRole || tokenRole || "analyst";

    setState((s) => ({
      ...s,
      userName: detectedUser,
      role: String(detectedRole).toLowerCase(),
    }));
  }, []);

  const save = async () => {
    setSaved(false);
    await new Promise((r) => setTimeout(r, 350));
    setSaved(true);
  };

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-2xl font-semibold">Settings</h1>

      <section className="rounded border bg-white p-4">
        <h2 className="text-lg font-semibold">Alert Thresholds</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-3">
          {(["medium", "high", "critical"] as const).map((k) => (
            <label key={k} className="text-sm">
              <span className="mb-1 block capitalize">{k}</span>
              <input
                type="range"
                min={0}
                max={100}
                value={state[k]}
                onChange={(e) => setState((s) => ({ ...s, [k]: Number(e.target.value) }))}
                className="w-full"
              />
              <span className="text-slate-600">{state[k]}</span>
            </label>
          ))}
        </div>
      </section>

      <section className="rounded border bg-white p-4">
        <h2 className="text-lg font-semibold">Notification Preferences</h2>
        <div className="mt-3 space-y-2 text-sm">
          <label className="flex items-center gap-2"><input type="checkbox" checked={state.notifyEmailCritical} onChange={(e) => setState((s) => ({ ...s, notifyEmailCritical: e.target.checked }))} /> Email on critical alerts</label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={state.notifyPushHigh} onChange={(e) => setState((s) => ({ ...s, notifyPushHigh: e.target.checked }))} /> Push on high alerts</label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={state.notifyDailySummary} onChange={(e) => setState((s) => ({ ...s, notifyDailySummary: e.target.checked }))} /> Daily summary</label>
        </div>
      </section>

      <section className="rounded border bg-white p-4">
        <h2 className="text-lg font-semibold">Account</h2>
        <p className="mt-2 text-sm text-slate-700">
          {state.userName} • <span className="rounded bg-slate-100 px-2 py-0.5">{state.role}</span>
        </p>
        <a className="mt-2 inline-block text-sm text-blue-700 underline" href="#">
          Change password
        </a>
      </section>

      <button type="button" onClick={save} className="rounded bg-slate-900 px-4 py-2 text-sm text-white">
        Save
      </button>
      {saved ? <p className="text-sm text-green-700">Settings saved.</p> : null}
    </main>
  );
}
