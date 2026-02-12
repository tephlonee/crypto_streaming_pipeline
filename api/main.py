import asyncio
import logging
import os
from pathlib import Path
from typing import List

import clickhouse_connect
import duckdb
import joblib
import pandas as pd
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="Crypto Streaming API")

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = logging.getLogger(__name__)

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_clickhouse_client():
    host = os.getenv("CLICKHOUSE_HOST", "localhost")
    port = int(os.getenv("CLICKHOUSE_PORT", "8123"))
    username = os.getenv("CLICKHOUSE_USER", "default")
    password = os.getenv("CLICKHOUSE_PASSWORD", "")
    return clickhouse_connect.get_client(
        host=host,
        port=port,
        username=username,
        password=password,
    )


def load_model():
    models_dir = Path(os.getenv("ML_MODELS_DIR", "ml_models"))
    
    horizon_type = os.getenv("HORIZON_TYPE", "tick")
    horizon_value = os.getenv("HORIZON_VALUE", "1")
    model_filename = f"price_movement_lgbm_{horizon_type}_{horizon_value}.pkl"
    
    model_path = models_dir / model_filename
    
    # Fallback to legacy name if specific one doesn't exist
    if not model_path.exists():
        legacy_path = models_dir / "price_movement_lgbm.pkl"
        if legacy_path.exists():
            model_path = legacy_path
            
    if not model_path.exists():
        return None
    try:
        return joblib.load(model_path)
    except Exception:
        logger.exception("Failed to load ML model from %s", model_path)
        return None


def load_latest_features():
    duckdb_path = Path(
        os.getenv("DUCKDB_ONLINE_PATH", "data/duckdb_online/online.duckdb")
    )
    if not duckdb_path.exists():
        return pd.DataFrame()
    conn = duckdb.connect(str(duckdb_path))
    try:
        df = conn.execute("SELECT * FROM latest_features").fetch_df()
    finally:
        conn.close()
    return df


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/summary")
def summary(product_id: str = "BTC-USD"):
    client = get_clickhouse_client()
    result = client.query(
        """
        SELECT
            anyLast(price) AS current_price,
            anyLast(spread) AS spread,
            anyLast(volatility) AS volatility,
            anyLast(volume_24h) AS volume_24h
        FROM crypto_ticks_features
        WHERE product_id = %(product_id)s
        """,
        parameters={"product_id": product_id},
    )
    row = result.first_row or [None, None, None, None]
    return {
        "product_id": product_id,
        "current_price": row[0],
        "spread": row[1],
        "volatility": row[2],
        "volume_24h": row[3],
    }


@app.get("/ml/signals")
def ml_signals() -> List[dict]:
    model = load_model()
    if model is None:
        return []
    df = load_latest_features()
    if df.empty:
        return []
    feature_cols = [
        "price",
        "spread",
        "volume_24h",
        "return_1s",
        "return_1m",
        "volatility",
        "order_imbalance",
    ]
    X = df[feature_cols]
    preds = model.predict(X)
    df["prediction"] = preds
    print("Predictions" , df["preds"])
    return df[["product_id", "time", "prediction"]].to_dict(orient="records")


@app.websocket("/ws/ml-signals")
async def websocket_ml_signals(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            payload = ml_signals()
            await websocket.send_json(payload)
            await asyncio.sleep(2.0)
    except WebSocketDisconnect:
        return