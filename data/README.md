# Data Directory

## Setup

Place the following CSVs in `data/raw/` before running the training pipeline.

### Required datasets

| File | Source | Instructions |
|------|--------|-------------|
| `neft_bankwise_monthly.csv` | [Kaggle — RBI NEFT 2008–2020](https://www.kaggle.com/datasets/jeshanis/the-reserve-bank-of-india-neft-payment-dataset) | Download and rename to this filename |
| `upi_transactions_2023.csv` | [Kaggle — UPI Transactions 2023](https://www.kaggle.com/datasets/bijitda/upi-transactions-dataset) | Download and rename to this filename |
| `baf_base.csv` | [Kaggle — BAF NeurIPS 2022](https://www.kaggle.com/datasets/sgpjesus/bank-account-fraud-dataset-neurips-2022) | Download `Base.csv` and rename |
| `creditcard.csv` | [Kaggle — ULB Credit Card Fraud](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) | Download as-is |

### After placing CSVs

```bash
cd backend
python scripts/build_baselines.py   # builds bank + UPI baselines → data/baselines/
python training/train.py            # trains models → backend/models/
```

## Directory layout

```
data/
├── raw/           # Downloaded CSVs — gitignored
├── processed/     # Cleaned/merged files — gitignored
└── baselines/     # Exported baseline JSONs — committed to repo
    ├── bank_baselines.json       (from RBI NEFT 2008–2020)
    └── upi_category_baselines.json (from UPI 2023)
```

The baseline JSONs in `data/baselines/` are committed to the repo so the app can run without rerunning the full data pipeline.
