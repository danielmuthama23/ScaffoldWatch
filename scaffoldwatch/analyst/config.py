"""Settings from the environment or a local .env file. The API key is never written or logged."""
from __future__ import annotations
import os
import pathlib
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_MODEL = "gpt-6.2-sol"
DEFAULT_EMBED_MODEL = "text-embedding-3-small"


def read_env_file(path: pathlib.Path) -> dict:
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[name.removeprefix("export ").strip()] = value
    return values


@dataclass
class Settings:
    api_key: str | None = field(default=None, repr=False)
    model: str = DEFAULT_MODEL
    embed_model: str = DEFAULT_EMBED_MODEL

    @property
    def ai_enabled(self) -> bool:
        return bool(self.api_key)


def load(env_file: pathlib.Path | None = None) -> Settings:
    """Real environment variables win over the .env file."""
    values = read_env_file(env_file or ROOT / ".env")
    values.update({k: v for k, v in os.environ.items() if k.startswith("OPENAI_") and v})
    key = values.get("OPENAI_API_KEY", "").strip()
    if key.endswith("..."):          # the untouched placeholder from .env.example
        key = ""
    return Settings(api_key=key or None,
                    model=values.get("OPENAI_MODEL") or DEFAULT_MODEL,
                    embed_model=values.get("OPENAI_EMBED_MODEL") or DEFAULT_EMBED_MODEL)


def make_client(settings: Settings):
    """An OpenAI client, or None when no key is configured."""
    if not settings.ai_enabled:
        return None
    try:
        from openai import OpenAI
    except ImportError as exc:      # pragma: no cover - depends on the install
        raise RuntimeError("Install the AI extras first: "
                           "pip install -r requirements-analyst.txt") from exc
    return OpenAI(api_key=settings.api_key, timeout=90, max_retries=2)
