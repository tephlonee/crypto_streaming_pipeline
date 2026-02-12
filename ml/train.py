import logging
import os
from pathlib import Path

import joblib
import lightgbm as lgb
import pandas as pd
import pyarrow.parquet as pq
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score


logger = logging.getLogger(__name__)


def load_parquet_dataset(base_path: Path) -> pd.DataFrame:
    logger.info("Loading parquet dataset from %s", base_path)
    if not base_path.exists():
        logger.error("Base path does not exist: %s", base_path)
        raise FileNotFoundError(str(base_path))
    files = list(base_path.rglob("*.parquet"))
    if not files:
        logger.error("No parquet files found under %s", base_path)
        raise FileNotFoundError("no parquet files found")
    logger.info("Found %d parquet files", len(files))
    import pyarrow as pa
    tables = [pq.read_table(f) for f in files]
    if len(tables) > 1:
        try:
            table = pa.concat_tables(tables, promote=True)
        except Exception:
            dfs = [t.to_pandas() for t in tables]
            df = pd.concat(dfs, ignore_index=True)
            logger.info("Loaded dataframe with shape %s", df.shape)
            return df
    else:
        table = tables[0]
    df = table.to_pandas()
    logger.info("Loaded dataframe with shape %s", df.shape)
    return df


def add_label_tick(df: pd.DataFrame, horizon: int = 1) -> pd.DataFrame:
    df = df.sort_values(["product_id", "time"])
    df["label"] = df.groupby("product_id")["price"].shift(-horizon) / df["price"] - 1.0
    df = df.dropna(subset=["label"])
    return df


def add_label_time(df: pd.DataFrame, minutes: int = 1) -> pd.DataFrame:
    # Ensure time column is in nanosecond precision to avoid mismatch with Timedelta addition
    # which can promote types to ns, causing merge_asof to fail against us types.
    df["time"] = df["time"].astype("datetime64[ns, UTC]")

    df = df.sort_values(["product_id", "time"])
    df["target_time"] = df["time"] + pd.Timedelta(minutes=minutes)
    
    # Lookup dataframe for future prices
    lookup = df[["product_id", "time", "price"]].rename(
        columns={"price": "future_price", "time": "lookup_time"}
    )
    
    # Find price at or just before target_time
    merged = pd.merge_asof(
        df,
        lookup,
        left_on="target_time",
        right_on="lookup_time",
        by="product_id",
        direction="backward",
        tolerance=pd.Timedelta(minutes=minutes)
    )
    
    merged["label"] = merged["future_price"] / merged["price"] - 1.0
    return merged.dropna(subset=["label"])


def calculate_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("Generating time-series features...")
    df = df.copy()
    # Ensure time is datetime for rolling operations
    if not pd.api.types.is_datetime64_any_dtype(df["time"]):
        df["time"] = pd.to_datetime(df["time"], utc=True)
    
    # Sort for correct lag/rolling calculations
    df = df.sort_values(["product_id", "time"])
    
    # Use time as index for time-based rolling
    df = df.set_index("time")
    grouped = df.groupby("product_id")
    
    # 1. Rolling Stats (Time-based 1 minute)
    # closed='left' ensures we don't leak current tick if that was a concern, 
    # but for features describing "current state", including current tick is standard.
    df["rolling_mean_1m"] = grouped["price"].rolling("1min").mean().reset_index(0, drop=True)
    df["rolling_std_1m"] = grouped["price"].rolling("1min").std().reset_index(0, drop=True)
    
    # 2. Rolling Stats (Tick-based 20 ticks)
    df["rolling_mean_20t"] = grouped["price"].rolling(20).mean().reset_index(0, drop=True)
    df["rolling_std_20t"] = grouped["price"].rolling(20).std().reset_index(0, drop=True)

    # 3. Lags (Tick-based)
    df["return_lag_1"] = grouped["return_1s"].shift(1)
    df["return_lag_5"] = grouped["return_1s"].shift(5)
    
    # 4. Velocity (Price change over 5 ticks)
    df["price_velocity_5"] = df["price"] - grouped["price"].shift(5)
    
    # 5. RSI (14 ticks)
    df["rsi_14"] = grouped["price"].transform(lambda x: calculate_rsi(x, 14))

    # Reset index
    df = df.reset_index()
    
    # Drop NaNs created by windows/lags
    df = df.dropna()
    logger.info("Features generated. Shape: %s", df.shape)
    return df


