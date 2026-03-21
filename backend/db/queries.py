from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import and_, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.models import AlertSummary, RiskLevel, RiskResult, TransactionInput
from core.model_runtime import load_runtime_config
from db.postgres import (
    Alert,
    AuditLog,
    BankBaselineDB,
    ComplianceReport,
    RiskScore,
    Transaction,
    UPICategoryBaselineDB,
)


def _to_dict(model_obj) -> dict[str, Any]:
    data = {k: v for k, v in vars(model_obj).items() if not k.startswith("_sa_")}
    return data


async def save_transaction(db: AsyncSession, tx: TransactionInput) -> None:
    existing = await db.get(Transaction, tx.tx_id)
    if existing:
        return
    db.add(
        Transaction(
            tx_id=tx.tx_id,
            bank_id=tx.bank_id,
            account_id=tx.account_id,
            recipient_id=tx.recipient_id,
            amount_paise=tx.amount_paise,
            tx_type=tx.tx_type.value,
            upi_category=tx.upi_category.value if tx.upi_category else None,
            tx_timestamp=tx.tx_timestamp,
            hour_of_day=tx.hour_of_day,
            ip_country=tx.ip_country,
            device_fingerprint=tx.device_fingerprint,
            note=tx.note,
            is_international=tx.is_international,
        )
    )
    await db.flush()


async def save_score(db: AsyncSession, tx_id: str, result: RiskResult) -> UUID:
    score = RiskScore(
        tx_id=tx_id,
        final_score=result.final_score,
        risk_level=result.risk_level.value,
        rule_score=result.rule_score,
        iso_score=result.iso_score,
        xgb_probability=result.xgb_probability,
        graph_bonus=result.graph_bonus,
        factor_breakdown=[f.model_dump() for f in result.factors],
        reasons=result.reasons,
        model_version=result.model_version,
        scored_at=result.scored_at,
    )
    db.add(score)
    await db.flush()
    return score.score_id


def _severity_from_score(score: int) -> str:
    runtime = load_runtime_config()
    if score >= runtime.threshold_critical:
        return RiskLevel.CRITICAL.value
    if score >= runtime.threshold_high:
        return RiskLevel.HIGH.value
    if score >= runtime.threshold_medium:
        return RiskLevel.MEDIUM.value
    return RiskLevel.LOW.value


async def create_alert(db: AsyncSession, tx: TransactionInput, result: RiskResult) -> UUID:
    score_row = await db.execute(
        select(RiskScore).where(RiskScore.tx_id == tx.tx_id).order_by(desc(RiskScore.scored_at)).limit(1)
    )
    score = score_row.scalar_one_or_none()
    alert = Alert(
        tx_id=tx.tx_id,
        score_id=score.score_id if score else None,
        severity=_severity_from_score(result.final_score),
        status="open",
    )
    db.add(alert)
    await db.flush()
    return alert.alert_id


async def get_alert(db: AsyncSession, alert_id: UUID, bank_id: str | None = None) -> dict[str, Any] | None:
    query = (
        select(Alert, Transaction, RiskScore)
        .join(Transaction, Transaction.tx_id == Alert.tx_id)
        .join(RiskScore, RiskScore.score_id == Alert.score_id, isouter=True)
        .where(Alert.alert_id == alert_id)
    )
    if bank_id:
        query = query.where(Transaction.bank_id == bank_id)
    row = await db.execute(query)
    data = row.first()
    if not data:
        return None
    alert, tx, score = data

    audit_rows = await db.execute(
        select(AuditLog).where(and_(AuditLog.entity_type == "alert", AuditLog.entity_id == str(alert.alert_id)))
    )
    audit = [a.__dict__ for a in audit_rows.scalars().all()]
    for entry in audit:
        entry.pop("_sa_instance_state", None)

    risk_payload = {
        "tx_id": tx.tx_id,
        "final_score": score.final_score if score else 0,
        "risk_level": score.risk_level if score else "low",
        "rule_score": score.rule_score if score else 0,
        "iso_score": score.iso_score if score else 0.0,
        "xgb_probability": score.xgb_probability if score else 0.0,
        "graph_bonus": score.graph_bonus if score else 0,
        "factors": score.factor_breakdown if score else [],
        "reasons": score.reasons if score else [],
        "model_version": score.model_version if score else "unavailable",
        "scored_at": (score.scored_at or datetime.utcnow()).isoformat(),
    }

    return {
        "alert_id": str(alert.alert_id),
        "tx_id": tx.tx_id,
        "severity": alert.severity,
        "status": alert.status,
        "final_score": score.final_score if score else 0,
        "amount_rupees": tx.amount_paise / 100.0,
        "tx_type": tx.tx_type,
        "bank_id": tx.bank_id,
        "created_at": alert.created_at.isoformat(),
        "assigned_to": str(alert.assigned_to) if alert.assigned_to else None,
        "risk_result": risk_payload,
        "audit_trail": audit,
        "upi_category": tx.upi_category,
    }


