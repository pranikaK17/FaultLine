from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import require_analyst
from db.postgres import get_db
from db.queries import get_bank_baseline, get_upi_baseline, list_bank_baselines, list_upi_baselines

router = APIRouter()


@router.get("/banks")
async def banks(db: AsyncSession = Depends(get_db), _=Depends(require_analyst)):
    return await list_bank_baselines(db)


@router.get("/banks/{bank_id}")
async def bank(bank_id: str, db: AsyncSession = Depends(get_db), _=Depends(require_analyst)):
    row = await get_bank_baseline(db, bank_id)
    if not row:
        raise HTTPException(status_code=404, detail="Bank baseline not found")
    row.pop("_sa_instance_state", None)
    return row


@router.get("/upi")
async def upi(db: AsyncSession = Depends(get_db), _=Depends(require_analyst)):
    rows = await list_upi_baselines(db)
    for row in rows:
        row.pop("_sa_instance_state", None)
    return rows


@router.get("/upi/{category}")
async def upi_category(category: str, db: AsyncSession = Depends(get_db), _=Depends(require_analyst)):
    row = await get_upi_baseline(db, category)
    if not row:
        raise HTTPException(status_code=404, detail="UPI category baseline not found")
    row.pop("_sa_instance_state", None)
    return row
