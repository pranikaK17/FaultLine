# Datasets

## Primary Training Data

### RBI NEFT Bankwise Monthly 2008–2020
- **Source**: Kaggle — `jeshanis/the-reserve-bank-of-india-neft-payment-dataset`
- **Columns**: Bank Name, Year, Month, Outward Count, Outward Value (₹Cr), Inward Count, Inward Value (₹Cr)
- **Use**: Per-bank volume baselines, seasonality multipliers, demonetisation anomaly label
- **Produces**: `data/baselines/bank_baselines.json`

### UPI Transactions 2023
- **Source**: Kaggle — `bijitda/upi-transactions-dataset`
- **Columns**: Date, Category, Reference Number, Withdrawal (₹), Deposit (₹), Balance (₹), Note
- **Use**: Category amount percentiles, balance/withdrawal ratio baseline, hourly/daily patterns, velocity norms
- **Produces**: `data/baselines/upi_category_baselines.json`

## Evaluation Benchmark

### ULB Credit Card Fraud
- **Source**: Kaggle — `mlg-ulb/creditcardfraud`
- **Use**: Evaluate model accuracy, precision, recall, F1, AUC-ROC against published baselines

## Supplementary Training

### BAF NeurIPS 2022
- **Source**: Kaggle — `sgpjesus/bank-account-fraud-dataset-neurips-2022`
- **Use**: Labelled fraud rows for XGBoost supervised training (1M rows, 1–5% fraud rate)
