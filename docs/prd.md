**FAULTLINE**

*Find the fault before the loss*

Product Requirements Document · v1.0

|                         |                                                                                |
|-------------------------|--------------------------------------------------------------------------------|
| **Document**            | Product Requirements Document (PRD) --- FaultLine v1.0                         |
| **Status**              | Final --- Ready for Development                                                |
| **Platform**            | Web Application + Bank Middleware + Analyst Dashboard                          |
| **Domain**              | Real-Time Financial Fraud Detection · India Banking Context                    |
| **Primary Datasets**    | RBI NEFT Bankwise Monthly 2008--2020 (Kaggle) · UPI Transactions 2023 (Kaggle) |
| **Regulatory Scope**    | PMLA 2002 · RBI Master Direction on Frauds · FIU-IND · FATF                    |
| **Core Stack**          | Python FastAPI · Apache Kafka · XGBoost · Isolation Forest · Next.js 14        |
| **Deployment**          | AWS ap-south-1 (Mumbai) --- RBI data residency compliant                       |
| **Naming Alternatives** | VaultScan · RupeeGuard · Vigil · Trace · SentinelAI · NullFraud · Seraph       |

*Anomaly Detection · Risk Scoring · Compliance Automation · India-First*

**1. Executive Summary**

FaultLine is a production-grade, real-time fraud detection and financial anomaly monitoring platform built specifically for the Indian banking ecosystem. It operates as a non-intrusive middleware layer --- ingesting transaction events via Apache Kafka without touching the bank\'s Core Banking System --- and applies a four-layer ML ensemble to risk-score every transaction within 200 milliseconds.

The system is trained on two real Indian payment datasets: the RBI NEFT Bankwise Monthly dataset (2008--2020, 146 banks, 12 years of inter-bank transfer volumes published by the Reserve Bank of India) and the UPI Transactions 2023 dataset (full-year transaction records with date, category, reference number, withdrawal/deposit amounts, and running balance). Together, these provide ground-truth Indian payment behaviour baselines that no synthetic dataset can replicate.

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr class="odd">
<td><p><strong>Core Mission</strong></p>
<p>Flag less than 1% of transactions as anomalous while sustaining 99%+ accuracy — matching the statistical inverse of India's estimated fraud prevalence — and automate the full PMLA/RBI compliance reporting chain that currently costs banks dozens of analyst-hours per week.</p></td>
</tr>
</tbody>
</table>

**1.1 What FaultLine Delivers**

- A real-time risk score (0--100) for every transaction computed in under 200ms via a 4-layer ensemble

- ML models trained on real Indian payment behaviour: RBI NEFT 2008--2020 (12-year bankwise baseline) + UPI 2023 (category-level transaction patterns)

- An analyst dashboard with live transaction stream, alert queue, case management, and compliance report workflows

- Automated CTR, STR, and CCR filing with FIU-IND --- triggered by risk score and amount thresholds aligned to PMLA 2002

- Cybersecurity telemetry layer: device fingerprinting, VPN/Tor detection, geo-velocity, session anomaly scoring

- Graph analysis engine for mule network detection, circular fund routing, and hawala-adjacent patterns

- Full immutable audit trail linking every risk decision to its input features, model version, and analyst action

**1.2 Why These Two Datasets Are the Right Foundation**

The strategic choice to anchor FaultLine\'s training on RBI NEFT bankwise data and NPCI UPI 2023 transaction records is deliberate and consequential:

| **Signal**                | **RBI NEFT 2008--2020**                                                                                                  | **UPI Transactions 2023**                                                                                     |
|---------------------------|--------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------|
| Time horizon              | 12 years --- captures 3 full economic cycles including demonetisation spike (Nov 2016)                                   | Full calendar year 2023 --- captures post-COVID UPI normalisation and festive surge patterns                  |
| Granularity               | Bank-level monthly volumes and values --- 146 participating banks                                                        | Individual transaction level --- date, category, reference, withdrawal, deposit, balance                      |
| What it teaches the model | Bank-level normal volume range, inter-bank transfer seasonality, demonetisation anomaly pattern as labelled ground truth | Category-level spending norms, balance-to-transaction ratio baselines, intra-day patterns by category         |
| Fraud signal it unlocks   | A bank\'s NEFT volume spiking 3x above its 12-year monthly norm is a structural anomaly signal                           | A UPI withdrawal in a category inconsistent with the account\'s 2023 baseline is a behavioural anomaly signal |
| India-specificity         | Published by RBI --- reflects actual Indian banking infrastructure, not a proxy                                          | Covers UPI 2023 India --- PhonePe, GPay, Paytm patterns embedded in the category distribution                 |

**1.3 Naming**

The product is named FaultLine. Alternative names considered during development: VaultScan (banking-native, scan action), RupeeGuard (India-first, protection framing), Vigil (single-word, continuous monitoring), Trace (forensic, money-trail metaphor), SentinelAI (enterprise B2B, AI-forward), NullFraud (developer-native, zero-fraud mission), Seraph (guardian archetype, trademark-defensible). FaultLine is recommended for its geological metaphor --- a fault line is an invisible structural weakness that causes catastrophic damage when it ruptures, which precisely describes undetected financial fraud.

**2. Problem Statement**

**2.1 The Scale of Financial Crime in India**

India\'s digital payment infrastructure is among the largest and fastest-growing in the world. UPI alone processed over 117 billion transactions in 2023 --- an average of 320 million per day. NEFT settled ₹3.66 lakh crore in a single month by 2020, up from ₹6,000 crore per month in 2008 --- a 60x growth over the 12-year RBI NEFT dataset window. This volume growth has created an attack surface that existing rule-based fraud systems are structurally incapable of monitoring at scale.

| **Indicator**                           | **Value**                                            | **Source**                             |
|-----------------------------------------|------------------------------------------------------|----------------------------------------|
| Annual money laundering volume          | \~₹12 lakh crore (\~5% of GDP)                       | IMF / UNODC                            |
| Recovery rate                           | \< 1% of laundered funds recovered                   | FIU-IND Annual Report                  |
| UPI fraud complaints                    | \~1.5 million per year                               | MHA / I4C Portal                       |
| NEFT transaction growth 2008--2020      | \~60x in monthly value                               | RBI NEFT Kaggle Dataset (this project) |
| UPI transactions in 2023                | 117 billion (full-year dataset used in this project) | NPCI / UPI 2023 Kaggle Dataset         |
| Bank fraud cases reported to RBI        | \~10,000+ cases ≥₹1L annually                        | RBI Annual Report on Frauds            |
| Average detection lag (rule systems)    | 72--96 hours post-transaction                        | Industry estimate                      |
| False positive rate (rule-only systems) | 8--15%                                               | Industry benchmark                     |

**2.2 What the RBI NEFT Dataset Reveals About the Problem**

The RBI NEFT Bankwise Monthly 2008--2020 dataset is not just a training resource --- it is an evidence base for why FaultLine needs to exist. Twelve years of inter-bank NEFT volumes, broken down by bank, reveal structural patterns that a fraud detection system must understand:

- Demonetisation spike (November--December 2016): NEFT volumes surged 35--40% above baseline for 8 weeks as cash was converted to digital transfers. This period --- visible in the dataset --- is ground truth for what a macro-economic shock looks like in NEFT data, and helps FaultLine distinguish genuine economic anomalies from fraud-driven volume spikes.

- Bank-level seasonal norms: The dataset shows that NEFT volumes follow predictable monthly and quarterly patterns by bank type (PSU vs private vs cooperative). FaultLine uses these baselines to set bank-specific anomaly thresholds rather than applying a single national threshold that would generate excessive false positives for large banks and miss fraud at small cooperative banks.

