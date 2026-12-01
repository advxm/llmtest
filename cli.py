"""Dependency-free command-line interface for EduLLM."""

from __future__ import annotations

import argparse
from pathlib import Path

from edullm.config import LLMSettings, load_env_file
from edullm.documents import load_document_bytes
from edullm.llm import OpenAICompatibleClient
from edullm.pipeline import EduLLMPipeline
from edullm.retrieval import TfidfRetriever


ROOT = Path(__file__).resolve().parent


class PreviewClient:
    """Return a deterministic marker without making a network request."""

    def complete(self, messages, **kwargs):
        combined = "\n".join(message["content"] for message in messages)
        if '<SOURCE id="S1"' in combined:
            return "Mode aperçu : le pipeline a préparé un contexte RAG [S1]."
        return "Mode aperçu : le pipeline a préparé une requête de base sans source."


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", help="Question à envoyer au prototype.")
    parser.add_argument("--course", type=Path, default=ROOT / "data" / "sample_course.txt")
    parser.add_argument("--mode", choices=("explain", "quiz", "socratic"), default="explain")
    parser.add_argument("--baseline", action="store_true", help="Désactive RAG et garde-fous.")
    parser.add_argument("--preview", action="store_true", help="N'effectue aucun appel réseau.")
    parser.add_argument("--show-context", action="store_true", help="Affiche les passages retrouvés.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    load_env_file(ROOT / ".env")
    chunks = load_document_bytes(args.course.name, args.course.read_bytes())
    client = PreviewClient() if args.preview else OpenAICompatibleClient(LLMSettings.from_env())
    pipeline = EduLLMPipeline(client, TfidfRetriever(chunks))
    result = pipeline.answer(
        args.question,
        mode=args.mode,
        protected=not args.baseline,
    )

    print(result.answer)
    print(
        f"\nAPI appelée : {'oui' if result.api_called and not args.preview else 'non'} | "
        f"passages : {len(result.sources)} | mots estimés : {result.estimated_prompt_words}"
    )
    for warning in result.warnings:
        print(f"AVERTISSEMENT : {warning}")
    if args.show_context:
        for source in result.sources:
            print(f"\n[{source.source_id}] {source.chunk.origin} — score {source.score:.3f}")
            print(source.chunk.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
