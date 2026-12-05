"""Minimal client for any OpenAI-compatible chat API (tool calls and JSON)."""
import os
import time

import httpx


def enabled() -> bool:
    return bool(os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL"))


def chat(messages: list[dict], tools: list[dict] | None = None, retries: int = 3) -> dict:
    base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    body = {"model": os.environ["LLM_MODEL"], "messages": messages}
    if tools:
        body["tools"] = tools
    for attempt in range(retries):
        try:
            r = httpx.post(f"{base}/chat/completions", json=body, timeout=45,
                           headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}"})
            r.raise_for_status()
            return r.json()["choices"][0]["message"]
        except httpx.HTTPError as e:
            status = getattr(getattr(e, "response", None), "status_code", None)
            retryable = status is None or status == 429 or status >= 500
            if not retryable or attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("retries must be at least 1")
