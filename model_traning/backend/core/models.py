
from enum import Enum
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class TxType(str, Enum):
    IMPS = "IMPS"
    NEFT = "NEFT"
    RTGS = "RTGS"
    UPI = "UPI"
    CASH_DEPOSIT = "CASH_DEPOSIT"
    CASH_WITHDRAWAL = "CASH_WITHDRAWAL"
    INTERNATIONAL_WIRE = "INTERNATIONAL_WIRE"

class UPICategory(str, Enum):
    groceries = "groceries"
    utilities = "utilities"
    transportation = "transportation"
    entertainment = "entertainment"
    healthcare = "healthcare"
    education = "education"
    transfer = "transfer"
    others = "others"

class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

class AlertStatus(str, Enum):
    open = "open"
    assigned = "assigned"
    resolved = "resolved"
    escalated = "escalated"

class AlertResolution(str, Enum):
    confirmed_fraud = "confirmed_fraud"
    false_positive = "false_positive"
    under_investigation = "under_investigation"
    escalated_str = "escalated_str"

class TransactionInput(BaseModel):
    tx_id: str
    bank_id: str
    account_id: str
    recipient_id: str
    amount_paise: int           # always in paise — divide by 100 for rupees
    tx_type: TxType
    upi_category: Optional[UPICategory] = None
    tx_timestamp: datetime
    hour_of_day: int            # 0–23
    ip_country: str
    device_fingerprint: str
    note: Optional[str] = ""
    account_balance_paise: int
    is_international: bool = False

class FactorContribution(BaseModel):
    name: str
    contribution: int           # 0–100
    value: str
    layer: str                  # "rule", "isolation_forest", "xgboost", "graph"

class RiskResult(BaseModel):
    tx_id: str
    final_score: int            # 0–100
    risk_level: RiskLevel
    rule_score: float
    iso_score: float
    xgb_probability: float
    graph_bonus: float
    factors: List[FactorContribution]
    reasons: List[str]
    model_version: str
    scored_at: datetime

class BankBaseline(BaseModel):
    bank_id: str
    bank_name: str
    bank_type: str              # PSU / Private / Cooperative / RRB / Foreign
    outward_vol_mean: float
    outward_vol_std: float
    outward_val_mean: float
    outward_val_std: float
    seasonal_multipliers: List[float]       # exactly 12 values
    inward_outward_ratio_p95: float
    last_updated: datetime

class UPICategoryBaseline(BaseModel):
    category: str
    amount_p25: float
    amount_p50: float
    amount_p75: float
    amount_p95: float
    amount_p99: float
    hourly_distribution: List[float]        # exactly 24 values
    daily_distribution: List[float]         # exactly 7 values, Mon=0
    median_balance_ratio: float
    velocity_median_per_hour: float
    velocity_p99_per_hour: float
    scam_note_keywords: List[str]