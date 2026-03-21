from datetime import datetime

import joblib
import numpy as np

from config import settings
from core.models import TransactionInput, RiskResult, RiskLevel, FactorContribution
from core.rules import RuleEngine

try:
    from core.features import FeatureEngineer
    _has_features = True
except ImportError:
    _has_features = False


class EnsembleScorer:

    WEIGHTS = {"rule": 0.35, "iso": 0.25, "xgb": 0.40}

    def __init__(self):
        self.rule_engine = RuleEngine()
        self.feature_engineer = FeatureEngineer() if _has_features else None
        self.iso_forest = None
        self.xgb_model  = None
        self.scaler     = None
        self._load_models()

    def _load_models(self):
        try:
            self.iso_forest = joblib.load(settings.ISOLATION_FOREST_PATH)
            self.xgb_model  = joblib.load(settings.XGBOOST_PATH)
            self.scaler     = joblib.load(settings.SCALER_PATH)
            print(f"[scorer] models loaded — version {settings.MODEL_VERSION}")
        except FileNotFoundError:
            print("[scorer] WARNING: model .pkl files not found. Run training/train.py first. Scoring will use rules only until then.")

    def score(self, tx: TransactionInput, enriched: dict) -> RiskResult:
        factors: list[FactorContribution] = []
        reasons: list[str] = []

        # Layer 1 — rules
        rule_score, rule_factors, rule_reasons = self.rule_engine.score(tx, enriched)
        factors.extend(rule_factors)
        reasons.extend(rule_reasons)

        # Layers 2 + 3 — ML (only if models and features are loaded)
        iso_score   = 0.0
        xgb_prob    = 0.0
        if self.feature_engineer and self.iso_forest and self.xgb_model:
            feature_vec = self.feature_engineer.build_vector(tx, enriched)

            # Isolation Forest
            raw_iso = float(self.iso_forest.decision_function([feature_vec])[0])
            iso_score = float(np.clip((0.5 - raw_iso) * 100, 0, 100))
            if iso_score > 30:
                factors.append(FactorContribution(
                    name="Isolation Forest anomaly",
                    contribution=round(iso_score * self.WEIGHTS["iso"]),
                    value=f"{iso_score:.1f}",
                    layer="isolation_forest",
                ))

            # XGBoost
            scaled = self.scaler.transform([feature_vec])
            xgb_prob = float(self.xgb_model.predict_proba(scaled)[0][1])
            if xgb_prob > 0.3:
                factors.append(FactorContribution(
                    name="XGBoost fraud probability",
                    contribution=round(xgb_prob * 100 * self.WEIGHTS["xgb"]),
                    value=f"{xgb_prob:.4f}",
                    layer="xgboost",
                ))

        # Layer 4 — graph bonus (pre-computed in enriched dict by neo4j_client)
        graph_bonus = int(enriched.get("graph_bonus", 0))
        if graph_bonus > 0:
            factors.append(FactorContribution(
                name="Graph network risk",
                contribution=graph_bonus,
                value=f"centrality={enriched.get('recipient_centrality', 0):.3f}",
                layer="graph",
            ))
            if graph_bonus >= 15:
                reasons.append(
                    f"Recipient shows unusual network centrality — possible mule account"
                )

        # Ensemble
        raw = (
            rule_score         * self.WEIGHTS["rule"] +
            iso_score          * self.WEIGHTS["iso"]  +
            xgb_prob * 100     * self.WEIGHTS["xgb"]  +
            graph_bonus
        )
        final_score = min(round(raw), 100)

        return RiskResult(
            tx_id=tx.tx_id,
            final_score=final_score,
            risk_level=self._level(final_score),
            rule_score=round(rule_score),
            iso_score=round(iso_score, 3),
            xgb_probability=round(xgb_prob, 4),
            graph_bonus=graph_bonus,
            factors=sorted(factors, key=lambda f: f.contribution, reverse=True)[:8],
            reasons=reasons,
            model_version=settings.MODEL_VERSION,
            scored_at=datetime.utcnow(),
        )

    @staticmethod
    def _level(score: int) -> RiskLevel:
        if score >= 75: return RiskLevel.CRITICAL
        if score >= 50: return RiskLevel.HIGH
        if score >= 25: return RiskLevel.MEDIUM
        return RiskLevel.LOW
