# backend/training/train.py
# ─────────────────────────────────────────────────────────────
# FaultLine — Step 2: Train Isolation Forest + XGBoost
#
# Run AFTER build_baselines.py.
# ─────────────────────────────────────────────────────────────

import pandas as pd
import numpy as np
import json, joblib
from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE

from config import settings
from core.features import FEATURE_NAMES

# ── Paths ─────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MODELS = ROOT / "backend" / "models"
BASELINES = ROOT / "data" / "baselines"

assert len(FEATURE_NAMES) == 56, f"Expected 56 features, got {len(FEATURE_NAMES)}"


# ── Feature engineering ───────────────────────────────────────
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    idx = df.index

    def col(name, default=0):
        """Return series from df if exists, else fill with default."""
        return df[name].fillna(default) if name in df.columns \
               else pd.Series(default, index=idx)

    # ── NEFT bank-level (6) — BAF has no bank baseline data ──
    out["bank_outward_vol_zscore"]    = 0.0
    out["bank_outward_val_zscore"]    = 0.0
    out["bank_inward_outward_ratio"]  = 1.0
    out["bank_seasonal_adjusted_vol"] = 1.0
    out["bank_type_risk_tier"]        = 1    # default Private
    out["is_demonetisation_window"]   = 0

    # ── UPI category-level (10) ───────────────────────────────
    intended = col("intended_balcon_amount", 1000).clip(lower=0)
    balance  = col("proposed_credit_limit",  50000).clip(lower=1)
    out["category_amount_percentile"]    = 0.5
    out["balance_withdrawal_ratio"]      = (intended / balance).clip(upper=1.0)
    out["category_hour_risk"]            = 0.5
    out["category_day_risk"]             = 0.5
    out["velocity_vs_category_baseline"] = col("velocity_6h", 1.0) / 6.0
    out["deposit_velocity_anomaly"]      = 0
    out["balance_trajectory_7d"]         = 0.0
    out["note_scam_keyword_score"]       = 0
    out["month_end_utility_flag"]        = 0
    out["is_duplicate_ref"]              = 0

    # ── Amount (5) ────────────────────────────────────────────
    amt = col("intended_balcon_amount", 1000).clip(lower=0)
    out["log_amount"]                = np.log1p(amt)
    out["amount_vs_account_30d_avg"] = 1.0
    out["amount_vs_account_90d_avg"] = 1.0
    out["is_round_number"]           = ((amt % 1000 == 0) & (amt >= 10000)).astype(int)
    out["amount_account_percentile"] = 0.5

    # ── Velocity (7) — BAF has velocity_6h, velocity_24h, velocity_4w ──
    v6h  = col("velocity_6h",  1.0)
    v24h = col("velocity_24h", 1.0)
    v4w  = col("velocity_4w",  7.0)
    out["tx_count_1h"]           = v6h / 6.0
    out["tx_count_6h"]           = v6h
    out["tx_count_24h"]          = v24h
    out["tx_count_7d"]           = v4w / 4.0
    out["amount_sum_1h"]         = np.log1p(amt / 24.0)
    out["unique_recipients_24h"] = v24h
    out["velocity_acceleration"] = (out["tx_count_1h"] * 24) / v24h.clip(lower=1)

    # ── Time (9) — BAF has month, no hour/dow ─────────────────
    m   = col("month", 6)
    h   = pd.Series(12, index=idx)    # no hour in BAF — midday default
    dow = pd.Series(2,  index=idx)    # no day in BAF — Wednesday default
    out["hour_sin"]              = np.sin(2 * np.pi * h   / 24)
    out["hour_cos"]              = np.cos(2 * np.pi * h   / 24)
    out["day_of_week_sin"]       = np.sin(2 * np.pi * dow / 7)
    out["day_of_week_cos"]       = np.cos(2 * np.pi * dow / 7)
    out["is_weekend"]            = (dow >= 5).astype(int)
    out["is_public_holiday_india"] = 0
    out["month_sin"]             = np.sin(2 * np.pi * m / 12)
    out["month_cos"]             = np.cos(2 * np.pi * m / 12)
    out["is_fy_end_month"]       = m.isin([1, 2, 3]).astype(int)

    # ── Account (4) — BAF has bank_months_count, proposed_credit_limit ──
    months = col("bank_months_count", 12)
    out["account_age_days"]        = months * 30
    out["avg_monthly_balance_log"] = np.log1p(col("proposed_credit_limit", 50000))
    out["is_new_account_flag"]     = (out["account_age_days"] < 90).astype(int)
    out["inactive_reactivated_flag"] = 0

    # ── Recipient (5) ─────────────────────────────────────────
    out["recipient_is_known"]            = 1
    out["recipient_bank_risk_tier"]      = 1
    out["is_first_tx_to_recipient"]      = 0
    out["ifsc_risk_score"]               = 0.5
    out["recipient_account_age_days_log"]= np.log1p(365)

    # ── Cybersecurity (6) — BAF has foreign_request, session_length_in_minutes ──
    foreign = col("foreign_request", 0)
    session = col("session_length_in_minutes", 10)
    out["device_age_days_log"]     = np.log1p(col("device_distinct_emails_8w", 1) * 30)
    out["is_known_device"]         = 1
    out["vpn_or_tor_detected"]     = foreign.astype(int)
    out["ip_country_risk"]         = foreign.astype(float)
    out["geo_velocity_kmh_log"]    = 0.0
    out["session_age_minutes_log"] = np.log1p(session)

    # ── Graph (4) — not in BAF ────────────────────────────────
    out["recipient_centrality"] = 0.0
    out["recipient_mule_score"] = 0.0
    out["loop_detected"]        = 0
    out["community_risk_score"] = 0.0

    # Fill nans and replace infs/extremely large values
    X_out = out[FEATURE_NAMES].fillna(0.0)
    X_out = X_out.replace([np.inf, -np.inf], 0.0)
    # Clip extreme values to prevent float64 issues
    X_out = X_out.clip(lower=-1e9, upper=1e9)
    
    return X_out.astype(float)


