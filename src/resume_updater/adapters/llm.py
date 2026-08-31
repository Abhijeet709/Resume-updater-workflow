"""OpenAI chat adapter with structured JSON responses."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel

from resume_updater.config import get_settings

T = TypeVar("T", bound=BaseModel)


def _client() -> OpenAI:
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.")
    return OpenAI(api_key=settings.openai_api_key)


def chat_json(
    *,
    system: str,
    user: str,
    response_model: type[T],
    model: str | None = None,
    temperature: float | None = None,
) -> T:
    """Call OpenAI and parse the response as response_model."""
    settings = get_settings()
    client = _client()
    model_name = model or settings.openai_model
    temp = settings.openai_temperature if temperature is None else temperature

    schema_hint = json.dumps(response_model.model_json_schema(), indent=2)
    full_system = (
        f"{system}\n\n"
        "Respond with a single JSON object only (no markdown fences) that validates "
        f"against this JSON Schema:\n{schema_hint}"
    )

    completion = client.chat.completions.create(
        model=model_name,
        temperature=temp,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": full_system},
            {"role": "user", "content": user},
        ],
    )
    content = completion.choices[0].message.content or "{}"
    content = _strip_fences(content)
    data = json.loads(content)
    return response_model.model_validate(data)


def chat_text(
    *,
    system: str,
    user: str,
    model: str | None = None,
    temperature: float | None = None,
) -> str:
    settings = get_settings()
    client = _client()
    model_name = model or settings.openai_model
    temp = settings.openai_temperature if temperature is None else temperature
    completion = client.chat.completions.create(
        model=model_name,
        temperature=temp,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return completion.choices[0].message.content or ""


def _strip_fences(text: str) -> str:
    text = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return text
