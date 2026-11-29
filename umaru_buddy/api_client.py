"""Minimal Gemini and Groq clients using environment-provided credentials."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import (
    AI_PROVIDER_ENV,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROQ_MODEL,
    GEMINI_KEY_ENV,
    GEMINI_MODEL_ENV,
    GROQ_KEY_ENV,
    GROQ_MODEL_ENV,
    PERSONA_PROMPT,
)


def ask_buddy(prompt: str) -> str:
    provider = os.getenv(AI_PROVIDER_ENV, "gemini").strip().lower()
    if provider == "gemini":
        return _ask_gemini(prompt)
    if provider == "groq":
        return _ask_groq(prompt)
    raise ValueError(f"Unsupported {AI_PROVIDER_ENV} value: {provider!r}; use gemini or groq.")


def _post(url: str, payload: dict, headers: dict | None = None) -> dict:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(f"AI provider returned HTTP {exc.code}.") from None
    except URLError as exc:
        raise RuntimeError(f"Could not reach the AI provider: {exc.reason}") from None
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"AI provider response failed: {exc}") from None


def _ask_gemini(prompt: str) -> str:
    key = os.getenv(GEMINI_KEY_ENV)
    if not key:
        raise RuntimeError(f"Set {GEMINI_KEY_ENV} in your environment to use Gemini.")
    model = os.getenv(GEMINI_MODEL_ENV, DEFAULT_GEMINI_MODEL)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    data = _post(url, {"systemInstruction": {"parts": [{"text": PERSONA_PROMPT}]}, "contents": [{"parts": [{"text": prompt}]}]})
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Gemini returned an unexpected response shape.") from exc


def _ask_groq(prompt: str) -> str:
    key = os.getenv(GROQ_KEY_ENV)
    if not key:
        raise RuntimeError(f"Set {GROQ_KEY_ENV} in your environment to use Groq.")
    model = os.getenv(GROQ_MODEL_ENV, DEFAULT_GROQ_MODEL)
    data = _post(
        "https://api.groq.com/openai/v1/chat/completions",
        {"model": model, "messages": [{"role": "system", "content": PERSONA_PROMPT}, {"role": "user", "content": prompt}]},
        {"Authorization": f"Bearer {key}"},
    )
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Groq returned an unexpected response shape.") from exc
