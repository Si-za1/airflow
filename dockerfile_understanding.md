# Docker Compose - The Guide
### Airflow + PostgreSQL ETL Stack

---

## What is a Docker Compose File?

A `docker-compose.yml` is a configuration file that tells Docker **how to run multiple containers together as one system**. 
Instead of running each container manually with long `docker run` commands, you define everything in one file and start it all with:

```bash
docker compose up
```

Think of it as a **recipe** - each service is an ingredient, and Docker Compose is the chef that puts it all together.

---

## File Format Basics

```yaml
key: value           # a simple setting
key:                 # a block with sub-settings
  sub-key: value
  another: value
```

- Uses **YAML** format - indentation matters (2 spaces per level)
- `#` is a comment
- `-` means it's a list item

---

## Full File Walkthrough

### 1. Version Declaration

```yaml
version: '3.8'
```

Tells Docker which version of the Compose specification to use. 
Version `3.8` supports features like 

`condition: service_completed_successfully` used later.

---

### 2. YAML Anchor - Reusable Config Block

```yaml
x-airflow-common: &airflow-common
  image: apache/airflow:2.7.0
  environment:
    AIRFLOW__CORE__EXECUTOR: LocalExecutor
    AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:airflow@postgres:5432/airflow
    AIRFLOW__CORE__FERNET_KEY: ''
    AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION: 'false'
    AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
    AIRFLOW__WEBSERVER__EXPOSE_CONFIG: 'true'
    PYTHONPATH: /opt/airflow/dags
  volumes:
    - ./dags:/opt/airflow/dags
    - ./scripts:/opt/airflow/dags/scripts
    - ./logs:/opt/airflow/logs
    - ./requirements.txt:/requirements.txt
  depends_on:
    postgres:
      condition: service_healthy
```

**What is `x-airflow-common`?**

This is a **YAML anchor** - a reusable block of config. The `&airflow-common` part gives it a name. Any service can "inherit" it by writing `<<: *airflow-common`. This avoids repeating the same settings 3 times across the three Airflow services.

> Think of it like a base class in programming — define once, reuse everywhere.

**Breaking down each setting:**

| Setting | What it does |
|---|---|
| `image: apache/airflow:2.7.0` | Use the official Airflow Docker image — Airflow is pre-installed here, no manual install needed |
| `AIRFLOW__CORE__EXECUTOR: LocalExecutor` | Run tasks locally in the same process (simple setup, no Celery/Kubernetes needed) |
| `AIRFLOW__DATABASE__SQL_ALCHEMY_CONN` | The database connection string — tells Airflow where its metadata database lives |
| `AIRFLOW__CORE__FERNET_KEY: ''` | Encryption key for sensitive values (left empty here for local dev) |
| `AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION: 'false'` | New DAGs start active (not paused) when created |
| `AIRFLOW__CORE__LOAD_EXAMPLES: 'false'` | Don't load Airflow's built-in example DAGs (keeps the UI clean) |
| `AIRFLOW__WEBSERVER__EXPOSE_CONFIG: 'true'` | Show the Airflow config in the web UI (useful for debugging) |
| `PYTHONPATH: /opt/airflow/dags` | Lets Python find modules inside the `dags/` folder |

**The Database Connection String explained:**

```
postgresql+psycopg2://airflow:airflow@postgres:5432/airflow
│           │          │       │        │        │     │
│           │          │       │        │        │     └─ database name
│           │          │       │        │        └─ port
│           │          │       │        └─ hostname (the postgres service name)
│           │          │       └─ password
│           │          └─ username
│           └─ Python driver (psycopg2)
└─ database type
```

**Volumes — mounting local folders into the container:**

```yaml
volumes:
  - ./dags:/opt/airflow/dags         # your local dags/ → inside container
  - ./scripts:/opt/airflow/dags/scripts
  - ./logs:/opt/airflow/logs
  - ./requirements.txt:/requirements.txt
```

Format: `local_path:container_path`

This means your local files are **live-linked** into the container. Edit a DAG file locally → it instantly updates inside the running container. No rebuild needed.

