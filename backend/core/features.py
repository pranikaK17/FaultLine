"""
Feature engineering — builds the 47-feature vector for both training and live inference.
Person A uses this exact file in training/train.py.
Person B uses it in core/scorer.py at inference time.
The order must NEVER change once training is done — changing it breaks the model.
"""
import json
import math
import os
import re
from datetime import date

try:
    import holidays as _holidays
    _india_holidays = _holidays.India()
except Exception:
    _india_holidays = set()

from core.models import TransactionInput, TxType

BANK_TYPE_RISK = {"Cooperative": 3, "RRB": 2, "Private": 1, "PSU": 0, "Foreign": 1}
TX_TYPE_RISK   = {
    TxType.INTERNATIONAL_WIRE: 0.9,
    TxType.CASH_DEPOSIT:       0.7,
    TxType.CASH_WITHDRAWAL:    0.7,
    TxType.RTGS:               0.4,
    TxType.NEFT:               0.3,
    TxType.IMPS:               0.3,
    TxType.UPI:                0.2,
}

SCAM_RE = re.compile(
    r"\b(kyc|prize|lottery|refund|otp\s*share|screen\s*share|"
    r"anydesk|teamviewer|verify\s*account|account\s*block)\b",
    re.IGNORECASE,
)

DEMONETISATION_START = date(2016, 11, 8)
DEMONETISATION_END   = date(2017, 1, 31)

# Feature names in order — must match training exactly
FEATURE_NAMES = [
    # NEFT bank-level (6)
    "bank_outward_vol_zscore",
    "bank_outward_val_zscore",
    "bank_inward_outward_ratio",
    "bank_seasonal_adjusted_vol",
    "bank_type_risk_tier",
    "is_demonetisation_window",
    # UPI category-level (10)
    "category_amount_percentile",
    "balance_withdrawal_ratio",
    "category_hour_risk",
    "category_day_risk",
    "velocity_vs_category_baseline",
    "deposit_velocity_anomaly",
    "balance_trajectory_7d",
    "note_scam_keyword_score",
    "month_end_utility_flag",
    "is_duplicate_ref",
    # Amount (5)
    "log_amount",
    "amount_vs_account_30d_avg",
    "amount_vs_account_90d_avg",
    "is_round_number",
    "amount_account_percentile",
    # Velocity (7)
    "tx_count_1h",
    "tx_count_6h",
    "tx_count_24h",
    "tx_count_7d",
    "amount_sum_1h",
    "unique_recipients_24h",
    "velocity_acceleration",
    # Time (9)
    "hour_sin",
    "hour_cos",
    "day_of_week_sin",
    "day_of_week_cos",
    "is_weekend",
    "is_public_holiday_india",
    "month_sin",
    "month_cos",
    "is_fy_end_month",
    # Account (4)
    "account_age_days",
    "avg_monthly_balance_log",
    "is_new_account_flag",
    "inactive_reactivated_flag",
    # Recipient (5)
    "recipient_is_known",
    "recipient_bank_risk_tier",
    "is_first_tx_to_recipient",
    "ifsc_risk_score",
    "recipient_account_age_days_log",
    # Cybersecurity (6)
    "device_age_days_log",
    "is_known_device",
    "vpn_or_tor_detected",
    "ip_country_risk",
    "geo_velocity_kmh_log",
    "session_age_minutes_log",
    # Graph (4)
    "recipient_centrality",
    "recipient_mule_score",
    "loop_detected",
    "community_risk_score",
]

assert len(FEATURE_NAMES) == 56, f"Expected 56 features, got {len(FEATURE_NAMES)}"


