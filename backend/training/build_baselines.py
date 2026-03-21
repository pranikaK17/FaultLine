from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

from config import settings

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
BASELINES = ROOT / "data" / "baselines"


def _first_existing(paths: list[Path]) -> Path:
    for p in paths:
        if p.exists():
            return p
    raise FileNotFoundError(f"None of expected files exist: {paths}")


def _bank_type(name: str) -> str:
    n = name.lower()
    if "co-op" in n or "cooperative" in n:
        return "Cooperative"
    if "rrb" in n or "regional rural" in n:
        return "RRB"
    if "foreign" in n or "bank of america" in n or "hsbc" in n:
        return "Foreign"
    if "state bank" in n or "bank of india" in n or "canara" in n or "punjab national" in n:
        return "PSU"
    return "Private"


def build_bank_baselines(rbi_csv: Path) -> list[dict]:
    df = pd.read_csv(rbi_csv)
    # Map your actual headers to PRD schema.
    rename = {
        "bank_name": "bank_name",
        "debit_transactions": "outward_count",
        "debit_amount": "outward_value",
        "credit_transactions": "inward_count",
        "credit_amount": "inward_value",
        "month": "month_text",
    }
    df = df.rename(columns=rename)
    required = ["bank_name", "outward_count", "outward_value", "inward_count", "inward_value", "month_text"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"RBI dataset missing columns: {missing}")

    # month_text expected like "January 2020"
    parsed = pd.to_datetime(df["month_text"], format="%B %Y", errors="coerce")
    df["year"] = parsed.dt.year
    df["month"] = parsed.dt.month
    df = df.dropna(subset=["month"])

    baselines = []
    now = datetime.utcnow().isoformat()
    for bank, g in df.groupby("bank_name"):
        outward = pd.to_numeric(g["outward_count"], errors="coerce").fillna(0.0)
        outward_val = pd.to_numeric(g["outward_value"], errors="coerce").fillna(0.0)
        inward = pd.to_numeric(g["inward_count"], errors="coerce").fillna(0.0)

        monthly_avg = g.groupby("month")["outward_count"].mean()
        overall = float(outward.mean()) or 1.0
        seasonal = [float(monthly_avg.get(m, overall) / overall) for m in range(1, 13)]

        ratio = np.where(outward.to_numpy() > 0, inward.to_numpy() / outward.to_numpy(), 0)
        baselines.append(
            {
                "bank_id": str(abs(hash(bank)) % 10_000_000).zfill(7),
                "bank_name": bank,
                "bank_type": _bank_type(bank),
                "outward_vol_mean": float(outward.mean()),
                "outward_vol_std": float(outward.std(ddof=0) or 1.0),
                "outward_val_mean": float(outward_val.mean()),
                "outward_val_std": float(outward_val.std(ddof=0) or 1.0),
                "seasonal_multipliers": seasonal,
                "inward_outward_ratio_p95": float(np.percentile(ratio, 95)),
                "last_updated": now,
            }
        )
    return baselines


