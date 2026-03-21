# Compliance

## Auto-Triggered Reports

| Report | Trigger | SLA | Destination |
|--------|---------|-----|-------------|
| CTR (Cash Transaction Report) | Cash ≥ ₹10,00,000 | 15 days (RBI) | FIU-IND FINTRAC |
| STR (Suspicious Transaction Report) | Risk score ≥ 75 | 7 days (PMLA) | FIU-IND FINTRAC |
| CCR (Cross Currency Report) | International ≥ ₹5,00,000 | 7 days (FEMA) | FIU-IND FINTRAC |

## Workflow

1. Compliance engine evaluates every scored transaction
2. If trigger met → draft created with status `draft`
3. Analyst/supervisor reviews in Compliance Queue screen
4. On approval → submitted to FIU-IND FINTRAC gateway
5. Acknowledgement stored → audit_log updated → SLA timer closed

## Regulatory Framework

- **PMLA 2002** — STR filing obligations
- **RBI Master Direction on Frauds (2021)** — CTR thresholds and timelines
- **FEMA 1999** — Cross-currency reporting
- **IT Act 2000 (S.43A)** — Data security obligations
- **RBI Data Localisation (2018)** — All data in AWS ap-south-1 (Mumbai)
- **FATF Recommendations** — Enhanced due diligence for blacklisted jurisdictions
