"""Config / LLM provider fallback tests."""

import os
from unittest.mock import MagicMock, patch

import pytest

from resume_updater import config
from resume_updater.adapters import llm
from resume_updater.config import (
    Settings,
    clear_settings_cache,
    default_model_for_provider,
    has_openai_key,
    has_tavily_key,
    resolve_llm_provider,
)


@pytest.fixture(autouse=True)
def _clear_settings():
    clear_settings_cache()
    yield
    clear_settings_cache()


def test_resolve_provider_prefers_openai() -> None:
    s = Settings(openai_api_key="sk-test", tavily_api_key="")
    assert resolve_llm_provider(s) == "openai"
    assert has_openai_key(s) is True
    assert has_tavily_key(s) is False
    assert default_model_for_provider("openai", s) == s.openai_model


def test_resolve_provider_falls_back_to_ollama() -> None:
    s = Settings(openai_api_key="", ollama_model="llama3.2")
    assert resolve_llm_provider(s) == "ollama"
    assert default_model_for_provider("ollama", s) == "llama3.2"


def test_blank_openai_key_is_treated_as_missing() -> None:
    s = Settings(openai_api_key="   ")
    assert has_openai_key(s) is False
    assert resolve_llm_provider(s) == "ollama"


def test_parse_json_object_extracts_embedded() -> None:
    data = llm._parse_json_object('Here you go:\n{"title": "Eng", "company": "Acme"}\n')
    assert data["title"] == "Eng"


def test_client_uses_ollama_when_no_openai_key() -> None:
    clear_settings_cache()
    with patch.dict(os.environ, {"OPENAI_API_KEY": "", "TAVILY_API_KEY": ""}, clear=False):
        clear_settings_cache()
        # Force Settings without openai key regardless of user .env
        with patch(
            "resume_updater.adapters.llm.get_settings",
            return_value=Settings(openai_api_key="", ollama_base_url="http://localhost:11434/v1"),
        ):
            client, provider, supports_json = llm._client()
            assert provider == "ollama"
            assert supports_json is False
            assert str(client.base_url).rstrip("/").endswith("11434/v1")


def test_client_uses_openai_when_key_present() -> None:
    with patch(
        "resume_updater.adapters.llm.get_settings",
        return_value=Settings(openai_api_key="sk-live", openai_model="gpt-4o-mini"),
    ):
        client, provider, supports_json = llm._client()
        assert provider == "openai"
        assert supports_json is True


def test_ollama_connection_error_message() -> None:
    from openai import APIConnectionError
    from pydantic import BaseModel

    class Tiny(BaseModel):
        x: str = ""

    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = APIConnectionError(request=MagicMock())

    with (
        patch(
            "resume_updater.adapters.llm._client",
            return_value=(mock_client, "ollama", False),
        ),
        patch(
            "resume_updater.adapters.llm.get_settings",
            return_value=Settings(openai_api_key="", ollama_model="llama3.2"),
        ),
        pytest.raises(RuntimeError, match="local Ollama"),
    ):
        llm.chat_json(system="s", user="u", response_model=Tiny)