def build_upi_baselines(upi_csv: Path) -> list[dict]:
    df = pd.read_csv(upi_csv)
    # Handle duplicate Date columns by position.
    if "Category" not in df.columns:
        raise ValueError("UPI dataset missing Category column")
    ref_col = "RefNo" if "RefNo" in df.columns else "Reference Number"
    wd_col = "Withdrawal" if "Withdrawal" in df.columns else "Withdrawal (Dr) ₹"
    dep_col = "Deposit" if "Deposit" in df.columns else "Deposit (Cr) ₹"
    bal_col = "Balance" if "Balance" in df.columns else "Balance ₹"
    date_col = "Date"

    df[date_col] = pd.to_datetime(df[date_col], errors="coerce", dayfirst=True)
    df = df.dropna(subset=[date_col, "Category"])
    df[wd_col] = pd.to_numeric(df[wd_col], errors="coerce").fillna(0.0)
    df[dep_col] = pd.to_numeric(df[dep_col], errors="coerce").fillna(0.0)
    df[bal_col] = pd.to_numeric(df[bal_col], errors="coerce").replace(0, np.nan)

    scam_keywords = [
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

    baselines = []
    for category, g in df.groupby("Category"):
        withdrawals = g[g[wd_col] > 0][wd_col]
        if withdrawals.empty:
            withdrawals = pd.Series([0.0])

        hours = g[date_col].dt.hour.fillna(0).astype(int)
        days = g[date_col].dt.weekday.fillna(0).astype(int)
        hour_counts = hours.value_counts(normalize=True).to_dict()
        day_counts = days.value_counts(normalize=True).to_dict()

        ratio = (g[wd_col] / g[bal_col]).replace([np.inf, -np.inf], np.nan).dropna()
        if ratio.empty:
            ratio = pd.Series([0.0])

        g["hour_key"] = g[date_col].dt.floor("h")
        vel = g.groupby("hour_key").size().astype(float)
        if vel.empty:
            vel = pd.Series([0.0])

        baselines.append(
            {
                "category": str(category).lower(),
                "amount_p25": float(np.percentile(withdrawals, 25)),
                "amount_p50": float(np.percentile(withdrawals, 50)),
                "amount_p75": float(np.percentile(withdrawals, 75)),
                "amount_p95": float(np.percentile(withdrawals, 95)),
                "amount_p99": float(np.percentile(withdrawals, 99)),
                "hourly_distribution": [float(hour_counts.get(h, 0.0)) for h in range(24)],
                "daily_distribution": [float(day_counts.get(d, 0.0)) for d in range(7)],
                "median_balance_ratio": float(np.median(ratio)),
                "velocity_median_per_hour": float(np.median(vel)),
                "velocity_p99_per_hour": float(np.percentile(vel, 99)),
                "scam_note_keywords": scam_keywords,
            }
        )
    return baselines


def _seed_postgres(bank_baselines: list[dict], upi_baselines: list[dict]) -> None:
    # SQLAlchemy sync engine for offline seed command; ignores if DB unavailable.
    db_url = settings.DATABASE_URL.replace("+asyncpg", "")
    engine = create_engine(db_url)
    with engine.begin() as conn:
        for b in bank_baselines:
            conn.execute(
                text(
                    """
                    INSERT INTO bank_baselines (
                      bank_id, bank_name, bank_type, outward_vol_mean, outward_vol_std,
                      outward_val_mean, outward_val_std, seasonal_multipliers,
                      inward_outward_ratio_p95, last_updated
                    ) VALUES (
                      :bank_id, :bank_name, :bank_type, :outward_vol_mean, :outward_vol_std,
                      :outward_val_mean, :outward_val_std, CAST(:seasonal_multipliers AS jsonb),
                      :inward_outward_ratio_p95, :last_updated
                    )
                    ON CONFLICT (bank_id) DO UPDATE SET
                      bank_name = EXCLUDED.bank_name,
                      bank_type = EXCLUDED.bank_type,
                      outward_vol_mean = EXCLUDED.outward_vol_mean,
                      outward_vol_std = EXCLUDED.outward_vol_std,
                      outward_val_mean = EXCLUDED.outward_val_mean,
                      outward_val_std = EXCLUDED.outward_val_std,
                      seasonal_multipliers = EXCLUDED.seasonal_multipliers,
                      inward_outward_ratio_p95 = EXCLUDED.inward_outward_ratio_p95,
                      last_updated = EXCLUDED.last_updated
                    """
                ),
                {**b, "seasonal_multipliers": json.dumps(b["seasonal_multipliers"])},
            )
        for u in upi_baselines:
            conn.execute(
                text(
                    """
                    INSERT INTO upi_category_baselines (
                      category, amount_p25, amount_p50, amount_p75, amount_p95, amount_p99,
                      hourly_distribution, daily_distribution, median_balance_ratio,
                      velocity_median_per_hour, velocity_p99_per_hour, scam_note_keywords
                    ) VALUES (
                      :category, :amount_p25, :amount_p50, :amount_p75, :amount_p95, :amount_p99,
                      CAST(:hourly_distribution AS jsonb), CAST(:daily_distribution AS jsonb), :median_balance_ratio,
                      :velocity_median_per_hour, :velocity_p99_per_hour, CAST(:scam_note_keywords AS jsonb)
                    )
                    ON CONFLICT (category) DO UPDATE SET
                      amount_p25 = EXCLUDED.amount_p25,
                      amount_p50 = EXCLUDED.amount_p50,
                      amount_p75 = EXCLUDED.amount_p75,
                      amount_p95 = EXCLUDED.amount_p95,
                      amount_p99 = EXCLUDED.amount_p99,
                      hourly_distribution = EXCLUDED.hourly_distribution,
                      daily_distribution = EXCLUDED.daily_distribution,
                      median_balance_ratio = EXCLUDED.median_balance_ratio,
                      velocity_median_per_hour = EXCLUDED.velocity_median_per_hour,
                      velocity_p99_per_hour = EXCLUDED.velocity_p99_per_hour,
                      scam_note_keywords = EXCLUDED.scam_note_keywords
                    """
                ),
                {
                    **u,
                    "hourly_distribution": json.dumps(u["hourly_distribution"]),
                    "daily_distribution": json.dumps(u["daily_distribution"]),
                    "scam_note_keywords": json.dumps(u["scam_note_keywords"]),
                },
            )


def run(seed_db: bool = False) -> None:
    BASELINES.mkdir(parents=True, exist_ok=True)
    rbi_csv = _first_existing([RAW / "neft_bankwise_monthly.csv", RAW / "RBI.csv"])
    upi_csv = _first_existing([RAW / "upi_transactions_2023.csv", RAW / "upi2023.csv"])

    bank_baselines = build_bank_baselines(rbi_csv)
    upi_baselines = build_upi_baselines(upi_csv)

    (BASELINES / "bank_baselines.json").write_text(json.dumps(bank_baselines, indent=2))
    (BASELINES / "upi_category_baselines.json").write_text(json.dumps(upi_baselines, indent=2))

    if seed_db:
        _seed_postgres(bank_baselines, upi_baselines)

    print(f"Wrote {len(bank_baselines)} bank baselines and {len(upi_baselines)} UPI category baselines.")


if __name__ == "__main__":
    run(seed_db=False)
