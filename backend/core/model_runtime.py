from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class ModelRuntimeConfig:
    model_version: str
    feature_count: int
    weight_rule: float
    weight_iso: float
    weight_xgb: float
    threshold_medium: int
    threshold_high: int
    threshold_critical: int
    threshold_str: int
    min_accuracy: float


def _models_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "models"


@lru_cache(maxsize=1)
def load_runtime_config() -> ModelRuntimeConfig:
    train_meta_path = _models_dir() / "train_meta.json"
    stats_path = _models_dir() / "stats.json"

    if not train_meta_path.exists():
        raise FileNotFoundError(
            f"Missing training metadata: {train_meta_path}. Run training/train.py first."
        )

    train_meta = json.loads(train_meta_path.read_text())
    stats = json.loads(stats_path.read_text()) if stats_path.exists() else {}

    weights = train_meta.get("ensemble_weights") or {}
    thresholds = train_meta.get("risk_thresholds") or {}

    missing = []
    for key in ("rule", "iso", "xgb"):
        if key not in weights:
            missing.append(f"ensemble_weights.{key}")
    for key in ("medium", "high", "critical", "str"):
        if key not in thresholds:
            missing.append(f"risk_thresholds.{key}")
    quality_gates = train_meta.get("quality_gates") or {}
    if "min_accuracy" not in quality_gates:
        missing.append("quality_gates.min_accuracy")

    if missing:
        raise ValueError(
            "Incomplete train_meta.json; missing: " + ", ".join(missing)
        )

    return ModelRuntimeConfig(
        model_version=str(stats.get("model_version") or train_meta.get("model_version") or "unversioned"),
        feature_count=int(train_meta.get("feature_count", 0)),
        weight_rule=float(weights["rule"]),
        weight_iso=float(weights["iso"]),
        weight_xgb=float(weights["xgb"]),
        threshold_medium=int(thresholds["medium"]),
        threshold_high=int(thresholds["high"]),
        threshold_critical=int(thresholds["critical"]),
        threshold_str=int(thresholds["str"]),
        min_accuracy=float(quality_gates["min_accuracy"]),
    )
