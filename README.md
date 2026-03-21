# FaultLine — Real-Time Financial Fraud Detection

> *Find the fault before the loss*

ML-powered fraud detection for Indian banking. Listens to transactions via Apache Kafka and scores each one in <200ms using a 4-layer ensemble.

## Stack

| Layer | Technology |
|-------|-----------|
| API | Python · FastAPI |
| Streaming | Apache Kafka (Amazon MSK) |
| ML | Isolation Forest + XGBoost |
| Graph | Neo4j + NetworkX |
| Database | PostgreSQL + Redis |
| Frontend | Next.js 14 · TypeScript · Tailwind |
| Deploy | AWS ap-south-1 (Mumbai) |

## Datasets

- **RBI NEFT Bankwise Monthly 2008–2020** — bank-level volume baselines and seasonality  
- **UPI Transactions 2023** — category baselines, balance ratios, velocity norms

## Quick Start

```bash
# Backend
cd backend && cp .env.example .env
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose -f ../infrastructure/docker/docker-compose.yml up -d
python scripts/build_baselines.py   # after placing CSVs in data/raw/
uvicorn api.main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```

## Structure

```
faultline/
├── backend/       FastAPI · scoring engine · Kafka · compliance
├── frontend/      Next.js 14 analyst dashboard
├── data/          Raw CSVs (gitignored) + baselines
├── infrastructure/ Docker + Kubernetes
└── docs/          Architecture · API · datasets
```

See `docs/` for full architecture and dataset documentation.
