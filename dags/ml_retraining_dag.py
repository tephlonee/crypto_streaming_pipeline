from datetime import datetime, timedelta
from pathlib import Path
import sys

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.models import Variable


PROJECT_ROOT = Path("/opt/airflow/project")
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.train import main as train_main  # noqa: E402


default_args = {
    "owner": "airflow",
    "retries": 0,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="ml_retraining",
    default_args=default_args,
    schedule_interval="0 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["ml", "crypto"],
) as dag:
    retrain_model = PythonOperator(
        task_id="train_ml_model",
        python_callable=train_main,
        op_kwargs={
            # Allows changing config via Airflow UI -> Admin -> Variables
            "horizon_type": Variable.get("horizon_type", default_var="tick"),
            "horizon_value": int(Variable.get("horizon_value", default_var="1")),
        },
    )