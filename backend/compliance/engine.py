from __future__ import annotations

from datetime import datetime, timedelta
from uuid import UUID

from config import settings
from compliance.reports import build_ccr, build_ctr, build_str
from core.models import RiskResult, TransactionInput, TxType
from db.queries import create_compliance_draft
from sqlalchemy.ext.asyncio import AsyncSession


class ComplianceEngine:
    async def evaluate(
        self,
        db: AsyncSession,
        tx: TransactionInput,
        result: RiskResult,
        alert_id: UUID | None,
    ) -> None:
        amount_inr = tx.amount_paise / 100.0
        now = datetime.utcnow()

        if tx.tx_type in (TxType.CASH_DEPOSIT, TxType.CASH_WITHDRAWAL) and amount_inr >= settings.CTR_CASH_THRESHOLD_INR:
            await create_compliance_draft(
                db=db,
                report_type="CTR",
                tx_id=tx.tx_id,
                alert_id=alert_id,
                trigger_reason=f"Cash transaction {amount_inr:.2f} INR >= CTR threshold",
                draft_data=build_ctr(tx, result),
                sla_deadline=now + timedelta(days=15),
            )

        if result.final_score >= settings.STR_SCORE_THRESHOLD:
            await create_compliance_draft(
                db=db,
                report_type="STR",
                tx_id=tx.tx_id,
                alert_id=alert_id,
                trigger_reason=f"Risk score {result.final_score} >= STR threshold",
                draft_data=build_str(tx, result),
                sla_deadline=now + timedelta(days=7),
            )

        if tx.is_international and amount_inr >= settings.CCR_INTERNATIONAL_THRESHOLD_INR:
            await create_compliance_draft(
                db=db,
                report_type="CCR",
                tx_id=tx.tx_id,
                alert_id=alert_id,
                trigger_reason=f"International amount {amount_inr:.2f} INR >= CCR threshold",
                draft_data=build_ccr(tx, result),
                sla_deadline=now + timedelta(days=7),
            )
