# Airflow ETL Pipeline - Setup & Run Guide

## Project Structure

```
airflow/
├── dags/
│   └── etl_dag.py          # DAG: start → extract → transform → validate → load → end
├── scripts/
│   ├── __init__.py          # ← NEW: makes scripts/ a Python package
│   ├── extract.py           # Fetches posts from JSONPlaceholder API
│   ├── transform.py         # Cleans & transforms data (adds word_count column)
│   └── load.py              # Loads into PostgreSQL (posts + etl_run_log tables)
├── logs/                    # Auto-created by Docker
├── docker-compose.yml
├── requirements.txt
└── .env
```

---

## What Gets Created in PostgreSQL

After the DAG runs, two tables appear in the `airflow` database:

| Table | Description |
|---|---|
| `posts` | 100 rows from JSONPlaceholder - userId, id, title (uppercased), word_count |
| `etl_run_log` | One row per DAG run - run_id, timestamp, rows_loaded, source_url, status |

---

## How to Run

### 1. Start everything
```bash
cd airflow
mkdir -p logs
docker compose up --build
```
> First startup takes ~2–3 minutes (DB init + pip installs).

### 2. Open Airflow UI

## How Airflow is Installed (via Docker)

Airflow is **not installed manually**. Instead, the official pre-built Docker image is used:

```yaml
image: apache/airflow:2.7.0
```

- URL: http://localhost:8080
- Username: `..`
- Password: `..`
- Find the **`etl_pipeline`** DAG → click the ▶ **Trigger DAG** button

### 3. Open pgAdmin
- URL: http://localhost:5050
- Email: `..`
- Password: `..`

**Connect pgAdmin to Postgres:**
1. Right-click **Servers** → **Register > Server**
2. **General tab** → Name: `Local Airflow`
3. **Connection tab**:
   - Host: `postgres`
   - Port: `5432`
   - Database: `airflow`
   - Username: `airflow`
   - Password: `airflow`
4. Click **Save**

**Find your tables:**
```
Servers → Local Airflow → Databases → airflow → Schemas → public → Tables
```
You'll see: `posts` and `etl_run_log`

---

## DAG Pipeline Flow

```
start → extract → transform → validate → load → end
```

| Task | What it does |
|---|---|
| `start` | Dummy start marker |
| `extract` | GET https://jsonplaceholder.typicode.com/posts → `/tmp/raw_data.csv` |
| `transform` | Filter columns, uppercase title, add word_count → `/tmp/clean_data.csv` |
| `validate` | Confirm CSV has rows (fails DAG if empty) |
| `load` | Write to `posts` table + append to `etl_run_log` |
| `end` | Dummy end marker |

---

## Stopping

```bash
docker compose down          # stop containers
docker compose down -v       # stop + delete all data volumes
```

---


