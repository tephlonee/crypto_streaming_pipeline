FROM python:3.11-slim

# Install system dependencies
# libgomp1 is needed for LightGBM
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

ENV AIRFLOW_HOME=/opt/airflow

# Copy requirements from root context
COPY requirements.txt /requirements.txt

# Install Airflow and project dependencies
RUN pip install --no-cache-dir "apache-airflow==2.9.3" -r /requirements.txt

WORKDIR /opt/airflow

# Create entrypoint script to initialize DB, create user, and start services
# This runs scheduler in background and webserver in foreground
RUN echo '#!/bin/bash' > /entrypoint.sh && \
    echo 'set -e' >> /entrypoint.sh && \
    echo 'airflow db migrate' >> /entrypoint.sh && \
    echo 'airflow users create --username admin --password admin --firstname Admin --lastname User --role Admin --email admin@example.com || true' >> /entrypoint.sh && \
    echo 'airflow scheduler &' >> /entrypoint.sh && \
    echo 'exec airflow webserver' >> /entrypoint.sh && \
    chmod +x /entrypoint.sh

CMD ["/entrypoint.sh"]