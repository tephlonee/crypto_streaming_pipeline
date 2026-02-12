import logging
import os
from pathlib import Path

import clickhouse_connect
import duckdb
from confluent_kafka import Consumer, KafkaError

try:
    from .processor import FeatureState, append_parquet_row, parse_message, upsert_latest_features
except ImportError:
    from processor import FeatureState, append_parquet_row, parse_message, upsert_latest_features

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_consumer() -> Consumer:
    bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    group_id = os.getenv("KAFKA_CONSUMER_GROUP", "coinbase_etl_group")
    conf = {
        "bootstrap.servers": bootstrap,
        "group.id": group_id,
        "auto.offset.reset": "earliest",
    }
    return Consumer(conf)


def create_clickhouse_client():
    host = os.getenv("CLICKHOUSE_HOST", "localhost")
    port = int(os.getenv("CLICKHOUSE_PORT", "8123"))
    username = os.getenv("CLICKHOUSE_USER", "default")
    password = os.getenv("CLICKHOUSE_PASSWORD", "")
    client = clickhouse_connect.get_client(
        host=host,
        port=port,
        username=username,
        password=password,
    )
    client.command(
        """
        CREATE TABLE IF NOT EXISTS crypto_ticks_features (
            product_id String,
            price Float64,
            best_bid Float64,
            best_ask Float64,
            spread Float64,
            volume_24h Float64,
            time DateTime64(3, 'UTC'),
            return_1s Float64,
            return_1m Float64,
            volatility Float64,
            order_imbalance Float64
        ) ENGINE = MergeTree
        ORDER BY (product_id, time)
        """
    )
    return client


def insert_clickhouse_row(client, row) -> None:
    client.insert(
        "crypto_ticks_features",
        [
            [
                row["product_id"],
                row["price"],
                row["best_bid"],
                row["best_ask"],
                row["spread"],
                row["volume_24h"],
                row["time"],
                row["return_1s"],
                row["return_1m"],
                row["volatility"],
                row["order_imbalance"],
            ]
        ],
        column_names=[
            "product_id",
            "price",
            "best_bid",
            "best_ask",
            "spread",
            "volume_24h",
            "time",
            "return_1s",
            "return_1m",
            "volatility",
            "order_imbalance",
        ],
    )


def main() -> None:
    logger.info("Starting Consumer Service...")
    topic = os.getenv("KAFKA_TOPIC", "coinbase_ticker")
    project_root = Path(__file__).resolve().parents[1]

    parquet_env = os.getenv("PARQUET_BASE_PATH")
    if parquet_env:
        parquet_base = Path(parquet_env)
        if not parquet_base.is_absolute():
            parquet_base = project_root / parquet_env
    else:
        parquet_base = project_root / "data/parquet/ml_data/features_offline"

    duckdb_env = os.getenv("DUCKDB_ONLINE_PATH")
    if duckdb_env:
        duckdb_path = Path(duckdb_env)
        if not duckdb_path.is_absolute():
            duckdb_path = project_root / duckdb_env
    else:
        duckdb_path = project_root / "data/duckdb_online/online.duckdb"
    
    logger.info(f"Configuration: Topic={topic}, ParquetBase={parquet_base}, DuckDB={duckdb_path}")

    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    parquet_base.mkdir(parents=True, exist_ok=True)
    
    logger.info("Initializing Kafka Consumer...")
    consumer = create_consumer()
    
    logger.info("Initializing ClickHouse Client...")
    client = create_clickhouse_client()
    
    logger.info("Initializing DuckDB connection...")
    conn = duckdb.connect(str(duckdb_path))
    
    state = FeatureState()
    
    logger.info(f"Subscribing to topic: {topic}")
    consumer.subscribe([topic])
    
    logger.info("Entering consumer loop...")
    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                break
            row = parse_message(msg.value().decode("utf-8"), state)
            if not row:
                continue
            insert_clickhouse_row(client, row)
            upsert_latest_features(conn, row)
            append_parquet_row(parquet_base, row)
    except KeyboardInterrupt:
        pass
    finally:
        consumer.close()
        conn.close()


if __name__ == "__main__":
    main()