**depends_on:**

```yaml
depends_on:
  postgres:
    condition: service_healthy
```

All Airflow services wait for `postgres` to pass its healthcheck before starting. Without this, Airflow would crash trying to connect to a database that isn't ready yet.

---

### 3. Services

The `services:` block is where all the containers are defined.

---

#### 🐘 Service: `postgres`

```yaml
postgres:
  image: postgres:13
  environment:
    POSTGRES_USER: airflow
    POSTGRES_PASSWORD: airflow
    POSTGRES_DB: airflow
  ports:
    - "5432:5432"
  volumes:
    - postgres_data:/var/lib/postgresql/data
  healthcheck:
    test: ["CMD", "pg_isready", "-U", "airflow"]
    interval: 5s
    retries: 5
```

| Setting | What it does |
|---|---|
| `image: postgres:13` | Official PostgreSQL 13 image - database pre-installed |
| `POSTGRES_USER: airflow` | Creates a database user named `airflow` on first start |
| `POSTGRES_PASSWORD: airflow` | Password for that user |
| `POSTGRES_DB: airflow` | Creates a database named `airflow` on first start |
| `ports: "5432:5432"` | Exposes the database on your local machine at port 5432 (format: `host:container`) |
| `volumes: postgres_data:...` | Stores database files in a named volume - data survives container restarts |
| `healthcheck` | Runs `pg_isready` every 5 seconds to confirm the database is accepting connections |

**Credentials at a glance:**

```
Host:     localhost  (from your machine) / postgres (from other containers)
Port:     5432
User:     airflow
Password: airflow
Database: airflow
```

---

#### 🖥️ Service: `pgadmin`

```yaml
pgadmin:
  image: dpage/pgadmin4:latest
  environment:
    PGADMIN_DEFAULT_EMAIL: admin@admin.com
    PGADMIN_DEFAULT_PASSWORD: admin
  ports:
    - "5050:80"
  depends_on:
    - postgres
  volumes:
    - pgadmin_data:/var/lib/pgadmin
```

A web-based GUI for browsing your PostgreSQL database. Access it at **http://localhost:5050**.

