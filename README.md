# FaultLine — Real-Time Financial Fraud Detection

> *Find the fault before the loss*

ML-powered fraud detection for Indian banking. Listens to transactions via Apache Kafka and scores each one in <200ms using a 4-layer ensemble.

## Stack

| Layer                 | Technology |
|-----------------------|-----------|
| API                   | Python · FastAPI |
| Streaming             | Apache Kafka (Amazon MSK) |
| ML                    | Isolation Forest + XGBoost |
| Graph                 | Neo4j |
| Database              | PostgreSQL |
| Frontend              | Next.js 14 · TypeScript · Tailwind |

## Datasets

- **RBI NEFT Bankwise Monthly 2008–2020** — bank-level volume baselines and seasonality  
- **UPI Transactions 2023** — category baselines, balance ratios, velocity norms

## Quick Start

```bash
# Backend
cd backend && cp .env.example .env
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/build_baselines.py   # after placing CSVs in ../data/raw/
python training/train.py
python training/evaluate.py
uvicorn api.main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```

Dataset filenames supported by baseline/training scripts:
- `data/raw/RBI.csv` or `data/raw/neft_bankwise_monthly.csv`
- `data/raw/upi2023.csv` or `data/raw/upi_transactions_2023.csv`
- `data/raw/creditcard.csv` (required)
- `data/raw/baf_base.csv` (optional, used if present)

## Structure

```
faultline/
├── backend/       FastAPI · scoring engine · Kafka · compliance
├── frontend/      Next.js 14 analyst dashboard
├── data/          Raw CSVs (gitignored) + baselines
└── docs/          Architecture · API · datasets
```


