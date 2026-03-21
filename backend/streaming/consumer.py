from __future__ import annotations

import asyncio
import json
import logging

from confluent_kafka import Consumer
from pydantic import ValidationError
from sqlalchemy import select

from config import settings
from compliance.engine import ComplianceEngine
from core.models import TransactionInput
from db.neo4j_client import get_graph_score
from db.postgres import AsyncSessionLocal, RiskScore
from db.queries import create_alert, get_account_enrichment, save_score, save_transaction
from db.redis_client import get_velocity, incr_velocity, publish_alert
from streaming.producer import KafkaProducer

logger = logging.getLogger(__name__)


async def run_consumer(scorer) -> None:
    consumer = Consumer(
        {
            "bootstrap.servers": settings.KAFKA_BROKERS,
            "group.id": settings.KAFKA_CONSUMER_GROUP,
            "auto.offset.reset": "latest",
        }
    )
    producer = KafkaProducer()
    consumer.subscribe([settings.KAFKA_TOPIC_RAW])

    try:
        while True:
            msg = consumer.poll(0.5)
            if msg is None:
                await asyncio.sleep(0.1)
                continue
            if msg.error():
                logger.warning("Kafka consumer error: %s", msg.error())
                continue

            try:
                payload = json.loads(msg.value().decode("utf-8"))
                tx = TransactionInput.model_validate(payload)
            except (json.JSONDecodeError, ValidationError) as exc:
                logger.warning("Skipping invalid transaction payload: %s", exc)
                continue

            async with AsyncSessionLocal() as db:
                try:
                    enriched = {}
                    enriched.update(await get_velocity(tx.account_id, tx.bank_id))
                    enriched.update(
                        await get_account_enrichment(
                            db,
                            tx.account_id,
                            tx.bank_id,
                            tx.upi_category.value if tx.upi_category else None,
                        )
                    )
                    enriched.update(await get_graph_score(tx.recipient_id))
                    result = scorer.score(tx, enriched)

                    await save_transaction(db, tx)
                    await save_score(db, tx.tx_id, result)
                    await incr_velocity(tx.account_id, tx.bank_id, tx.amount_paise)

                    alert_id = None
                    if result.final_score >= settings.RISK_THRESHOLD_MEDIUM:
                        alert_id = await create_alert(db, tx, result)
                        await publish_alert(
                            tx.bank_id,
                            {
                                "alert_id": str(alert_id),
                                "tx_id": tx.tx_id,
                                "score": result.final_score,
                                "level": result.risk_level.value,
                                "time": result.scored_at.isoformat(),
                            },
                        )

                    if result.final_score >= settings.STR_SCORE_THRESHOLD:
                        await ComplianceEngine().evaluate(db, tx, result, alert_id)

                    await db.commit()
                    producer.publish(
                        settings.KAFKA_TOPIC_ALERTS,
                        key=tx.tx_id,
                        value={"tx_id": tx.tx_id, "final_score": result.final_score},
                    )
                except Exception:
                    await db.rollback()
                    logger.exception("Failed processing Kafka event tx_id=%s", tx.tx_id)
    except asyncio.CancelledError:
        logger.info("Kafka consumer cancelled")
    finally:
        consumer.close()
        producer.flush()
