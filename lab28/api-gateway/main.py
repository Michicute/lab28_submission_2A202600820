import os
import time
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

try:
    from prometheus_fastapi_instrumentator import Instrumentator
except ModuleNotFoundError:
    Instrumentator = None


VLLM_URL = os.environ.get("VLLM_URL") or os.environ.get("VLLM_NGROK_URL", "")
QDRANT_URL = os.environ.get("QDRANT_URL", "http://qdrant:6333")
REDIS_URL = os.environ.get("REDIS_URL", "redis://redis:6379")
MODEL_NAME = os.environ.get("MODEL_NAME", "Qwen/Qwen2.5-7B-Instruct-GPTQ-Int4")
VECTOR_SIZE = int(os.environ.get("VECTOR_SIZE", "384"))


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)
    embedding: list[float] | None = None


async def ensure_qdrant_collection() -> None:
    async with httpx.AsyncClient(timeout=5) as client:
        collection_url = f"{QDRANT_URL}/collections/documents"
        response = await client.get(collection_url)
        if response.status_code == 404:
            await client.put(
                collection_url,
                json={
                    "vectors": {
                        "size": VECTOR_SIZE,
                        "distance": "Cosine",
                    }
                },
            )
        elif response.status_code >= 400:
            response.raise_for_status()

        await client.put(
            f"{collection_url}/points",
            json={
                "points": [
                    {
                        "id": 1,
                        "vector": [0.1] * VECTOR_SIZE,
                        "payload": {
                            "id": "seed_doc_001",
                            "text": "AI platform integration seed document",
                        },
                    },
                    {
                        "id": 2,
                        "vector": [0.2] * VECTOR_SIZE,
                        "payload": {
                            "id": "seed_doc_002",
                            "text": "Kafka Prefect Delta Feast Qdrant observability flow",
                        },
                    },
                ]
            },
        )


async def ensure_feature_seed() -> None:
    try:
        import redis.asyncio as redis

        client = redis.from_url(REDIS_URL, decode_responses=True)
        await client.set(
            "feature:seed_doc_001",
            '{"text":"AI platform integration seed document","processed":true}',
        )
        await client.aclose()
    except Exception:
        # Redis readiness is checked separately; the API should still serve chat.
        return


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await ensure_qdrant_collection()
    except Exception:
        pass
    await ensure_feature_seed()
    yield


app = FastAPI(title="AI Platform API Gateway", lifespan=lifespan)
if Instrumentator:
    Instrumentator().instrument(app).expose(app)
else:
    @app.get("/metrics", response_class=PlainTextResponse)
    def metrics_fallback():
        return "lab28_api_gateway_up 1\n"


async def search_context(embedding: list[float]) -> list[dict[str, Any]]:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(
                f"{QDRANT_URL}/collections/documents/points/search",
                json={"vector": embedding, "limit": 3, "with_payload": True},
            )
            response.raise_for_status()
            return response.json().get("result", [])
    except Exception:
        return []


async def call_vllm(prompt: str) -> tuple[str, str]:
    if not VLLM_URL:
        return (
            "Fallback answer: platform engineering integrates data ingestion, "
            "feature/vector storage, model serving, and observability into one "
            "reliable operating layer.",
            "local-fallback",
        )

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{VLLM_URL.rstrip('/')}/v1/chat/completions",
                json={
                    "model": MODEL_NAME,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"], result.get("model", MODEL_NAME)
    except Exception:
        return (
            "Fallback answer: the remote Kaggle vLLM endpoint is unavailable, "
            "so the gateway degraded gracefully and returned a local response.",
            "local-fallback",
        )


@app.get("/")
def root():
    return {"status": "ok", "service": "api-gateway"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "qdrant_url": QDRANT_URL,
        "vllm_configured": bool(VLLM_URL),
    }


@app.post("/api/v1/chat")
async def chat(payload: ChatRequest):
    start = time.time()
    embedding = payload.embedding or [0.0] * VECTOR_SIZE
    if len(embedding) != VECTOR_SIZE:
        raise HTTPException(status_code=422, detail=f"embedding must have {VECTOR_SIZE} values")

    try:
        await ensure_qdrant_collection()
    except Exception:
        pass

    context = await search_context(embedding)
    prompt = f"Context: {context}\n\nQuery: {payload.query}"
    answer, model = await call_vllm(prompt)
    latency_ms = (time.time() - start) * 1000

    return {
        "answer": answer,
        "latency_ms": round(latency_ms, 2),
        "model": model,
        "context_count": len(context),
    }
