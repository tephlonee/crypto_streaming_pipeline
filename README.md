# Crypto Streaming & ML Pipeline

A real-time cryptocurrency data engineering and machine learning pipeline. This project ingests real-time market data from Coinbase, processes it via Kafka, stores it for analytics (ClickHouse) and online inference (DuckDB), and orchestrates ML model retraining using Airflow.

![Project Architecture](Coinbase_Crypto_Streaming_Pipeline.drawio.svg)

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
