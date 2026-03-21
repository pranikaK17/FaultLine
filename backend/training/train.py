"""Training pipeline.
1. Load RBI NEFT CSV + UPI 2023 CSV from data/raw/
2. Build feature vectors using engineered features
3. Train Isolation Forest on normal-only rows
4. Train XGBoost on SMOTE-balanced BAF NeurIPS 2022 dataset
5. Evaluate on ULB Credit Card Fraud benchmark
6. Save models to backend/models/
"""