async def list_alerts(
    db: AsyncSession,
    bank_id: str,
    severity: str | None,
    status: str | None,
    page: int,
    page_size: int,
) -> list[dict[str, Any]]:
    query = (
        select(Alert, Transaction, RiskScore)
        .join(Transaction, Transaction.tx_id == Alert.tx_id)
        .join(RiskScore, RiskScore.score_id == Alert.score_id, isouter=True)
        .where(Transaction.bank_id == bank_id)
        .order_by(desc(Alert.created_at))
    )
    if severity:
        query = query.where(Alert.severity == severity)
    if status:
        query = query.where(Alert.status == status)

    query = query.offset((max(page, 1) - 1) * page_size).limit(page_size)
    rows = (await db.execute(query)).all()

    results: list[dict[str, Any]] = []
    for alert, tx, score in rows:
        results.append(
            AlertSummary(
                alert_id=alert.alert_id,
                tx_id=tx.tx_id,
                severity=alert.severity,
                status=alert.status,
                final_score=score.final_score if score else 0,
                amount_rupees=tx.amount_paise / 100.0,
                tx_type=tx.tx_type,
                bank_id=tx.bank_id,
                created_at=alert.created_at,
                assigned_to=alert.assigned_to,
            ).model_dump(mode="json")
        )
    return results


async def resolve_alert(
    db: AsyncSession, alert_id: UUID, resolution: str, notes: str | None, analyst_id: str
) -> None:
    await db.execute(
        update(Alert)
        .where(Alert.alert_id == alert_id)
        .values(status="resolved", resolution=resolution, analyst_notes=notes, resolved_at=datetime.utcnow())
    )
    await write_audit_log(
        db,
        entity_type="alert",
        entity_id=str(alert_id),
        actor_type="analyst",
        actor_id=analyst_id,
        action="resolved",
        metadata={"resolution": resolution, "notes": notes or ""},
    )


async def get_account_enrichment(
    db: AsyncSession, account_id: str, bank_id: str, upi_category: str | None
) -> dict[str, Any]:
    tx_stats = await db.execute(
        select(
            func.count(Transaction.tx_id),
            func.avg(Transaction.amount_paise),
            func.max(Transaction.tx_timestamp),
        ).where(and_(Transaction.account_id == account_id, Transaction.bank_id == bank_id))
    )
    count, avg_amount_paise, _ = tx_stats.one()

    bank = (await db.execute(select(BankBaselineDB).where(BankBaselineDB.bank_id == bank_id))).scalar_one_or_none()
    upi = None
    if upi_category:
        upi = (
            await db.execute(select(UPICategoryBaselineDB).where(UPICategoryBaselineDB.category == upi_category))
        ).scalar_one_or_none()

    enrichment: dict[str, Any] = {
        "account_age_days": 365 if count == 0 else min(3650, 30 + int(count)),
        "amount_avg_30d_rupees": float((avg_amount_paise or 100000) / 100),
        "amount_avg_90d_rupees": float((avg_amount_paise or 100000) / 100),
        "avg_monthly_balance_rupees": 50000.0,
        "recipient_is_known": count > 0,
        "bank_type": bank.bank_type if bank else "Private",
        "bank_outward_vol_mean": bank.outward_vol_mean if bank else 1000.0,
        "bank_outward_vol_std": bank.outward_vol_std if bank else 100.0,
        "bank_outward_val_mean": bank.outward_val_mean if bank else 1000.0,
        "bank_outward_val_std": bank.outward_val_std if bank else 100.0,
        "bank_inward_outward_ratio_p95": bank.inward_outward_ratio_p95 if bank else 1.0,
        "seasonal_multipliers": bank.seasonal_multipliers if bank else [1.0] * 12,
    }

    if upi:
        enrichment.update(
            {
                "category_amount_p95": upi.amount_p95,
                "category_amount_percentile": 0.5,
                "category_hourly_distribution": upi.hourly_distribution,
                "category_daily_distribution": upi.daily_distribution,
                "velocity_p99_per_hour": upi.velocity_p99_per_hour,
            }
        )
    return enrichment


