from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────

class TxType(str, Enum):
    IMPS = "IMPS"
    NEFT = "NEFT"
    RTGS = "RTGS"
    UPI = "UPI"
    CASH_DEPOSIT = "CASH_DEPOSIT"
    CASH_WITHDRAWAL = "CASH_WITHDRAWAL"
    INTERNATIONAL_WIRE = "INTERNATIONAL_WIRE"


class UPICategory(str, Enum):
    GROCERIES = "groceries"
    UTILITIES = "utilities"
    TRANSPORTATION = "transportation"
    ENTERTAINMENT = "entertainment"
    HEALTHCARE = "healthcare"
    EDUCATION = "education"
    TRANSFER = "transfer"
    OTHERS = "others"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, Enum):
    OPEN = "open"
    ASSIGNED = "assigned"
    RESOLVED = "resolved"
    ESCALATED = "escalated"


class AlertResolution(str, Enum):
    CONFIRMED_FRAUD = "confirmed_fraud"
    FALSE_POSITIVE = "false_positive"
    UNDER_INVESTIGATION = "under_investigation"
    ESCALATED_STR = "escalated_str"


class ComplianceReportType(str, Enum):
    CTR = "CTR"
    STR = "STR"
    CCR = "CCR"


class ComplianceReportStatus(str, Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    SUBMITTED = "submitted"
    ACKNOWLEDGED = "acknowledged"
    REJECTED = "rejected"


# ── Transaction input ──────────────────────────────────

class TransactionInput(BaseModel):
    tx_id: str
    bank_id: str
    account_id: str
    recipient_id: str
    amount_paise: int = Field(..., gt=0)  # always paise, never rupees
    tx_type: TxType
    upi_category: Optional[UPICategory] = None
    tx_timestamp: datetime
    hour_of_day: int = Field(..., ge=0, le=23)
    ip_country: Optional[str] = Field(None, max_length=2)
    device_fingerprint: Optional[str] = None
    note: Optional[str] = Field(None, max_length=500)
    account_balance_paise: Optional[int] = None
    is_international: bool = False

    @property
    def amount_rupees(self) -> float:
        return self.amount_paise / 100


# ── Scoring output ──────────────────────────────────────

class FactorContribution(BaseModel):
    name: str
    contribution: int = Field(..., ge=0, le=100)
    value: str
    layer: str  # "rule" | "isolation_forest" | "xgboost" | "graph"


class RiskResult(BaseModel):
    tx_id: str
    final_score: int = Field(..., ge=0, le=100)
    risk_level: RiskLevel
    rule_score: int
    iso_score: float
    xgb_probability: float
    graph_bonus: int
    factors: List[FactorContribution]
    reasons: List[str]
    model_version: str
    scored_at: datetime


# ── Alert models ────────────────────────────────────────

class AlertSummary(BaseModel):
    alert_id: UUID
    tx_id: str
    severity: RiskLevel
    status: AlertStatus
    final_score: int
    amount_rupees: float
    tx_type: TxType
    bank_id: str
    created_at: datetime
    assigned_to: Optional[UUID] = None


class AlertDetail(AlertSummary):
    risk_result: RiskResult
    audit_trail: List[dict] = []


class AlertResolveRequest(BaseModel):
    resolution: AlertResolution
    notes: Optional[str] = None


# ── Baseline models ─────────────────────────────────────

class BankBaseline(BaseModel):
    bank_id: str
    bank_name: str
    bank_type: str
    outward_vol_mean: float
    outward_vol_std: float
    outward_val_mean: float
    outward_val_std: float
    seasonal_multipliers: List[float]  # 12 values, index 0 = January
    inward_outward_ratio_p95: float
    last_updated: datetime


class UPICategoryBaseline(BaseModel):
    category: UPICategory
    amount_p25: float
    amount_p50: float
    amount_p75: float
    amount_p95: float
    amount_p99: float
    hourly_distribution: List[float]   # 24 values
    daily_distribution: List[float]    # 7 values (Mon–Sun)
    median_balance_ratio: float
    velocity_median_per_hour: float
    velocity_p99_per_hour: float
    scam_note_keywords: List[str]


# ── Compliance models ───────────────────────────────────

class ComplianceDraft(BaseModel):
    report_id: UUID
    report_type: ComplianceReportType
    status: ComplianceReportStatus
    tx_id: str
    alert_id: Optional[UUID] = None
    trigger_reason: str
    draft_data: dict
    sla_deadline: datetime
    created_at: datetime
