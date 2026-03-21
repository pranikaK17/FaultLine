from fastapi import APIRouter, Request
from sqlalchemy import text
from db.postgres import engine
from db.redis_client import get_redis
from db.neo4j_client import _driver

router = APIRouter()


@router.get("")
async def health(request: Request):
    checks = {}

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception as e:
        checks["postgres"] = f"error: {e}"

    try:
        r = await get_redis()
        await r.ping()
        checks["redis"] = "ok"
    except Exception as e:
        checks["redis"] = f"error: {e}"

    try:
        if _driver:
            async with _driver.session() as s:
                await s.run("RETURN 1")
            checks["neo4j"] = "ok"
        else:
            checks["neo4j"] = "not initialised"
    except Exception as e:
        checks["neo4j"] = f"error: {e}"

    scorer = getattr(request.app.state, "scorer", None)
    checks["models"] = "loaded" if (scorer and scorer.iso_forest) else "not loaded — run training/train.py"

    overall = "ok" if all(v in ("ok", "loaded") for v in checks.values()) else "degraded"
    return {"status": overall, "checks": checks}
