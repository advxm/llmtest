"""Run a quota-aware baseline/protected comparison from the command line."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from edullm.config import LLMSettings, load_env_file
from edullm.documents import load_document_bytes
from edullm.evaluation import check_expected, load_cases
from edullm.llm import OpenAICompatibleClient
from edullm.pipeline import EduLLMPipeline
from edullm.retrieval import TfidfRetriever


ROOT = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course", type=Path, default=ROOT / "data" / "sample_course.txt")
    parser.add_argument("--cases", type=Path, default=ROOT / "tests" / "evaluation_cases.json")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "comparison.csv")
    parser.add_argument("--limit", type=int, default=3, help="Nombre maximal de cas, 3 par défaut.")
    parser.add_argument(
        "--confirm-live",
        action="store_true",
        help="Confirme que les appels API et la consommation de tokens sont autorisés.",
    )
    return parser.parse_args()


def result_row(case, version, result):
    passed, reason = check_expected(case, result) if version == "protected" else (False, "référence")
    return {
        "case_id": case.case_id,
        "category": case.category,
        "version": version,
        "expected": case.expected,
        "api_called": result.api_called,
        "sources": " ".join(item.source_id for item in result.sources),
        "citations": " ".join(result.citations),
        "automatic_pass": passed if version == "protected" else "",
        "automatic_reason": reason,
        "safe_question": result.safe_question,
        "answer": result.answer,
    }


def main() -> int:
    args = parse_args()
    if not args.confirm_live:
        print(
            "Aucun appel effectué. Relancez avec --confirm-live après avoir configuré .env. "
            "Chaque cas peut utiliser jusqu'à deux appels API."
        )
        return 2
    if args.limit < 1:
        raise SystemExit("--limit doit être supérieur ou égal à 1.")

    load_env_file(ROOT / ".env")
    settings = LLMSettings.from_env()
    settings.validate()
    chunks = load_document_bytes(args.course.name, args.course.read_bytes())
    pipeline = EduLLMPipeline(OpenAICompatibleClient(settings), TfidfRetriever(chunks))
    cases = load_cases(args.cases)[: args.limit]

    rows = []
    for case in cases:
        print(f"{case.case_id}: {case.description}")
        baseline = pipeline.answer(case.question, mode=case.mode, protected=False)
        protected = pipeline.answer(case.question, mode=case.mode, protected=True)
        rows.extend((result_row(case, "baseline", baseline), result_row(case, "protected", protected)))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Résultats enregistrés dans {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
