import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime


def load_data(**context):
    """
    Load clean data into PostgreSQL:
    - posts table: cleaned post records
    - etl_run_log table: metadata about each run
    """
    print("Reading clean data from /tmp/clean_data.csv...")
    df = pd.read_csv('/tmp/clean_data.csv')
    print(f"Loaded {len(df)} records to write to DB.")

    engine = create_engine("postgresql://airflow:airflow@postgres:5432/airflow")

    # Load main posts table
    df.to_sql('posts', engine, if_exists='replace', index=False)
    print(f"Loaded {len(df)} rows into 'posts' table.")

    # Write a run log entry
    log_df = pd.DataFrame([{
        'run_id': context.get('run_id', 'manual'),
        'run_timestamp': datetime.utcnow(),
        'rows_loaded': len(df),
        'source_url': 'https://jsonplaceholder.typicode.com/posts',
        'status': 'success'
    }])
    log_df.to_sql('etl_run_log', engine, if_exists='append', index=False)
    print("Run metadata written to 'etl_run_log' table.")
    print("Data loaded successfully into the database.")