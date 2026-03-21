from __future__ import annotations

import json

from confluent_kafka import Producer

from config import settings


class KafkaProducer:
    def __init__(self) -> None:
        self._producer = Producer({"bootstrap.servers": settings.KAFKA_BROKERS})

    def publish(self, topic: str, key: str, value: dict) -> None:
        self._producer.produce(topic, key=key, value=json.dumps(value, default=str).encode("utf-8"))
        self._producer.poll(0)

    def flush(self) -> None:
        self._producer.flush(2.0)
