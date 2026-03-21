FaultLine — Work Split
4 people. 2 on backend/data/ML. 2 on frontend.
Zero file overlap between any two people.
---
The golden rule
Person	Owns	Never touches
Person A	data pipeline + ML training	everything else
Person B	backend API + scoring engine	everything else
Person C	frontend foundation + core screens	everything in backend/, data/, models/
Person D	frontend secondary screens + components	everything in backend/, data/, models/
Person A and B never touch frontend/.
Person C and D never touch backend/, data/, models/.
Person C and Person D never touch each other's app/ pages.
Person C owns components/charts/. Person D owns components/alerts/. Neither touches the other's components folder.
---
PERSON A — Data Pipeline + ML
Background needed: Python, pandas, basic ML concepts.
No web framework knowledge needed. No database knowledge needed.
Every file you own
```
data/
└── raw/                         ← Place the 4 Kaggle CSVs here manually

backend/
├── core/
│   └── models.py                ← YOU write this first. Shared with everyone.
│
├── training/
│   ├── build\_baselines.py       ← Step 1 in your work
│   ├── train.py                 ← Step 2
│   └── evaluate.py              ← Step 3
│
└── scripts/
    └── build\_baselines.py       ← CLI wrapper. One line that calls training/build\_baselines.py
```
That is the complete list. You own exactly these files and nothing else.
---
What each file does
`backend/core/models.py`
Write this on day 1 before anything else. It defines every shared data type used
across the entire project. Person B imports from it for the scorer. Person C and D
mirror it in TypeScript for the frontend.
Types to define:
`TransactionInput` — raw transaction from the bank (tx_id, bank_id, account_id,
recipient_id, amount_paise, tx_type, upi_category, tx_timestamp, hour_of_day,
ip_country, device_fingerprint, note, account_balance_paise, is_international)
`RiskLevel` — enum: low, medium, high, critical
`TxType` — enum: IMPS, NEFT, RTGS, UPI, CASH_DEPOSIT, CASH_WITHDRAWAL, INTERNATIONAL_WIRE
`UPICategory` — enum: groceries, utilities, transportation, entertainment,
healthcare, education, transfer, others
`FactorContribution` — name, contribution (int 0-100), value (str), layer (str)
`RiskResult` — tx_id, final_score, risk_level, rule_score, iso_score,
xgb_probability, graph_bonus, factors (list), reasons (list), model_version, scored_at
`AlertStatus` — enum: open, assigned, resolved, escalated
`AlertResolution` — enum: confirmed_fraud, false_positive, under_investigation, escalated_str
`BankBaseline` — bank_id, bank_name, bank_type, outward_vol_mean, outward_vol_std,
outward_val_mean, outward_val_std, seasonal_multipliers (list of 12),
inward_outward_ratio_p95, last_updated
`UPICategoryBaseline` — category, amount_p25, amount_p50, amount_p75, amount_p95,
amount_p99, hourly_distribution (list of 24), daily_distribution (list of 7),
median_balance_ratio, velocity_median_per_hour, velocity_p99_per_hour, scam_note_keywords
Tell Person B and Person C when this file is stable.
---
`backend/training/build\_baselines.py`
Reads the two Indian datasets and computes all statistical baselines.
Input files (must exist in data/raw/ with these exact names):
`data/raw/neft\_bankwise\_monthly.csv`
`data/raw/upi\_transactions\_2023.csv`
What to compute from the RBI NEFT CSV (columns: Bank Name, Year, Month,
No. of Transactions Outward, Value of Transactions Outward ₹ Cr,
No. of Transactions Inward, Value of Transactions Inward ₹ Cr):
For each of the 146 banks across 144 months:
outward_vol_mean, outward_vol_std
outward_val_mean, outward_val_std
seasonal_multipliers — list of 12 values (one per month),
each = that month's average / overall average
inward_outward_ratio_p95 — 95th percentile of (inward count / outward count)
bank_type — map from bank name to PSU / Private / Cooperative / RRB / Foreign
What to compute from the UPI 2023 CSV (columns: Date, Category,
Reference Number, Withdrawal (Dr) ₹, Deposit (Cr) ₹, Balance ₹):
For each category:
amount_p25, amount_p50, amount_p75, amount_p95, amount_p99
on the Withdrawal column (excluding zeros)
hourly_distribution — list of 24 floats, each = fraction of transactions
in that hour. Derive from the Date column (parse to datetime, extract hour).
daily_distribution — list of 7 floats (Mon=0 to Sun=6),
fraction of transactions on that day of week
median_balance_ratio — median of (Withdrawal / Balance) per transaction
velocity_median_per_hour, velocity_p99_per_hour — transactions per hour
grouped by date+hour, then take median and 99th percentile
scam_note_keywords — hardcode these for now, UPI 2023 may not have a notes column:
["kyc update", "verify account", "account block", "rbi verify", "prize",
"lottery", "government refund", "income tax refund", "otp share"]
Output:
Write `data/baselines/bank\_baselines.json`
Write `data/baselines/upi\_category\_baselines.json`
Also seed these into PostgreSQL bank_baselines and upi_category_baselines tables
(Person B will have created these tables — coordinate on timing)
---
`backend/training/train.py`
Trains the two ML models.
Input files needed:
`data/raw/baf\_base.csv` — Bank Account Fraud NeurIPS 2022 (1M rows, 30 features)
`data/raw/creditcard.csv` — ULB Credit Card Fraud (for evaluation only)
`data/baselines/bank\_baselines.json` — must exist first (run build_baselines.py first)
`data/baselines/upi\_category\_baselines.json` — must exist first
Feature engineering — build these 47 features from the BAF dataset
(Person B will use the exact same feature order in the live scorer):
NEFT bank-level (6):
bank_outward_vol_zscore
bank_outward_val_zscore
bank_inward_outward_ratio
bank_seasonal_adjusted_vol
bank_type_risk_tier (Cooperative=3, RRB=2, Private=1, PSU=0, Foreign=1)
is_demonetisation_window (1 if date between 2016-11-08 and 2017-01-31)
UPI category-level (10):
7. category_amount_percentile
8. balance_withdrawal_ratio (amount / balance, capped at 1.0)
9. category_hour_risk
10. category_day_risk
11. velocity_vs_category_baseline
12. deposit_velocity_anomaly
13. balance_trajectory_7d
14. note_scam_keyword_score (0–30)
15. month_end_utility_flag
16. is_duplicate_ref
Amount (5):
17. log_amount (log1p of amount in rupees)
18. amount_vs_account_30d_avg
19. amount_vs_account_90d_avg
20. is_round_number (1 if amount % 1000 == 0 and amount >= 10000)
21. amount_account_percentile
Velocity (7):
22. tx_count_1h
23. tx_count_6h
24. tx_count_24h
25. tx_count_7d
26. amount_sum_1h (log1p)
27. unique_recipients_24h
28. velocity_acceleration (tx_count_1h * 24 / max(tx_count_24h, 1))
Time (9):
29. hour_sin
30. hour_cos
31. day_of_week_sin
32. day_of_week_cos
33. is_weekend
34. is_public_holiday_india
35. month_sin
36. month_cos
37. is_fy_end_month (1 if month in Jan, Feb, Mar)
Account (4):
38. account_age_days
39. avg_monthly_balance_log (log1p)
40. is_new_account_flag (1 if account_age_days < 90)
41. inactive_reactivated_flag
Recipient (5):
42. recipient_is_known
43. recipient_bank_risk_tier
44. is_first_tx_to_recipient
45. ifsc_risk_score
46. recipient_account_age_days_log
Cybersecurity (6):
47. device_age_days_log
48. is_known_device
49. vpn_or_tor_detected
50. ip_country_risk
51. geo_velocity_kmh_log
52. session_age_minutes_log
Graph (4):
53. recipient_centrality
54. recipient_mule_score
55. loop_detected
56. community_risk_score
Note: BAF dataset does not have all 47 columns. For missing columns use 0 or
sensible defaults. The feature vector must always be exactly 47 elements in
exactly this order — Person B relies on this.
Training steps:
Load baf_base.csv
Engineer features using the list above (use 0 for missing BAF columns)
Apply SMOTE to balance classes (fraud is ~1% of data)
Split 80/20 train/test
Train Isolation Forest: contamination=0.01, n_estimators=200, random_state=42
— train on fraud=0 rows only
Train XGBoost: n_estimators=500, max_depth=7, learning_rate=0.05,
scale_pos_weight=99, eval_metric='aucpr', early_stopping_rounds=50
Fit StandardScaler on training features
Save with joblib:
backend/models/isolation_forest.pkl
backend/models/xgboost_fraud.pkl
backend/models/scaler.pkl
backend/models/feature_names.json  (list of 47 feature names in order)
Tell Person B when the .pkl files are ready.
---
`backend/training/evaluate.py`
Loads creditcard.csv, runs both trained models, prints:
Accuracy, Precision, Recall, F1, AUC-ROC
False positive rate
Flagging rate (% of transactions scoring above threshold)
Target: accuracy ≥ 99.2%, F1 ≥ 0.974, FPR ≤ 0.8%
If targets are not met, go back to train.py and adjust hyperparameters.
---
`backend/scripts/build\_baselines.py`
Just this:
```python
from training.build\_baselines import run
if \_\_name\_\_ == "\_\_main\_\_":
    run()
```
---
Person A — order of work
Day 1:   Write core/models.py. Share with Person B and Person C.
Day 2-3: Write training/build_baselines.py. Run it. Verify JSONs appear in data/baselines/.
Day 4-7: Write training/train.py. Run it. Verify .pkl files appear in backend/models/.
Day 8:   Write training/evaluate.py. Check accuracy targets are met.
Day 9+:  Fix anything that is below target. Help Person B integrate the models.
---
PERSON B — Backend API + Scoring Engine
Background needed: Python, FastAPI or any web framework, basic SQL.
No ML knowledge needed. No frontend knowledge needed.
Every file you own
```
backend/
├── config.py
├── api/
│   ├── \_\_init\_\_.py
│   ├── main.py
│   ├── deps.py
│   └── routes/
│       ├── \_\_init\_\_.py
│       ├── transactions.py
│       ├── alerts.py
│       ├── compliance.py
│       ├── baselines.py
│       ├── model.py
│       ├── health.py
│       └── auth.py
├── core/
│   ├── \_\_init\_\_.py
│   ├── scorer.py
│   ├── rules.py
│   ├── features.py
│   └── graph.py
│   (NOT models.py — that is Person A's)
├── compliance/
│   ├── \_\_init\_\_.py
│   ├── engine.py
│   ├── reports.py
│   └── fiu\_client.py
├── db/
│   ├── \_\_init\_\_.py
│   ├── postgres.py
│   ├── redis\_client.py
│   ├── neo4j\_client.py
│   ├── queries.py
│   └── migrations/
├── streaming/
│   ├── \_\_init\_\_.py
│   ├── consumer.py
│   └── producer.py
├── scripts/
│   └── seed\_demo\_data.py
└── tests/
    ├── \_\_init\_\_.py
    ├── unit/
    │   ├── \_\_init\_\_.py
    │   ├── test\_scorer.py
    │   ├── test\_rules.py
    │   └── test\_features.py
    └── integration/
        ├── \_\_init\_\_.py
        └── test\_api.py
```
You do NOT own `backend/core/models.py` — that is Person A's.
You import from it, never modify it.
---
What each file does
`backend/config.py`
Pydantic-settings class. Reads all values from .env.
One global `settings` instance imported everywhere.
Fields:
APP_ENV, APP_SECRET_KEY, LOG_LEVEL
DATABASE_URL, DATABASE_POOL_SIZE
REDIS_URL, REDIS_VELOCITY_DB
KAFKA_BROKERS, KAFKA_TOPIC_RAW, KAFKA_TOPIC_ENRICHED, KAFKA_TOPIC_ALERTS, KAFKA_CONSUMER_GROUP
NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
MODEL_VERSION, MODEL_DIR, ISOLATION_FOREST_PATH, XGBOOST_PATH, SCALER_PATH
RISK_THRESHOLD_MEDIUM=25, RISK_THRESHOLD_HIGH=50, RISK_THRESHOLD_CRITICAL=75
CTR_CASH_THRESHOLD_INR=1000000, STR_SCORE_THRESHOLD=75, CCR_INTERNATIONAL_THRESHOLD_INR=500000
FIU_IND_API_URL, FIU_IND_API_KEY
FATF_BLACKLIST_COUNTRIES (comma-separated string → parse to list)
CORS_ORIGINS (comma-separated string → parse to list)
---
`backend/db/postgres.py`
Async SQLAlchemy engine. init_db() creates all tables.
Tables to define (SQLAlchemy models):
transactions: tx_id (PK), bank_id, account_id, recipient_id, amount_paise,
tx_type, upi_category, tx_timestamp, hour_of_day, ip_country, device_fingerprint,
note, is_international, created_at
risk_scores: score_id (PK), tx_id (FK), final_score, risk_level, rule_score,
iso_score, xgb_probability, graph_bonus, factor_breakdown (JSON), reasons (JSON),
model_version, scored_at
alerts: alert_id (PK), tx_id (FK), score_id (FK), severity, status, assigned_to,
resolution, analyst_notes, resolved_at, created_at
audit_log: log_id (PK), entity_type, entity_id, actor_type, actor_id, action,
metadata (JSON), created_at. NO update or delete permissions on this table.
bank_baselines: bank_id (PK), bank_name, bank_type, outward_vol_mean,
outward_vol_std, outward_val_mean, outward_val_std, seasonal_multipliers (JSON),
inward_outward_ratio_p95, last_updated
upi_category_baselines: category (PK), amount_p25, amount_p50, amount_p75,
amount_p95, amount_p99, hourly_distribution (JSON), daily_distribution (JSON),
median_balance_ratio, velocity_median_per_hour, velocity_p99_per_hour,
scam_note_keywords (JSON)
compliance_reports: report_id (PK), report_type, status, tx_id, alert_id,
trigger_reason, draft_data (JSON), sla_deadline, submitted_at, fiu_acknowledgement_id,
created_at
users: user_id (PK), email, hashed_password, role (analyst/supervisor/compliance/admin),
bank_id, is_active, created_at
---
`backend/db/redis\_client.py`
Redis connection pool.
DB0: app cache and pub/sub for WebSocket
DB1: velocity counters
DB2: Celery broker
DB3: Celery results
Helper functions:
incr_velocity(account_id, bank_id, amount_paise) — increments all 4 time window counters
get_velocity(account_id, bank_id) → dict with tx_count_1h, 6h, 24h, 7d, amount_sum_1h
publish_alert(bank_id, payload) — Redis PUBLISH to alerts:{bank_id} channel
---
`backend/db/neo4j\_client.py`
Async Neo4j driver.
Function: get_graph_score(recipient_id: str) → dict
Returns:
recipient_centrality: float (0–1)
recipient_mule_score: float (0–1)
loop_detected: bool
community_risk_score: float (0–1)
graph_bonus: int (0–30, computed from the above)
If Neo4j is empty (first run), return all zeros.
---
`backend/db/queries.py`
All database functions. No SQL anywhere outside this file.
Functions to write:
save_transaction(tx: TransactionInput) → None
save_score(tx_id, result: RiskResult) → None
create_alert(tx_id, result: RiskResult) → alert_id
get_alert(alert_id) → AlertDetail
list_alerts(bank_id, filters) → list[AlertSummary]
resolve_alert(alert_id, resolution, notes, analyst_id) → None
get_account_enrichment(account_id, bank_id, upi_category) → dict
(queries bank_baselines + upi_category_baselines + account history)
get_bank_baseline(bank_id) → BankBaseline
list_bank_baselines(bank_id) → list[BankBaseline]
get_upi_baseline(category) → UPICategoryBaseline
list_upi_baselines() → list[UPICategoryBaseline]
create_compliance_draft(report_type, tx_id, alert_id, trigger_reason, draft_data, sla_deadline)
list_compliance_drafts(bank_id, status) → list
approve_compliance_report(report_id, analyst_id) → None
write_audit_log(entity_type, entity_id, actor_type, actor_id, action, metadata) → None
---
`backend/core/features.py`
Builds the 47-feature vector at inference time (not training time — that is Person A).
The feature list and order must exactly match what Person A defined in train.py.
Copy the 47 feature names from Person A's backend/models/feature_names.json.
Class: FeatureEngineer
Method: build_vector(tx: TransactionInput, enriched: dict) → list[float]
The enriched dict comes from queries.get_account_enrichment() and
redis_client.get_velocity() and neo4j_client.get_graph_score().
This file is called in the hot scoring path on every transaction.
It must be fast — no database calls inside, all data comes in via the enriched dict.
---
`backend/core/rules.py`
12 PMLA / RBI rules. Each returns a score contribution (int) and a reason string.
Rule list:
CTR cash threshold — cash ≥ ₹10L → +85
Near-CTR smurfing — cash ₹9.5L–₹10L with ≥3 similar tx today → +75
Off-hours high value — hour 0–4 and amount > ₹1L → +40
New account large transfer — account_age_days < 90 and amount > ₹5L → +60
FATF blacklisted jurisdiction — ip_country in FATF list → +90
International CCR trigger — international transfer ≥ ₹5L → +35
UPI scam keyword — note field contains known scam pattern → +30
Balance drain — amount > 90% of balance → +50
High velocity — tx_count_1h ≥ 10 → +45
Elevated velocity — tx_count_1h ≥ 5 → +20
Dormant reactivation — inactive_reactivated_flag=True and amount > ₹50K → +35
NEFT bank volume anomaly — bank_outward_vol_zscore > 3.0
(suppress during demonetisation window 2016-11-08 to 2017-01-31) → +25
Class: RuleEngine
Method: score(tx: TransactionInput, enriched: dict) → tuple[float, list[FactorContribution], list[str]]
Cap total at 100.
---
`backend/core/scorer.py`
EnsembleScorer class. Loads .pkl files on startup. Calls all 4 layers.
Weights: rule=0.35, isolation_forest=0.25, xgboost=0.40, graph=additive bonus
Method: score(tx: TransactionInput, enriched: dict) → RiskResult
Steps:
Call RuleEngine.score() → rule_score, rule_factors, rule_reasons
Call _iso_score() — Isolation Forest inference on features.build_vector()
Call _xgb_score() — XGBoost inference, scale with scaler first
Get graph_bonus from enriched dict
Combine: (rule × 0.35) + (iso × 0.25) + (xgb_prob × 100 × 0.40) + graph_bonus
Cap at 100, round to int
Return RiskResult
If models not loaded (Person A hasn't trained yet), return a stub result with score=0
and a warning log. The API should start even without .pkl files.
---
`backend/core/graph.py`
Wraps neo4j_client.get_graph_score() for use by the scorer.
Computes graph_bonus from raw Neo4j output:
centrality > 0.7 → +20
mule_score > 0.5 → +15
loop_detected → +10
community_risk_score > 0.6 → +5
Cap at 30.
---
`backend/api/main.py`
FastAPI app. Lifespan:
init_db() — create tables
init_redis() — test connection
Load EnsembleScorer into app.state.scorer
Start Kafka consumer as background asyncio task
On shutdown: cancel Kafka consumer task
Register routers with prefixes:
/auth, /score, /alerts, /compliance, /baselines, /model, /health
Add CORSMiddleware with settings.CORS_ORIGINS.
---
`backend/api/deps.py`
FastAPI Depends functions:
get_db() — yields async database session
get_redis() — returns Redis client
get_current_user(token: str = Depends(oauth2_scheme)) → User
require_analyst(user = Depends(get_current_user)) — raises 403 if role not in (analyst, supervisor, compliance, admin)
require_supervisor(user = Depends(get_current_user)) — raises 403 if role not in (supervisor, compliance, admin)
require_compliance(user = Depends(get_current_user)) — raises 403 if role not in (compliance, admin)
---
`backend/api/routes/transactions.py`
POST /score
Accept TransactionInput
Call get_account_enrichment(), get_velocity(), get_graph_score()
Call app.state.scorer.score()
Call save_transaction(), save_score()
If score ≥ 25: call create_alert() and publish_alert() via Redis
If score ≥ 75: call compliance engine evaluate()
Return RiskResult
POST /score/batch
Accept list of TransactionInput, max 1000
Loop and score each one
Return list of RiskResult
WebSocket /transactions/stream
Subscribe to Redis channel alerts:{bank_id}
Push every message to the WebSocket client
Handle disconnect cleanly
---
`backend/api/routes/alerts.py`
GET /alerts
Query params: severity, status, date_from, date_to, assigned_to, page, page_size
Return paginated list of AlertSummary
GET /alerts/{alert_id}
Return full AlertDetail with audit trail
POST /alerts/{alert_id}/resolve
Body: resolution (enum), notes (str optional)
Update alert status and resolution
Write to audit_log
Return updated alert
POST /alerts/{alert_id}/escalate
Change status to escalated
Trigger compliance engine to create STR draft
Write to audit_log
---
`backend/api/routes/compliance.py`
GET /compliance/ctr — list drafts with status=draft, type=CTR
GET /compliance/str — list drafts with status=draft, type=STR
GET /compliance/ccr — list drafts with status=draft, type=CCR
POST /compliance/{report_id}/approve
Require supervisor or compliance role
Call fiu_client.submit(report)
Update status to submitted
Write to audit_log
GET /compliance/history
All filed reports with submission status and FIU acknowledgement ID
---
`backend/api/routes/baselines.py`
GET /baselines/banks — list all bank baselines
GET /baselines/banks/{bank_id} — single bank baseline
GET /baselines/upi — list all UPI category baselines
GET /baselines/upi/{category} — single category baseline
---
`backend/api/routes/model.py`
GET /model/stats
Return: accuracy, precision, recall, f1, auc_roc, fpr, flagging_rate, model_version
Read from a stats JSON file written by training/evaluate.py
GET /model/features
Return XGBoost feature importances from the trained model
---
`backend/api/routes/health.py`
GET /health
Check Postgres: try a SELECT 1
Check Redis: try PING
Check Neo4j: try a simple Cypher query
Check Kafka: check consumer lag
Check models: are .pkl files loaded in app.state.scorer
Return status for each
---
`backend/api/routes/auth.py`
POST /auth/login — email + password → JWT access token + refresh token
POST /auth/refresh — refresh token → new access token
POST /auth/logout — invalidate session (add token to Redis blocklist)
---
`backend/compliance/engine.py`
ComplianceEngine class.
Method: evaluate(tx: TransactionInput, result: RiskResult, alert_id: UUID) → None
Checks three triggers:
If tx.tx_type in (CASH_DEPOSIT, CASH_WITHDRAWAL) and amount ≥ ₹10L
→ create CTR draft with sla_deadline = now + 15 days
If result.final_score ≥ 75
→ create STR draft with sla_deadline = now + 7 days
If tx.is_international and amount ≥ ₹5L
→ create CCR draft with sla_deadline = now + 7 days
---
`backend/compliance/reports.py`
Three functions:
build_ctr(tx, result) → dict with all required FIU-IND CTR fields
build_str(tx, result) → dict with all required FIU-IND STR fields
build_ccr(tx, result) → dict with all required FIU-IND CCR fields
Use mock / placeholder values for FIU-IND specific fields in dev.
---
`backend/compliance/fiu\_client.py`
HTTP client for FIU-IND.
submit(report_data: dict) → str (acknowledgement_id)
check_status(report_id: str) → str
In development, use a mock that returns a fake acknowledgement ID.
The real FIU-IND API URL goes into .env when available.
---
`backend/streaming/consumer.py`
Kafka consumer loop. Runs as an asyncio background task.
On each message from tx.raw:
Parse TransactionInput from JSON
Fetch enrichment (account data, baselines, velocity, graph)
Call scorer.score()
Save transaction, risk score, create alert if needed
Publish enriched result to tx.alerts topic
Handle consumer errors without crashing — log and continue.
---
`backend/streaming/producer.py`
Kafka producer.
publish(topic: str, key: str, value: dict) → None
Used by consumer.py and alert creation to publish to tx.enriched and tx.alerts.
---
`backend/scripts/seed\_demo\_data.py`
Insert 20 demo transactions covering all 4 risk levels (5 each).
Used to test the dashboard without a live Kafka feed.
Call POST /score for each one so the full pipeline runs.
---
`backend/tests/unit/test\_rules.py`
One test per rule (12 tests).
Create a minimal TransactionInput and enriched dict that triggers each rule.
Assert the contribution is the expected value.
`backend/tests/unit/test\_scorer.py`
Test that final_score is always 0–100.
Test that level assignment matches score ranges.
Test that scorer works when .pkl files are missing (stub mode).
`backend/tests/unit/test\_features.py`
Test that build_vector() always returns a list of exactly 47 floats.
Test that all values are finite (no NaN, no inf).
`backend/tests/integration/test\_api.py`
POST /score with a valid TransactionInput → 200, score is 0–100.
GET /alerts → 200, returns list.
POST /auth/login with wrong password → 401.
GET /health → 200.
---
Person B — order of work
Day 1:   config.py. Confirm .env.example covers all fields.
Day 2-3: db/postgres.py — all tables. db/redis_client.py. db/neo4j_client.py.
Run docker compose up or start services manually. Verify tables are created.
Day 3-4: db/queries.py — all read/write functions.
Day 4-5: core/rules.py — 12 rules (can write before Person A finishes — just import models.py).
Day 5:   api/main.py, api/deps.py, api/routes/health.py — get the API starting.
Day 6-7: core/scorer.py + core/features.py — wire up once Person A delivers .pkl files.
Day 7-8: All remaining api/routes/ files.
Day 8-9: streaming/consumer.py + producer.py.
Day 9-10: compliance/ engine, reports, fiu_client.
Day 10+: Tests. Seed data. Help Person C and D with API questions.
Coordinate with Person A:
Day 1: Agree on core/models.py types together before Person A writes them.
When Person A finishes build_baselines.py: run it and verify your DB tables populate correctly.
When Person A delivers .pkl files: plug into scorer.py and run evaluate.py.
---
PERSON C — Frontend Foundation + Core Screens
Background needed: HTML/CSS/JavaScript basics. No backend knowledge needed.
You do not need to understand the ML or the scoring. You just need to display data.
Your starting point
Ask Person B for this before you start week 2:
A sample JSON response from POST /score (so you know what RiskResult looks like)
A sample JSON response from GET /alerts (so you know what AlertSummary looks like)
In week 1, use hardcoded mock data that matches those shapes.
---
Every file you own
```
frontend/
├── types/
│   ├── transaction.ts
│   ├── alert.ts
│   ├── compliance.ts
│   └── index.ts
│
├── lib/
│   ├── api.ts
│   ├── auth.ts
│   └── utils.ts
│
├── hooks/
│   ├── useWebSocket.ts
│   ├── useAlerts.ts
│   └── useAuth.ts
│
├── components/
│   └── charts/
│       ├── RiskGauge.tsx
│       ├── RiskDistribution.tsx
│       └── CategoryDonut.tsx
│
├── components/ui/index.ts
│
├── app/
│   ├── layout.tsx
│   ├── page.tsx
│   ├── dashboard/page.tsx
│   ├── alerts/page.tsx
│   └── alerts/\[id]/page.tsx
│
├── package.json
├── tsconfig.json
├── tailwind.config.ts
├── next.config.ts
└── .env.local.example
```
Do not touch `components/alerts/` — that is Person D's folder.
Do not touch any page under `app/` except the five listed above.
---
What each file does
`frontend/types/transaction.ts`
Mirror of Person A's core/models.py Pydantic types in TypeScript.
Ask Person A when models.py is stable before writing these.
```typescript
export type TxType = 'IMPS' | 'NEFT' | 'RTGS' | 'UPI' |
  'CASH\_DEPOSIT' | 'CASH\_WITHDRAWAL' | 'INTERNATIONAL\_WIRE'

export type UPICategory = 'groceries' | 'utilities' | 'transportation' |
  'entertainment' | 'healthcare' | 'education' | 'transfer' | 'others'

export type RiskLevel = 'low' | 'medium' | 'high' | 'critical'

export interface FactorContribution {
  name: string
  contribution: number
  value: string
  layer: string
}

export interface RiskResult {
  tx\_id: string
  final\_score: number
  risk\_level: RiskLevel
  rule\_score: number
  iso\_score: number
  xgb\_probability: number
  graph\_bonus: number
  factors: FactorContribution\[]
  reasons: string\[]
  model\_version: string
  scored\_at: string
}
```
`frontend/types/alert.ts`
```typescript
export type AlertStatus = 'open' | 'assigned' | 'resolved' | 'escalated'
export type AlertResolution = 'confirmed\_fraud' | 'false\_positive' |
  'under\_investigation' | 'escalated\_str'

export interface AlertSummary {
  alert\_id: string
  tx\_id: string
  severity: RiskLevel
  status: AlertStatus
  final\_score: number
  amount\_rupees: number
  tx\_type: TxType
  bank\_id: string
  created\_at: string
  assigned\_to: string | null
}

export interface AlertDetail extends AlertSummary {
  risk\_result: RiskResult
  audit\_trail: AuditEntry\[]
}
```
`frontend/types/compliance.ts`
```typescript
export type ComplianceReportType = 'CTR' | 'STR' | 'CCR'
export type ComplianceReportStatus = 'draft' | 'pending\_approval' |
  'submitted' | 'acknowledged' | 'rejected'

export interface ComplianceDraft {
  report\_id: string
  report\_type: ComplianceReportType
  status: ComplianceReportStatus
  tx\_id: string
  trigger\_reason: string
  sla\_deadline: string
  created\_at: string
}
```
`frontend/types/index.ts`
Just re-exports:
```typescript
export \* from './transaction'
export \* from './alert'
export \* from './compliance'
```
---
`frontend/lib/utils.ts`
Helper functions used across all pages:
```typescript
// Format a number as Indian rupees: 1500000 → "₹15,00,000"
export function formatRupees(amount: number): string

// Return Tailwind colour class for a risk level
export function getRiskColor(level: RiskLevel): string
// low → 'text-green-600', medium → 'text-blue-600',
// high → 'text-amber-600', critical → 'text-red-600'

// Return background colour class for a risk level badge
export function getRiskBg(level: RiskLevel): string

// Tailwind class merging (copy from shadcn docs)
export function cn(...classes: string\[]): string
```
---
`frontend/lib/api.ts`
Typed wrappers for every backend endpoint Person C uses.
Use mock data until Person B says an endpoint is ready.
```typescript
const API = process.env.NEXT\_PUBLIC\_API\_URL ?? 'http://localhost:8000'

export async function scoreTransaction(tx: Partial<TransactionInput>): Promise<RiskResult>
export async function getAlerts(filters?: AlertFilters): Promise<AlertSummary\[]>
export async function getAlert(id: string): Promise<AlertDetail>
export async function resolveAlert(id: string, resolution: AlertResolution, notes?: string): Promise<void>
export async function getBankBaselines(): Promise<BankBaseline\[]>
export async function getUPIBaselines(): Promise<UPICategoryBaseline\[]>
export async function getModelStats(): Promise<ModelStats>
```
How to use mock data while waiting for the backend:
```typescript
// At the top of api.ts
const USE\_MOCK = process.env.NEXT\_PUBLIC\_USE\_MOCK === 'true'

export async function getAlerts(): Promise<AlertSummary\[]> {
  if (USE\_MOCK) return MOCK\_ALERTS  // define MOCK\_ALERTS as a const in this file
  const res = await fetch(`${API}/alerts`, { headers: authHeaders() })
  return res.json()
}
```
Set `NEXT\_PUBLIC\_USE\_MOCK=true` in .env.local. Switch to false when backend is ready.
---
`frontend/lib/auth.ts`
```typescript
export function getToken(): string | null       // reads from localStorage
export function setToken(token: string): void
export function clearToken(): void
export function authHeaders(): Record<string, string>
// returns { Authorization: `Bearer ${getToken()}` }
export async function login(email: string, password: string): Promise<void>
export async function logout(): Promise<void>
```
---
`frontend/hooks/useWebSocket.ts`
```typescript
export function useWebSocket(url: string) {
  // Connect to ws://localhost:8000/transactions/stream
  // Store lastMessage in state
  // Auto-reconnect after 3 seconds on disconnect
  // Return { lastMessage, isConnected }
}
```
---
`frontend/hooks/useAlerts.ts`
```typescript
import { useQuery } from '@tanstack/react-query'
import { getAlerts } from '@/lib/api'

export function useAlerts(filters?: AlertFilters) {
  return useQuery({
    queryKey: \['alerts', filters],
    queryFn: () => getAlerts(filters),
    refetchInterval: 10000,  // refresh every 10 seconds
  })
}
```
---
`frontend/hooks/useAuth.ts`
```typescript
export function useAuth() {
  // Return: user (or null), isLoading, login(), logout()
}
```
---
`frontend/components/ui/index.ts`
Install shadcn/ui and re-export the components you use:
```
npx shadcn-ui@latest init
npx shadcn-ui@latest add button badge card table input select
```
Then:
```typescript
export { Button } from '@/components/ui/button'
export { Badge } from '@/components/ui/badge'
export { Card } from '@/components/ui/card'
// etc.
```
---
`frontend/components/charts/RiskGauge.tsx`
Radial bar chart (use Recharts RadialBarChart).
Props: `score: number` (0–100), `level: RiskLevel`
Shows the number in the centre, arc coloured by level.
Used on dashboard and alert detail page.
---
`frontend/components/charts/RiskDistribution.tsx`
Bar chart (Recharts BarChart).
Props: `data: Array<{ bucket: string, count: number }>`
Buckets: '0-24', '25-49', '50-74', '75-100'
Each bar coloured by risk level: green, blue, amber, red.
Used on dashboard.
---
`frontend/components/charts/CategoryDonut.tsx`
Doughnut chart (Recharts PieChart).
Props: `data: Array<{ name: string, value: number }>`
Shows anomaly breakdown by type (velocity, off-hours, large amount, etc.)
Used on dashboard.
---
`frontend/app/layout.tsx`
Root layout. Wraps everything.
`<QueryClientProvider>` from TanStack Query
Sidebar navigation with links to: Dashboard, Alerts, Compliance, Transactions,
Analyze, Model Stats, Settings, Bank Baselines, UPI Baselines
Header with current user name and role badge
Auth check — redirect to /login if no token
---
`frontend/app/page.tsx`
```typescript
import { redirect } from 'next/navigation'
export default function Home() {
  redirect('/dashboard')
}
```
---
`frontend/app/dashboard/page.tsx`
Four metric cards at the top:
Total transactions (last 24h)
Flagged alerts (count of score ≥ 25)
Under review (count of status = assigned)
Model accuracy (from GET /model/stats)
Live transaction table below the cards:
Use useWebSocket to receive new transactions
Show last 10-15 rows: tx_id, amount, type, score bar, level badge, time
New rows appear at the top
Two charts side by side:
RiskDistribution (score bucket breakdown)
CategoryDonut (anomaly type breakdown)
---
`frontend/app/alerts/page.tsx`
Import AlertQueue from Person D's components/alerts/AlertQueue.tsx.
Pass it the data from useAlerts(filters).
Filter bar above the table:
Severity: All / Low / Medium / High / Critical (buttons or select)
Status: All / Open / Assigned / Resolved (select)
Date range: two date inputs
Pagination at the bottom.
---
`frontend/app/alerts/\[id]/page.tsx`
Full alert detail. Call getAlert(id) on load.
Layout top to bottom:
Back button → /alerts
RiskGauge (score) + severity badge + tx summary (amount, type, time, bank)
Factor breakdown table: name, layer, value, contribution bar
Reasons list (plain English reasons from the scorer)
NEFT bank context panel — call GET /baselines/banks/{bank_id},
show the bank's normal range vs current transaction
UPI category panel — call GET /baselines/upi/{category},
show where this transaction sits on the percentile distribution
Analyst action section (import AlertDetail from Person D):
Resolve / Escalate / Assign to me buttons
---
Person C — order of work
Day 1:   Set up Next.js. Confirm npm run dev works. Ask Person A for types.
Day 2:   types/, lib/utils.ts, lib/auth.ts — all with mock data
Day 3:   lib/api.ts with mocks. hooks/ — all three.
Day 4:   components/charts/ — all three Recharts components with hardcoded data
Day 5:   components/ui/index.ts — install shadcn
Day 5-6: app/layout.tsx — sidebar, nav, auth check
Day 7-8: app/dashboard/page.tsx — wire charts and WebSocket
Day 9-10: app/alerts/page.tsx and app/alerts/[id]/page.tsx
Day 10+: Swap mock data for live API as Person B finishes endpoints
---
PERSON D — Frontend Secondary Screens + Alert Components
Background needed: HTML/CSS/JavaScript basics. No backend knowledge needed.
You do not need to understand the ML or the scoring. You just need to display data.
Your starting point
Ask Person B for sample JSON from:
GET /compliance/str (so you know what ComplianceDraft looks like)
GET /baselines/banks and GET /baselines/upi
Import types from Person C's frontend/types/index.ts.
Import utility functions from Person C's frontend/lib/utils.ts.
Do not rewrite these — just import.
---
Every file you own
```
frontend/
├── components/
│   └── alerts/
│       ├── AlertCard.tsx
│       ├── AlertQueue.tsx
│       └── AlertDetail.tsx
│
└── app/
    ├── compliance/page.tsx
    ├── transactions/page.tsx
    ├── analyze/page.tsx
    ├── baselines/
    │   ├── banks/page.tsx
    │   └── upi/page.tsx
    ├── model/page.tsx
    └── settings/page.tsx
```
Do not touch `components/charts/` — that is Person C's folder.
Do not touch `app/dashboard/`, `app/alerts/`, or any of Person C's files.
You may import RiskGauge from Person C's components/charts/RiskGauge.tsx.
---
What each file does
`frontend/components/alerts/AlertCard.tsx`
A single alert row. Used inside AlertQueue.
Props:
```typescript
interface AlertCardProps {
  alert: AlertSummary
  onClick: () => void
}
```
Display:
Left: severity colour dot + tx_id (monospace, truncated)
Middle: amount (formatted with formatRupees), tx_type badge
Right: risk score bar (small, coloured) + score number + time ago
Full row is clickable (calls onClick)
Hover state: slightly darker background
---
`frontend/components/alerts/AlertQueue.tsx`
Renders a list of AlertCard components.
Props:
```typescript
interface AlertQueueProps {
  alerts: AlertSummary\[]
  isLoading: boolean
  onAlertClick: (id: string) => void
}
```
If isLoading: show skeleton loading state (3–5 placeholder rows)
If alerts is empty: show "No alerts matching your filters"
Otherwise: render one AlertCard per alert
No pagination logic here — pagination is handled by the page that uses this component.
---
`frontend/components/alerts/AlertDetail.tsx`
The analyst action section at the bottom of the alert detail page.
Props:
```typescript
interface AlertDetailProps {
  alertId: string
  currentStatus: AlertStatus
  onResolved: () => void  // callback to refresh the page
}
```
Three buttons:
Resolve → dropdown: Confirmed fraud / False positive / Under investigation
Escalate to STR → calls POST /alerts/{id}/escalate
Assign to me → calls POST /alerts/{id}/assign
Text area for analyst notes.
Submit button saves the resolution.
After successful action, calls onResolved() so the parent page can refresh.
---
`frontend/app/compliance/page.tsx`
Three tabs: CTR | STR | CCR
Each tab shows a list of pending drafts from GET /compliance/ctr (or /str, /ccr).
Each draft card shows:
Report type badge
Transaction ID and amount
Trigger reason (e.g. "Risk score 87/100")
SLA deadline with countdown: "6 days 4 hours remaining" (amber if < 48h, red if < 24h)
Approve button → calls POST /compliance/{report_id}/approve → refreshes list
Also a History tab linking to GET /compliance/history — table of all filed reports
with status, submission date, and FIU-IND acknowledgement ID.
---
`frontend/app/transactions/page.tsx`
Table of all scored transactions from GET /transactions (Person B's endpoint).
Columns: tx_id, bank, amount, type, score, level badge, flagged (yes/no), time
Search bar: filter by tx_id or account_id
Filter: risk level (all/low/medium/high/critical), flagged only toggle
Sort: by score (default desc), by time, by amount
CSV export button: downloads current filtered results as CSV.
Pagination: 25 rows per page.
---
`frontend/app/analyze/page.tsx`
Manual transaction scoring form.
The analyst fills in a transaction and sees it scored immediately.
Form fields (all from TransactionInput):
Amount (₹) — number input
Transaction type — select (IMPS/NEFT/RTGS/UPI/CASH_DEPOSIT/CASH_WITHDRAWAL/INTERNATIONAL_WIRE)
UPI Category — select (only shown when type = UPI)
Hour of day (0–23) — slider or number input
IP country — text input (2-letter ISO code)
Note — text input
Account balance (₹) — number input
Is international — checkbox
Submit button → POST /score → show result below the form:
RiskGauge (import from Person C)
Factor breakdown table
Reasons list
Two preset buttons: "Load smurfing scenario" and "Load normal transaction" that fill
the form with preset values for quick testing.
---
`frontend/app/baselines/banks/page.tsx`
Bank baseline explorer.
Data from GET /baselines/banks.
Search / filter by bank name or bank type.
Table columns: bank name, type, normal monthly volume range (mean ± std),
seasonal peak month, last updated.
Clicking a row expands to show:
Seasonal multiplier chart (12-month bar chart — use Recharts, not Person C's charts)
Inward/outward ratio P95
---
`frontend/app/baselines/upi/page.tsx`
UPI category baseline explorer.
Data from GET /baselines/upi.
One card per category (groceries, utilities, transportation, etc.)
Each card shows:
Category name
Amount percentile table: P25, P50, P75, P95, P99 in ₹
Median balance ratio
Velocity: median and P99 transactions per hour
Clicking the card expands a small bar chart of the hourly distribution
(24 bars, one per hour — shows when this category is normally active)
---
`frontend/app/model/page.tsx`
Model performance screen.
Data from GET /model/stats and GET /model/features.
Top row: 6 metric cards
Accuracy (e.g. 99.2%)
Precision (98.7%)
Recall (97.1%)
F1 Score (0.974)
False positive rate (0.8%)
Flagging rate (0.9%)
Below: Feature importance bar chart
Horizontal bar chart (build with Recharts BarChart directly, not Person C's component)
Top 10 features by importance score
X axis: importance score 0–1
Below: Model info table
Model version, training date, training dataset, number of features
---
`frontend/app/settings/page.tsx`
Settings form. Calls GET /settings on load to populate, POST /settings on save.
Sections:
Alert thresholds — sliders for medium (default 25), high (50), critical (75)
Notification preferences — toggles for email/push on critical, high, daily summary
Account — current user name, role badge, change password link
Save button at the bottom. Show success toast on save.
---
Person D — order of work
Day 1:   Set up environment. Import types from Person C (ask when types/ is stable).
Day 2-3: components/alerts/AlertCard.tsx — build with mock data
Day 3-4: components/alerts/AlertQueue.tsx — wraps AlertCard
Day 4-5: components/alerts/AlertDetail.tsx — action buttons
Day 5-6: app/compliance/page.tsx — most important secondary screen
Day 6-7: app/analyze/page.tsx — second most used screen
Day 7-8: app/transactions/page.tsx
Day 8-9: app/baselines/banks/page.tsx + app/baselines/upi/page.tsx
Day 9-10: app/model/page.tsx + app/settings/page.tsx
Day 10+: Swap mocks for live API as Person B finishes endpoints
---
Coordination summary
What each person needs from the others
Needs	From	What exactly	When
Person B	Person A	core/models.py stable	Day 1
Person B	Person A	models/*.pkl files	After train.py runs
Person C	Person A	core/models.py to mirror in TypeScript	Day 1-2
Person C	Person B	Sample JSON from POST /score	Before week 2
Person C	Person B	Sample JSON from GET /alerts	Before week 2
Person D	Person C	types/index.ts and lib/utils.ts	Before Day 1
Person D	Person B	Sample JSON from GET /compliance/str	Before day 5
Files that require both people to agree before writing
File	People	What to agree
backend/core/models.py	A + B	All type names and fields before Person A writes it
backend/core/features.py	A + B	Feature list of 47, names and order, before Person A writes train.py
frontend/types/	A + C	TypeScript mirrors match Python types exactly
Branch names
```
p-a/data-pipeline
p-a/ml-training
p-b/db-setup
p-b/scoring-engine
p-b/api-routes
p-b/compliance
p-c/ui-foundation
p-c/core-screens
p-d/alert-components
p-d/secondary-screens
```
Merge order:
p-a branches merge to main first (baselines and models)
p-b branches merge after p-a (needs .pkl files)
p-c and p-d branches merge independently (no dependency on each other)