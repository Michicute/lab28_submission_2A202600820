import subprocess

import requests


results: dict[str, str] = {}


def check(name: str, fn) -> None:
    try:
        fn()
        results[name] = "PASS"
        print(f"  [PASS] {name}")
    except Exception as exc:
        results[name] = f"FAIL: {exc}"
        print(f"  [FAIL] {name}: {exc}")


def assert_status(url: str, expected: set[int] | None = None) -> None:
    response = requests.get(url, timeout=10)
    if expected:
        assert response.status_code in expected, response.status_code
    else:
        response.raise_for_status()


print("\n=== RELIABILITY ===")
check("Health check endpoint", lambda: assert_status("http://localhost:8000/health"))
check("API Gateway responds", lambda: assert_status("http://localhost:8000/docs"))

print("\n=== OBSERVABILITY ===")
check("Prometheus up", lambda: assert_status("http://localhost:9090/-/healthy"))
check("Grafana up", lambda: assert_status("http://localhost:3000/api/health"))
check("Metrics endpoint exposed", lambda: assert_status("http://localhost:8000/metrics"))

print("\n=== SECURITY ===")
check("Unauthorized request rejected", lambda: assert_status("http://localhost:8000/admin", {401, 403, 404}))

print("\n=== VECTOR STORE ===")
check("Qdrant healthy", lambda: assert_status("http://localhost:6333/healthz"))
check("Collection exists", lambda: assert_status("http://localhost:6333/collections/documents"))

print("\n=== FEATURE STORE ===")


def check_redis() -> None:
    result = subprocess.run(
        ["docker", "compose", "exec", "-T", "redis", "redis-cli", "ping"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "PONG" in result.stdout


check("Redis reachable", check_redis)

print("\n=== KAFKA ===")


def check_kafka_topics() -> None:
    result = subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "kafka",
            "kafka-topics",
            "--list",
            "--bootstrap-server",
            "localhost:9092",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "data.raw" in result.stdout


check("Kafka topics exist", check_kafka_topics)

passed = sum(1 for value in results.values() if value == "PASS")
total = len(results)
score = (passed / total) * 100
print(f"\n{'=' * 40}")
print(f"Production Readiness Score: {passed}/{total} = {score:.0f}%")
print(f"Target: >80% - Status: {'READY' if score >= 80 else 'NOT READY'}")