| Setting | What it does |
|---|---|
| `PGADMIN_DEFAULT_EMAIL` | Login email for the pgAdmin web UI |
| `PGADMIN_DEFAULT_PASSWORD` | Login password |
| `ports: "5050:80"` | pgAdmin runs on port 80 inside container → exposed as port 5050 on your machine |
| `depends_on: postgres` | Starts after postgres (but doesn't wait for healthy, just started) |

**Login credentials:**

```
URL:      http://localhost:5050
Email:    admin@admin.com
Password: admin
```

---

#### ⚙️ Service: `airflow-init`

```yaml
airflow-init:
  <<: *airflow-common
  command: bash -c "pip install -r /requirements.txt --quiet && airflow db migrate && airflow users create --username admin --password admin --firstname Admin --lastname User --role Admin --email admin@example.com"
  restart: "no"
```

**What `<<: *airflow-common` does:** Pulls in all the shared config from the YAML anchor (image, env vars, volumes, depends_on) — like inheriting a base class.

This is a **one-time setup container**. It runs three commands sequentially:

```bash
pip install -r /requirements.txt --quiet   # 1. Install your extra Python packages
airflow db migrate                          # 2. Create all Airflow metadata tables in Postgres
airflow users create ...                    # 3. Create the admin web UI user
```

Then it **exits**. `restart: "no"` ensures it never restarts — it's a setup job, not a long-running service.

**The admin user it creates:**

```
Username: admin
Password: admin
Role:     Admin
Email:    admin@example.com
```

---

#### 🔄 Service: `airflow-scheduler`

```yaml
airflow-scheduler:
  <<: *airflow-common
  command: bash -c "pip install -r /requirements.txt --quiet && airflow scheduler"
  depends_on:
    airflow-init:
      condition: service_completed_successfully
  restart: always
```

The **brain of Airflow**. It continuously:
- Scans the `dags/` folder for DAG files
- Checks which DAGs are scheduled to run
- Triggers tasks and manages their execution order

`condition: service_completed_successfully` — waits for `airflow-init` to finish (not just start) before starting. This ensures the database is fully set up first.

`restart: always` — if the scheduler crashes, Docker automatically restarts it.

---

#### 🌐 Service: `airflow-webserver`

```yaml
airflow-webserver:
  <<: *airflow-common
  command: bash -c "pip install -r /requirements.txt --quiet && airflow webserver"
  ports:
    - "8080:8080"
  depends_on:
    airflow-init:
      condition: service_completed_successfully
  restart: always
  healthcheck:
    test: ["CMD", "curl", "--fail", "http://localhost:8080/health"]
    interval: 30s
    timeout: 10s
    retries: 5
```

The **Airflow web UI**. Access it at **http://localhost:8080**.

| Setting | What it does |
|---|---|
| `ports: "8080:8080"` | Exposes the UI on port 8080 of your local machine |
| `healthcheck` | Hits `/health` endpoint every 30s to confirm the UI is alive |
| `restart: always` | Auto-restarts if it crashes |

**Login credentials:**

```
URL:      http://localhost:8080
Username: admin
Password: admin
```

---

### 4. Named Volumes

```yaml
volumes:
  postgres_data:
  pgadmin_data:
```

Named volumes are **persistent storage** managed by Docker. Unlike bind mounts (`./local:/container`), named volumes live inside Docker's own storage area on your machine.

| Volume | Used by | Stores |
|---|---|---|
| `postgres_data` | postgres | All database files — tables, rows, indexes |
| `pgadmin_data` | pgadmin | pgAdmin settings and server registrations |

If you run `docker compose down`, containers are removed but these volumes survive — your data is safe. To delete everything including data:

```bash
docker compose down -v   # the -v flag removes volumes too
```

---

## How Everything Connects

```
Your Machine
├── http://localhost:8080  ──▶  airflow-webserver  ─┐
├── http://localhost:5050  ──▶  pgadmin             │  all talk to postgres
└── localhost:5432         ──▶  postgres  ◀──────────┴── airflow-scheduler
                                                         airflow-init
```

All containers share the **same internal Docker network** by default. They reference each other by **service name** as hostname (e.g., the postgres connection string uses `@postgres:5432` — not `localhost`).

---

## Startup Order (Dependency Chain)

```
postgres
  │ (healthcheck passes)
  ▼
airflow-init   ← runs once: pip install + db migrate + create admin user
  │ (exits successfully)
  ├──▶  airflow-scheduler  (pip install + start scheduler)
  └──▶  airflow-webserver  (pip install + start webserver)

pgadmin        ← starts independently after postgres starts
```

---

## All Credentials at a Glance

| Service | URL | Username | Password |
|---|---|---|---|
| Airflow UI | http://localhost:8080 | `admin` | `admin` |
| pgAdmin | http://localhost:5050 | `admin@admin.com` | `admin` |
| PostgreSQL | localhost:5432 | `airflow` | `airflow` |

---

## Key Commands

```bash
# Start all services (builds if needed)
docker compose up --build

# Start in background (detached mode)
docker compose up -d

# View logs for a specific service
docker compose logs airflow-scheduler

# Stop all containers (data volumes kept)
docker compose down

# Stop all containers AND delete all data
docker compose down -v

# See what's running
docker compose ps
```

---

## Summary

| Concept | Example in this file |
|---|---|
| Pre-built image | `apache/airflow:2.7.0`, `postgres:13` |
| Environment variables | Database credentials, Airflow config flags |
| Port mapping (`host:container`) | `"8080:8080"`, `"5050:80"` |
| Bind mount (local folder → container) | `./dags:/opt/airflow/dags` |
| Named volume (persistent data) | `postgres_data:/var/lib/postgresql/data` |
| Healthcheck | `pg_isready` on postgres, `curl /health` on webserver |
| Dependency ordering | `condition: service_healthy`, `condition: service_completed_successfully` |
| YAML anchor (reusable block) | `&airflow-common` / `<<: *airflow-common` |
| One-time init container | `airflow-init` with `restart: "no"` |