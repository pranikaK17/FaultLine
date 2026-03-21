"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ReactNode } from "react";

const navGroups = [
  {
    title: "Monitor",
    items: [
      { href: "/dashboard", label: "Dashboard" },
      { href: "/alerts", label: "Alert Queue" },
      { href: "/transactions", label: "Transactions" },
    ],
  },
  {
    title: "Compliance",
    items: [
      { href: "/compliance", label: "Filing Queue" },
      { href: "/compliance/history", label: "Compliance History" },
      { href: "/alerts/ALT-2847", label: "Alert Detail" },
    ],
  },
  {
    title: "Intelligence",
    items: [
      { href: "/baselines/banks", label: "Bank Baseline" },
      { href: "/baselines/upi", label: "UPI Baseline" },
      { href: "/model", label: "Model Statistics" },
    ],
  },
];

export default function NavShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">FaultLine</div>
        {navGroups.map((group) => (
          <div className="nav-group" key={group.title}>
            <div className="nav-title">{group.title}</div>
            {group.items.map((item) => (
              <Link
                className={`nav-item ${pathname === item.href ? "active" : ""}`}
                href={item.href}
                key={item.href}
              >
                {item.label}
              </Link>
            ))}
          </div>
        ))}
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
