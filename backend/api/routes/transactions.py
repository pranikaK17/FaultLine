from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user, require_analyst
from core.models import TransactionInput, RiskResult
from db.postgres import User, get_db
from db.redis_client import get_redis, get_velocity, incr_velocity, publish_alert
from db.neo4j_client import get_graph_score
from db.queries import (
    create_alert,
    get_account_enrichment,
    list_scored_transactions,
    save_score,
    save_transaction,
)

router = APIRouter()


async def _enrich_and_score(tx: TransactionInput, request: Request, db: AsyncSession) -> RiskResult:
    enriched = {}
    enriched.update(await get_velocity(tx.account_id, tx.bank_id))
    enriched.update(await get_account_enrichment(db, tx.account_id, tx.bank_id,
                                                   tx.upi_category.value if tx.upi_category else None))
    enriched.update(await get_graph_score(tx.recipient_id))

    result = request.app.state.scorer.score(tx, enriched)

    await save_transaction(db, tx)
    await save_score(db, tx.tx_id, result)
    await incr_velocity(tx.account_id, tx.bank_id, tx.amount_paise)

    high_threshold = request.app.state.scorer.threshold_high
    if result.final_score >= high_threshold:
        await create_alert(db, tx, result)
        await publish_alert(tx.bank_id, {"tx_id": tx.tx_id, "score": result.final_score, "level": result.risk_level.value})

    str_threshold = request.app.state.scorer.threshold_str
    if result.final_score >= str_threshold:
        from compliance.engine import ComplianceEngine
        await ComplianceEngine().evaluate(db, tx, result, None)

    return result


@router.post("/score", response_model=RiskResult, dependencies=[Depends(require_analyst)])
async def score_single(tx: TransactionInput, request: Request, db: AsyncSession = Depends(get_db)):
    return await _enrich_and_score(tx, request, db)


@router.post("/score/batch", response_model=List[RiskResult], dependencies=[Depends(require_analyst)])
async def score_batch(transactions: List[TransactionInput], request: Request, db: AsyncSession = Depends(get_db)):
    if len(transactions) > 1000:
        raise HTTPException(status_code=400, detail="Batch limit is 1000")
    return [await _enrich_and_score(tx, request, db) for tx in transactions]


@router.get("/transactions", dependencies=[Depends(require_analyst)])
async def list_transactions(
    query: str | None = None,
    risk_level: str | None = None,
    flagged_only: bool = False,
    page: int = 1,
    page_size: int = 25,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return await list_scored_transactions(
        db=db,
        bank_id=user.bank_id,
        query=query,
        risk_level=risk_level,
        flagged_only=flagged_only,
        page=page,
        page_size=page_size,
    )


@router.websocket("/transactions/stream")
async def transaction_stream(websocket: WebSocket):
    await websocket.accept()
    r = await get_redis()
    pubsub = r.pubsub()
    await pubsub.subscribe("alerts:global")
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        await pubsub.unsubscribe()
