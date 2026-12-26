import httpx
from fastapi import HTTPException

from .config import settings

BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _post(path: str, body: dict) -> dict:
    try:
        response = httpx.post(f"{BASE}/{path}", json=body, timeout=60,
                              headers={"x-goog-api-key": settings.gemini_api_key})
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        raise HTTPException(502, f"Gemini returned {error.response.status_code}")
    except httpx.HTTPError:
        raise HTTPException(502, "Could not reach Gemini")
    return response.json()


def embed(texts: list[str], task: str) -> list[list[float]]:
    model = settings.embed_model
    requests = [{"model": f"models/{model}", "content": {"parts": [{"text": t}]},
                 "taskType": task, "outputDimensionality": 768} for t in texts]
    data = _post(f"{model}:batchEmbedContents", {"requests": requests})
    return [item["values"] for item in data["embeddings"]]


def generate(system: str, prompt: str) -> str:
    data = _post(f"{settings.chat_model}:generateContent", {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
    })
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise HTTPException(502, "Gemini gave no answer")