async def list_scored_transactions(
    db: AsyncSession,
    bank_id: str,
    query: str | None,
    risk_level: str | None,
    flagged_only: bool,
    page: int,
    page_size: int,
) -> list[dict[str, Any]]:
    runtime = load_runtime_config()
    q = (
        select(Transaction, RiskScore)
        .join(RiskScore, RiskScore.tx_id == Transaction.tx_id, isouter=True)
        .where(Transaction.bank_id == bank_id)
        .order_by(desc(Transaction.tx_timestamp))
    )

    if query:
        like = f"%{query}%"
        q = q.where((Transaction.tx_id.ilike(like)) | (Transaction.account_id.ilike(like)))
    if risk_level and risk_level != "all":
        q = q.where(RiskScore.risk_level == risk_level)
    if flagged_only:
        q = q.where(RiskScore.final_score >= runtime.threshold_high)

    q = q.offset((max(page, 1) - 1) * page_size).limit(page_size)
    rows = (await db.execute(q)).all()

    return [
        {
            "tx_id": tx.tx_id,
            "account_id": tx.account_id,
            "bank_id": tx.bank_id,
            "amount_rupees": tx.amount_paise / 100.0,
            "tx_type": tx.tx_type,
            "final_score": score.final_score if score else 0,
            "risk_level": score.risk_level if score else "low",
            "flagged": bool(score and score.final_score >= runtime.threshold_high),
            "tx_timestamp": tx.tx_timestamp.isoformat(),
        }
        for tx, score in rows
    ]


async def get_bank_baseline(db: AsyncSession, bank_id: str) -> dict[str, Any] | None:
    bank = (await db.execute(select(BankBaselineDB).where(BankBaselineDB.bank_id == bank_id))).scalar_one_or_none()
    return _to_dict(bank) if bank else None


async def list_bank_baselines(db: AsyncSession) -> list[dict[str, Any]]:
    rows = (await db.execute(select(BankBaselineDB).order_by(BankBaselineDB.bank_name))).scalars().all()
    return [_to_dict(r) for r in rows]


async def get_upi_baseline(db: AsyncSession, category: str) -> dict[str, Any] | None:
    row = (
        await db.execute(select(UPICategoryBaselineDB).where(UPICategoryBaselineDB.category == category))
    ).scalar_one_or_none()
    return _to_dict(row) if row else None


async def list_upi_baselines(db: AsyncSession) -> list[dict[str, Any]]:
    rows = (await db.execute(select(UPICategoryBaselineDB).order_by(UPICategoryBaselineDB.category))).scalars().all()
    return [_to_dict(r) for r in rows]


async def create_compliance_draft(
    db: AsyncSession,
    report_type: str,
    tx_id: str,
    alert_id: UUID | None,
    trigger_reason: str,
    draft_data: dict[str, Any],
    sla_deadline: datetime,
) -> UUID:
    draft = ComplianceReport(
        report_type=report_type,
        status="draft",
        tx_id=tx_id,
        alert_id=alert_id,
        trigger_reason=trigger_reason,
        draft_data=draft_data,
        sla_deadline=sla_deadline,
    )
    db.add(draft)
    await db.flush()
    return draft.report_id


async def list_compliance_drafts(db: AsyncSession, status: str | None = None, report_type: str | None = None):
    query = select(ComplianceReport).order_by(desc(ComplianceReport.created_at))
    if status:
        query = query.where(ComplianceReport.status == status)
    if report_type:
        query = query.where(ComplianceReport.report_type == report_type)
    rows = (await db.execute(query)).scalars().all()
    return [_to_dict(r) for r in rows]


async def approve_compliance_report(
    db: AsyncSession, report_id: UUID, analyst_id: str, ack_id: str | None = None
) -> None:
    await db.execute(
        update(ComplianceReport)
        .where(ComplianceReport.report_id == report_id)
        .values(status="submitted", submitted_at=datetime.utcnow(), fiu_acknowledgement_id=ack_id)
    )
    await write_audit_log(
        db,
        "compliance_report",
        str(report_id),
        "analyst",
        analyst_id,
        "approved_and_submitted",
        {"ack_id": ack_id or ""},
    )


async def write_audit_log(
    db: AsyncSession,
    entity_type: str,
    entity_id: str,
    actor_type: str,
    actor_id: str | None,
    action: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            entity_type=entity_type,
            entity_id=entity_id,
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            log_metadata=metadata or {},
        )
    )
    await db.flush()