class FeatureEngineer:
    """
    Converts a TransactionInput + enriched context dict into a flat list of floats.
    The enriched dict is built by the Kafka consumer before calling scorer.score().
    No database calls inside this class — all data arrives via the enriched dict.
    """

    def build_vector(self, tx: TransactionInput, enriched: dict) -> list[float]:
        ts     = tx.tx_timestamp
        amount = tx.amount_paise / 100
        hour   = tx.hour_of_day
        dow    = ts.weekday()   # 0 = Monday
        month  = ts.month

        # ── NEFT bank-level ──────────────────────────────────
        bank_vol_mean = enriched.get("bank_outward_vol_mean", 1)
        bank_vol_std  = enriched.get("bank_outward_vol_std", 1) or 1
        bank_val_mean = enriched.get("bank_outward_val_mean", 1)
        bank_val_std  = enriched.get("bank_outward_val_std", 1) or 1

        # Current-month volume estimate from velocity (proxy at inference time)
        current_vol = enriched.get("tx_count_24h", 0) * 30

        seasonal = enriched.get("seasonal_multipliers", [1.0] * 12)
        season_m  = seasonal[month - 1] if len(seasonal) == 12 else 1.0
        adjusted  = current_vol / season_m if season_m else current_vol

        f = [
            (current_vol - bank_vol_mean) / bank_vol_std,               # bank_outward_vol_zscore
            0.0,                                                          # bank_outward_val_zscore (not available at tx level)
            float(enriched.get("bank_inward_outward_ratio_p95", 1.0)),   # bank_inward_outward_ratio
            adjusted,                                                     # bank_seasonal_adjusted_vol
            float(BANK_TYPE_RISK.get(enriched.get("bank_type", "Private"), 1)),  # bank_type_risk_tier
            float(DEMONETISATION_START <= ts.date() <= DEMONETISATION_END),       # is_demonetisation_window
        ]

        # ── UPI category-level ───────────────────────────────
        bal_paise  = tx.account_balance_paise or 1
        bal_ratio  = min(tx.amount_paise / bal_paise, 1.0)

        # Category amount percentile: compare amount to p95 from baseline
        cat_p95 = enriched.get("category_amount_p95", amount) or amount
        cat_pct = min(amount / cat_p95, 1.0) if cat_p95 > 0 else 0.5

        hourly_dist = enriched.get("category_hourly_distribution", [1/24] * 24)
        daily_dist  = enriched.get("category_daily_distribution",  [1/7]  * 7)
        hour_risk   = 1.0 - (hourly_dist[hour] * 24) if len(hourly_dist) == 24 else 0.5
        day_risk    = 1.0 - (daily_dist[dow]   * 7)  if len(daily_dist)  == 7  else 0.5

        vel_p99 = enriched.get("velocity_p99_per_hour", 10) or 10
        vel_1h  = enriched.get("tx_count_1h", 0)
        vel_ratio = min(vel_1h / vel_p99, 1.0)

        scam_score = 0.0
        if tx.note:
            matches = len(SCAM_RE.findall(tx.note))
            scam_score = min(matches * 10, 30) / 30  # normalise 0-1

        month_end_utility = float(
            bool(tx.upi_category and tx.upi_category.value == "utilities" and ts.day >= 28)
        )

        f += [
            cat_pct,                                          # category_amount_percentile
            bal_ratio,                                        # balance_withdrawal_ratio
            max(0.0, min(1.0, hour_risk)),                    # category_hour_risk
            max(0.0, min(1.0, day_risk)),                     # category_day_risk
            vel_ratio,                                        # velocity_vs_category_baseline
            float(enriched.get("deposit_velocity_anomaly", 0)),   # deposit_velocity_anomaly
            float(enriched.get("balance_trajectory_7d", 0)),      # balance_trajectory_7d
            scam_score,                                       # note_scam_keyword_score
            month_end_utility,                                # month_end_utility_flag
            float(enriched.get("is_duplicate_ref", False)),  # is_duplicate_ref
        ]

        # ── Amount ───────────────────────────────────────────
        avg_30d = enriched.get("amount_avg_30d_rupees", amount) or amount
        avg_90d = enriched.get("amount_avg_90d_rupees", amount) or amount
        f += [
            math.log1p(amount),
            amount / avg_30d if avg_30d else 1.0,
            amount / avg_90d if avg_90d else 1.0,
            float(amount >= 10_000 and amount % 1000 == 0),
            float(enriched.get("amount_account_percentile", 0.5)),
        ]

        # ── Velocity ─────────────────────────────────────────
        tx_1h  = float(enriched.get("tx_count_1h",  0))
        tx_24h = float(enriched.get("tx_count_24h", 1))
        f += [
            tx_1h,
            float(enriched.get("tx_count_6h",  0)),
            tx_24h,
            float(enriched.get("tx_count_7d",  0)),
            math.log1p(float(enriched.get("amount_sum_1h", 0))),
            float(enriched.get("unique_recipients_24h", 0)),
            (tx_1h * 24) / max(tx_24h, 1),  # velocity acceleration
        ]

        # ── Time ─────────────────────────────────────────────
        f += [
            math.sin(2 * math.pi * hour / 24),
            math.cos(2 * math.pi * hour / 24),
            math.sin(2 * math.pi * dow  / 7),
            math.cos(2 * math.pi * dow  / 7),
            float(dow >= 5),
            float(ts.date() in _india_holidays),
            math.sin(2 * math.pi * month / 12),
            math.cos(2 * math.pi * month / 12),
            float(month in (1, 2, 3)),
        ]

        # ── Account ───────────────────────────────────────────
        age = float(enriched.get("account_age_days", 365))
        f += [
            age,
            math.log1p(float(enriched.get("avg_monthly_balance_rupees", 50_000))),
            float(age < 90),
            float(enriched.get("inactive_reactivated_flag", False)),
        ]

        # ── Recipient ─────────────────────────────────────────
        f += [
            float(enriched.get("recipient_is_known",          True)),
            float(enriched.get("recipient_bank_risk_tier",       1)),
            float(enriched.get("is_first_tx_to_recipient",    False)),
            float(enriched.get("ifsc_risk_score",               0.0)),
            math.log1p(float(enriched.get("recipient_account_age_days", 365))),
        ]

        # ── Cybersecurity ─────────────────────────────────────
        f += [
            math.log1p(float(enriched.get("device_age_days",       30))),
            float(enriched.get("is_known_device",               True)),
            float(enriched.get("vpn_or_tor_detected",          False)),
            float(enriched.get("ip_country_risk",                0.0)),
            math.log1p(float(enriched.get("geo_velocity_kmh",     0.0))),
            math.log1p(float(enriched.get("session_age_minutes",  60.0))),
        ]

        # ── Graph ─────────────────────────────────────────────
        f += [
            float(enriched.get("recipient_centrality",    0.0)),
            float(enriched.get("recipient_mule_score",    0.0)),
            float(enriched.get("loop_detected",          False)),
            float(enriched.get("community_risk_score",    0.0)),
        ]

        assert len(f) == 56, f"Feature vector length {len(f)}, expected 56"
        return f
