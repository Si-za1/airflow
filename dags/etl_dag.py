import sys

# Ensure scripts/ is importable inside the Airflow container
sys.path.insert(0, '/opt/airflow/dags')

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.empty import EmptyOperator
from datetime import datetime, timedelta

from scripts.extract import extract_data
from scripts.transform import transform_data
from scripts.load import load_data


def validate_data(**context):
    """Sanity check: make sure the clean CSV exists and has rows."""
    import pandas as pd
    df = pd.read_csv('/tmp/clean_data.csv')
    row_count = len(df)
    print(f"Validation passed: {row_count} rows ready to load.")
    if row_count == 0:
        raise ValueError("Validation failed: clean_data.csv is empty!")
    return row_count


default_args = {
    'owner': 'airflow',
    'start_date': datetime(2025, 1, 1),
    'retries': 1,
    'retry_delay': timedelta(minutes=2),
    'email_on_failure': False,
}

with DAG(
    dag_id='etl_pipeline',
    default_args=default_args,
    description='ETL: fetch posts -> transform -> load into PostgreSQL',
    schedule_interval='@daily',
    catchup=False,
    tags=['etl', 'postgres', 'jsonplaceholder'],
) as dag:

    start = EmptyOperator(task_id='start')

    extract = PythonOperator(
        task_id='extract',
        python_callable=extract_data,
    )

    transform = PythonOperator(
        task_id='transform',
        python_callable=transform_data,
    )

    validate = PythonOperator(
        task_id='validate',
        python_callable=validate_data,
    )

    load = PythonOperator(
        task_id='load',
        python_callable=load_data,
    )

    end = EmptyOperator(task_id='end')

    start >> extract >> transform >> validate >> load >> end
