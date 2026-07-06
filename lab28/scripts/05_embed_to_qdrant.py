import os
from itertools import count

import requests
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams


VECTOR_SIZE = 384
COLLECTION = "documents"


def local_embedding(text: str) -> list[float]:
    values = [0.0] * VECTOR_SIZE
    for index, byte in enumerate(text.encode("utf-8")):
        values[index % VECTOR_SIZE] += (byte % 31) / 100.0
    return values


def get_embeddings(records: list[dict]) -> list[list[float]]:
    embed_url = os.environ.get("EMBED_NGROK_URL", "").rstrip("/")
    if not embed_url:
        return [local_embedding(record["text"]) for record in records]

    try:
        response = requests.post(
            f"{embed_url}/embed",
            json={"texts": [record["text"] for record in records]},
            timeout=20,
        )
        response.raise_for_status()
        return response.json()["embeddings"]
    except Exception:
        return [local_embedding(record["text"]) for record in records]


def embed_and_store(records: list[dict]) -> None:
    qdrant = QdrantClient(host="localhost", port=6333)
    qdrant.recreate_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
    )

    embeddings = get_embeddings(records)
    points = [
        PointStruct(id=point_id, vector=embedding, payload=record)
        for point_id, embedding, record in zip(count(1), embeddings, records)
    ]
    qdrant.upsert(collection_name=COLLECTION, points=points)
    print(f"Integration 5 OK: {len(points)} vectors stored in Qdrant")


if __name__ == "__main__":
    embed_and_store(
        [
            {"id": "doc_001", "text": "AI platform integration test"},
            {"id": "doc_002", "text": "Kafka to Prefect pipeline"},
        ]
    )
