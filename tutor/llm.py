"""A thin wrapper around any OpenAI-compatible chat API.

Every LLM call in this project goes through `chat()`. Keeping it in one place means
that later we can log cost/latency, cache answers or swap providers in one line.
"""
from __future__ import annotations

import time

from tutor import config

_client = None
LOG: list[dict] = []


def get_client():
    """Create the API client once and reuse it."""
    global _client
    if _client is None:
        from openai import OpenAI

        if not config.LLM_API_KEY and "localhost" not in config.LLM_BASE_URL:
            raise RuntimeError(
                "LLM_API_KEY is not set. Copy .env.example to .env and fill it in "
                "(see setup/setup_guide.md)."
            )
        _client = OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY or "ollama")
    return _client


_LAST_CALL = 0.0

def chat(messages: list[dict], model: str | None = None, temperature: float = 0.0,
         max_tokens: int = 4096, retries: int = 5) -> str:
    """Send a list of chat messages and return the assistant's reply as a string."""
    global _LAST_CALL
    model = model or config.LLM_MODEL
    if not model:
        raise RuntimeError("LLM_MODEL is not set in your .env")

    client = get_client()

    for attempt in range(retries):
        wait = 4.5 - (time.perf_counter() - _LAST_CALL)
        if wait > 0:
            time.sleep(wait)
        try:
            _LAST_CALL = time.perf_counter()
            start = time.perf_counter()
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            elapsed = time.perf_counter() - start

            usage = getattr(response, "usage", None)
            LOG.append({
                "model": model,
                "latency": elapsed,
                "prompt_tokens": getattr(usage, "prompt_tokens", 0) or 0,
                "completion_tokens": getattr(usage, "completion_tokens", 0) or 0,
            })
            return response.choices[0].message.content or ""
        except Exception as e:
            if attempt == retries - 1:
                raise
            delay = 20 * (attempt + 1) if "429" in str(e) else 5 * (2 ** attempt)
            time.sleep(delay)

    return ""

             
def summary() -> None:
    """Print total calls, average latency, and total tokens logged."""
    if not LOG:
        print("No LLM calls logged.")
        return
    total_calls = len(LOG)
    avg_latency = sum(entry["latency"] for entry in LOG) / total_calls
    total_tokens = sum(entry["prompt_tokens"] + entry["completion_tokens"] for entry in LOG)
    print(f"Calls: {total_calls} | Avg latency: {avg_latency:.2f}s | Total tokens: {total_tokens}")



def ask(question: str, system: str = "You are a helpful tutor for data structures and algorithms.") -> str:
    """Convenience: one question in, one answer out."""
    return chat([{"role": "system", "content": system}, {"role": "user", "content": question}])
