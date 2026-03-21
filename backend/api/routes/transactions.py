import asyncio
import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import require_analyst, get_current_user
from core.models import TransactionInput, RiskResult
from db.postgres import get_db
from db.redis_client import get_redis, get_velocity, incr_velocity, publish_alert
from db.neo4j_client import get_graph_score
from db.queries import save_transaction, save_score, create_alert, get_account_enrichment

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

    if result.final_score >= 25:
        await create_alert(db, tx, result)
        await publish_alert(tx.bank_id, {"tx_id": tx.tx_id, "score": result.final_score, "level": result.risk_level.value})

    if result.final_score >= 75:
        from compliance.engine import ComplianceEngine
        await ComplianceEngine().evaluate(db, tx, result, None)

    return result


@router.post("", response_model=RiskResult, dependencies=[Depends(require_analyst)])
async def score_single(tx: TransactionInput, request: Request, db: AsyncSession = Depends(get_db)):
    return await _enrich_and_score(tx, request, db)


@router.post("/batch", response_model=List[RiskResult], dependencies=[Depends(require_analyst)])
async def score_batch(transactions: List[TransactionInput], request: Request, db: AsyncSession = Depends(get_db)):
    if len(transactions) > 1000:
        raise HTTPException(status_code=400, detail="Batch limit is 1000")
    return [await _enrich_and_score(tx, request, db) for tx in transactions]


@router.websocket("/stream")
async def transaction_stream(websocket: WebSocket):
    await websocket.accept()
    r = await get_redis()
    pubsub = r.pubsub()
    # Subscribe to all bank alert channels (wildcard not supported — subscribe to a general channel)
    await pubsub.subscribe("alerts:*")
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        await pubsub.unsubscribe()