def train_model(df: pd.DataFrame):
    feature_cols = [
        "price",
        "spread",
        "volume_24h",
        "return_1s",
        "return_1m",
        "volatility",
        "order_imbalance",
        # New Time-Series Features
        "rolling_mean_1m",
        "rolling_std_1m",
        "rolling_mean_20t",
        "rolling_std_20t",
        "return_lag_1",
        "return_lag_5",
        "price_velocity_5",
        "rsi_14",
    ]
    # Ensure all columns exist
    missing = [c for c in feature_cols if c not in df.columns]
    if missing:
        logger.warning("Missing features in dataframe: %s", missing)
        # Filter to available features
        feature_cols = [c for c in feature_cols if c in df.columns]

    X = df[feature_cols]
    y = df["label"]
    print("Label" , y)
    logger.info("Training data shape X=%s y=%s", X.shape, y.shape)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )
    logger.info(
        "Split data: X_train=%s X_test=%s", X_train.shape, X_test.shape
    )
    train_data = lgb.Dataset(X_train, label=y_train)
    valid_data = lgb.Dataset(X_test, label=y_test)
    params = {"objective": "regression", "metric": "rmse"}
    logger.info("Starting LightGBM training")
    model = lgb.train(
        params,
        train_data,
        valid_sets=[valid_data],
        valid_names=["valid"],
        num_boost_round=300,
        callbacks=[lgb.log_evaluation(period=50), lgb.early_stopping(stopping_rounds=50)],
    )
    logger.info("Finished LightGBM training")
    y_pred = model.predict(X_test, num_iteration=model.best_iteration)
    rmse = mean_squared_error(y_test, y_pred)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    logger.info("Validation metrics: RMSE=%.6f MAE=%.6f R2=%.6f", rmse, mae, r2)
    return model


def main(horizon_type: str = None, horizon_value: int = None) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    )
    logger.info("Starting ML training")
    project_root = Path(__file__).resolve().parents[1]

    parquet_env = os.getenv("PARQUET_BASE_PATH")
    if parquet_env:
        base_path = Path(parquet_env)
        if not base_path.is_absolute():
            base_path = project_root / parquet_env
    else:
        base_path = project_root / "data/parquet/ml_data/features_offline"

    try:
        df = load_parquet_dataset(base_path)
        
        # Generate Features before labeling
        df = add_features(df)
        
        # Priority: Function Args > Environment Variables > Defaults
        if horizon_type is None:
            horizon_type = os.getenv("HORIZON_TYPE", "tick")
        if horizon_value is None:
            horizon_value = int(os.getenv("HORIZON_VALUE", "1"))
            
        logger.info("Using horizon: type=%s value=%d", horizon_type, horizon_value)
        
        if horizon_type == "time":
            df = add_label_time(df, minutes=horizon_value)
        else:
            df = add_label_tick(df, horizon=horizon_value)
            
        logger.info("Data with labels shape %s", df.shape)
        model = train_model(df)
        models_env = os.getenv("ML_MODELS_DIR")
        if models_env:
            models_dir = Path(models_env)
            if not models_dir.is_absolute():
                models_dir = project_root / models_env
        else:
            models_dir = project_root / "ml_models"
        models_dir.mkdir(parents=True, exist_ok=True)
        
        model_filename = f"price_movement_lgbm_{horizon_type}_{horizon_value}.pkl"
        model_path = models_dir / model_filename
        
        joblib.dump(model, model_path)
        logger.info("Saved model to %s", model_path)
    except Exception:
        logger.exception("ML training failed")
        raise


if __name__ == "__main__":
    main()