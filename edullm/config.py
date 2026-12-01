"""Configuration helpers with no third-party dependency."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from typing import Mapping


class ConfigurationError(ValueError):
    """Raised when the LLM configuration is incomplete or invalid."""


def load_env_file(path: str | Path = ".env") -> None:
    """Load a small .env file without overwriting existing environment variables."""

    env_path = Path(path)
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


def _read_extra_headers(raw: str) -> dict[str, str]:
    if not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConfigurationError("LLM_EXTRA_HEADERS_JSON doit contenir un objet JSON valide.") from exc
    if not isinstance(parsed, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in parsed.items()
    ):
        raise ConfigurationError("Les en-têtes supplémentaires doivent être des chaînes de caractères.")
    return parsed


@dataclass(slots=True)
class LLMSettings:
    """Settings for an OpenAI-compatible chat-completions endpoint."""

    api_key: str = ""
    base_url: str = ""
    model: str = ""
    timeout_seconds: int = 45
    max_tokens: int = 500
    temperature: float = 0.2
    extra_headers: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "LLMSettings":
        env = environ if environ is not None else os.environ
        return cls(
            api_key=env.get("LLM_API_KEY", "").strip(),
            base_url=env.get("LLM_BASE_URL", "").strip(),
            model=env.get("LLM_MODEL", "").strip(),
            timeout_seconds=int(env.get("LLM_TIMEOUT_SECONDS", "45")),
            max_tokens=int(env.get("LLM_MAX_TOKENS", "500")),
            temperature=float(env.get("LLM_TEMPERATURE", "0.2")),
            extra_headers=_read_extra_headers(env.get("LLM_EXTRA_HEADERS_JSON", "")),
        )

    @property
    def endpoint(self) -> str:
        base = self.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return f"{base}/chat/completions"

    def validate(self) -> None:
        missing = []
        if not self.api_key:
            missing.append("LLM_API_KEY")
        if not self.base_url:
            missing.append("LLM_BASE_URL")
        if not self.model:
            missing.append("LLM_MODEL")
        if missing:
            raise ConfigurationError("Configuration manquante : " + ", ".join(missing))
        if not self.base_url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
            raise ConfigurationError(
                "LLM_BASE_URL doit utiliser HTTPS, sauf pour un serveur local explicitement indiqué."
            )
        if not 1 <= self.max_tokens <= 4000:
            raise ConfigurationError("LLM_MAX_TOKENS doit être compris entre 1 et 4000.")
        if not 0 <= self.temperature <= 2:
            raise ConfigurationError("LLM_TEMPERATURE doit être comprise entre 0 et 2.")
