from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import require_analyst
from core.models import AlertResolveRequest
from db.postgres import Alert, get_db, User
from db.queries import list_alerts, get_alert, resolve_alert, write_audit_log

router = APIRouter()


@router.get("")
async def get_alerts(
    severity: Optional[str] = None,
    status: Optional[str] = None,
    page: int = 1,
    page_size: int = 25,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_analyst),
):
    return await list_alerts(db, user.bank_id, severity, status, page, page_size)


@router.get("/{alert_id}")
async def get_alert_detail(alert_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(require_analyst)):
    alert = await get_alert(db, alert_id, user.bank_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.post("/{alert_id}/resolve")
async def resolve(
    alert_id: UUID,
    payload: AlertResolveRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_analyst),
):
    alert = await get_alert(db, alert_id, user.bank_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    await resolve_alert(db, alert_id, payload.resolution.value, payload.notes, str(user.user_id))
    return {"status": "resolved"}


@router.post("/{alert_id}/escalate")
async def escalate(alert_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(require_analyst)):
    alert = await get_alert(db, alert_id, user.bank_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    await db.execute(update(Alert).where(Alert.alert_id == alert_id).values(status="escalated"))
    await write_audit_log(db, "alert", str(alert_id), "analyst", str(user.user_id), "escalated_to_str")
    return {"status": "escalated"}


@router.post("/{alert_id}/assign")
async def assign(alert_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(require_analyst)):
    alert = await get_alert(db, alert_id, user.bank_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    await db.execute(
        update(Alert)
        .where(Alert.alert_id == alert_id)
        .values(status="assigned", assigned_to=user.user_id)
    )
    await write_audit_log(db, "alert", str(alert_id), "analyst", str(user.user_id), "assigned_to_self")
    return {"status": "assigned", "assigned_to": str(user.user_id)}
