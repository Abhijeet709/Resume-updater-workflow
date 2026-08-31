"""Prompt loader utilities."""

from functools import lru_cache
from importlib import resources


@lru_cache
def load_prompt(name: str) -> str:
    """Load a prompt markdown file from the prompts package directory."""
    # Prefer package data; fall back to sibling file path for editable installs
    try:
        root = resources.files("resume_updater").joinpath("prompts")
        path = root.joinpath(name)
        return path.read_text(encoding="utf-8")
    except (FileNotFoundError, TypeError, ModuleNotFoundError, AttributeError):
        from pathlib import Path

        local = Path(__file__).resolve().parent / name
        return local.read_text(encoding="utf-8")
