from datetime import datetime

from core.features import FeatureEngineer, FEATURE_NAMES
from core.models import TransactionInput, TxType, UPICategory


def _tx():
    return TransactionInput(
        tx_id="tx-feat-1",
        bank_id="BANK-001",
        account_id="ACC-001",
        recipient_id="REC-001",
        amount_paise=75_000 * 100,
        tx_type=TxType.UPI,
        upi_category=UPICategory.TRANSFER,
        tx_timestamp=datetime.utcnow(),
        hour_of_day=13,
        ip_country="IN",
        device_fingerprint="dev",
        note="utility payment",
        account_balance_paise=200_000 * 100,
        is_international=False,
    )


def test_feature_vector_length_matches_feature_names():
    tx = _tx()
    fe = FeatureEngineer()

    vector = fe.build_vector(tx, {})

    assert len(vector) == len(FEATURE_NAMES) == 56


def test_feature_vector_is_numeric_and_finite():
    tx = _tx()
    fe = FeatureEngineer()

    vector = fe.build_vector(tx, {})

    assert all(isinstance(v, (int, float)) for v in vector)
    assert all(v == v for v in vector)

