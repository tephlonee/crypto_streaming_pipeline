# Crypto Streaming & ML Pipeline

A real-time cryptocurrency data engineering and machine learning pipeline. This project ingests real-time market data from Coinbase, processes it via Kafka, stores it for analytics (ClickHouse) and online inference (DuckDB), and orchestrates ML model retraining using Airflow.

![Project Architecture](https://viewer.diagrams.net/?tags=%7B%7D&lightbox=1&highlight=0000ff&edit=_blank&layers=1&nav=1&title=Coinbase_Crypto_Streaming_Pipeline.drawio&dark=auto#R%3Cmxfile%3E%3Cdiagram%20name%3D%22Page-1%22%20id%3D%228M_7H4s1IKnl82V0O88V%22%3E3Vpdj5s4FP01eSwyBpzkcSaZtLvbSpGy2u4%2BjRxwwA1gZJyv%2Fvq1wXwYMmk6DVJSHiJ8MBf7nnN9rz0zcmbJ8SPHWfSFBSQeQRAcR858BOEETuSvAk4l4NpuCYScBiVkN8CKficaBBrd0YDkRkfBWCxoZoI%2BS1PiCwPDnLOD2W3DYvOrGQ5JD1j5OO6jX2kgIj0tDzT4J0LDqPqyDfSTBFedNZBHOGCHFuS8jJwZZ0yUd8lxRmLlu8ov5XuLN57WA%2BMkFde8sLL%2F%2BdP9jNdLGqGdP84%2BktXiAyqtkKDnhcashnK24z65YKvqJ06V85TZlW4yLiIWshTHLw36zNkuDYgaIZCtps9nxjIJ2hL8RoQ4aWHgnWASikQS66daEpiHRFwYGyz77XG802OrGZDKJSwhgp9kB05iLOjedAbWGgrrfo2b5Y329E94%2FYKTG%2BfRpJDmM86zUtgbelSeas8%2BYzQVxei855E3V71jGqYS8KVlwiWwYanQ3rPljJ%2B12TlNQjn2mK7lL%2F6%2B40TNCWfZa074nvoy5uBiRTD3o9eVRqx8H9Yu77hSAoQLcmzNpu%2FdqBUpnn7t0ETVWEPaSBVjeuWwJ2AgOuA1dJxx9QViejTU0a90HuA8qkW%2FoXE8YzHjxXecxQI9AYXngrMtqZ6kLCWlmUwNKDmGarm15HfWeI1f%2FZjtAmuLN1t8M4bcPkMestC0fSGDMXvapcwbiDLnXiMoJCnhWI5%2FMZckrxnmwU3Dxp30SEETM2wcZJAwHipsqkx%2Bk%2BTh3nHysO8re7j3qn0qSxm4%2BJsmRKUMSvLXORZY3ovbpg7UjwHPtszk4TjImhhxACdoqEAANwwE744DwbmrOPB%2Bl7Ttx9TfRmyXk9tVV641Be0L9ULGNdOG45q5GyHLGyp7VwvqZerUlKncicm3SbxkORWUKXLWTAiW%2FIDJrsdzuaPLN0zGnoVlZJyk5Ry2aSxiKS%2BMaUQOZ1Y3nHZfWHIOHBggQwtO%2BWBTXB2RVFI4p48brYugXxsAszbokAyngxUH6BqK5eyEydshooKsMlyskQdJ3VsuO%2BPaXvRWCnrSDxIaBGcWzJ73Z3LRWGMZjhB8Jeuc%2BVu5LELwBfPyRqW1EUSxGntA9%2FI2FIWdElrzLiJdaPR7B7nOj8ntcIsG43b8wNz%2BVeyR7o687tYJuoOxN3lg9v5IQ5IXeWAgGqqlt9rBDrZ7gt4Ni0bYLxrT4EkdfyqnxzjPqW%2ByafqZHKn4V91bUw%2Fq9n9F26vb82Or8%2FzUaixlsS%2BdoogtsVQ6SJn7ACwAJhWiDSJYAY3FonVqt7o2r6xQ3SsrVKNW0hSfrVrbe4wLUtBfWKpqs1GTCzpB3TVREqvfagTVN9Rd20HHUOmYnqFCmfW0f0Gstzwn%2FmWxVvICprJcOH6Pst7WPrJ%2FWvpXytS7K5n2Kgf7UWX6yIVJfV54f8WJ57pmVhysOIGPXJzM1D7%2BU7GPH4aH%2FqGW7QzGxPSBmZjv%2FO18qGjos%2BAMttWqRvOQLKiT4Lw4CJb4kpOA%2BgOW7t2zjfeQIpvNH%2BTLrNT8V4Pz8j8%3D%3C%2Fdiagram%3E%3C%2Fmxfile%3E)

## 🏗 Architecture

1.  **Ingestion**: `producer.py` connects to Coinbase WebSocket API (ticker channel) and pushes data to Kafka.
2.  **Streaming & Processing**:
    *   **Kafka**: Message broker for decoupling producers and consumers.
    *   **Consumer/Processor**: Reads from Kafka, calculates real-time features (RSI, volatility, lags), and routes data:
        *   **Hot Path**: Writes latest features to **DuckDB** for low-latency inference.
        *   **Cold Path**: Batches data to **Parquet** files for offline training.
        *   **Analytics**: Ingests into **ClickHouse** for historical analysis.
3.  **Machine Learning**:
    *   **Model**: LightGBM regressor predicting price movement.
    *   **Orchestration**: **Apache Airflow** schedules hourly retraining jobs.
    *   **Versioning**: Models are versioned by prediction horizon (e.g., `tick` vs `time` based).
4.  **Serving**:
    *   **FastAPI**: Serves predictions and real-time stats via REST and WebSocket.
5.  **Frontend**:
    *   **React Dashboard**: Visualization of real-time data and predictions (running on port 3000).

## 🚀 Tech Stack

*   **Streaming**: Kafka, Zookeeper, Confluent Kafka Python
*   **Storage**: ClickHouse (OLAP), DuckDB (Online Feature Store), Parquet (Offline)
*   **ML**: LightGBM, Scikit-Learn, Pandas
*   **Orchestration**: Apache Airflow (Dockerized)
*   **API**: FastAPI, Uvicorn
*   **Containerization**: Docker, Docker Compose

## 🛠 Prerequisites

*   Docker and Docker Compose installed on your machine.

## 🏃‍♂️ Getting Started

1.  **Clone the repository**
    ```bash
    git clone <repo-url>
    cd crypto_streaming_pipeline
    ```

2.  **Start the services**
    ```bash
    docker-compose up -d --build
    ```

3.  **Access Services**
    *   **Airflow UI**: [http://localhost:8080](http://localhost:8080) (User: `admin`, Pass: `admin`)
    *   **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
    *   **React Dashboard**: [http://localhost:3000](http://localhost:3000)
    *   **ClickHouse**: Port `8123` (HTTP) / `9000` (Native)

4.  **Run Producers/Consumers**
    *   **Producer**:
        ```bash
        # Run locally (requires python env) or add to docker-compose
        python producer.py
        ```
    *   **Consumer**:
        ```bash
        python consumer.py
        ```

## 🧠 Machine Learning

The pipeline supports dynamic prediction horizons:
*   **Tick-based**: Predict price $N$ ticks into the future.
*   **Time-based**: Predict price $N$ minutes into the future.

Configuration is handled via Environment Variables or Airflow Variables:
*   `HORIZON_TYPE`: `tick` or `time`
*   `HORIZON_VALUE`: Integer (e.g., `1` for next tick or 1 minute)

### Feature Engineering
The model uses:
*   **Lags**: `return_lag_1`, `return_lag_5`
*   **Rolling Stats**: Mean/Std (1m time-based & 20-tick based)
*   **Momentum**: RSI (14), Price Velocity
*   **Market Data**: Spread, Volume, Order Imbalance

## 📂 Project Structure

```
├── airflow/            # Airflow Dockerfile & config
├── api/                # FastAPI application
├── consumer/           # Kafka consumer & processor logic
├── dags/               # Airflow DAGs
├── dashboard/          # React frontend
├── ml/                 # ML training script
├── producer.py         # Coinbase WebSocket Producer
├── consumer.py         # Entry point for consumer
├── docker-compose.yml  # Service orchestration
└── requirements.txt    # Python dependencies
```
