# Lab 28 Submission - 2A202600820

This repository contains the completed Lab 28 AI platform integration demo.

## Contents

```text
lab28_submission_2A202600820
├── lab28/
│   ├── docker-compose.yml
│   ├── prefect/flows/
│   ├── scripts/
│   ├── api-gateway/
│   └── monitoring/
├── screenshots/
│   ├── prefect_ui.png
│   ├── api_gateway.png
│   └── grafana_dashboard.png
├── smoke_tests_results.png
├── production_readiness.png
├── ANSWER.md
└── README.md
```

## Start Platform

```bash
cd lab28
cp .env.example .env
docker compose up -d --build
docker compose ps
```

Init containers such as `kafka-init`, `qdrant-init`, and `redis-init` are expected to finish with `exited (0)` after creating the Kafka topic, Qdrant collection, and Redis seed data.

## Access Dashboards

- API Gateway: http://localhost:8000/docs
- Health check: http://localhost:8000/health
- Prefect UI: http://localhost:4200
- Grafana: http://localhost:3000, login `admin` / `admin`
- Grafana dashboard: http://localhost:3000/d/lab28-ai-platform/lab28-ai-platform-observability
- Prometheus: http://localhost:9090
- Qdrant dashboard: http://localhost:6333/dashboard

## Run Prefect Demo Flow

```bash
docker compose exec prefect-worker python /opt/prefect/flows/lab28_demo_flow.py
```

Then open Prefect UI and check **Flow Runs** for `Lab28 Platform Demo Flow`.

## Run Integration Scripts

```bash
python scripts/01_ingest_to_kafka.py
python scripts/05_embed_to_qdrant.py
python scripts/09_verify_observability.py
```

The gateway and embedding scripts include local fallback behavior when Kaggle/vLLM tunnel URLs are not configured.

## Smoke Tests

```bash
pytest smoke-tests/ -v
```

Expected result: 5 tests passing.

## Production Readiness

```bash
python scripts/production_readiness_check.py
```

Expected result: score above 80% and status `READY`.

## Written Answers

See `ANSWER.md` for the 5 required submission questions.
