"""RabbitMQ publisher (best-effort, optional).

Lab 6 requirement: proxy publishes domain events asynchronously if RabbitMQ is available.
"""

from __future__ import annotations

import asyncio
import json
import uuid

from util.config import RABBITMQ_URL


EXCHANGE_NAME = "planner.events"
EXCHANGE_TYPE = "topic"


def _publish_blocking(message: dict, routing_key: str) -> None:
    # Pika is blocking; keep it isolated from FastAPI event loop.
    import pika  # pylint: disable=import-outside-toplevel

    params = pika.URLParameters(RABBITMQ_URL)
    connection = pika.BlockingConnection(params)
    try:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type=EXCHANGE_TYPE, durable=True)
        body = json.dumps(message, ensure_ascii=False).encode("utf-8")
        channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key=routing_key,
            body=body,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=2,  # persistent
                message_id=str(message.get("event_id") or str(uuid.uuid4())),
                type=str(message.get("event_type") or ""),
            ),
        )
    finally:
        try:
            connection.close()
        except Exception:  # pylint: disable=broad-except
            pass


async def publish_event_best_effort(event: dict, routing_key: str) -> None:
    """Publish event to RabbitMQ in a best-effort mode.

    Never raises to caller; if RabbitMQ is down, request handling must continue.
    """
    try:
        await asyncio.to_thread(_publish_blocking, event, routing_key)
    except Exception:  # pylint: disable=broad-except
        return

