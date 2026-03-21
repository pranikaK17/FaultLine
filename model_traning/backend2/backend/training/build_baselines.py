# backend/training/build_baselines.py
# ─────────────────────────────────────────────────────────────
# FaultLine — Step 1: Compute bank and UPI category baselines
#
# Run BEFORE train.py.
# Reads:
#   data/raw/neft_bankwise_monthly.csv
#   data/raw/upi_transactions_2023.csv
# Writes:
#   data/baselines/bank_baselines.json
#   data/baselines/upi_category_baselines.json
#
# Then coordinate with Person B to seed PostgreSQL tables.
# ─────────────────────────────────────────────────────────────

import pandas as pd
import numpy as np
import json
from pathlib import Path
from datetime import datetime

# ── Bank type lookup ──────────────────────────────────────────
BANK_TYPE_MAP = {
    # PSU
    "State Bank of India": "PSU",
    "Punjab National Bank": "PSU",
    "Bank of Baroda": "PSU",
    "Canara Bank": "PSU",
    "Union Bank of India": "PSU",
    "Bank of India": "PSU",
    "Central Bank of India": "PSU",
    "Indian Bank": "PSU",
    "UCO Bank": "PSU",
    "Bank of Maharashtra": "PSU",
    # Private
    "HDFC Bank": "Private",
    "ICICI Bank": "Private",
    "Axis Bank": "Private",
    "Kotak Mahindra Bank": "Private",
    "IndusInd Bank": "Private",
    "Yes Bank": "Private",
    "Federal Bank": "Private",
    "IDFC First Bank": "Private",
    "South Indian Bank": "Private",
    "RBL Bank": "Private",
    # Foreign
    "Citibank": "Foreign",
    "Standard Chartered": "Foreign",
    "HSBC": "Foreign",
    "Deutsche Bank": "Foreign",
    "DBS Bank": "Foreign",
}

SCAM_KEYWORDS = [
    "kyc update",
    "verify account",
    "account block",
    "rbi verify",
    "prize",
    "lottery",
    "government refund",
    "income tax refund",
    "otp share",
]


# ── Bank baselines ────────────────────────────────────────────
def build_bank_baselines(neft_path: str) -> list:
    print(f"  Reading {neft_path}...")
    df = pd.read_csv(neft_path)

    # Normalise column names regardless of exact CSV header
    df.columns = [c.strip() for c in df.columns]
    col_map = {
        df.columns[0]: "bank_name",
        df.columns[1]: "year",
        df.columns[2]: "month",
        df.columns[3]: "outward_vol",
        df.columns[4]: "outward_val",
        df.columns[5]: "inward_vol",
        df.columns[6]: "inward_val",
    }
    df = df.rename(columns=col_map)
    df = df.dropna(subset=["bank_name", "outward_vol"])
    df["outward_vol"] = pd.to_numeric(df["outward_vol"], errors="coerce").fillna(0)
    df["outward_val"] = pd.to_numeric(df["outward_val"], errors="coerce").fillna(0)
    df["inward_vol"]  = pd.to_numeric(df["inward_vol"],  errors="coerce").fillna(0)

    # Exclude demonetisation window (Nov–Dec 2016) for clean baseline
    demo_mask = (df["year"] == 2016) & (df["month"].isin([11, 12]))
    clean = df[~demo_mask].copy()

    baselines = []
    for bank_name, grp in clean.groupby("bank_name"):
        overall_mean = grp["outward_vol"].mean()

        # 12 seasonal multipliers — month avg / overall avg
        monthly_avgs = grp.groupby("month")["outward_vol"].mean()
        seasonal = []
        for m in range(1, 13):
            if m in monthly_avgs.index and overall_mean > 0:
                seasonal.append(round(float(monthly_avgs[m] / overall_mean), 4))
            else:
                seasonal.append(1.0)

        # Inward / outward ratio
        ratio = grp["inward_vol"] / grp["outward_vol"].clip(lower=1)
        p95   = float(np.percentile(ratio.dropna(), 95))

        # Bank type detection
        bank_type = BANK_TYPE_MAP.get(bank_name, "Private")
        name_lower = bank_name.lower()
        if any(k in name_lower for k in ["cooperative", "co-op", "co op", "sahakari"]):
            bank_type = "Cooperative"
        elif any(k in name_lower for k in ["gramin", "rrb"]):
            bank_type = "RRB"

        baselines.append({
            "bank_id":                  bank_name.lower().replace(" ", "_"),
            "bank_name":                bank_name,
            "bank_type":                bank_type,
            "outward_vol_mean":         round(float(grp["outward_vol"].mean()), 4),
            "outward_vol_std":          round(float(grp["outward_vol"].std()),  4),
            "outward_val_mean":         round(float(grp["outward_val"].mean()), 4),
            "outward_val_std":          round(float(grp["outward_val"].std()),  4),
            "seasonal_multipliers":     seasonal,
            "inward_outward_ratio_p95": round(p95, 4),
            "last_updated":             datetime.utcnow().isoformat(),
        })

    return baselines


