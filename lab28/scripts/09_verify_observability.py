import os

import requests


def check_prometheus() -> None:
    response = requests.get(
        "http://localhost:9090/api/v1/query",
        params={"query": 'up{job="api-gateway"}'},
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["result"], "api-gateway target not found in Prometheus"
    print("Integration 9 OK: Prometheus metrics flowing")


def check_langsmith() -> None:
    api_key = os.environ.get("LANGCHAIN_API_KEY")
    if not api_key:
        print("Integration 10 SKIPPED: LANGCHAIN_API_KEY is not configured")
        return

    from langsmith import Client

    client = Client(api_key=api_key)
    runs = list(client.list_runs(project_name=os.environ.get("LANGCHAIN_PROJECT", "lab28-platform"), limit=1))
    assert runs, "No LangSmith runs found"
    print("Integration 10 OK: LangSmith traces visible")


if __name__ == "__main__":
    check_prometheus()
    check_langsmith()
