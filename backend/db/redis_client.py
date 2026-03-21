import json
import redis.asyncio as aioredis
from config import settings

_redis: aioredis.Redis | None = None
_velocity_redis: aioredis.Redis | None = None


async def init_redis():
    global _redis, _velocity_redis
    _redis = await aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    _velocity_redis = await aioredis.from_url(
        settings.REDIS_URL.replace("/0", f"/{settings.REDIS_VELOCITY_DB}"),
        decode_responses=True
    )


async def get_redis() -> aioredis.Redis:
    return _redis


async def get_velocity_redis() -> aioredis.Redis:
    return _velocity_redis


# ── Velocity counters ──────────────────────────────────

async def incr_velocity(account_id: str, bank_id: str, amount_paise: int):
    """Increment all velocity counters after a transaction is scored."""
    r = await get_velocity_redis()
    prefix = f"vel:{bank_id}:{account_id}"
    pipe = r.pipeline()
    for window, ttl in [("1h", 3600), ("6h", 21600), ("24h", 86400), ("7d", 604800)]:
        k = f"{prefix}:count:{window}"
        pipe.incr(k)
        pipe.expire(k, ttl)
    pipe.incrby(f"{prefix}:amount:1h", amount_paise)
    pipe.expire(f"{prefix}:amount:1h", 3600)
    await pipe.execute()


async def get_velocity(account_id: str, bank_id: str) -> dict:
    """Fetch current velocity counts for feature engineering."""
    r = await get_velocity_redis()
    prefix = f"vel:{bank_id}:{account_id}"
    pipe = r.pipeline()
    pipe.get(f"{prefix}:count:1h")
    pipe.get(f"{prefix}:count:6h")
    pipe.get(f"{prefix}:count:24h")
    pipe.get(f"{prefix}:count:7d")
    pipe.get(f"{prefix}:amount:1h")
    results = await pipe.execute()
    return {
        "tx_count_1h":   int(results[0] or 0),
        "tx_count_6h":   int(results[1] or 0),
        "tx_count_24h":  int(results[2] or 0),
        "tx_count_7d":   int(results[3] or 0),
        "amount_sum_1h": int(results[4] or 0) / 100,  # paise → rupees
    }


# ── Pub/sub for WebSocket alerts ───────────────────────

async def publish_alert(bank_id: str, payload: dict):
    r = await get_redis()
    data = json.dumps(payload, default=str)
    await r.publish(f"alerts:{bank_id}", data)
    await r.publish("alerts:global", data)
