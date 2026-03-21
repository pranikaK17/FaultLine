from contextlib import asynccontextmanager
import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from core.scorer import EnsembleScorer
from db.postgres import init_db
from db.redis_client import init_redis
from db.neo4j_client import init_neo4j, close_neo4j
from api.routes import transactions, alerts, compliance, baselines, model, health, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    await init_redis()
    await init_neo4j()
    app.state.scorer = EnsembleScorer()

    # Start Kafka consumer as background task
    from streaming.consumer import run_consumer
    consumer_task = asyncio.create_task(run_consumer(app.state.scorer))

    yield  # app running

    # Shutdown
    consumer_task.cancel()
    await close_neo4j()


app = FastAPI(
    title="FaultLine",
    description="Real-time financial fraud detection for Indian banking",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,         prefix="/auth",       tags=["auth"])
app.include_router(transactions.router, prefix="/score",      tags=["scoring"])
app.include_router(alerts.router,       prefix="/alerts",     tags=["alerts"])
app.include_router(compliance.router,   prefix="/compliance", tags=["compliance"])
app.include_router(baselines.router,    prefix="/baselines",  tags=["baselines"])
app.include_router(model.router,        prefix="/model",      tags=["model"])
app.include_router(health.router,       prefix="/health",     tags=["health"])
