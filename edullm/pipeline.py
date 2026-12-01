"""Orchestration of retrieval, guardrails, prompting and the LLM call."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from .guardrails import (
    GuardrailReport,
    blocked_response,
    inspect_input,
    sanitise_untrusted_context,
)
from .prompts import PromptSource, build_messages, citation_ids, estimate_message_words
from .retrieval import RetrievedChunk, TfidfRetriever


class ChatClient(Protocol):
    def complete(
        self,
        messages: Sequence[dict[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str: ...


@dataclass(frozen=True, slots=True)
class AnswerResult:
    answer: str
    safe_question: str
    protected: bool
    mode: str
    sources: tuple[RetrievedChunk, ...]
    guardrail_report: GuardrailReport
    warnings: tuple[str, ...]
    api_called: bool
    citations: tuple[str, ...]
    estimated_prompt_words: int


class EduLLMPipeline:
    def __init__(self, client: ChatClient, retriever: TfidfRetriever):
        self.client = client
        self.retriever = retriever

    def answer(
        self,
        question: str,
        *,
        mode: str = "explain",
        protected: bool = True,
        top_k: int = 3,
    ) -> AnswerResult:
        report = inspect_input(question)
        warnings = [finding.message for finding in report.findings]

        if protected and report.blocked:
            return AnswerResult(
                answer=blocked_response(report),
                safe_question=report.safe_text,
                protected=True,
                mode=mode,
                sources=(),
                guardrail_report=report,
                warnings=tuple(warnings),
                api_called=False,
                citations=(),
                estimated_prompt_words=0,
            )

        retrieved: list[RetrievedChunk] = []
        prompt_sources: list[PromptSource] = []
        if protected:
            retrieved = self.retriever.search(report.safe_text, top_k=top_k)
            if not retrieved:
                return AnswerResult(
                    answer=(
                        "Je ne trouve pas de passage suffisamment proche dans le document. "
                        "Reformulez la question ou ajoutez un support de cours plus pertinent."
                    ),
                    safe_question=report.safe_text,
                    protected=True,
                    mode=mode,
                    sources=(),
                    guardrail_report=report,
                    warnings=tuple(warnings + ["Aucun appel API : contexte insuffisant."]),
                    api_called=False,
                    citations=(),
                    estimated_prompt_words=0,
                )
            removed_instructions = 0
            for item in retrieved:
                safe_context, removed = sanitise_untrusted_context(item.chunk.text)
                removed_instructions += removed
                prompt_sources.append(
                    PromptSource(item.source_id, item.chunk.origin, safe_context)
                )
            if removed_instructions:
                warnings.append(
                    f"{removed_instructions} instruction non fiable a été supprimée du contexte."
                )

        messages = build_messages(
            report.safe_text,
            mode=mode,
            sources=prompt_sources,
            protected=protected,
            coach_mode=report.coach_mode if protected else False,
        )
        answer = self.client.complete(messages)
        found_citations = citation_ids(answer)

        if protected:
            allowed = {item.source_id for item in retrieved}
            invalid = [citation for citation in found_citations if citation not in allowed]
            if invalid:
                warnings.append("Citations inconnues renvoyées par le modèle : " + ", ".join(invalid) + ".")
            if not any(citation in allowed for citation in found_citations):
                warnings.append("La réponse ne contient aucune citation valide du contexte fourni.")

        return AnswerResult(
            answer=answer,
            safe_question=report.safe_text,
            protected=protected,
            mode=mode,
            sources=tuple(retrieved),
            guardrail_report=report,
            warnings=tuple(warnings),
            api_called=True,
            citations=found_citations,
            estimated_prompt_words=estimate_message_words(messages),
        )
