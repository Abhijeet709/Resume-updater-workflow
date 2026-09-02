"""LLM chat adapter: OpenAI when keyed, otherwise local Ollama."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from openai import APIConnectionError, OpenAI
from pydantic import BaseModel
from rich.console import Console

from resume_updater.config import (
    default_model_for_provider,
    get_settings,
    resolve_llm_provider,
)

T = TypeVar("T", bound=BaseModel)
console = Console(stderr=True)


def _client() -> tuple[OpenAI, str, bool]:
    """
    Return (client, provider_name, supports_json_response_format).

    OpenAI is used when OPENAI_API_KEY is set; otherwise Ollama's OpenAI-compatible
    endpoint at OLLAMA_BASE_URL (default http://localhost:11434/v1).
    """
    settings = get_settings()
    provider = resolve_llm_provider(settings)

    if provider == "openai":
        return OpenAI(api_key=settings.openai_api_key), "openai", True

    console.print(
        "[yellow]OPENAI_API_KEY not set — using local Ollama[/yellow] "
        f"({settings.ollama_base_url}, model={settings.ollama_model})"
    )
    client = OpenAI(
        base_url=settings.ollama_base_url,
        api_key=settings.ollama_api_key or "ollama",
    )
    return client, "ollama", False


def chat_json(
    *,
    system: str,
    user: str,
    response_model: type[T],
    model: str | None = None,
    temperature: float | None = None,
) -> T:
    """Call the active LLM and parse the response as response_model."""
    settings = get_settings()
    client, provider, supports_json_format = _client()
    model_name = model or default_model_for_provider(provider, settings)  # type: ignore[arg-type]
    temp = settings.openai_temperature if temperature is None else temperature

    schema_hint = json.dumps(response_model.model_json_schema(), indent=2)
    full_system = (
        f"{system}\n\n"
        "Respond with a single JSON object only (no markdown fences) that validates "
        f"against this JSON Schema:\n{schema_hint}"
    )

    kwargs: dict = {
        "model": model_name,
        "temperature": temp,
        "messages": [
            {"role": "system", "content": full_system},
            {"role": "user", "content": user},
        ],
    }
    if supports_json_format:
        kwargs["response_format"] = {"type": "json_object"}

    try:
        completion = client.chat.completions.create(**kwargs)
    except APIConnectionError as exc:
        if provider == "ollama":
            raise RuntimeError(
                "Could not reach local Ollama. Start it (e.g. `ollama serve`) and pull a model "
                f"(e.g. `ollama pull {settings.ollama_model}`), or set OPENAI_API_KEY."
            ) from exc
        raise

    content = completion.choices[0].message.content or "{}"
    content = _strip_fences(content)
    data = _parse_json_object(content)
    return response_model.model_validate(data)


def chat_text(
    *,
    system: str,
    user: str,
    model: str | None = None,
    temperature: float | None = None,
) -> str:
    settings = get_settings()
    client, provider, _ = _client()
    model_name = model or default_model_for_provider(provider, settings)  # type: ignore[arg-type]
    temp = settings.openai_temperature if temperature is None else temperature

    try:
        completion = client.chat.completions.create(
            model=model_name,
            temperature=temp,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
    except APIConnectionError as exc:
        if provider == "ollama":
            raise RuntimeError(
                "Could not reach local Ollama. Start it (e.g. `ollama serve`) and pull a model "
                f"(e.g. `ollama pull {settings.ollama_model}`), or set OPENAI_API_KEY."
            ) from exc
        raise

    return completion.choices[0].message.content or ""


def _strip_fences(text: str) -> str:
    text = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text


def _parse_json_object(text: str) -> dict:
    """Parse JSON; if the model wrapped extra text, extract the first object."""
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
        raise ValueError("JSON root must be an object")
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            data = json.loads(text[start : end + 1])
            if isinstance(data, dict):
                return data
        raise
