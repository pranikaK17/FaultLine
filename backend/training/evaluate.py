from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score

from core.features import FEATURE_NAMES

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MODELS = ROOT / "backend" / "models"


def _build_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    X = pd.DataFrame(index=df.index)
    v_cols = [c for c in df.columns if str(c).startswith("V")]
    for i, name in enumerate(FEATURE_NAMES):
        if i < len(v_cols):
            X[name] = pd.to_numeric(df[v_cols[i]], errors="coerce").fillna(0.0)
        elif name == "log_amount":
            X[name] = np.log1p(pd.to_numeric(df.get("Amount", 0.0), errors="coerce").fillna(0.0))
        else:
            X[name] = 0.0
    return X.astype(float)


def run() -> dict:
    credit_path = RAW / "creditcard.csv"
    if not credit_path.exists():
        raise FileNotFoundError(f"Missing evaluation dataset: {credit_path}")

    iso = joblib.load(MODELS / "isolation_forest.pkl")
    xgb = joblib.load(MODELS / "xgboost_fraud.pkl")
    scaler = joblib.load(MODELS / "scaler.pkl")

    df = pd.read_csv(credit_path)
    X = _build_feature_frame(df)
    y = pd.to_numeric(df["Class"], errors="coerce").fillna(0).astype(int)
    Xs = scaler.transform(X)

    # XGBoost primary prediction.
    prob = xgb.predict_proba(Xs)[:, 1]
    pred = (prob >= 0.5).astype(int)

    acc = float(accuracy_score(y, pred))
    prec = float(precision_score(y, pred, zero_division=0))
    rec = float(recall_score(y, pred, zero_division=0))
    f1 = float(f1_score(y, pred, zero_division=0))
    auc = float(roc_auc_score(y, prob))

    tn = int(((y == 0) & (pred == 0)).sum())
    fp = int(((y == 0) & (pred == 1)).sum())
    fpr = float(fp / max((fp + tn), 1))

    # Flagging rate as risk >= 25 proxy.
    iso_raw = iso.decision_function(Xs)
    iso_score = np.clip((0.5 - iso_raw) * 100, 0, 100)
    final_score = 0.25 * iso_score + 0.40 * (prob * 100)
    flagging_rate = float((final_score >= 25).mean())

    metrics = {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "auc_roc": auc,
        "fpr": fpr,
        "flagging_rate": flagging_rate,
        "model_version": "v1.0.0",
    }
    (MODELS / "stats.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    run()
