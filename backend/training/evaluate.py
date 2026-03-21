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
    w_rule = float(weights["rule"])
    w_iso = float(weights["iso"])
    w_xgb = float(weights["xgb"])

    n_features = len(feature_names)

    # ── Load ULB benchmark ────────────────────────────────────
    print("Loading ULB Credit Card Fraud benchmark...")
    credit_path = RAW / "creditcard.csv"
    if not credit_path.exists():
        print(f"  Evaluation dataset {credit_path.name} not found. skipping benchmark.")
        return

    ulb = pd.read_csv(credit_path)
    # Check for Class label
    if "Class" not in ulb.columns:
         label_col = "fraud_bool" if "fraud_bool" in ulb.columns else "fraud"
         if label_col not in ulb.columns:
              raise ValueError("Evaluation dataset must include fraud label column (Class/fraud_bool/fraud)")
         ulb["Class"] = ulb[label_col].astype(int)
    
    y = ulb["Class"].astype(int)
    print(f"  {len(ulb):,} rows | fraud rate: {y.mean():.4%}")

    # ── Align ULB columns to 56-feature vector ────────────────
    # ULB has 28 PCA features (V1–V28) + Time + Amount.
    # Map what we can; fill the rest with 0.
    X_raw = pd.DataFrame(0.0, index=ulb.index, columns=feature_names)
    X_raw["log_amount"] = np.log1p(ulb.get("Amount", 0.0).fillna(0.0))

    # Map V1–V28 into first available numeric slots after NEFT block
    v_cols = [c for c in ulb.columns if str(c).startswith("V")]
    for i, vc in enumerate(v_cols):
        target_idx = 6 + i   # start after the 6 NEFT features
        if target_idx < n_features:
            col_name = feature_names[target_idx]
            X_raw[col_name] = pd.to_numeric(ulb[vc], errors="coerce").fillna(0.0)

    X_scaled = scaler.transform(X_raw)

    # ── Score with ensemble ───────────────────────────────────
    # Rule layer = 0.5 baseline here (no live CBS data)
    if_raw  = -iso.decision_function(X_scaled)
    if_min, if_max = if_raw.min(), if_raw.max()
    if_norm = (if_raw - if_min) / (if_max - if_min + 1e-9)

    xgb_prob  = xgb.predict_proba(X_scaled)[:, 1]
    ensemble  = w_rule * 0.5 + w_iso * if_norm + w_xgb * xgb_prob
    preds     = (ensemble > 0.5).astype(int)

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


if __name__ == "__main__":
    run()
