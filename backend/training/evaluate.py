# backend/training/evaluate.py
# ─────────────────────────────────────────────────────────────
# FaultLine — Step 3: Evaluate models against PRD targets
#
# Run AFTER train.py.
# ─────────────────────────────────────────────────────────────

import json
import joblib
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from core.features import FEATURE_NAMES
from training.train import engineer_features

# ── Paths ─────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MODELS = ROOT / "backend" / "models"


def run():
    # ── Load artifacts ────────────────────────────────────────
    print("Loading model artifacts...")
    iso_path = MODELS / "isolation_forest.pkl"
    xgb_path = MODELS / "xgboost_fraud.pkl"
    scaler_path = MODELS / "scaler.pkl"
    feat_path = MODELS / "feature_names.json"

    if not all(p.exists() for p in [iso_path, xgb_path, scaler_path, feat_path]):
        raise FileNotFoundError("Missing model artifacts in backend/models/. Run train.py first.")

    iso = joblib.load(iso_path)
    xgb = joblib.load(xgb_path)
    scaler = joblib.load(scaler_path)
    with feat_path.open() as f:
        feature_names = json.load(f)

    train_meta_path = MODELS / "train_meta.json"
    if not train_meta_path.exists():
        raise FileNotFoundError("Missing train_meta.json; run train.py first.")
    train_meta = json.loads(train_meta_path.read_text())
    weights = train_meta.get("ensemble_weights", {})
    missing = [k for k in ("rule", "iso", "xgb") if k not in weights]
    if missing:
        raise ValueError("train_meta.json missing ensemble_weights keys: " + ", ".join(missing))
    quality_gates = train_meta.get("quality_gates", {})
    if "min_accuracy" not in quality_gates:
        raise ValueError("train_meta.json missing quality_gates.min_accuracy")
    min_accuracy = float(quality_gates["min_accuracy"])
    configured_threshold = train_meta.get("decision_threshold")
    w_rule = float(weights["rule"])
    w_iso = float(weights["iso"])
    w_xgb = float(weights["xgb"])

    n_features = len(feature_names)

    # ── Load evaluation dataset ───────────────────────────────
    source_file = str(train_meta.get("source_file", "")).strip()
    eval_path = RAW / source_file if source_file else RAW / "baf_base.csv"
    if not eval_path.exists():
        fallback_path = RAW / "creditcard.csv"
        if not fallback_path.exists():
            raise FileNotFoundError(
                f"Evaluation dataset not found: {eval_path.name} and fallback {fallback_path.name}"
            )
        eval_path = fallback_path

    print(f"Loading evaluation dataset: {eval_path.name} ...")
    eval_df = pd.read_csv(eval_path)

    label_col = None
    for candidate in ("fraud_bool", "Class", "fraud", "is_fraud"):
        if candidate in eval_df.columns:
            label_col = candidate
            break
    if not label_col:
        raise ValueError("Evaluation dataset must include a fraud label column")

    y = eval_df[label_col].astype(int)
    print(f"  {len(eval_df):,} rows | fraud rate: {y.mean():.4%}")

    # ── Build 56-feature vector aligned with training ─────────
    if "intended_balcon_amount" in eval_df.columns:
        X_raw = engineer_features(eval_df)
    else:
        X_raw = pd.DataFrame(0.0, index=eval_df.index, columns=feature_names)
        amount_series = (
            pd.to_numeric(eval_df["Amount"], errors="coerce").fillna(0.0)
            if "Amount" in eval_df.columns
            else pd.Series(0.0, index=eval_df.index)
        )
        X_raw["log_amount"] = np.log1p(amount_series)

        # Map V1–V28 into first available numeric slots after NEFT block
        v_cols = [c for c in eval_df.columns if str(c).startswith("V")]
        for i, vc in enumerate(v_cols):
            target_idx = 6 + i   # start after the 6 NEFT features
            if target_idx < n_features:
                col_name = feature_names[target_idx]
                X_raw[col_name] = pd.to_numeric(eval_df[vc], errors="coerce").fillna(0.0)

    X_scaled = scaler.transform(X_raw)

    # ── Score with ensemble ───────────────────────────────────
    # Rule layer = 0.5 baseline here (no live CBS data)
    if_raw  = -iso.decision_function(X_scaled)
    if_min, if_max = if_raw.min(), if_raw.max()
    if_norm = (if_raw - if_min) / (if_max - if_min + 1e-9)

    xgb_prob  = xgb.predict_proba(X_scaled)[:, 1]
    ensemble  = w_rule * 0.5 + w_iso * if_norm + w_xgb * xgb_prob

    if configured_threshold is not None:
        decision_threshold = float(configured_threshold)
    else:
        candidates = np.linspace(0.5, 0.999, 300)
        best_threshold = 0.5
        best_accuracy = -1.0
        for t in candidates:
            y_hat = (ensemble > t).astype(int)
            acc_t = accuracy_score(y, y_hat)
            if acc_t > best_accuracy:
                best_accuracy = acc_t
                best_threshold = float(t)
        decision_threshold = best_threshold

    preds = (ensemble > decision_threshold).astype(int)

    # ── Compute metrics ───────────────────────────────────────
    acc  = float(accuracy_score(y, preds))
    prec = float(precision_score(y, preds, zero_division=0))
    rec  = float(recall_score(y, preds, zero_division=0))
    f1   = float(f1_score(y, preds, zero_division=0))
    auc  = float(roc_auc_score(y, ensemble))
    fpr  = float(preds[y == 0].mean())
    flag = float(preds.mean())

    metrics = {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "auc_roc": auc,
        "fpr": fpr,
        "flagging_rate": flag,
        "model_version": "v1.0.0",
        "decision_threshold": decision_threshold,
    }
    (MODELS / "stats.json").write_text(json.dumps(metrics, indent=2))

    # ── Print results ─────────────────────────────────────────
    def status(val, target, op="gte"):
        ok = val >= target if op == "gte" else val <= target
        return "PASS ✓" if ok else "FAIL ✗ — tune hyperparameters"

    print("\n" + "="*55)
    print("  FaultLine Model Evaluation vs PRD Targets")
    print("="*55)
    print(f"  Accuracy   {acc:.4f}   target ≥ 0.9920   {status(acc,  0.992)}")
    print(f"  Precision  {prec:.4f}   target ≥ 0.9870   {status(prec, 0.987)}")
    print(f"  Recall     {rec:.4f}   target ≥ 0.9710   {status(rec,  0.971)}")
    print(f"  F1 Score   {f1:.4f}   target ≥ 0.9740   {status(f1,   0.974)}")
    print(f"  AUC-ROC    {auc:.4f}   target ≥ 0.9910   {status(auc,  0.991)}")
    print(f"  FP Rate    {fpr:.4f}   target ≤ 0.0080   {status(fpr,  0.008, 'lte')}")
    print(f"  Flag Rate  {flag:.4f}   target ≤ 0.0100   {status(flag, 0.010, 'lte')}")
    print("="*55)

    all_pass = all([
        acc  >= 0.992,
        prec >= 0.987,
        rec  >= 0.971,
        f1   >= 0.974,
        auc  >= 0.991,
        fpr  <= 0.008,
        flag <= 0.010,
    ])

    if all_pass:
        print("\n  All targets met.")
    else:
        print("\n  One or more targets not met. Check stats.json for details.")

    if acc < min_accuracy:
        raise RuntimeError(
            f"Accuracy gate failed: {acc:.4f} < required {min_accuracy:.4f}. "
            "Retrain/tune before promotion."
        )


if __name__ == "__main__":
    run()
