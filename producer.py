import json
import logging
import os
from confluent_kafka import Producer
import websocket

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def create_producer() -> Producer:
    bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    config = {"bootstrap.servers": bootstrap}
    return Producer(config)


TOPIC = os.getenv("KAFKA_TOPIC", "coinbase_ticker")


def on_message(ws, message: str) -> None:
    # logger.debug(f"Received message: {len(message)} bytes")
    producer.produce(TOPIC, message.encode("utf-8"))
    producer.poll(0)


def on_error(ws, error) -> None:
    logger.error(f"WebSocket error: {error}")


def on_close(ws, close_status_code, close_msg) -> None:
    logger.info("WebSocket closed")


def on_open(ws) -> None:
    logger.info("WebSocket connection opened. Subscribing to channels...")
    subscribe_message = {
        "type": "subscribe",
        "product_ids": ["BTC-USD", "ETH-USD"],
        "channels": ["ticker"],
    }
    ws.send(json.dumps(subscribe_message))
    logger.info(f"Subscribed to {subscribe_message['product_ids']}")


if __name__ == "__main__":
    logger.info("Starting Producer Service...")
    producer = create_producer()
    ws = websocket.WebSocketApp(
        "wss://ws-feed.exchange.coinbase.com",
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close,
    )
    logger.info("Connecting to Coinbase WebSocket...")
    try:
        ws.run_forever()
    finally:
        logger.info("Flushing producer...")
        producer.flush()
        logger.info("Producer flushed. Exiting.")

