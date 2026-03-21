from datetime import datetime

from core.models import TransactionInput, TxType, UPICategory
from core.rules import RuleEngine


def _tx(**overrides):
    payload = {
        "tx_id": "tx-1",
        "bank_id": "BANK-001",
        "account_id": "ACC-001",
        "recipient_id": "REC-001",
        "amount_paise": 1_000_000 * 100,
        "tx_type": TxType.CASH_DEPOSIT,
        "upi_category": UPICategory.OTHERS,
        "tx_timestamp": datetime.utcnow(),
        "hour_of_day": 11,
        "ip_country": "IN",
        "device_fingerprint": "dev",
        "note": None,
        "account_balance_paise": 2_000_000 * 100,
        "is_international": False,
    }
    payload.update(overrides)
    return TransactionInput(**payload)


def test_ctr_threshold_matches_rupee_config_not_paise_scaled():
    engine = RuleEngine()
    tx = _tx(amount_paise=1_000_000 * 100, tx_type=TxType.CASH_DEPOSIT)

    score, factors, _ = engine.score(tx, {})

    assert score > 0
    assert any(f.name == "CTR cash threshold" for f in factors)


def test_no_ctr_below_threshold():
    engine = RuleEngine()
    tx = _tx(amount_paise=999_999 * 100, tx_type=TxType.CASH_DEPOSIT)

    score, factors, _ = engine.score(tx, {})

    assert not any(f.name == "CTR cash threshold" for f in factors)
    assert score < 85


def test_ccr_threshold_trigger_for_international_wire():
    engine = RuleEngine()
    tx = _tx(
        tx_type=TxType.INTERNATIONAL_WIRE,
        amount_paise=500_000 * 100,
        is_international=True,
    )

    score, factors, _ = engine.score(tx, {})

    assert score > 0
    assert any(f.name == "CCR international threshold" for f in factors)

