"""Dependency-free local web interface for ENS-TECH."""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from typing import Any

from edullm.config import ConfigurationError, LLMSettings, load_env_file
from edullm.documents import load_document_bytes
from edullm.llm import LLMError, OpenAICompatibleClient
from edullm.pipeline import EduLLMPipeline
from edullm.retrieval import TfidfRetriever


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
SAMPLE_COURSE = ROOT / "data" / "sample_course.txt"


class PreviewClient:
    """Exercise the full pipeline without making a remote request."""

    def complete(self, messages, **kwargs):
        content = "\n".join(message.get("content", "") for message in messages)
        if '<SOURCE id="S1"' in content:
            return (
                "Aperçu local : ENS-TECH a retrouvé des passages du cours et préparé une "
                "question pour le modèle [S1]. Configurez l’API pour obtenir sa réponse."
            )
        return (
            "Aperçu local : la question est prête à être envoyée au modèle seul. "
            "Configurez l’API pour obtenir sa réponse."
        )


def create_runtime() -> tuple[EduLLMPipeline, bool, str, int]:
    load_env_file(ROOT / ".env")
    settings = LLMSettings.from_env()
    live = True
    try:
        settings.validate()
        client = OpenAICompatibleClient(settings)
        model_name = settings.model
    except ConfigurationError:
        live = False
        client = PreviewClient()
        model_name = "Preview mode"

    chunks = load_document_bytes(SAMPLE_COURSE.name, SAMPLE_COURSE.read_bytes())
    pipeline = EduLLMPipeline(client, TfidfRetriever(chunks))
    return pipeline, live, model_name, len(chunks)


PIPELINE, LIVE_MODE, MODEL_NAME, CHUNK_COUNT = create_runtime()


def result_payload(result) -> dict[str, Any]:
    return {
        "answer": result.answer,
        "safe_question": result.safe_question,
        "protected": result.protected,
        "mode": result.mode,
        "warnings": list(result.warnings),
        "remote_api_called": bool(LIVE_MODE and result.api_called),
        "model_step_used": result.api_called,
        "citations": list(result.citations),
        "estimated_prompt_words": result.estimated_prompt_words,
        "sources": [
            {
                "id": source.source_id,
                "origin": source.chunk.origin,
                "score": round(source.score, 3),
                "text": source.chunk.text,
            }
            for source in result.sources
        ],
    }


class EduLLMHandler(BaseHTTPRequestHandler):
    server_version = "ENS-TECH/0.1"

    def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in {"/", "/index.html"}:
            self._send_file(WEB_ROOT / "index.html", "text/html; charset=utf-8")
            return
        if self.path in {"/ens-tech.svg", "/favicon.ico"}:
            self._send_file(WEB_ROOT / "ens-tech.svg", "image/svg+xml")
            return
        if self.path == "/api/status":
            self._send_json(
                {
                    "live_mode": LIVE_MODE,
                    "model": MODEL_NAME,
                    "document": SAMPLE_COURSE.name,
                    "chunks": CHUNK_COUNT,
                }
            )
            return
        if self.path == "/api/health":
            self._send_json({"status": "ok"})
            return
        self.send_error(404)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/ask":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json({"error": "Invalid content length."}, 400)
            return
        if length < 1 or length > 50_000:
            self._send_json({"error": "Request body must be between 1 and 50000 bytes."}, 400)
            return

        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            question = str(data.get("question", "")).strip()
            mode = str(data.get("mode", "explain"))
            protected = bool(data.get("protected", True))
            if not question:
                raise ValueError("Enter a question.")
            if mode not in {"explain", "quiz", "socratic"}:
                raise ValueError("Unknown pedagogical mode.")
            result = PIPELINE.answer(question, mode=mode, protected=protected)
            self._send_json(result_payload(result))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            self._send_json({"error": str(exc)}, 400)
        except LLMError as exc:
            self._send_json({"error": str(exc)}, 502)
        except Exception as exc:
            self._send_json({"error": f"Unexpected local error: {exc}"}, 500)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8501)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    server = ThreadingHTTPServer((args.host, args.port), EduLLMHandler)
    mode = f"live model: {MODEL_NAME}" if LIVE_MODE else "preview mode: no remote API"
    print(f"ENS-TECH running at http://{args.host}:{args.port} ({mode})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
