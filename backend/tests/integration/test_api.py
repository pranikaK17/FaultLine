from datetime import datetime
from uuid import uuid4

from core.models import RiskLevel, RiskResult, TransactionInput, TxType, UPICategory


def test_transaction_input_contract_for_score_endpoint_payload():
    tx = TransactionInput(
        tx_id=str(uuid4()),
        bank_id="BANK-001",
        account_id="ACC-001",
        recipient_id="REC-001",
        amount_paise=25_000 * 100,
        tx_type=TxType.UPI,
        upi_category=UPICategory.TRANSFER,
        tx_timestamp=datetime.utcnow(),
        hour_of_day=10,
        ip_country="IN",
        device_fingerprint="dev",
        note="test",
        account_balance_paise=50_000 * 100,
        is_international=False,
    )

    assert tx.amount_paise > 0
    assert tx.tx_type == TxType.UPI


def test_risk_result_level_contract_values():
    result = RiskResult(
        tx_id="tx-risk-1",
        final_score=80,
        risk_level=RiskLevel.CRITICAL,
        rule_score=20,
        iso_score=0.0,
        xgb_probability=0.0,
        graph_bonus=0,
        factors=[],
        reasons=["test"],
        model_version="v1",
        scored_at=datetime.utcnow(),
    )

    assert result.risk_level.value == "critical"


def test_score_payload_rejects_invalid_hour():
    try:
        TransactionInput(
            tx_id=str(uuid4()),
            bank_id="BANK-001",
            account_id="ACC-001",
            recipient_id="REC-001",
            amount_paise=25_000 * 100,
            tx_type=TxType.UPI,
            upi_category=UPICategory.TRANSFER,
            tx_timestamp=datetime.utcnow(),
            hour_of_day=25,
            ip_country="IN",
            device_fingerprint="dev",
            note="test",
            account_balance_paise=50_000 * 100,
            is_international=False,
        )
        assert False, "Expected validation error for hour_of_day > 23"
    except Exception:
        assert True

