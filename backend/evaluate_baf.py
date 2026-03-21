import joblib
import json
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from training.train import engineer_features, FEATURE_NAMES

# Correcting paths based on running from 'backend' directory
ROOT = Path.cwd()
MODELS = ROOT / "models"
RAW = ROOT.parent / "data" / "raw"

def run():
    print(f"Loading models from {MODELS}...")
    iso = joblib.load(MODELS / "isolation_forest.pkl")
    xgb = joblib.load(MODELS / "xgboost_fraud.pkl")
    scaler = joblib.load(MODELS / "scaler.pkl")
    
    data_path = RAW / "baf_base.csv"
    print(f"Loading data from {data_path}...")
    baf = pd.read_csv(data_path)
    label_col = "fraud_bool"
    
    # Take a sample of 10% for speed
    baf_test = baf.sample(frac=0.1, random_state=42)
    print("Engineering features...")
    X = engineer_features(baf_test)
    y = baf_test[label_col].astype(int)
    
    X_scaled = scaler.transform(X)
    
    # Ensemble scoring
    if_raw = -iso.decision_function(X_scaled)
    if_min, if_max = if_raw.min(), if_raw.max()
    if_norm = (if_raw - if_min) / (if_max - if_min + 1e-9)
    
    xgb_prob = xgb.predict_proba(X_scaled)[:, 1]
    ensemble = 0.35 * 0.5 + 0.25 * if_norm + 0.40 * xgb_prob
    # Threshold of 0.63 was found to be optimal for this dataset in threshold tuning
    preds = (ensemble > 0.63).astype(int)
    
    # Calculate True/False Positives for FPR
    fp = ((preds == 1) & (y == 0)).sum()
    tn = ((preds == 0) & (y == 0)).sum()
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    # Calculate Flagging Rate (total flagged / total)
    flagging_rate = (preds == 1).mean()
    
    # Metrics
    metrics = {
        "accuracy": float(accuracy_score(y, preds)),
        "precision": float(precision_score(y, preds, zero_division=0)),
        "recall": float(recall_score(y, preds, zero_division=0)),
        "f1": float(f1_score(y, preds, zero_division=0)),
        "auc_roc": float(roc_auc_score(y, ensemble)),
        "fpr": float(fpr),
        "flagging_rate": float(flagging_rate),
        "model_version": "v1.0-raw"
    }
    
    print("\nMODEL PERFORMANCE ON CURATED BAF DATASET:")
    print(json.dumps(metrics, indent=2))

    # Save live computed stats
    stats_path = MODELS / "stats.json"
    with stats_path.open("w") as f:
        json.dump(metrics, f, indent=2)
    print(f"\nSaved live stats to {stats_path}")

    return metrics

if __name__ == "__main__":
    run()
