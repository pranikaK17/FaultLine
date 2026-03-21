import re
from datetime import date
from typing import Tuple

from config import settings
from core.models import TransactionInput, TxType, FactorContribution

SCAM_RE = re.compile(
    r"\b(kyc\s*update|kyc\s*verify|verify\s*account|account\s*block|"
    r"rbi\s*(verify|check|notice)|prize|lottery|reward|won|winner|"
    r"government\s*refund|income\s*tax\s*refund|otp\s*share|"
    r"screen\s*share|remote\s*access|anydesk|teamviewer)\b",
    re.IGNORECASE,
)

DEMONETISATION_START = date(2016, 11, 8)
DEMONETISATION_END   = date(2017, 1, 31)


class RuleEngine:

    def score(
        self,
        tx: TransactionInput,
        enriched: dict,
    ) -> Tuple[float, list[FactorContribution], list[str]]:

        total = 0
        factors: list[FactorContribution] = []
        reasons: list[str] = []

        amount = tx.amount_paise / 100

        def add(name: str, contrib: int, value: str, reason: str = ""):
            nonlocal total
            if contrib <= 0:
                return
            total += contrib
            factors.append(FactorContribution(
                name=name, contribution=contrib, value=value, layer="rule"
            ))
            if reason:
                reasons.append(reason)

        # Rule 1 — CTR cash threshold
        if tx.tx_type in (TxType.CASH_DEPOSIT, TxType.CASH_WITHDRAWAL):
            if amount >= settings.CTR_CASH_THRESHOLD_INR / 100:
                add("CTR cash threshold", 85, f"₹{amount:,.0f}",
                    f"Cash ₹{amount:,.0f} meets CTR threshold (≥₹10L) — mandatory PMLA filing")

        # Rule 2 — Near-CTR smurfing
        if tx.tx_type in (TxType.CASH_DEPOSIT, TxType.CASH_WITHDRAWAL):
            lower = settings.NEAR_CTR_LOWER_BOUND_INR / 100
            upper = settings.CTR_CASH_THRESHOLD_INR / 100
            if lower <= amount < upper:
                daily = enriched.get("cash_tx_count_today", 0)
                if daily >= settings.SMURFING_DAILY_TX_THRESHOLD:
                    add("Smurfing / structuring", 75,
                        f"₹{amount:,.0f} × {daily} today",
                        f"₹{amount:,.0f} just below CTR threshold, {daily} similar tx today — structuring pattern")

        # Rule 3 — Off-hours high value
        if tx.hour_of_day in range(0, 5) and amount > 100_000:
            add("Off-hours high value", 40,
                f"{tx.hour_of_day:02d}:xx, ₹{amount:,.0f}",
                f"₹{amount:,.0f} at {tx.hour_of_day:02d}:00 — outside normal banking hours")

        # Rule 4 — New account large transfer
        age = enriched.get("account_age_days", 999)
        if age < 90 and amount > 500_000:
            add("New account large transfer", 60,
                f"{age}d old, ₹{amount:,.0f}",
                f"Account only {age} days old with ₹{amount:,.0f} transfer — mule account profile")

        # Rule 5 — FATF blacklisted jurisdiction
        if tx.ip_country and tx.ip_country in settings.FATF_BLACKLIST_COUNTRIES:
            add("FATF blacklisted jurisdiction", 90, tx.ip_country,
                f"Transaction from FATF-blacklisted country: {tx.ip_country}")

        # Rule 6 — International CCR trigger
        if tx.tx_type == TxType.INTERNATIONAL_WIRE:
            if amount >= settings.CCR_INTERNATIONAL_THRESHOLD_INR / 100:
                add("CCR international threshold", 35, f"₹{amount:,.0f} intl",
                    f"International wire ₹{amount:,.0f} meets CCR threshold — FEMA 1999")

        # Rule 7 — UPI scam keywords in note
        if tx.note:
            match = SCAM_RE.search(tx.note)
            if match:
                add("UPI scam keyword", 30, f'"{match.group(0)}"',
                    f'Note contains known scam keyword: "{match.group(0)}"')

        # Rule 8 — Balance drain
        if tx.account_balance_paise and tx.account_balance_paise > 0:
            ratio = tx.amount_paise / tx.account_balance_paise
            if ratio > 0.90:
                add("Account balance drain", 50, f"{ratio:.0%} of balance",
                    f"Transaction drains {ratio:.0%} of account balance — account takeover pattern")

        # Rule 9 — High velocity
        v1h = enriched.get("tx_count_1h", 0)
        if v1h >= 10:
            add("High velocity", 45, f"{v1h} tx/hr",
                f"{v1h} transactions in 1 hour — far above normal baseline")
        elif v1h >= 5:
            add("Elevated velocity", 20, f"{v1h} tx/hr",
                f"{v1h} transactions in 1 hour — elevated")

        # Rule 10 — Dormant account reactivation
        if enriched.get("inactive_reactivated_flag", False) and amount > 50_000:
            add("Dormant account reactivated", 35,
                f"₹{amount:,.0f}",
                "Previously inactive account reactivated with high-value transfer")

        # Rule 11 — NEFT bank volume anomaly (suppress during demonetisation)
        z = enriched.get("bank_outward_vol_zscore", 0)
        if z > 3.0:
            tx_date = tx.tx_timestamp.date()
            in_demo = DEMONETISATION_START <= tx_date <= DEMONETISATION_END
            if not in_demo:
                add("NEFT bank volume anomaly", 25, f"z={z:.2f}",
                    f"Bank NEFT volume is {z:.1f}σ above its 12-year baseline")

        # Rule 12 — UPI category amount outlier
        cat_pct = enriched.get("category_amount_percentile", 0)
        if cat_pct > 0.99:
            add("Category amount outlier", 20,
                f"P{cat_pct*100:.1f}",
                f"Amount is 99th percentile for category '{tx.upi_category}' (UPI 2023 baseline)")

        return min(total, 100), factors, reasons