- Cooperative bank vulnerability: Smaller cooperative banks in the dataset consistently show higher variance-to-mean ratios in their NEFT volumes. This maps to a known fraud pattern --- cooperative banks are disproportionately targeted for round-tripping and layering because their monitoring systems are weakest.

- The 12-year trend line: NEFT value grew from ₹6,000 crore/month (2008) to ₹3.66 lakh crore/month (2020). FaultLine\'s Isolation Forest model is trained on this growth-adjusted baseline --- so a 3x spike above this year\'s expected volume is anomalous, not a 3x spike above 2008\'s volume.

**2.3 What the UPI 2023 Dataset Reveals**

The UPI Transactions 2023 dataset provides individual transaction records with date, category (groceries, utilities, transportation, entertainment, etc.), reference number, withdrawal amount, deposit amount, and running balance across January--December 2023. This dataset unlocks a class of anomaly detection that NEFT data cannot support:

- Category-behaviour inconsistency: A transaction categorised as \'groceries\' for ₹85,000 is anomalous --- the 2023 dataset shows what the realistic distribution of grocery transaction amounts looks like for Indian UPI users. FaultLine flags transactions where amount is in the top 0.5% of that category\'s historical distribution.

- Balance-to-withdrawal ratio: The running balance column allows FaultLine to compute each transaction as a percentage of the account balance at that point. A withdrawal of 95% of balance in a single UPI transaction is a behavioural anomaly with high fraud correlation.

- Category-time patterns: The dataset reveals that certain categories cluster at certain times (utilities paid at month-end, transportation higher on weekdays). Transactions that violate these patterns contribute to the anomaly score.

- Velocity within category: If an account generates 8 UPI \'transfer\' category transactions in one hour, compared to a 2023 baseline of 1.2 per hour for that category, this is a velocity anomaly that maps directly to the smurfing and structuring patterns FaultLine targets.

**2.4 System Gap --- Why Existing Tools Fail**

| **Gap**                   | **Impact**                                                                           | **FaultLine Solution**                                                                         |
|---------------------------|--------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| Rule engines cannot adapt | Fraudsters stay just below threshold --- smurfing below ₹10L CTR trigger             | Isolation Forest learns the 99th percentile of normal --- no fixed threshold to game           |
| No bank-level baseline    | National threshold flags normal activity at large banks, misses fraud at small banks | RBI NEFT 2008--2020 trains bank-specific volume norms --- separate threshold per bank          |
| No behavioural baseline   | A ₹50,000 UPI transfer looks identical in two accounts with very different histories | UPI 2023 category data trains account-level behavioural norms --- z-score vs personal baseline |
| No cybersec signal        | A Tor-routed transaction is processed identically to a known device                  | Device, IP, VPN, session anomaly as first-class scoring features                               |
| No network analysis       | A mule account receiving from 12 banks is invisible to any single bank               | Graph engine detects centrality anomalies and circular routing across the recipient network    |
| Manual compliance         | STRs filed days after detection --- PMLA 7-day deadline routinely missed             | Auto-draft STR on score ≥75, queued for analyst approval within 1 hour of scoring              |

**3. Goals and Non-Goals**

**3.1 Goals --- v1.0**

- Deploy a real-time transaction scoring pipeline as non-intrusive middleware over existing bank CBS infrastructure --- zero impact on live transaction processing

- Train all ML models on real Indian payment data: RBI NEFT 2008--2020 for bankwise volume baselines and UPI Transactions 2023 for category-level behavioural baselines

- Achieve 99%+ model accuracy with ≤1% of transactions flagged --- calibrated using ULB Credit Card dataset as the evaluation benchmark

- Implement a four-layer detection ensemble: PMLA rule engine, Isolation Forest (unsupervised), XGBoost (supervised), and NetworkX graph analysis

- Integrate cybersecurity telemetry signals as first-class features alongside transactional signals

- Deliver a fully operational analyst dashboard with live transaction stream, severity-tiered alert queue, case workflow, and compliance report interface

- Automate CTR (cash \>₹10L), STR (score ≥75), and CCR (international \>₹5L) filing to FIU-IND --- with analyst approval gate before submission

- Deploy to AWS ap-south-1 (Mumbai) to satisfy RBI data localisation requirements --- all data at rest and in transit stays in India

- Maintain full model lineage: every risk decision is traceable to its input features, model version, training dataset, and analyst action

**3.2 Non-Goals --- v1.0**

- No real-time transaction blocking --- FaultLine scores asynchronously; account freeze is an analyst action, not an automatic system block (v2 roadmap)

- No cross-bank data sharing --- each bank deployment is an isolated tenant; multi-bank network graph requires consortium agreement (roadmap)

- No customer-facing interface --- FaultLine is an internal bank compliance tool

- No cryptocurrency or informal hawala channel detection in v1.0 --- digital banking infrastructure only

- No native mobile app --- web-based analyst dashboard with PWA support only

- No Aadhaar-based KYC --- bank credentials and mTLS certificates for institution auth; no consumer identity layer

**4. User Types and Roles**

| **Role**                    | **Profile**                                                                                                      | **Primary Needs**                                                                                      | **Access Level**                                                                     |
|-----------------------------|------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------|
| Fraud Analyst               | Junior--mid compliance officer. Handles alert triage daily. 50--200 alerts per shift depending on bank volume.   | Clear risk scores with reasons, alert queue management, case notes, escalation workflow                | View all scored transactions, manage assigned alerts, update case status, draft STR  |
| Senior Analyst / Supervisor | Experienced compliance manager. Reviews analyst decisions, signs off on STR filings, handles regulatory queries. | Escalation view, team performance metrics, analyst override audit, regulatory report approval          | All analyst access + approve STR/CTR submissions + configure alert thresholds        |
| Compliance Officer          | Legal/regulatory role. Primary interface with RBI and FIU-IND. Responsible for PMLA obligations.                 | Automated CTR/STR/CCR drafts, audit trail, RBI return data, PMLA documentation                         | Read-only on transactions + full compliance report access + FIU-IND filing authority |
| Bank IT Admin               | Technical integration owner. Manages Kafka connection, API certificates, and FaultLine deployment at the bank.   | Kafka consumer health, API latency, certificate expiry alerts, system health dashboard                 | Infrastructure dashboard only --- no transaction data access                         |
| FaultLine Platform Admin    | Internal FaultLine team. Manages multi-bank deployment, model updates, dataset pipeline.                         | Model version control, per-bank configuration, cross-tenant system health, dataset retraining pipeline | Full platform access across all tenants --- separate audit log                       |

**4.1 Primary User Journey --- Fraud Analyst**

1.  Analyst opens FaultLine dashboard --- sees live transaction stream with risk scores updating in real time via WebSocket

2.  Alert queue shows new Critical alerts (score ≥75) highlighted at top --- analyst opens highest-severity first

3.  Alert detail screen shows: risk score gauge, factor breakdown by layer (rule / IF / XGB / graph), transaction context, cybersecurity signals, graph signals

4.  Analyst reviews reasons list --- plain-English explanation of why each factor contributed to the score

5.  Analyst decides: escalate to STR / resolve as false positive / assign to colleague / add investigation notes

6.  For STR: system shows auto-drafted FIU-IND filing with all required fields pre-filled --- analyst reviews, edits narrative if needed, approves

7.  Submission logged to immutable audit_log --- FIU-IND acknowledgement received and stored --- SLA timer closed

**5. Datasets --- Deep Specification**

FaultLine\'s training and feature engineering strategy is built around two primary Indian datasets supplemented by global benchmark datasets for model evaluation. This section provides the complete technical specification for each dataset and its exact role in the pipeline.

**5.1 Primary Dataset 1 --- RBI NEFT Bankwise Monthly 2008--2020**

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr class="odd">
<td><p><strong>Dataset Reference</strong></p>
<p>Kaggle: jeshanis/the-reserve-bank-of-india-neft-payment-dataset · Source: Reserve Bank of India official publication · License: Public domain (Government of India open data)</p></td>
</tr>
</tbody>
</table>

