# Architecture

## System Overview

FaultLine is a non-intrusive middleware layer. It never sits in the primary transaction path.

```
Bank CBS → Kafka (copy) → FaultLine Scoring Engine → PostgreSQL / Redis
                                                     → Analyst Dashboard (WebSocket)
                                                     → FIU-IND FINTRAC (compliance)
```

## Scoring Pipeline

| Step                       | Component           | Latency target |
|----------------------------|---------------------|----------------|
| Kafka ingestion            | Amazon MSK consumer | < 10ms |
| NEFT + UPI baseline lookup | PostgreSQL indexed  | < 20ms |
| Redis velocity counts      | ElastiCache         | < 5ms |
| Rule engine (12 rules)     | Python in-process   | < 5ms |
| Isolation Forest           | In-memory sklearn   | < 20ms |
| XGBoost (47 features)      | In-memory XGBoost   | < 15ms |
| Graph score                | Neo4j cached centrality | < 50ms |
| Ensemble + DB write        | Async PostgreSQL    | < 20ms |
| WebSocket push             | Redis pub/sub       | < 10ms |
| **Total** | | **< 200ms (p95)** |

## Ensemble Weights

```
final_score = (rule_score × 0.35) + (iso_score × 0.25) + (xgb_prob × 100 × 0.40) + graph_bonus
```

## Risk Levels

| Level     | Score  | Action |
|-----------|--------|--------|
| Low       | 0–24   | Monitor only |
| Medium    | 25–49  | Alert created |
| High      | 50–74  | Priority alert |
| Critical  | 75–100 | Push notification + compliance trigger |
