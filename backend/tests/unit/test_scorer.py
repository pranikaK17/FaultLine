from datetime import datetime

from core.models import TransactionInput, TxType, UPICategory
from core.scorer import EnsembleScorer


class _DummyRuleEngine:
    def score(self, tx, enriched):
        return 20, [], ["dummy rule"]


class _DummyFeatureEngineer:
    def build_vector(self, tx, enriched):
        return [0.0] * 56


def _tx():
    return TransactionInput(
        tx_id="tx-score-1",
        bank_id="BANK-001",
        account_id="ACC-001",
        recipient_id="REC-001",
        amount_paise=25_000 * 100,
        tx_type=TxType.UPI,
        upi_category=UPICategory.TRANSFER,
        tx_timestamp=datetime.utcnow(),
        hour_of_day=14,
        ip_country="IN",
        device_fingerprint="dev",
        note=None,
        account_balance_paise=150_000 * 100,
        is_international=False,
    )


def test_score_result_is_bounded_and_contains_model_metadata(monkeypatch):
    monkeypatch.setattr(EnsembleScorer, "_load_models", lambda self: None)
    scorer = EnsembleScorer()
    scorer.rule_engine = _DummyRuleEngine()
    scorer.feature_engineer = _DummyFeatureEngineer()
    scorer.iso_forest = None
    scorer.xgb = None

    result = scorer.score(_tx(), {"graph_bonus": 5})

    assert 0 <= result.final_score <= 100
    assert result.model_version
    assert result.risk_level.value in {"low", "medium", "high", "critical"}
    assert len(result.factors) >= 3


def test_graph_bonus_is_capped_at_30(monkeypatch):
    monkeypatch.setattr(EnsembleScorer, "_load_models", lambda self: None)
    scorer = EnsembleScorer()
    scorer.rule_engine = _DummyRuleEngine()
    scorer.feature_engineer = _DummyFeatureEngineer()
    scorer.iso_forest = None
    scorer.xgb = None

    result = scorer.score(_tx(), {"graph_bonus": 999})

    assert result.graph_bonus == 30

