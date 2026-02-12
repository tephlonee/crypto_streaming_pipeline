import os
from pathlib import Path

import duckdb
import joblib
import pandas as pd


def load_latest_features(duckdb_path: Path) -> pd.DataFrame:
    conn = duckdb.connect(str(duckdb_path))
    try:
        df = conn.execute("SELECT * FROM latest_features").fetch_df()
    finally:
        conn.close()
    return df


def main() -> None:
    models_dir = Path(os.getenv("ML_MODELS_DIR", "ml_models"))
    model_path = models_dir / "price_movement_lgbm.pkl"
    if not model_path.exists():
        raise FileNotFoundError(str(model_path))
    model = joblib.load(model_path)
    duckdb_path = Path(os.getenv("DUCKDB_ONLINE_PATH", "data/duckdb_online/online.duckdb"))
    df = load_latest_features(duckdb_path)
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
    print(df[["product_id", "time", "prediction"]])


if __name__ == "__main__":
    main()

