import json
import subprocess
import time

import requests


BASE_URL = "http://localhost:8000"


def test_full_inference_returns_200():
    response = requests.post(
        f"{BASE_URL}/api/v1/chat",
        json={"query": "What is platform engineering?", "embedding": [0.1] * 384},
        timeout=30,
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["answer"]) > 10
    assert data["latency_ms"] < 2000


def test_health_check_passes():
    response = requests.get(f"{BASE_URL}/health", timeout=5)
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_kafka_ingest_and_qdrant_store():
    message = json.dumps({"id": "smoke_001", "text": "smoke test document"})
    result = subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "kafka",
            "kafka-console-producer",
            "--bootstrap-server",
            "localhost:9092",
            "--topic",
            "data.raw",
        ],
        input=message,
        text=True,
        capture_output=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr

    time.sleep(2)
    response = requests.get("http://localhost:6333/collections/documents", timeout=10)
    assert response.status_code == 200
    assert response.json()["result"]["points_count"] > 0


def test_observability_stack_accessible():
    prometheus = requests.get(
        "http://localhost:9090/api/v1/query",
        params={"query": "up"},
        timeout=10,
    )
    assert prometheus.status_code == 200
    assert prometheus.json()["status"] == "success"

    grafana = requests.get("http://localhost:3000/api/health", auth=("admin", "admin"), timeout=10)
    assert grafana.status_code == 200


def test_failure_path_and_feature_store():
    invalid = requests.post(f"{BASE_URL}/api/v1/chat", json={}, timeout=10)
    assert invalid.status_code == 422

    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "redis", "redis-cli", "keys", "feature:*"],
        text=True,
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert "feature:" in result.stdout
