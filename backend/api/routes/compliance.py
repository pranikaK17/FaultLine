from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import require_supervisor
from compliance.fiu_client import FIUClient
from db.postgres import get_db
from db.queries import approve_compliance_report, list_compliance_drafts

router = APIRouter()


@router.get("/ctr")
async def ctr(db: AsyncSession = Depends(get_db), _=Depends(require_supervisor)):
    rows = await list_compliance_drafts(db, status="draft", report_type="CTR")
    for row in rows:
        row.pop("_sa_instance_state", None)
    return rows


@router.get("/str")
async def str_reports(db: AsyncSession = Depends(get_db), _=Depends(require_supervisor)):
    rows = await list_compliance_drafts(db, status="draft", report_type="STR")
    for row in rows:
        row.pop("_sa_instance_state", None)
    return rows


@router.get("/ccr")
async def ccr(db: AsyncSession = Depends(get_db), _=Depends(require_supervisor)):
    rows = await list_compliance_drafts(db, status="draft", report_type="CCR")
    for row in rows:
        row.pop("_sa_instance_state", None)
    return rows


@router.post("/{report_id}/approve")
async def approve(report_id: UUID, db: AsyncSession = Depends(get_db), user=Depends(require_supervisor)):
    rows = await list_compliance_drafts(db)
    report = next((r for r in rows if str(r.get("report_id")) == str(report_id)), None)
    if not report:
        raise HTTPException(status_code=404, detail="Compliance report not found")
    payload = report.get("draft_data", {})
    ack_id = await FIUClient().submit(payload)
    await approve_compliance_report(db, report_id, str(user.user_id), ack_id)
    return {"status": "submitted", "acknowledgement_id": ack_id}


@router.get("/history")
async def history(db: AsyncSession = Depends(get_db), _=Depends(require_supervisor)):
    rows = await list_compliance_drafts(db)
    filtered = [r for r in rows if r.get("status") in {"submitted", "acknowledged", "rejected"}]
    for row in filtered:
        row.pop("_sa_instance_state", None)
    return filtered