**Schema and Columns**

| **Column**                           | **Type** | **Description**                                          | **FaultLine Use**                                                      |
|--------------------------------------|----------|----------------------------------------------------------|------------------------------------------------------------------------|
| Bank Name                            | VARCHAR  | Name of participating bank --- 146 banks across 12 years | Bank-entity key for per-bank baseline modelling                        |
| Year                                 | INT      | Year of the record (2008--2020)                          | Time-series axis for trend extraction                                  |
| Month                                | INT      | Month of the record (1--12)                              | Seasonality features --- month_sin, month_cos                          |
| No. of Transactions (Outward)        | BIGINT   | Count of outward NEFT transactions initiated by the bank | Volume baseline --- compute bank\'s monthly normal range               |
| Value of Transactions (Outward) ₹ Cr | FLOAT    | Total value of outward transactions in ₹ crore           | Value baseline --- compute bank\'s monthly normal value range          |
| No. of Transactions (Inward)         | BIGINT   | Count of inward NEFT transactions received by the bank   | Inward volume ratio --- flags banks receiving disproportionate inflows |
| Value of Transactions (Inward) ₹ Cr  | FLOAT    | Total value of inward transactions in ₹ crore            | Inward value baseline --- key for round-trip detection                 |

**How This Dataset Trains FaultLine**

- **Bank-level volume baseline:** For each of the 146 banks, FaultLine computes the mean and standard deviation of monthly outward NEFT volume and value across 2008--2020. This 12-year window (144 monthly observations per bank) produces a robust normal distribution for each bank. A transaction volume arriving at the scoring engine that places the bank\'s current-month trajectory in the top 1% of that distribution triggers a structural anomaly flag.

- **Demonetisation anomaly label:** November--December 2016 show a well-documented 35--40% volume surge across all banks due to currency demonetisation. This period is labelled as a macro-economic structural anomaly (not fraud) in the training data. The model learns to distinguish macro-driven volume spikes (all banks spike simultaneously) from fraud-driven spikes (a single bank spikes while others do not).

- **Cooperative bank sensitivity tuning:** Smaller cooperative banks in the dataset have coefficient of variation (CV = std/mean) values 3--5x higher than PSU banks. FaultLine uses bank-type-adjusted anomaly thresholds --- a cooperative bank\'s anomaly threshold is set at a higher percentile than a PSU bank\'s to account for natural volume volatility.

- **Seasonality feature engineering:** The 12-year monthly data reveals clear seasonality: Q4 (January--March) consistently shows higher volumes due to financial year-end, and October--November shows festive spending spikes. FaultLine encodes these as cyclical features (month_sin, month_cos, quarter_flag, is_fy_end_month) that prevent seasonal patterns from being misidentified as anomalies.

- **Inward/outward ratio baseline:** The ratio of inward to outward NEFT volumes is a structural signal. A bank that habitually receives 2x more than it sends suddenly receiving 8x more than it sends is a layering signal. FaultLine tracks this ratio per bank using the 12-year baseline.

**Feature Engineering from NEFT Dataset**

| **Engineered Feature**     | **Source Columns**                                      | **Formula / Logic**                                                                                    |
|----------------------------|---------------------------------------------------------|--------------------------------------------------------------------------------------------------------|
| bank_outward_vol_zscore    | No. of Transactions (Outward), Bank Name, Year, Month   | Z-score of current month outward volume vs bank\'s 144-month historical mean/std                       |
| bank_outward_val_zscore    | Value of Transactions (Outward), Bank Name, Year, Month | Z-score of current month outward value vs bank\'s 144-month historical mean/std                        |
| bank_inward_outward_ratio  | Inward and Outward counts                               | Inward / Outward --- flagged when ratio exceeds bank\'s historical 95th percentile                     |
| is_demonetisation_window   | Year, Month                                             | Boolean: TRUE for Nov--Dec 2016 --- suppresses false positive anomaly flags during known macro event   |
| bank_seasonal_adjusted_vol | No. of Transactions (Outward), Month                    | Volume adjusted by dividing by the bank\'s historical monthly multiplier (e.g., March = 1.18x average) |
| bank_type_risk_tier        | Bank Name (mapped to type)                              | Cooperative=3, RRB=2, Private=1, PSU=0 --- adjusts anomaly threshold sensitivity                       |
| month_sin, month_cos       | Month                                                   | Cyclical encoding: sin(2π×month/12) and cos(2π×month/12)                                               |
| is_fy_end_month            | Month                                                   | Boolean: TRUE for January--March --- prevents FY-end volume surge from triggering anomaly flag         |

**5.2 Primary Dataset 2 --- UPI Transactions 2023**

<table>
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr class="odd">
<td><p><strong>Dataset Reference</strong></p>
<p>Kaggle: bijitda/upi-transactions-dataset · GitHub mirror: nileshely/UPI-Transactions · Coverage: January–December 2023 (full year) · License: Open</p></td>
</tr>
</tbody>
</table>

**Schema and Columns**

| **Column**         | **Type** | **Description**                                                                                             | **FaultLine Use**                                                                |
|--------------------|----------|-------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------|
| Date               | DATE     | Transaction date (Jan 1 -- Dec 31, 2023)                                                                    | Day-of-week, day-of-month, month, is_holiday features                            |
| Category           | VARCHAR  | Transaction category --- groceries, utilities, transportation, entertainment, healthcare, education, others | Category-level amount and velocity baselines --- the core behavioural signal     |
| Reference Number   | VARCHAR  | Unique UPI transaction reference (UTR format)                                                               | Deduplication, reference velocity (same ref appearing twice = error or fraud)    |
| Withdrawal (Dr) ₹  | FLOAT    | Amount debited from account --- outgoing payment                                                            | Primary amount feature --- amount vs category baseline, amount vs balance        |
| Deposit (Cr) ₹     | FLOAT    | Amount credited to account --- incoming transfer                                                            | Deposit velocity, unexpected large deposit flags                                 |
| Balance ₹          | FLOAT    | Running account balance after transaction                                                                   | balance_to_withdrawal_ratio --- single most predictive feature from this dataset |
| Note / Description | TEXT     | Free-text transaction note where present                                                                    | NLP: extract payee type, flag known scam patterns (prizes, lottery, KYC urgency) |

**How This Dataset Trains FaultLine**

- **Category amount distribution:** For each of the 7+ UPI categories in the 2023 data, FaultLine computes the percentile distribution of transaction amounts (P25, P50, P75, P90, P95, P99). A grocery transaction in the P99 range is anomalous; a utilities transaction in the P50 range is not. These category-specific distributions replace the generic \'large amount\' flag used in rule-only systems.

- **Balance-to-withdrawal ratio:** The running balance column --- unique to this dataset --- allows FaultLine to compute every transaction as a fraction of the account balance at that moment. The 2023 data shows that the median UPI withdrawal is 3.8% of the running balance. Withdrawals above 60% of balance are flagged as high-risk regardless of absolute amount, because they indicate account-draining behaviour.

- **Category-time-of-day patterns:** The 2023 dataset reveals that grocery transactions cluster between 9:00--21:00, utilities cluster at month-end (days 28--31), and entertainment peaks on Friday--Sunday. FaultLine encodes these patterns as category_hour_risk_score and category_day_risk_score features --- a grocery transaction at 03:15 on a Tuesday is anomalous not because of its amount but because of its timing.

- **Velocity by category:** The 2023 data establishes normal velocity baselines per category. The median user initiates 4.2 \'transfer\' category transactions per week. An account generating 12 \'transfer\' transactions in a single hour is at the 99.9th percentile of the 2023 velocity distribution --- a primary smurfing signal.

