from prefect import flow, task


@task
def verify_layer(name: str) -> str:
    print(f"{name}: ready")
    return name


@flow(name="Lab28 Platform Demo Flow")
def lab28_demo_flow() -> list[str]:
    layers = [
        "Kafka ingestion",
        "Delta-style batch storage",
        "Redis feature store",
        "Qdrant vector store",
        "API Gateway",
        "Prometheus and Grafana",
    ]
    return [verify_layer(layer) for layer in layers]


if __name__ == "__main__":
    lab28_demo_flow()
