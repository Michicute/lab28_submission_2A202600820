# Lab 28 - Full Platform Integration Sprint

This folder contains the completed local AI platform stack for Lab 28:

- Kafka for event ingestion
- Prefect flow for Kafka to Delta-style parquet
- Redis as the Feast online store
- Qdrant vector store
- FastAPI API gateway with Prometheus metrics
- Prometheus and Grafana observability
- Kaggle/vLLM integration with local fallback for demos and smoke tests

## 1. Start Platform

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
```

`kafka-init`, `qdrant-init`, and `redis-init` are one-shot setup containers. Their healthy final state is `exited (0)` after Kafka topic, Qdrant collection, and Redis seed data are created.

Dashboards:

- API Gateway: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Prefect UI: http://localhost:4200
- Grafana: http://localhost:3000, login `admin` / `admin`
- Prometheus: http://localhost:9090
- Qdrant: http://localhost:6333/dashboard

## 2. Kaggle GPU

If you have a Kaggle vLLM tunnel, put it in `.env`:

```bash
VLLM_NGROK_URL=https://your-vllm-url.ngrok-free.app
EMBED_NGROK_URL=https://your-embedding-url.ngrok-free.app
```

When these values are empty or unreachable, the gateway returns a deterministic local fallback answer so the platform still demonstrates graceful degradation.

## 3. Run Integration Scripts

```bash
docker compose exec prefect-worker python /opt/prefect/flows/lab28_demo_flow.py
python scripts/01_ingest_to_kafka.py
docker compose exec prefect-worker python /opt/prefect/flows/kafka_to_delta.py
python scripts/03_delta_to_feast.py
python scripts/05_embed_to_qdrant.py
python scripts/09_verify_observability.py
```

## 4. Smoke Tests

```bash
pytest smoke-tests/ -v
```

Expected result: 5 tests passing.

## 5. Production Readiness

```bash
python scripts/production_readiness_check.py
```

Expected result: score above 80%.

## Submission Notes

Suggested screenshots:

- Prefect UI at http://localhost:4200
- API call result from `curl http://localhost:8000/health`
- Grafana health/dashboard at http://localhost:3000
- `pytest smoke-tests/ -v`
- `python scripts/production_readiness_check.py`