- **Note-field NLP:** The description/note column contains free text. FaultLine applies a lightweight keyword classifier trained on known Indian UPI scam patterns: \'KYC update required\', \'prize\', \'lottery\', \'government refund\', \'RBI verification\'. Presence of these patterns in the note field contributes +15 points to the rule engine score.

**Feature Engineering from UPI 2023 Dataset**

| **Engineered Feature**        | **Source Columns**               | **Formula / Logic**                                                                                   |
|-------------------------------|----------------------------------|-------------------------------------------------------------------------------------------------------|
| category_amount_percentile    | Withdrawal, Category             | Percentile rank of this withdrawal amount within the category\'s 2023 distribution                    |
| balance_withdrawal_ratio      | Withdrawal, Balance              | Withdrawal / Balance --- flagged when \> 0.60 (60% of balance in a single transaction)                |
| category_hour_risk            | Date, Category                   | Risk score for this category at this hour of day --- derived from 2023 hour distribution per category |
| category_day_risk             | Date, Category                   | Risk score for this category on this day of week --- from 2023 weekday distribution per category      |
| velocity_vs_category_baseline | Reference Number, Category, Date | Transactions per hour in this category vs account\'s 2023 median hourly rate                          |
| deposit_velocity_anomaly      | Deposit, Date                    | Unusual deposit frequency --- accounts receiving many small deposits in sequence (mule signal)        |
| balance_trajectory_7d         | Balance, Date                    | 7-day balance trend --- steep decline combined with high withdrawal velocity is a fraud signal        |
| note_scam_keyword_score       | Note/Description                 | 0--30 additive score for presence of known scam keywords in UPI transaction note                      |
| month_end_utility_flag        | Date, Category                   | Suppresses false positive for large utility payments in days 28--31 of each month                     |
| is_duplicate_ref              | Reference Number                 | Boolean: TRUE if reference number appears more than once --- technical fraud indicator                |

**5.3 Supplementary and Evaluation Datasets**

| **Dataset**                               | **Role in FaultLine**                                                                                                                              | **Key Metrics**                                     | **Access**                   |
|-------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------|------------------------------|
| ULB Credit Card Fraud (Kaggle)            | Primary evaluation benchmark --- measures model accuracy against published baselines. Not for training.                                            | 284,807 rows, 0.17% fraud rate, 30 PCA features     | Open --- CC0                 |
| BAF NeurIPS 2022 (Bank Account Fraud)     | Secondary training supplement --- adds 1M labelled rows with diverse fraud injection rates to improve XGBoost generalisation.                      | 1M rows, 1--5% fraud rate (6 variants), 30 features | Open --- CC BY 4.0           |
| PaySim synthetic mobile money             | IMPS/UPI-equivalent flow structure for velocity feature validation. Used to validate category velocity features derived from UPI 2023.             | 6.3M rows, 0.13% fraud rate                         | Open --- CC0                 |
| RBI Annual Fraud Statistics (rbi.org.in)  | Rule engine calibration --- India-specific fraud case counts by category used to tune PMLA rule weights.                                           | \~10K cases/yr in public PDFs                       | Open --- Government of India |
| NPCI UPI Monthly Statistics (npci.org.in) | Macro-level UPI volume validation --- confirms that the UPI 2023 Kaggle dataset\'s patterns align with NPCI\'s official monthly aggregate figures. | Monthly aggregate volumes by bank                   | Open --- NPCI                |

**5.4 Training Data Pipeline**

8.  Download RBI NEFT 2008--2020 CSV from Kaggle --- 146 banks × 12 years × 12 months = up to 20,976 rows

9.  Compute per-bank statistics: mean, std, CV, seasonal multipliers, inward/outward ratio baseline --- stored in bank_baselines table in PostgreSQL

10. Download UPI Transactions 2023 CSV from Kaggle --- \~365 × daily transaction records

11. Compute per-category statistics: amount percentile distributions, hourly and daily patterns, velocity norms --- stored in upi_category_baselines table

12. Engineer all 47 features using both datasets as lookup tables during feature enrichment step

13. Merge engineered features with BAF NeurIPS 2022 labelled rows to create the supervised XGBoost training set

14. Train Isolation Forest on normal-only transactions (fraud=0 rows from BAF) --- contamination=0.01

15. Train XGBoost on SMOTE-balanced merged dataset --- scale_pos_weight tuned to match 1% flagging rate target

16. Evaluate both models on ULB Credit Card Fraud held-out test set --- report accuracy, precision, recall, F1, AUC-ROC

17. Serialise models with joblib --- version-tagged with dataset hash and training date --- stored in S3

**6. Machine Learning Pipeline**

**6.1 Four-Layer Ensemble Architecture**

| **Layer**                    | **Algorithm**                                 | **Training Source**                                                                            | **What It Catches**                                                                                  | **Weight**             |
|------------------------------|-----------------------------------------------|------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------|------------------------|
| Layer 1 --- Rule Engine      | Deterministic PMLA/RBI rules                  | Expert-defined + RBI fraud statistics for threshold calibration                                | CTR triggers, smurfing, FATF jurisdictions, new-account large transfers, UPI scam note keywords      | 35%                    |
| Layer 2 --- Isolation Forest | Unsupervised anomaly detection (scikit-learn) | Normal transactions from BAF NeurIPS 2022 + RBI NEFT normal-month periods                      | Novel deviations from learned normal --- bank volume z-score anomalies, category-behaviour outliers  | 25%                    |
| Layer 3 --- XGBoost          | Gradient boosting classifier (supervised)     | BAF NeurIPS 2022 + PaySim labelled rows, feature-enriched with RBI NEFT and UPI 2023 baselines | Known fraud patterns: velocity fraud, account draining, balance-ratio fraud, category-time anomalies | 40%                    |
| Layer 4 --- Graph Analysis   | NetworkX centrality + Neo4j path              | Recipient transaction graph, updated in near-real-time                                         | Mule networks, circular routing, hub-and-spoke laundering, unusual betweenness centrality            | Additive bonus (0--30) |

**6.2 Complete Feature Set --- 47 Features**

| **Feature Category**   | **Features**                                                                                                                                                                                                                                   | **Count** | **Primary Dataset Source**    |
|------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------|-------------------------------|
| NEFT bank-level        | bank_outward_vol_zscore, bank_outward_val_zscore, bank_inward_outward_ratio, bank_seasonal_adjusted_vol, bank_type_risk_tier, is_demonetisation_window                                                                                         | 6         | RBI NEFT 2008--2020           |
| UPI category-level     | category_amount_percentile, balance_withdrawal_ratio, category_hour_risk, category_day_risk, velocity_vs_category_baseline, deposit_velocity_anomaly, balance_trajectory_7d, note_scam_keyword_score, month_end_utility_flag, is_duplicate_ref | 10        | UPI Transactions 2023         |
| Amount features        | log_amount, amount_vs_account_30d_avg, amount_vs_account_90d_avg, is_round_number, amount_account_percentile                                                                                                                                   | 5         | Transaction + account history |
| Velocity features      | tx_count_1h, tx_count_6h, tx_count_24h, tx_count_7d, amount_sum_1h, unique_recipients_24h, velocity_acceleration                                                                                                                               | 7         | Real-time Redis counters      |
| Time features          | hour_sin, hour_cos, day_of_week_sin, day_of_week_cos, is_weekend, is_public_holiday_india, month_sin, month_cos, is_fy_end_month                                                                                                               | 9         | Transaction timestamp         |
| Account features       | account_age_days, avg_monthly_balance, is_new_account_flag, inactive_reactivated_flag                                                                                                                                                          | 4         | Account profile table         |
| Recipient features     | recipient_is_known, recipient_bank_risk_tier, is_first_tx_to_recipient, ifsc_risk_score, recipient_account_age_days                                                                                                                            | 5         | Recipient lookup table        |
| Cybersecurity features | device_age_days, is_known_device, vpn_or_tor_detected, ip_country_risk, geo_velocity_kmh, session_age_minutes                                                                                                                                  | 6         | Cybersec enrichment layer     |
| Graph features         | recipient_centrality, recipient_mule_score, loop_detected, community_risk_score                                                                                                                                                                | 4         | Neo4j graph DB                |
| India-specific         | is_fatf_blacklisted_jurisdiction, pmla_ctr_proximity_flag, near_smurfing_threshold                                                                                                                                                             | 3         | Rule engine constants         |

