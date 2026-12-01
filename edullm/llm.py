"""Minimal OpenAI-compatible HTTP client built with the Python standard library."""

from __future__ import annotations

import json
from typing import Any, Iterable, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import LLMSettings


class LLMError(RuntimeError):
    """Raised when the remote model cannot produce a usable response."""


def _extract_text(payload: Mapping[str, Any]) -> str:
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("La réponse de l'API ne contient pas choices[0].message.content.") from exc

    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        if parts:
            return "\n".join(parts).strip()
    raise LLMError("Le contenu renvoyé par l'API possède un format non pris en charge.")


class OpenAICompatibleClient:
    """Call a chat-completions endpoint while keeping provider details configurable."""

    def __init__(self, settings: LLMSettings):
        self.settings = settings

    def complete(
        self,
        messages: Iterable[Mapping[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        self.settings.validate()
        body = {
            "model": self.settings.model,
            "messages": list(messages),
            "temperature": self.settings.temperature if temperature is None else temperature,
            "max_tokens": self.settings.max_tokens if max_tokens is None else max_tokens,
        }
        encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.settings.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "EduLLM/0.1",
            **self.settings.extra_headers,
        }
        request = Request(self.settings.endpoint, data=encoded, headers=headers, method="POST")

        try:
            with urlopen(request, timeout=self.settings.timeout_seconds) as response:
                raw = response.read().decode("utf-8")
        except HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")[:1500]
            raise LLMError(f"L'API a répondu avec le statut {exc.code}: {details}") from exc
        except URLError as exc:
            raise LLMError(f"Impossible de joindre l'API du LLM : {exc.reason}") from exc
        except TimeoutError as exc:
            raise LLMError("L'appel au LLM a dépassé le délai autorisé.") from exc

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMError("L'API n'a pas renvoyé de JSON valide.") from exc
        return _extract_text(payload)
