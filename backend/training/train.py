from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from core.features import FEATURE_NAMES

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MODELS = ROOT / "backend" / "models"


def _first_existing(paths: list[Path]) -> Path:
    for p in paths:
        if p.exists():
            return p
    raise FileNotFoundError(f"None of expected files exist: {paths}")


def _build_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    # Build a 56-feature matrix aligned with runtime feature order.
    X = pd.DataFrame(index=df.index)
    # Bootstrap from credit-card PCA columns where available.
    v_cols = [c for c in df.columns if str(c).startswith("V")]
    for i, name in enumerate(FEATURE_NAMES):
        if i < len(v_cols):
            X[name] = pd.to_numeric(df[v_cols[i]], errors="coerce").fillna(0.0)
        elif name == "log_amount":
            X[name] = np.log1p(pd.to_numeric(df.get("Amount", 0.0), errors="coerce").fillna(0.0))
        elif name == "is_weekend":
            X[name] = (pd.to_numeric(df.get("Time", 0), errors="coerce").fillna(0).astype(int) % 7 >= 5).astype(float)
        else:
            X[name] = 0.0
    return X.astype(float)


def run() -> None:
    MODELS.mkdir(parents=True, exist_ok=True)
    # Prefer BAF if present, else fallback to ULB creditcard for supervised training.
    train_csv = _first_existing([RAW / "baf_base.csv", RAW / "creditcard.csv"])
    df = pd.read_csv(train_csv)
    if "Class" not in df.columns:
        # Best-effort adaptation for alternate fraud label columns.
        label_col = "fraud" if "fraud" in df.columns else "is_fraud"
        if label_col not in df.columns:
            raise ValueError("Training dataset must include fraud label column (Class/fraud/is_fraud)")
        df["Class"] = df[label_col].astype(int)

    X = _build_feature_frame(df)
    y = pd.to_numeric(df["Class"], errors="coerce").fillna(0).astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Isolation Forest on normal-only rows.
    normal_mask = y_train == 0
    iso = IsolationForest(
        contamination=0.01,
        n_estimators=200,
        random_state=42,
        n_jobs=-1,
    )
    iso.fit(X_train_scaled[normal_mask])

    # XGBoost with SMOTE balancing for supervised classifier.
    smote = SMOTE(random_state=42)
    X_res, y_res = smote.fit_resample(X_train_scaled, y_train)
    xgb = XGBClassifier(
        n_estimators=500,
        max_depth=7,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=99,
        eval_metric="aucpr",
        random_state=42,
        n_jobs=-1,
    )
    xgb.fit(X_res, y_res)

    # Persist artifacts for backend runtime.
    joblib.dump(iso, MODELS / "isolation_forest.pkl")
    joblib.dump(xgb, MODELS / "xgboost_fraud.pkl")
    joblib.dump(scaler, MODELS / "scaler.pkl")
    (MODELS / "feature_names.json").write_text(json.dumps(FEATURE_NAMES, indent=2))
    (MODELS / "train_meta.json").write_text(
        json.dumps(
            {
                "train_rows": int(len(X_train)),
                "test_rows": int(len(X_test)),
                "feature_count": len(FEATURE_NAMES),
                "source_file": train_csv.name,
            },
            indent=2,
        )
    )
    print(f"Saved model artifacts to: {MODELS}")


if __name__ == "__main__":
    run()