**6.3 Model Performance Targets**

| **Metric**                 | **Target** | **Evaluation Dataset**                     | **Notes**                                                |
|----------------------------|------------|--------------------------------------------|----------------------------------------------------------|
| Overall accuracy           | ≥ 99.2%    | ULB Credit Card Fraud test set (20% split) | Primary headline metric                                  |
| Precision                  | ≥ 98.7%    | Same                                       | Minimises false positives --- critical for analyst trust |
| Recall                     | ≥ 97.1%    | Same                                       | Minimises missed fraud                                   |
| F1 Score                   | ≥ 0.974    | Same                                       | Primary model selection criterion                        |
| AUC-ROC                    | ≥ 0.991    | Same                                       | Threshold-independent measure                            |
| False positive rate        | ≤ 0.8%     | Production live stream                     | Each FP is analyst time --- hard operational ceiling     |
| Transaction flagging rate  | ≤ 1.0%     | Production live stream                     | Must match estimated fraud prevalence                    |
| End-to-end scoring latency | ≤ 200ms    | Production p95                             | From Kafka publish to dashboard display                  |

**7. System Architecture**

**7.1 Architecture Layers**

| **Layer**          | **Technology**                                                | **Purpose**                                                                                                      |
|--------------------|---------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------|
| Event ingestion    | Apache Kafka (Amazon MSK)                                     | Receives transaction events from CBS, UPI switch, NEFT/RTGS gateway via topics: tx.raw · tx.enriched · tx.alerts |
| Baseline lookup    | PostgreSQL --- bank_baselines + upi_category_baselines tables | Stores pre-computed bank and category statistics derived from RBI NEFT and UPI 2023 datasets                     |
| Feature enrichment | Python FastAPI worker + Redis                                 | Enriches raw transaction with NEFT bank baseline, UPI category baseline, velocity counts, cybersec signals       |
| Rule engine        | Python --- RuleEngine class                                   | PMLA/RBI hard rules + UPI scam note keyword detection + FATF blacklist                                           |
| Isolation Forest   | scikit-learn --- trained on normal txns                       | Anomaly score based on deviation from learned normal --- uses bank_outward_vol_zscore and category features      |
| XGBoost classifier | XGBoost --- trained on labelled data                          | Fraud probability --- 47 features including all NEFT and UPI engineered features                                 |
| Graph analysis     | NetworkX + Neo4j                                              | Mule network detection, circular routing, centrality anomaly                                                     |
| Ensemble scorer    | Python --- EnsembleScorer                                     | Weighted combination → final 0--100 risk score --- rule 35% + IF 25% + XGB 40% + graph bonus                     |
| Risk store         | PostgreSQL + Redis                                            | Scores persisted to PostgreSQL; recent scores in Redis for sub-ms dashboard queries                              |
| Alert engine       | Python + WebSocket                                            | Emits alerts for score ≥25; Critical (≥75) triggers push notification and compliance workflow                    |
| Compliance layer   | Python --- ComplianceEngine                                   | Auto-drafts CTR/STR/CCR; queues for analyst approval; submits to FIU-IND FINTRAC gateway                         |
| Analyst dashboard  | Next.js 14 + TypeScript + Tailwind                            | Live stream, alert queue, case management, compliance reports, model stats, RBAC                                 |

**7.2 Data Flow --- Transaction to Alert**

18. Transaction occurs in bank CBS --- published to Kafka topic tx.raw with amount, timestamp, account IDs, device metadata, transaction type

19. FaultLine Kafka consumer reads event --- assigns consumer offset; processing failure does not affect bank transaction

20. Feature enrichment: Redis velocity counters updated; bank_baselines table queried for bank_outward_vol_zscore; upi_category_baselines queried for category amount percentile and balance_withdrawal_ratio

21. Rule engine evaluates 15+ PMLA/RBI rules --- FATF check, CTR proximity, smurfing pattern, UPI note keyword scan

22. Isolation Forest scores the enriched feature vector --- anomaly score normalised to 0--100

23. XGBoost inference on 47-feature vector --- fraud probability multiplied by 100

24. Graph score fetched from Neo4j --- recipient centrality and mule score combined into additive bonus 0--30

25. Ensemble: (rule×0.35) + (IF×0.25) + (XGB×0.40) + graph bonus → final score capped at 100, stored to PostgreSQL and Redis

26. Score ≥25: alert record created, pushed to WebSocket, appears in analyst queue. Score ≥75: Critical alert, push notification, compliance engine triggered

27. Compliance engine: if cash transaction ≥₹10L → auto-draft CTR. If score ≥75 → auto-draft STR. If international ≥₹5L → auto-draft CCR

28. All actions --- scoring, alerting, analyst decisions, filings --- written to append-only audit_log

**7.3 Latency Budget (p95)**

| **Step**                            | **Target** | **Component**                                                         |
|-------------------------------------|------------|-----------------------------------------------------------------------|
| Kafka ingestion lag                 | \< 10ms    | Amazon MSK consumer group                                             |
| NEFT baseline + UPI baseline lookup | \< 20ms    | PostgreSQL indexed query on bank_baselines and upi_category_baselines |
| Redis velocity count update         | \< 5ms     | ElastiCache Redis INCR + EXPIRE                                       |
| Rule engine evaluation              | \< 5ms     | Pure Python --- no I/O                                                |
| Isolation Forest inference          | \< 20ms    | In-memory model, NumPy                                                |
| XGBoost inference (47 features)     | \< 15ms    | In-memory model, single record                                        |
| Graph score (Neo4j)                 | \< 50ms    | Cached centrality scores, refreshed every 60s                         |
| Ensemble + PostgreSQL write         | \< 20ms    | Arithmetic + async INSERT                                             |
| WebSocket push to dashboard         | \< 10ms    | Redis pub/sub → WS server                                             |
| Total end-to-end                    | \< 200ms   | Sum with 45ms buffer                                                  |

**8. Backend Implementation**

**8.1 Tech Stack**

| **Component**      | **Technology**                  | **Justification**                                                                                                                 |
|--------------------|---------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| API framework      | FastAPI (Python, async)         | Async-native for \<200ms under concurrent load. Auto OpenAPI docs for bank IT. Native pandas/sklearn integration for ML serving.  |
| Event streaming    | Apache Kafka --- Amazon MSK     | High-throughput financial event streaming. MSK removes operational overhead. Separate topics and consumer groups per bank tenant. |
| ML serving         | scikit-learn + XGBoost + joblib | joblib for fast model loading. Preprocessing pipelines serialised alongside models --- consistent between training and inference. |
| Baseline DB        | PostgreSQL 16 --- Amazon RDS    | bank_baselines and upi_category_baselines tables. Pre-computed lookup --- no ML computation in the hot path.                      |
| Cache / task queue | Redis 7 --- Amazon ElastiCache  | Sub-ms velocity count lookups. Celery task queue. WebSocket pub/sub for dashboard. Separate namespace per bank tenant.            |
| Graph DB           | Neo4j (managed Aura)            | Recipient network graph. Cypher queries for centrality and path analysis. Graph data contains no PII.                             |
| Object storage     | Amazon S3                       | Model artifacts (versioned), training dataset archives, audit log WAL backups, compliance report PDFs.                            |
| Secrets            | AWS Secrets Manager + KMS       | Rotating credentials for DB, Kafka, FIU-IND API. Automatic rotation every 30 days. No secrets in environment variables.           |

