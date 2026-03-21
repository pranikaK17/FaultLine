import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { RiskLevel } from "@/types";

export function formatRupees(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

export function getRiskColor(level: RiskLevel): string {
  switch (level) {
    case "low":
      return "text-green-400";
    case "medium":
      return "text-sky-400";
    case "high":
      return "text-amber-400";
    case "critical":
      return "text-red-400";
    default:
      return "text-slate-300";
  }
}

export function getRiskBg(level: RiskLevel): string {
  switch (level) {
    case "low":
      return "bg-green-500/20 border-green-400/30";
    case "medium":
      return "bg-sky-500/20 border-sky-400/30";
    case "high":
      return "bg-amber-500/20 border-amber-400/30";
    case "critical":
      return "bg-red-500/20 border-red-400/30";
    default:
      return "bg-slate-600/20 border-slate-500/30";
  }
}

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