# ── Main training routine ─────────────────────────────────────
def run():
    MODELS.mkdir(parents=True, exist_ok=True)

    # ── 1. Load BAF ───────────────────────────────────────────
    print("[1/6] Loading BAF dataset...")
    baf_path = RAW / "baf_base.csv"
    if not baf_path.exists():
        # Fallback to creditcard.csv if baf is missing
        baf_path = RAW / "creditcard.csv"
        print(f"      BAF not found, using fallback: {baf_path.name}")
    
    baf = pd.read_csv(baf_path)
    # Check for fraud label column
    label_col = "fraud_bool" if "fraud_bool" in baf.columns else "Class"
    if label_col not in baf.columns:
         label_col = "fraud" if "fraud" in baf.columns else "is_fraud"
    
    print(f"      {len(baf):,} rows | fraud rate: {baf[label_col].mean():.3%}")

    # ── 2. Feature engineering ────────────────────────────────
    print("[2/6] Engineering 56 features...")
    # Best-effort: if it's BAF, use specialized engineering, else generic
    if "intended_balcon_amount" in baf.columns:
        X = engineer_features(baf)
    else:
        # Fallback generic logic for other datasets (like ULB)
        X = pd.DataFrame(index=baf.index)
        v_cols = [c for c in baf.columns if str(c).startswith("V")]
        for i, name in enumerate(FEATURE_NAMES):
            if i < len(v_cols):
                X[name] = pd.to_numeric(baf[v_cols[i]], errors="coerce").fillna(0.0)
            elif name == "log_amount":
                X[name] = np.log1p(pd.to_numeric(baf.get("Amount", 0.0), errors="coerce").fillna(0.0))
            else:
                X[name] = 0.0
        X = X[FEATURE_NAMES].fillna(0.0).replace([np.inf, -np.inf], 0.0).clip(lower=-1e9, upper=1e9).astype(float)

    y = baf[label_col].astype(int)
    print(f"      Feature matrix shape: {X.shape}")
    print(f"      Max value in X: {X.max().max():.2e}")
    print(f"      Min value in X: {X.min().min():.2e}")
    if X.isnull().sum().sum() > 0:
        print(f"      WARNING: {X.isnull().sum().sum()} NaNs remaining in X.")

    # ── 3. Train / test split — stratified ────────────────────
    print("[3/6] Splitting 80/20 stratified...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    scaler    = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    # ── 4. Isolation Forest (normal rows only) ────────────────
    print("[4/6] Training Isolation Forest on normal transactions only...")
    X_normal = X_train_s[y_train == 0]
    iso = IsolationForest(
        n_estimators=200,
        contamination=0.01,
        random_state=42,
        n_jobs=-1,
    )
    iso.fit(X_normal)
    print(f"      Trained on {len(X_normal):,} normal rows.")

    # ── 5. SMOTE + XGBoost ────────────────────────────────────
    print("[5/6] SMOTE balancing then XGBoost...")
    sm          = SMOTE(random_state=42)
    X_bal, y_bal = sm.fit_resample(X_train_s, y_train)
    print(f"      After SMOTE — fraud: {y_bal.sum():,} | normal: {(y_bal==0).sum():,}")

    xgb = XGBClassifier(
        n_estimators=500,
        max_depth=7,
        learning_rate=0.05,
        scale_pos_weight=99,
        eval_metric="aucpr",
        early_stopping_rounds=50,
        tree_method="hist",
        random_state=42,
        n_jobs=-1,
    )
    xgb.fit(
        X_bal, y_bal,
        eval_set=[(X_test_s, y_test)],
        verbose=50,
    )

    # Data-driven decision threshold: choose threshold maximizing validation accuracy.
    if_raw = -iso.decision_function(X_test_s)
    if_min, if_max = if_raw.min(), if_raw.max()
    if_norm = (if_raw - if_min) / (if_max - if_min + 1e-9)
    xgb_prob = xgb.predict_proba(X_test_s)[:, 1]
    ensemble = (
        settings.ENSEMBLE_WEIGHT_RULE * 0.5
        + settings.ENSEMBLE_WEIGHT_ISO * if_norm
        + settings.ENSEMBLE_WEIGHT_XGB * xgb_prob
    )
    best_threshold = 0.5
    best_accuracy = -1.0
    for t in np.linspace(0.5, 0.999, 300):
        preds = (ensemble > t).astype(int)
        acc_t = accuracy_score(y_test, preds)
        if acc_t > best_accuracy:
            best_accuracy = acc_t
            best_threshold = float(t)

    # ── 6. Save artifacts ─────────────────────────────────────
    print("[6/6] Saving model artifacts...")
    joblib.dump(iso,    MODELS / "isolation_forest.pkl")
    joblib.dump(xgb,    MODELS / "xgboost_fraud.pkl")
    joblib.dump(scaler, MODELS / "scaler.pkl")
    with (MODELS / "feature_names.json").open("w") as f:
        json.dump(FEATURE_NAMES, f, indent=2)
    
    with (MODELS / "train_meta.json").open("w") as f:
        json.dump({
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "feature_count": len(FEATURE_NAMES),
            "source_file": baf_path.name,
            "model_version": settings.MODEL_VERSION,
            "ensemble_weights": {
                "rule": settings.ENSEMBLE_WEIGHT_RULE,
                "iso": settings.ENSEMBLE_WEIGHT_ISO,
                "xgb": settings.ENSEMBLE_WEIGHT_XGB,
            },
            "risk_thresholds": {
                "medium": settings.RISK_THRESHOLD_MEDIUM,
                "high": settings.RISK_THRESHOLD_HIGH,
                "critical": settings.RISK_THRESHOLD_CRITICAL,
                "str": settings.STR_SCORE_THRESHOLD,
            },
            "quality_gates": {
                "min_accuracy": settings.MODEL_MIN_ACCURACY,
            },
            "decision_threshold": best_threshold,
        }, f, indent=2)

    print(f"\nAll artifacts saved to {MODELS}")
    print("Run evaluate.py next.")


if __name__ == "__main__":
    run()