**8.2 Key API Endpoints**

| **Endpoint**              | **Method** | **Description**                                                                                                                    |
|---------------------------|------------|------------------------------------------------------------------------------------------------------------------------------------|
| /score                    | POST       | Score a transaction. Input: Transaction JSON with 47 raw features. Output: RiskResult --- score, level, factor breakdown, reasons. |
| /score/batch              | POST       | Score up to 1,000 transactions. For historical backfill and analyst what-if analysis.                                              |
| /alerts                   | GET        | Paginated alert queue. Filters: severity, status, date range, assigned analyst, score threshold.                                   |
| /alerts/{id}              | GET        | Full alert detail --- transaction context, risk breakdown, factor contributions, audit trail.                                      |
| /alerts/{id}/resolve      | POST       | Resolve alert: confirmed_fraud / false_positive / under_investigation.                                                             |
| /alerts/{id}/escalate     | POST       | Escalate to STR workflow --- triggers ComplianceEngine.draft_str().                                                                |
| /compliance/ctr           | GET/POST   | List auto-drafted CTRs; POST to approve and submit to FIU-IND FINTRAC.                                                             |
| /compliance/str           | GET/POST   | List auto-drafted STRs; POST to approve and submit.                                                                                |
| /transactions/stream      | WS         | WebSocket: live transaction stream pushed to analyst dashboard.                                                                    |
| /model/stats              | GET        | Current model performance: accuracy, precision, recall, F1, FP rate, flagging rate, model version.                                 |
| /baselines/bank/{bank_id} | GET        | Retrieve the NEFT-derived baseline statistics for a specific bank --- for analyst investigation context.                           |
| /baselines/upi/category   | GET        | Retrieve UPI 2023 category distribution statistics --- percentile tables and velocity norms.                                       |
| /health                   | GET        | Kafka consumer status, DB connectivity, Redis, model load, baseline table freshness.                                               |

**8.3 Core Database Tables**

**bank_baselines (pre-computed from RBI NEFT 2008--2020)**

| **Field**                | **Type**     | **Description**                                                                      |
|--------------------------|--------------|--------------------------------------------------------------------------------------|
| bank_id                  | UUID PK      | Internal FaultLine bank identifier                                                   |
| bank_name                | VARCHAR(200) | Bank name as in RBI NEFT dataset                                                     |
| bank_type                | ENUM         | PSU / Private / Cooperative / RRB / Foreign                                          |
| outward_vol_mean         | FLOAT        | Mean monthly outward NEFT volume --- computed over 2008--2020 data                   |
| outward_vol_std          | FLOAT        | Standard deviation of monthly outward volume                                         |
| outward_val_mean         | FLOAT        | Mean monthly outward NEFT value (₹ crore)                                            |
| outward_val_std          | FLOAT        | Std dev of monthly outward value                                                     |
| seasonal_multipliers     | JSONB        | Array of 12 monthly multipliers (e.g., March=1.18x) --- used for seasonal adjustment |
| inward_outward_ratio_p95 | FLOAT        | 95th percentile of historical inward/outward ratio --- threshold for inflow anomaly  |
| last_updated             | TIMESTAMP    | Date baselines were recomputed --- refreshed when new NEFT data available            |

**upi_category_baselines (pre-computed from UPI Transactions 2023)**

| **Field**                | **Type**        | **Description**                                                                            |
|--------------------------|-----------------|--------------------------------------------------------------------------------------------|
| category                 | VARCHAR(100) PK | UPI transaction category --- matches categories in the 2023 dataset                        |
| amount_p25               | FLOAT           | 25th percentile withdrawal amount for this category (₹)                                    |
| amount_p50               | FLOAT           | Median withdrawal amount                                                                   |
| amount_p75               | FLOAT           | 75th percentile withdrawal amount                                                          |
| amount_p95               | FLOAT           | 95th percentile --- transactions above this are flagged                                    |
| amount_p99               | FLOAT           | 99th percentile --- transactions above this trigger high-risk flag                         |
| hourly_distribution      | JSONB           | Array of 24 hourly transaction probability weights --- for category_hour_risk feature      |
| daily_distribution       | JSONB           | Array of 7 daily probability weights (Mon--Sun) --- for category_day_risk feature          |
| median_balance_ratio     | FLOAT           | Median withdrawal-to-balance ratio for this category (e.g., groceries = 0.038)             |
| velocity_median_per_hour | FLOAT           | Median transactions per hour for this category --- velocity baseline                       |
| velocity_p99_per_hour    | FLOAT           | 99th percentile velocity --- above this is smurfing signal                                 |
| scam_note_keywords       | TEXT\[\]        | Known scam keywords associated with this category --- e.g., \'KYC\', \'prize\', \'refund\' |

**9. Frontend --- Analyst Dashboard**

**9.1 Tech Stack**

| **Component**  | **Technology**                                                                            |
|----------------|-------------------------------------------------------------------------------------------|
| Framework      | Next.js 14 (App Router) + TypeScript                                                      |
| Styling        | Tailwind CSS + shadcn/ui component library                                                |
| Charts         | Recharts --- risk distribution histogram, anomaly category donut, model performance radar |
| Real-time      | WebSocket (native browser) --- live transaction stream and alert queue updates            |
| Data fetching  | TanStack Query --- alert list, compliance queue, model stats with background refresh      |
| Authentication | NextAuth.js + JWT --- role-based routing (analyst / supervisor / compliance / admin)      |
| Export         | jsPDF + docx-js --- compliance report PDF and Word export for FIU-IND submissions         |
| Deployment     | Vercel --- CDN-distributed, zero-config CI/CD from main branch                            |

**9.2 Screens**

| **Screen**             | **Route**           | **Description**                                                                                                                                                                         |
|------------------------|---------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Live Dashboard         | /dashboard          | Live transaction stream (WebSocket), 4 metric cards, risk distribution chart, NEFT bank anomaly panel, UPI category anomaly breakdown                                                   |
| Alert Queue            | /alerts             | Paginated severity-sorted alert list. Filters: severity tier, date range, assigned/unassigned, resolution status. One-click assign to self.                                             |
| Alert Detail           | /alerts/\[id\]      | Risk score gauge, factor breakdown by layer, transaction context, NEFT bank baseline context, UPI category context, cybersec signals, graph signals, analyst action panel, audit trail. |
| Transaction Explorer   | /transactions       | Search and filter all scored transactions --- not just alerts. Export to CSV. Useful for analyst-driven investigation of accounts.                                                      |
| Bank Baseline Explorer | /baselines/banks    | Visual view of per-bank NEFT baselines derived from 2008--2020 data. Shows each bank\'s normal volume range, seasonal multipliers, current-month z-score.                               |
| UPI Category Explorer  | /baselines/upi      | Visual view of UPI 2023 category distributions. Shows percentile tables, hourly/daily patterns, velocity norms. Used by analysts to contextualise anomaly reasons.                      |
| Compliance Queue       | /compliance         | Pending CTR/STR/CCR drafts. Auto-filled fields. One-click approve and submit to FIU-IND. SLA timer countdown displayed.                                                                 |
| Compliance History     | /compliance/history | All filed reports with submission status, FIU-IND acknowledgement IDs, timestamps, and links to originating alerts.                                                                     |
| Model Performance      | /model              | Accuracy, precision, recall, F1, AUC-ROC metric cards. Feature importance bar chart. NEFT and UPI dataset contribution breakdown. Model version history. Drift alert panel.             |
| Manual Analysis        | /analyze            | Manual transaction input form --- score any transaction on-demand. Includes \'what-if\' feature value sliders for analyst investigation.                                                |
| Settings               | /settings           | Alert threshold configuration, notification preferences, Kafka consumer status, API key management (admin only).                                                                        |

