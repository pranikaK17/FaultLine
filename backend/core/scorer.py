from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np

from config import settings
from core.features import FEATURE_NAMES, FeatureEngineer
from core.model_runtime import load_runtime_config
from core.models import FactorContribution, RiskLevel, RiskResult, TransactionInput
from core.rules import RuleEngine

logger = logging.getLogger(__name__)


class EnsembleScorer:
    def __init__(self) -> None:
        self.rule_engine = RuleEngine()
        self.feature_engineer = FeatureEngineer()
        self.iso_forest = None
        self.xgb = None
        self.scaler = None
        self.feature_names = FEATURE_NAMES
        runtime = load_runtime_config()
        self.model_version = runtime.model_version
        self.weight_rule = runtime.weight_rule
        self.weight_iso = runtime.weight_iso
        self.weight_xgb = runtime.weight_xgb
        self.threshold_medium = runtime.threshold_medium
        self.threshold_high = runtime.threshold_high
        self.threshold_critical = runtime.threshold_critical
        self.threshold_str = runtime.threshold_str
        self.trained_feature_count = runtime.feature_count
        self._load_models()

    def _resolve_model_path(self, path_like: str) -> Path:
        p = Path(path_like)
        if p.is_absolute():
            return p
        base = Path(__file__).resolve().parents[1]
        return base / path_like

    def _load_models(self) -> None:
        try:
            iso_path = self._resolve_model_path(settings.ISOLATION_FOREST_PATH)
            xgb_path = self._resolve_model_path(settings.XGBOOST_PATH)
            scaler_path = self._resolve_model_path(settings.SCALER_PATH)
            names_path = self._resolve_model_path("models/feature_names.json")

            if iso_path.exists():
                self.iso_forest = joblib.load(iso_path)
            if xgb_path.exists():
                self.xgb = joblib.load(xgb_path)
            if scaler_path.exists():
                self.scaler = joblib.load(scaler_path)
            if names_path.exists():
                self.feature_names = json.loads(names_path.read_text())
            logger.info("Model artifacts loaded")
        except Exception as exc:
            logger.warning("Model artifacts unavailable, entering stub mode: %s", exc)

    def _risk_level(self, score: int) -> RiskLevel:
        if score >= self.threshold_critical:
            return RiskLevel.CRITICAL
        if score >= self.threshold_high:
            return RiskLevel.HIGH
        if score >= self.threshold_medium:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    def score(self, tx: TransactionInput, enriched: dict) -> RiskResult:
        rule_score, rule_factors, rule_reasons = self.rule_engine.score(tx, enriched)

        vector = self.feature_engineer.build_vector(tx, enriched)
        if self.trained_feature_count and len(vector) != self.trained_feature_count:
            raise ValueError(
                f"Feature vector length mismatch: got {len(vector)}, trained with {self.trained_feature_count}"
            )
        X = np.array(vector, dtype=float).reshape(1, -1)

        if self.scaler is not None:
            X_scaled = self.scaler.transform(X)
        else:
            X_scaled = X

        iso_score = 0.0
        xgb_prob = 0.0
        graph_bonus = int(min(max(enriched.get("graph_bonus", 0), 0), 30))
        model_ready = self.iso_forest is not None and self.xgb is not None

        if model_ready:
            # decision_function: higher is normal, lower is anomaly.
            iso_raw = float(self.iso_forest.decision_function(X_scaled)[0])
            iso_score = float(np.clip((0.5 - iso_raw) * 100, 0, 100))
            probs = self.xgb.predict_proba(X_scaled)
            xgb_prob = float(probs[0][1] if probs.shape[1] > 1 else probs[0][0])
        else:
            logger.warning("Scorer in stub mode; model artifacts missing")

        final_score = int(
            min(
                100,
                max(
                    0,
                    round(
                        rule_score * self.weight_rule
                        + iso_score * self.weight_iso
                        + (xgb_prob * 100.0) * self.weight_xgb
                        + graph_bonus
                    ),
                ),
            )
        )
        risk_level = self._risk_level(final_score)

        factors: list[FactorContribution] = list(rule_factors)
        factors.append(
            FactorContribution(
                name="isolation_forest",
                contribution=int(round(iso_score)),
                value=f"{iso_score:.2f}",
                layer="isolation_forest",
            )
        )
        factors.append(
            FactorContribution(
                name="xgboost_probability",
                contribution=int(round(xgb_prob * 100)),
                value=f"{xgb_prob:.4f}",
                layer="xgboost",
            )
        )
        factors.append(
            FactorContribution(
                name="graph_bonus",
                contribution=graph_bonus,
                value=str(graph_bonus),
                layer="graph",
            )
        )

        reasons = list(rule_reasons)
        reasons.append(
            "Weighted score breakdown: "
            f"Rule {rule_score:.1f}*{self.weight_rule:.2f} + "
            f"IF {iso_score:.1f}*{self.weight_iso:.2f} + "
            f"XGB {(xgb_prob*100):.1f}*{self.weight_xgb:.2f} + Graph {graph_bonus}"
        )
        if model_ready:
            reasons.append(f"Isolation Forest anomaly contribution: {iso_score:.1f}/100")
            reasons.append(f"XGBoost fraud probability: {xgb_prob*100:.1f}%")
        else:
            reasons.append("ML model artifacts not loaded; operating with rule-engine-first scoring")

        if risk_level == RiskLevel.LOW:
            reasons.append(f"Risk action: auto-clear (0-{self.threshold_medium-1})")
        elif risk_level == RiskLevel.MEDIUM:
            reasons.append(
                f"Risk action: monitor/watchlist only ({self.threshold_medium}-{self.threshold_high-1})"
            )
        elif risk_level == RiskLevel.HIGH:
            reasons.append(
                f"Risk action: analyst alert required ({self.threshold_high}-{self.threshold_critical-1})"
            )
        else:
            reasons.append(f"Risk action: critical alert + STR workflow ({self.threshold_critical}-100)")

        return RiskResult(
            tx_id=tx.tx_id,
            final_score=final_score,
            risk_level=risk_level,
            rule_score=int(round(rule_score)),
            iso_score=iso_score,
            xgb_probability=xgb_prob,
            graph_bonus=graph_bonus,
            factors=factors,
            reasons=reasons,
            model_version=self.model_version,
            scored_at=datetime.utcnow(),
        )
