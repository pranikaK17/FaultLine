from __future__ import annotations

from core.models import RiskResult, TransactionInput


def _base(tx: TransactionInput, result: RiskResult) -> dict:
    return {
        "tx_id": tx.tx_id,
        "bank_id": tx.bank_id,
        "account_id": tx.account_id,
        "recipient_id": tx.recipient_id,
        "amount_inr": tx.amount_paise / 100.0,
        "tx_type": tx.tx_type.value,
        "timestamp": tx.tx_timestamp.isoformat(),
        "risk_score": result.final_score,
        "risk_level": result.risk_level.value,
        "model_version": result.model_version,
    }


def build_ctr(tx: TransactionInput, result: RiskResult) -> dict:
    payload = _base(tx, result)
    payload.update(
        {
            "report_type": "CTR",
            "trigger": "Cash transaction >= ₹10,00,000",
            "narrative": "Auto-drafted CTR based on threshold trigger.",
            "fiu_schema_version": "mock-v1",
        }
    )
    return payload


def build_str(tx: TransactionInput, result: RiskResult) -> dict:
    payload = _base(tx, result)
    payload.update(
        {
            "report_type": "STR",
            "trigger": "Risk score >= 75 or manual escalation",
            "reasons": result.reasons,
            "narrative": "Auto-drafted STR due to suspicious behavior pattern.",
            "fiu_schema_version": "mock-v1",
        }
    )
    return payload


def build_ccr(tx: TransactionInput, result: RiskResult) -> dict:
    payload = _base(tx, result)
    payload.update(
        {
            "report_type": "CCR",
            "trigger": "International transfer >= ₹5,00,000",
            "narrative": "Auto-drafted CCR as per FEMA threshold trigger.",
            "jurisdiction": tx.ip_country or "UNKNOWN",
            "fiu_schema_version": "mock-v1",
        }
    )
    return payload