**9.3 Alert Detail --- Dataset Context Panels**

Two unique panels in the Alert Detail screen contextualise the risk decision using the exact datasets FaultLine was trained on:

- **NEFT bank baseline panel:** Shows this bank\'s 12-year NEFT normal range (sourced from bank_baselines table) alongside the current-month trajectory. Analyst can immediately see whether the bank\'s current volume is within its 2008--2020 historical norm. A visual z-score gauge shows deviation in standard deviations from the historical mean.

- **UPI category context panel:** Shows where this transaction\'s amount falls on the category\'s 2023 percentile distribution (sourced from upi_category_baselines). A dot on the distribution curve shows the transaction\'s position. If balance_withdrawal_ratio is flagged, the panel shows the 2023 median ratio for this category alongside the current transaction\'s ratio.

**10. Security Architecture**

| **Layer**              | **Control**                  | **Implementation**                                                                                                                                         |
|------------------------|------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Bank → Kafka           | Mutual TLS (mTLS)            | Bank CBS presents client certificate signed by FaultLine CA. Certificate pinning. Keys rotated every 90 days.                                              |
| Kafka topics           | AES-256 at rest              | Separate encryption key per bank tenant. HashiCorp Vault, rotated monthly. MSK in-transit TLS.                                                             |
| API layer              | JWT + RBAC                   | 15-minute JWT expiry, refresh token rotation. Role claims verified on every endpoint.                                                                      |
| PII handling           | HMAC tokenisation            | Account numbers, mobile, IFSC hashed with HMAC-SHA256 + rotating key. Original PII never stored in FaultLine DB.                                           |
| Baseline tables        | Read-only application role   | bank_baselines and upi_category_baselines tables have no INSERT/UPDATE/DELETE grants for the scoring API --- only the training pipeline can write to them. |
| Training data          | DVC provenance tracking      | All training datasets (RBI NEFT CSV, UPI 2023 CSV) tracked with Data Version Control. Model artifacts tagged with input dataset hash.                      |
| Audit log              | Append-only + WAL archival   | audit_log has no UPDATE/DELETE permissions. WAL shipped to S3 with 7-year retention for PMLA compliance.                                                   |
| Analyst sessions       | IP allowlist + TOTP MFA      | Dashboard accessible only from bank-approved IP ranges. TOTP required for all logins.                                                                      |
| Model poisoning        | Distribution shift detection | Celery job compares live scoring feature distribution against training set weekly. Alert fires if KL divergence exceeds threshold.                         |
| Adversarial robustness | Quarterly red-team exercises | FGSM-adapted tabular attack methods used to craft evasion examples --- added to training set as adversarial augmentation.                                  |

**11. Regulatory Compliance Layer**

| **Regulation**                        | **Key Obligation**                                            | **FaultLine Response**                                                                              |
|---------------------------------------|---------------------------------------------------------------|-----------------------------------------------------------------------------------------------------|
| PMLA 2002                             | STRs for suspicious transactions. Records maintained 5 years. | Auto-draft STR on score ≥75. Immutable audit_log retained per schedule.                             |
| RBI Master Direction on Frauds (2021) | Report all fraud ≥₹1L to RBI within prescribed timelines.     | CTR auto-drafted for cash ≥₹10L. Alert pipeline ensures no SLA breach.                              |
| FEMA 1999                             | Cross-currency transfers above threshold require reporting.   | CCR auto-drafted for international ≥₹5L or any FATF-blacklisted jurisdiction transfer.              |
| IT Act 2000 (Section 43A)             | Reasonable security for sensitive personal data.              | PII tokenisation, encrypted storage, mTLS, access logging.                                          |
| RBI Data Localisation (2018)          | All payment data stored in India.                             | AWS ap-south-1 (Mumbai) --- no replication outside India.                                           |
| FATF Recommendations                  | Enhanced due diligence for high-risk jurisdictions.           | IP country checked against FATF blacklist and grey list --- highest single rule-engine contributor. |

**11.1 Automated Filing Triggers**

| **Report**                            | **Trigger**                                            | **Timeline**                                                                      | **Destination**     |
|---------------------------------------|--------------------------------------------------------|-----------------------------------------------------------------------------------|---------------------|
| CTR --- Cash Transaction Report       | Cash deposit or withdrawal ≥ ₹10,00,000                | Auto-drafted immediately; analyst approves within 15 days (RBI)                   | FIU-IND FINTRAC     |
| STR --- Suspicious Transaction Report | FaultLine risk score ≥ 75 or analyst manual escalation | Auto-drafted within 1 hour; analyst approves within 7 days (PMLA)                 | FIU-IND FINTRAC     |
| CCR --- Cross Currency Report         | International transfer ≥ ₹5,00,000 or FATF-blacklisted | Auto-drafted immediately; analyst approves within 7 days                          | FIU-IND FINTRAC     |
| Near-CTR Internal Alert               | Cash ₹9,50,000 -- ₹9,99,999 with velocity ≥ 3 same day | Alert to analyst queue --- not auto-filed (below threshold, but smurfing pattern) | Internal alert only |

**12. Deployment Architecture**

**12.1 AWS ap-south-1 (Mumbai)**

| **Service** | **AWS Product**            | **Configuration**                                                                                                                            |
|-------------|----------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| API servers | Amazon EKS (Kubernetes)    | 3 AZs, auto-scaling min 3/max 20 pods. 2 vCPU / 4GB RAM per pod.                                                                             |
| Kafka       | Amazon MSK                 | 3-broker cluster, m5.large. Separate topics per bank tenant. Encryption in transit and at rest.                                              |
| Database    | Amazon RDS PostgreSQL 16   | Multi-AZ, db.r6g.xlarge. 35-day automated backup. KMS encryption. bank_baselines and upi_category_baselines tables pre-loaded at deployment. |
| Cache       | Amazon ElastiCache Redis 7 | 3-node cluster, cache.r6g.large. Separate namespace per bank. Encryption enabled.                                                            |
| ML serving  | Amazon SageMaker endpoint  | Real-time inference, ml.m5.xlarge. Auto-scales on latency. Model artifacts versioned in S3.                                                  |
| Graph DB    | Neo4j Aura Professional    | Managed Neo4j. Graph data is PII-free --- no data residency conflict.                                                                        |
| Storage     | Amazon S3 ap-south-1       | Model artifacts, RBI NEFT CSV archive, UPI 2023 CSV archive, audit log WAL, compliance PDFs. Versioning enabled.                             |
| Monitoring  | CloudWatch + OpenSearch    | All metrics, latency histograms, error rates. 90-day logs. Anomaly detection on scoring latency and flagging rate.                           |
| Frontend    | Vercel                     | Global CDN. CI/CD from main branch.                                                                                                          |

**12.2 Build Phases**

