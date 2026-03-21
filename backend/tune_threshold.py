import joblib
import json
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from training.train import engineer_features

ROOT = Path.cwd()
MODELS = ROOT / "models"
RAW = ROOT.parent / "data" / "raw"

def run():
    iso = joblib.load(MODELS / "isolation_forest.pkl")
    xgb = joblib.load(MODELS / "xgboost_fraud.pkl")
    scaler = joblib.load(MODELS / "scaler.pkl")
    
    baf = pd.read_csv(RAW / "baf_base.csv")
    baf_test = baf.sample(frac=0.1, random_state=42)
    X = engineer_features(baf_test)
    y = baf_test["fraud_bool"].astype(int)
    X_scaled = scaler.transform(X)
    
    if_raw = -iso.decision_function(X_scaled)
    if_min, if_max = if_raw.min(), if_raw.max()
    if_norm = (if_raw - if_min) / (if_max - if_min + 1e-9)
    xgb_prob = xgb.predict_proba(X_scaled)[:, 1]
    
    results = []
    for threshold in [0.5, 0.6, 0.7, 0.8, 0.9]:
        ensemble = 0.35 * 0.5 + 0.25 * if_norm + 0.40 * xgb_prob
        preds = (ensemble > threshold).astype(int)
        
        results.append({
            "threshold": threshold,
            "accuracy": accuracy_score(y, preds),
            "precision": precision_score(y, preds, zero_division=0),
            "recall": recall_score(y, preds, zero_division=0),
            "f1": f1_score(y, preds, zero_division=0)
        })
    
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    run()
