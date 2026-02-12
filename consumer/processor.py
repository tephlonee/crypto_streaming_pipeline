import json
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Deque, Dict, Any

import duckdb
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


class FeatureState:
    def __init__(self, window_size: int = 60) -> None:
        self.prices: Dict[str, Deque[float]] = {}
        self.window_size = window_size

    def update_price(self, product_id: str, price: float) -> Dict[str, float]:
        if product_id not in self.prices:
            self.prices[product_id] = deque(maxlen=self.window_size)
        history = self.prices[product_id]
        last_price = history[-1] if history else price
        history.append(price)
        return_1s = (price / last_price - 1.0) if last_price else 0.0
        returns = pd.Series(list(history)).pct_change().dropna()
        volatility = float(returns.std()) if not returns.empty else 0.0
        return {"return_1s": return_1s, "return_1m": return_1s, "volatility": volatility}


def parse_message(message: str, state: FeatureState) -> Dict[str, Any]:
    data = json.loads(message)
    if data.get("type") != "ticker":
        return {}
    product_id = data.get("product_id")
    price = float(data.get("price", 0.0))
    best_bid = float(data.get("best_bid", price))
    best_ask = float(data.get("best_ask", price))
    spread = best_ask - best_bid
    volume_24h = float(data.get("volume_24h", 0.0))
    time_str = data.get("time")
    if time_str:
        ts = datetime.fromisoformat(time_str.replace("Z", "+00:00"))
    else:
        ts = datetime.now(timezone.utc)
    feature_values = state.update_price(product_id, price)
    order_imbalance = 0.0
    features = {
        "product_id": product_id,
        "price": price,
        "best_bid": best_bid,
        "best_ask": best_ask,
        "spread": spread,
        "volume_24h": volume_24h,
        "time": ts,
        "return_1s": feature_values["return_1s"],
        "return_1m": feature_values["return_1m"],
        "volatility": feature_values["volatility"],
        "order_imbalance": order_imbalance,
    }
    return features


def ensure_duckdb_schema(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS latest_features (
            product_id TEXT,
            price DOUBLE,
            best_bid DOUBLE,
            best_ask DOUBLE,
            spread DOUBLE,
            volume_24h DOUBLE,
            time TIMESTAMP,
            return_1s DOUBLE,
            return_1m DOUBLE,
            volatility DOUBLE,
            order_imbalance DOUBLE
        )
        """
    )


def upsert_latest_features(conn: duckdb.DuckDBPyConnection, row: Dict[str, Any]) -> None:
    ensure_duckdb_schema(conn)
    conn.execute(
        "DELETE FROM latest_features WHERE product_id = ?",
        [row["product_id"]],
    )
    conn.execute(
        """
        INSERT INTO latest_features
        (product_id, price, best_bid, best_ask, spread, volume_24h, time,
         return_1s, return_1m, volatility, order_imbalance)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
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
        ],
    )


def append_parquet_row(base_path: Path, row: Dict[str, Any]) -> None:
    product = row["product_id"]
    ts: datetime = row["time"]
    date_str = ts.date().isoformat()
    partition_dir = base_path / f"product={product}" / f"date={date_str}"
    partition_dir.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pydict(
        {
            "product_id": [row["product_id"]],
            "price": [row["price"]],
            "best_bid": [row["best_bid"]],
            "best_ask": [row["best_ask"]],
            "spread": [row["spread"]],
            "volume_24h": [row["volume_24h"]],
            "time": [row["time"]],
            "return_1s": [row["return_1s"]],
            "return_1m": [row["return_1m"]],
            "volatility": [row["volatility"]],
            "order_imbalance": [row["order_imbalance"]],
        }
    )
    file_path = partition_dir / "data.parquet"
    if file_path.exists():
        existing = pq.read_table(file_path)
        core_columns = [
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
        ]
        existing_cols = [c for c in core_columns if c in existing.schema.names]
        existing = existing.select(existing_cols)
        combined = pa.concat_tables([existing, table], promote=True)
        pq.write_table(combined, file_path)
    else:
        pq.write_table(table, file_path)
