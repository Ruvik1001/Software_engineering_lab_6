"""RabbitMQ consumer worker for lab 6 (mock notification delivery)."""

from __future__ import annotations

import json
import os
import threading
import time


EXCHANGE_NAME = "planner.events"
EXCHANGE_TYPE = "topic"
QUEUE_NAME = "notification.events"


def _worker_loop() -> None:
    import pika  # pylint: disable=import-outside-toplevel

    rabbitmq_url = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")
    params = pika.URLParameters(rabbitmq_url)

    while True:
        try:
            connection = pika.BlockingConnection(params)
            channel = connection.channel()
            channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type=EXCHANGE_TYPE, durable=True)
            channel.queue_declare(queue=QUEUE_NAME, durable=True)
            channel.queue_bind(queue=QUEUE_NAME, exchange=EXCHANGE_NAME, routing_key="#")
            channel.basic_qos(prefetch_count=1)

            def on_message(ch, method, properties, body):  # noqa: ANN001
                try:
                    event = json.loads(body.decode("utf-8"))
                except Exception:  # pylint: disable=broad-except
                    event = {"raw": body.decode("utf-8", errors="replace")}

                # Imitate long processing.
                time.sleep(5)

                payload = event.get("payload") if isinstance(event, dict) else {}
                user_id = payload.get("user_id") if isinstance(payload, dict) else None
                user_email = payload.get("user_email") if isinstance(payload, dict) else None
                print(
                    f"отправлено уведомление пользователю user_id: {user_id}, "
                    f"user_email: {user_email}, payload:{json.dumps(payload, ensure_ascii=False)}",
                    flush=True,
                )
                ch.basic_ack(delivery_tag=method.delivery_tag)

            channel.basic_consume(queue=QUEUE_NAME, on_message_callback=on_message, auto_ack=False)
            channel.start_consuming()
        except Exception as exc:  # pylint: disable=broad-except
            print(f"notification worker: rabbitmq error: {exc}", flush=True)
            time.sleep(2)
        finally:
            try:
                connection.close()  # type: ignore[misc]
            except Exception:  # pylint: disable=broad-except
                pass


def start_notification_worker() -> None:
    """Start consumer in background thread."""
    thread = threading.Thread(target=_worker_loop, name="notification-rabbitmq-worker", daemon=True)
    thread.start()