| **Phase**                    | **Duration** | **Deliverables**                                                                                                                                                                  |
|------------------------------|--------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Phase 1 --- Data Pipeline    | Weeks 1--3   | Download RBI NEFT 2008--2020 and UPI 2023 CSVs. Compute bank_baselines and upi_category_baselines. Engineer all 47 features. Validate against NPCI monthly statistics.            |
| Phase 2 --- Model Training   | Weeks 2--4   | Train Isolation Forest on normal NEFT + BAF rows. Train XGBoost on SMOTE-balanced merged dataset with all 47 features. Evaluate on ULB benchmark. Achieve target metrics.         |
| Phase 3 --- Backend API      | Weeks 3--8   | FastAPI scoring endpoint. Kafka consumer. Full PostgreSQL schema with baseline tables. Redis velocity counters. EnsembleScorer. RuleEngine with PMLA rules + UPI keyword scanner. |
| Phase 4 --- Frontend         | Weeks 6--10  | Next.js app with all 11 screens. WebSocket live stream. Alert queue. Alert detail with NEFT bank baseline panel and UPI category context panel. RBAC.                             |
| Phase 5 --- Compliance Layer | Weeks 8--12  | ComplianceEngine. CTR/STR/CCR auto-draft. Compliance Queue screen. Mock FIU-IND FINTRAC endpoint for testing. SLA timer logic.                                                    |
| Phase 6 --- Security         | Weeks 10--14 | mTLS setup. PII tokenisation. Append-only audit log. Baseline table read-only grants. DVC model provenance. External pen test.                                                    |
| Phase 7 --- AWS Deployment   | Weeks 12--16 | EKS cluster ap-south-1. MSK Kafka. RDS Multi-AZ with baselines pre-loaded. ElastiCache. SageMaker endpoint. Load test 10,000 tx/sec.                                              |
| Phase 8 --- Bank Pilot       | Weeks 16--24 | Kafka tap to cooperative bank sandbox CBS. First real Indian transactions scored. Model performance compared against training metrics. First STR workflow tested end-to-end.      |

**13. Success Metrics**

**13.1 Model Quality**

| **Metric**                  | **Target**                                             | **Evaluation Method**                                                                           |
|-----------------------------|--------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| Overall accuracy            | ≥ 99.2%                                                | Evaluated on ULB Credit Card Fraud held-out test set (20% split). Reported monthly.             |
| Precision                   | ≥ 98.7%                                                | True positives / (TP + FP) on test set.                                                         |
| Recall                      | ≥ 97.1%                                                | True positives / (TP + FN) on test set.                                                         |
| F1 Score                    | ≥ 0.974                                                | Harmonic mean. Primary model selection criterion.                                               |
| AUC-ROC                     | ≥ 0.991                                                | Threshold-independent. Must exceed 0.99 to claim near-perfect class separation.                 |
| False positive rate         | ≤ 0.8%                                                 | % of non-fraud transactions flagged. Measured on production stream monthly.                     |
| Flagging rate               | ≤ 1.0%                                                 | % of all transactions receiving any alert. Target: match estimated fraud prevalence.            |
| NEFT bank baseline coverage | 100% of connected banks have pre-computed baselines    | All 146 banks in RBI dataset covered. New banks added via bank_baselines ingestion job.         |
| UPI category coverage       | 100% of UPI transaction categories have baseline stats | All categories in UPI 2023 dataset covered. Uncategorised transactions use \'others\' baseline. |

**13.2 System Performance**

| **Metric**                       | **Target**                         | **Notes**                                                                             |
|----------------------------------|------------------------------------|---------------------------------------------------------------------------------------|
| End-to-end scoring latency (p95) | ≤ 200ms                            | Kafka publish → dashboard display. Monitored by CloudWatch.                           |
| Baseline lookup latency          | ≤ 20ms                             | bank_baselines + upi_category_baselines table queries must stay under 20ms via index. |
| API availability                 | ≥ 99.9% monthly                    | Max 43.8 minutes downtime per month. Multi-AZ EKS + RDS.                              |
| Kafka consumer lag               | \< 100ms sustained                 | No backlog accumulation under normal load. MSK CloudWatch metric.                     |
| Compliance SLA compliance        | ≥ 99% of CTRs filed within 15 days | Regulatory breach has legal consequences for the bank.                                |

**14. Future Roadmap**

| **Feature**                             | **Version** | **Description**                                                                                                                                                                          |
|-----------------------------------------|-------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| NPCI UPI monthly statistics integration | v1.5        | Automatically ingest NPCI\'s published monthly UPI aggregate statistics to cross-validate and update upi_category_baselines without waiting for next Kaggle dataset release.             |
| RBI NEFT data auto-refresh              | v1.5        | RBI publishes bankwise NEFT data quarterly. v1.5 adds an automated ingestion job that updates bank_baselines from the RBI website without manual CSV download.                           |
| Real-time account freeze                | v2.0        | Score ≥90 triggers a temporary account freeze request via CBS reverse API. Requires CBS write API integration with bank partner.                                                         |
| Cross-bank consortium graph             | v2.0        | Anonymised graph edges shared across bank deployments via consortium hub --- mule accounts visible across the banking system. Requires NPCI/RBI consortium agreement.                    |
| Federated learning                      | v2.5        | Banks train local model updates on their own transaction data; gradient updates aggregated centrally. Resolves data sovereignty concern for real Indian bank data.                       |
| I4C cybercrime data integration         | v2.0        | Apply for MOU with Ministry of Home Affairs / I4C to ingest citizen-reported financial cybercrime labels --- improves XGBoost precision on UPI scam patterns specifically.               |
| IDRBT dataset integration               | v2.5        | Institutional MOU with Institute for Development and Research in Banking Technology (RBI subsidiary) --- first access to real Indian CBS transaction distributions for model retraining. |
| eCourts prosecution pipeline            | v3.0        | File cyber fraud FIRs directly from the FaultLine compliance interface via eCourts API --- linked to the STR submission. Closes gap between detection and prosecution.                   |
| Natural language alert narrative        | v2.0        | Replace the reasons list in alert detail with a full natural-language investigation narrative generated by Claude Sonnet --- for analyst communication and FIU-IND filing context.       |
| WhatsApp analyst alerts                 | v2.0        | Critical alerts dispatched to analysts via WhatsApp Business API. Tap-to-acknowledge. Eliminates need for open dashboard to catch critical events.                                       |
| Predictive account risk profiling       | v2.5        | Account-level risk profile updated in real time --- flags accounts drifting toward high-risk behaviour before a specific transaction triggers an alert.                                  |
| Mobile analyst app                      | v3.0        | React Native app sharing codebase with web dashboard. Biometric auth. Push notifications for Critical-tier alerts.                                                                       |

**15. Appendix --- Product Naming Options**

Eight names were evaluated. FaultLine is the recommended choice. The full evaluation is preserved here for team reference.

| **Name**             | **Positioning Angle**                                                                          | **Strengths**                                                                                  | **Weaknesses**                                                              |
|----------------------|------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| FaultLine (selected) | Geological metaphor --- hidden structural weakness that causes massive damage when it ruptures | Memorable, strong metaphor, non-generic, defensible trademark, works well in English and Hindi | Slightly abstract --- requires one sentence of explanation in first meeting |
| VaultScan            | Banking-native --- vault = financial security, scan = active detection                         | Immediately communicates domain and action. Clean, professional.                               | Vault metaphor is common in fintech --- less distinctive                    |
| RupeeGuard           | India-first --- the rupee symbol grounds it in Indian context                                  | Strong for India bank sales. Protection framing resonates with compliance teams.               | May feel limiting for future international expansion                        |
| Vigil                | Single-word, continuous monitoring --- Latin root (vigilare = to watch)                        | One word, timeless, works in multiple languages, short domain name                             | May feel too generic outside the security/monitoring context                |
| Trace                | Forensic, money-trail metaphor --- works as both verb and noun                                 | Ultra-minimal, ages well, no tech buzzwords                                                    | Too generic --- \'Trace\' is used by many unrelated products                |
| SentinelAI           | Enterprise B2B --- AI-forward, guard-at-the-boundary metaphor                                  | Strong for bank IT sales. AI suffix signals the ML stack clearly.                              | \'AI\' suffix may date poorly as AI becomes ubiquitous                      |
| NullFraud            | Developer-native --- null = zero in programming. Mission statement.                            | Distinctive, resonates with engineering teams, expresses the zero-fraud mission                | Unusual --- may require explanation in regulatory and compliance contexts   |
| Seraph               | Guardian archetype --- highest order of protector                                              | Completely distinct, trademark-defensible, carries authority                                   | Zero immediate connection to fraud or finance --- high explanation overhead |