# ── UPI category baselines ────────────────────────────────────
def build_upi_baselines(upi_path: str) -> list:
    print(f"  Reading {upi_path}...")
    df = pd.read_csv(upi_path)
    df.columns = [c.strip() for c in df.columns]

    # Flexible column rename — handle minor header variations
    rename = {}
    for col in df.columns:
        cl = col.lower()
        if "date" in cl:                          rename[col] = "date"
        elif "category" in cl:                    rename[col] = "category"
        elif "reference" in cl:                   rename[col] = "reference"
        elif "withdrawal" in cl or "dr" in cl:    rename[col] = "withdrawal"
        elif "deposit" in cl or "cr" in cl:       rename[col] = "deposit"
        elif "balance" in cl:                     rename[col] = "balance"
    df = df.rename(columns=rename)

    required = {"date", "category", "withdrawal", "balance"}
    missing  = required - set(df.columns)
    if missing:
        raise ValueError(f"UPI CSV missing columns: {missing}")

    df["date"]       = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    df["withdrawal"] = pd.to_numeric(df["withdrawal"], errors="coerce").fillna(0)
    df["balance"]    = pd.to_numeric(df["balance"],    errors="coerce").fillna(1)
    df["category"]   = df["category"].str.lower().str.strip()
    df["hour"]       = df["date"].dt.hour
    df["dow"]        = df["date"].dt.dayofweek  # Mon=0, Sun=6

    baselines = []
    for cat, grp in df.groupby("category"):
        txns = grp[grp["withdrawal"] > 0].copy()
        if len(txns) < 5:
            continue

        # Amount percentiles
        pcts = np.percentile(txns["withdrawal"], [25, 50, 75, 95, 99]).tolist()

        # Hourly distribution — 24 floats summing to 1.0
        hc    = txns.groupby("hour").size().reindex(range(24), fill_value=0)
        total = hc.sum()
        hourly_dist = (hc / total).round(4).tolist() if total > 0 else [1/24]*24

        # Daily distribution — 7 floats summing to 1.0
        dc      = txns.groupby("dow").size().reindex(range(7), fill_value=0)
        total_d = dc.sum()
        daily_dist = (dc / total_d).round(4).tolist() if total_d > 0 else [1/7]*7

        # Balance ratio — withdrawal / balance, capped at 1.0
        ratios = (txns["withdrawal"] / txns["balance"].clip(lower=1)).clip(upper=1)
        median_bal_ratio = float(ratios.median())

        # Velocity per date+hour bucket
        vel        = txns.groupby([txns["date"].dt.date, "hour"]).size()
        vel_median = float(vel.median())
        vel_p99    = float(np.percentile(vel, 99))

        baselines.append({
            "category":                 cat,
            "amount_p25":               round(pcts[0], 2),
            "amount_p50":               round(pcts[1], 2),
            "amount_p75":               round(pcts[2], 2),
            "amount_p95":               round(pcts[3], 2),
            "amount_p99":               round(pcts[4], 2),
            "hourly_distribution":      hourly_dist,
            "daily_distribution":       daily_dist,
            "median_balance_ratio":     round(median_bal_ratio, 4),
            "velocity_median_per_hour": round(vel_median, 4),
            "velocity_p99_per_hour":    round(vel_p99, 4),
            "scam_note_keywords":       SCAM_KEYWORDS,
        })

    return baselines


# ── Entry point ───────────────────────────────────────────────
def run():
    Path("data/baselines").mkdir(parents=True, exist_ok=True)

    print("[1/2] Building bank baselines from RBI NEFT...")
    bank_b = build_bank_baselines("data/raw/neft_bankwise_monthly.csv")
    out_path = "data/baselines/bank_baselines.json"
    with open(out_path, "w") as f:
        json.dump(bank_b, f, indent=2)
    print(f"      Done — {len(bank_b)} banks written to {out_path}")

    print("[2/2] Building UPI category baselines...")
    upi_b  = build_upi_baselines("data/raw/upi_transactions_2023.csv")
    out_path2 = "data/baselines/upi_category_baselines.json"
    with open(out_path2, "w") as f:
        json.dump(upi_b, f, indent=2)
    print(f"      Done — {len(upi_b)} categories written to {out_path2}")

    print("\nNext step: coordinate with Person B to seed PostgreSQL tables.")
    print("Send them both JSON files.")


if __name__ == "__main__":
    run()
