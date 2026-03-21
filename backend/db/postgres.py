from datetime import datetime
from typing import AsyncGenerator
from uuid import uuid4

from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey,
    Integer, String, Text, BigInteger, SmallInteger
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from config import settings


# ── Engine ─────────────────────────────────────────────

engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    echo=(settings.APP_ENV == "development"),
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


# ── Base ───────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


# ── Tables ─────────────────────────────────────────────

class Transaction(Base):
    __tablename__ = "transactions"
    tx_id             = Column(String, primary_key=True)
    bank_id           = Column(String, nullable=False, index=True)
    account_id        = Column(String, nullable=False, index=True)
    recipient_id      = Column(String, nullable=False)
    amount_paise      = Column(BigInteger, nullable=False)
    tx_type           = Column(String, nullable=False)
    upi_category      = Column(String, nullable=True)
    tx_timestamp      = Column(DateTime, nullable=False, index=True)
    hour_of_day       = Column(SmallInteger, nullable=False)
    ip_country        = Column(String(2), nullable=True)
    device_fingerprint = Column(String, nullable=True)
    note              = Column(Text, nullable=True)
    is_international  = Column(Boolean, default=False)
    created_at        = Column(DateTime, default=datetime.utcnow)


class RiskScore(Base):
    __tablename__ = "risk_scores"
    score_id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    tx_id            = Column(String, ForeignKey("transactions.tx_id"), nullable=False, index=True)
    final_score      = Column(SmallInteger, nullable=False)
    risk_level       = Column(String, nullable=False)
    rule_score       = Column(SmallInteger, nullable=False)
    iso_score        = Column(Float, nullable=False)
    xgb_probability  = Column(Float, nullable=False)
    graph_bonus      = Column(SmallInteger, nullable=False)
    factor_breakdown = Column(JSONB, nullable=False)
    reasons          = Column(JSONB, nullable=False)
    model_version    = Column(String, nullable=False)
    scored_at        = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"
    alert_id    = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    tx_id       = Column(String, ForeignKey("transactions.tx_id"), nullable=False, index=True)
    score_id    = Column(UUID(as_uuid=True), ForeignKey("risk_scores.score_id"), nullable=True)
    severity    = Column(String, nullable=False, index=True)
    status      = Column(String, nullable=False, default="open", index=True)
    assigned_to = Column(UUID(as_uuid=True), nullable=True)
    resolution  = Column(String, nullable=True)
    analyst_notes = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow, index=True)


class AuditLog(Base):
    __tablename__ = "audit_log"
    log_id      = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    entity_type = Column(String, nullable=False)
    entity_id   = Column(String, nullable=False)
    actor_type  = Column(String, nullable=False)
    actor_id    = Column(String, nullable=True)
    action      = Column(String, nullable=False)
    log_metadata = Column(JSONB, nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow, index=True)


class BankBaselineDB(Base):
    __tablename__ = "bank_baselines"
    bank_id                  = Column(String, primary_key=True)
    bank_name                = Column(String, nullable=False)
    bank_type                = Column(String, nullable=False)
    outward_vol_mean         = Column(Float, nullable=False)
    outward_vol_std          = Column(Float, nullable=False)
    outward_val_mean         = Column(Float, nullable=False)
    outward_val_std          = Column(Float, nullable=False)
    seasonal_multipliers     = Column(JSONB, nullable=False)
    inward_outward_ratio_p95 = Column(Float, nullable=False)
    last_updated             = Column(DateTime, default=datetime.utcnow)


class UPICategoryBaselineDB(Base):
    __tablename__ = "upi_category_baselines"
    category                 = Column(String, primary_key=True)
    amount_p25               = Column(Float, nullable=False)
    amount_p50               = Column(Float, nullable=False)
    amount_p75               = Column(Float, nullable=False)
    amount_p95               = Column(Float, nullable=False)
    amount_p99               = Column(Float, nullable=False)
    hourly_distribution      = Column(JSONB, nullable=False)
    daily_distribution       = Column(JSONB, nullable=False)
    median_balance_ratio     = Column(Float, nullable=False)
    velocity_median_per_hour = Column(Float, nullable=False)
    velocity_p99_per_hour    = Column(Float, nullable=False)
    scam_note_keywords       = Column(JSONB, nullable=False)


class ComplianceReport(Base):
    __tablename__ = "compliance_reports"
    report_id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    report_type            = Column(String, nullable=False)
    status                 = Column(String, nullable=False, default="draft")
    tx_id                  = Column(String, ForeignKey("transactions.tx_id"), nullable=False)
    alert_id               = Column(UUID(as_uuid=True), nullable=True)
    trigger_reason         = Column(Text, nullable=False)
    draft_data             = Column(JSONB, nullable=False)
    sla_deadline           = Column(DateTime, nullable=False)
    submitted_at           = Column(DateTime, nullable=True)
    fiu_acknowledgement_id = Column(String, nullable=True)
    created_at             = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"
    user_id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email           = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    role            = Column(String, nullable=False, default="analyst")
    bank_id         = Column(String, nullable=False)
    is_active       = Column(Boolean, default=True)
    created_at      = Column(DateTime, default=datetime.utcnow)


# ── Init ───────────────────────────────────────────────

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
