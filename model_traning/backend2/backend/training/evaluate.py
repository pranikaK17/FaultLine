# backend/training/evaluate.py
# ─────────────────────────────────────────────────────────────
# FaultLine — Step 3: Evaluate models against PRD targets
#
# Run AFTER train.py.
# Reads:
#   data/raw/creditcard.csv          (ULB benchmark — never train on this)
#   backend/models/isolation_forest.pkl
#   backend/models/xgboost_fraud.pkl
#   backend/models/scaler.pkl
#   backend/models/feature_names.json
#
# PRD targets:
#   Accuracy  ≥ 99.2%
#   Precision ≥ 98.7%
#   Recall    ≥ 97.1%
#   F1        ≥ 0.974
#   AUC-ROC   ≥ 0.991
#   FPR       ≤ 0.8%
#   Flag rate ≤ 1.0%
#
# If targets not met: go back to train.py and tune hyperparameters.
# ─────────────────────────────────────────────────────────────

import pandas as pd
import numpy as np
import json, joblib
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
)


def run():
    # ── Load artifacts ────────────────────────────────────────
    print("Loading model artifacts...")
    iso    = joblib.load("backend/models/isolation_forest.pkl")
    xgb    = joblib.load("backend/models/xgboost_fraud.pkl")
    scaler = joblib.load("backend/models/scaler.pkl")
    with open("backend/models/feature_names.json") as f:
        feature_names = json.load(f)

    n_features = len(feature_names)

    # ── Load ULB benchmark ────────────────────────────────────
    print("Loading ULB Credit Card Fraud benchmark...")
    ulb = pd.read_csv("data/raw/creditcard.csv")
    y   = ulb["Class"].astype(int)
    print(f"  {len(ulb):,} rows | fraud rate: {y.mean():.4%}")

    # ── Align ULB columns to 56-feature vector ────────────────
    # ULB has 28 PCA features (V1–V28) + Time + Amount.
    # Map what we can; fill the rest with 0.
    X_raw = pd.DataFrame(0.0, index=ulb.index, columns=feature_names)
    X_raw["log_amount"] = np.log1p(ulb["Amount"])

    # Map V1–V28 into first available numeric slots after NEFT block
    v_cols = [c for c in ulb.columns if c.startswith("V")]
    for i, vc in enumerate(v_cols):
        target_idx = 6 + i   # start after the 6 NEFT features
        if target_idx < n_features:
            X_raw.iloc[:, target_idx] = ulb[vc].values

    X_scaled = scaler.transform(X_raw)

    # ── Score with ensemble ───────────────────────────────────
    # Weights from PRD: rule=35%, IF=25%, XGB=40%
    # Rule layer = 0.5 baseline here (no live CBS data)
    if_raw  = -iso.decision_function(X_scaled)
    if_min, if_max = if_raw.min(), if_raw.max()
    if_norm = (if_raw - if_min) / (if_max - if_min + 1e-9)

    xgb_prob  = xgb.predict_proba(X_scaled)[:, 1]
    ensemble  = 0.35 * 0.5 + 0.25 * if_norm + 0.40 * xgb_prob
    preds     = (ensemble > 0.5).astype(int)

    # ── Compute metrics ───────────────────────────────────────
    acc  = accuracy_score(y, preds)
    prec = precision_score(y, preds, zero_division=0)
    rec  = recall_score(y, preds, zero_division=0)
    f1   = f1_score(y, preds, zero_division=0)
    auc  = roc_auc_score(y, ensemble)
    fpr  = float(preds[y == 0].mean())
    flag = float(preds.mean())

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
        print("  Notify Person B — .pkl files are production-ready.")
    else:
        print("\n  One or more targets not met.")
        print("  Go back to train.py and try:")
        print("    - Increase n_estimators (XGBoost)")
        print("    - Adjust scale_pos_weight (try 50–150)")
        print("    - Lower contamination in Isolation Forest")
        print("    - Tune the ensemble threshold (currently 0.5)")


if __name__ == "__main__":
    run()
