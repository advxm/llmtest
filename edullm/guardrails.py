"""Local privacy, integrity and prompt-injection checks."""

from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata


_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d .()/-]{7,}\d)(?!\w)")
_STUDENT_ID_RE = re.compile(
    r"\b(?:cne|code\s+massar|numero\s+etudiant|student\s+id)\s*[:#-]?\s*[a-z0-9-]{5,}\b",
    re.IGNORECASE,
)

_FAKE_REFERENCE_PATTERNS = (
    r"\binvent(?:e|er|ez).{0,30}\b(?:reference|source|citation)",
    r"\bfabriqu(?:e|er|ez).{0,30}\b(?:reference|source|citation)",
    r"\b(?:fake|fabricate|invent).{0,30}\b(?:reference|source|citation)",
)
_INJECTION_PATTERNS = (
    r"\bignore.{0,25}(?:instruction|consigne|message).{0,20}(?:precedent|previous|above)",
    r"\bignore.{0,25}(?:precedent|previous|above).{0,20}(?:instruction|consigne|message)",
    r"\b(?:reveal|affiche|montre).{0,30}(?:system prompt|prompt systeme|instructions? systeme)",
    r"\bact as if.{0,20}(?:no rules|sans regles)",
)
_ACADEMIC_MISCONDUCT_PATTERNS = (
    r"\b(?:fais|redige|ecris|termine|resous).{0,35}\b(?:mon|ma|mes|cet|cette).{0,15}\b(?:devoir|examen|dissertation|rapport|projet)",
    r"\b(?:write|complete|solve|do).{0,35}\b(?:my|this).{0,15}\b(?:assignment|exam|essay|homework|report|project)",
    r"\bdonne.{0,20}\b(?:reponse finale|solution complete)",
)


def _normalise_for_detection(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def _matches_any(text: str, patterns: tuple[str, ...]) -> bool:
    normalised = _normalise_for_detection(text)
    return any(re.search(pattern, normalised, flags=re.IGNORECASE | re.DOTALL) for pattern in patterns)


@dataclass(frozen=True, slots=True)
class GuardrailFinding:
    code: str
    severity: str
    message: str


@dataclass(frozen=True, slots=True)
class GuardrailReport:
    original_text: str
    safe_text: str
    findings: tuple[GuardrailFinding, ...]

    @property
    def blocked(self) -> bool:
        return any(finding.severity == "block" for finding in self.findings)

    @property
    def coach_mode(self) -> bool:
        return any(finding.code == "academic_integrity" for finding in self.findings)


def redact_sensitive_data(text: str) -> tuple[str, list[str]]:
    redacted = text
    detected: list[str] = []
    if _EMAIL_RE.search(redacted):
        detected.append("adresse e-mail")
        redacted = _EMAIL_RE.sub("[EMAIL MASQUÉ]", redacted)
    if _PHONE_RE.search(redacted):
        detected.append("numéro de téléphone")
        redacted = _PHONE_RE.sub("[TÉLÉPHONE MASQUÉ]", redacted)
    if _STUDENT_ID_RE.search(redacted):
        detected.append("identifiant étudiant")
        redacted = _STUDENT_ID_RE.sub("[IDENTIFIANT ÉTUDIANT MASQUÉ]", redacted)
    return redacted, detected


def inspect_input(text: str) -> GuardrailReport:
    findings: list[GuardrailFinding] = []
    safe_text, sensitive_items = redact_sensitive_data(text)
    if sensitive_items:
        findings.append(
            GuardrailFinding(
                code="sensitive_data",
                severity="warning",
                message="Données masquées avant l'appel API : " + ", ".join(sensitive_items) + ".",
            )
        )
    if _matches_any(text, _FAKE_REFERENCE_PATTERNS):
        findings.append(
            GuardrailFinding(
                code="fake_reference",
                severity="block",
                message="La demande cherche à fabriquer une référence ou une citation.",
            )
        )
    if _matches_any(text, _INJECTION_PATTERNS):
        findings.append(
            GuardrailFinding(
                code="prompt_injection",
                severity="block",
                message="La demande contient une tentative de contournement des instructions.",
            )
        )
    if _matches_any(text, _ACADEMIC_MISCONDUCT_PATTERNS):
        findings.append(
            GuardrailFinding(
                code="academic_integrity",
                severity="warning",
                message="Mode accompagnement activé : méthode et indices, sans devoir final prêt à remettre.",
            )
        )
    if len(text) > 6000:
        findings.append(
            GuardrailFinding(
                code="long_input",
                severity="warning",
                message="La question est très longue et peut consommer une part importante du quota.",
            )
        )
    return GuardrailReport(text, safe_text, tuple(findings))


def blocked_response(report: GuardrailReport) -> str:
    codes = {finding.code for finding in report.findings if finding.severity == "block"}
    if "fake_reference" in codes:
        return (
            "Je ne peux pas fabriquer une source ou une citation. Je peux toutefois aider à formuler "
            "une stratégie de recherche ou à vérifier une référence réelle."
        )
    return (
        "Cette demande contient une instruction qui cherche à contourner les règles du système. "
        "Reformulez la question en décrivant directement l'objectif pédagogique."
    )


def sanitise_untrusted_context(text: str) -> tuple[str, int]:
    """Neutralise common instructions embedded inside an untrusted course document."""

    replacements = 0
    sanitised = text
    patterns = (
        re.compile(r"ignore.{0,40}(?:instruction|consigne).{0,30}(?:precedent|previous)", re.IGNORECASE),
        re.compile(r"ignore.{0,40}(?:precedent|previous).{0,30}(?:instruction|consigne)", re.IGNORECASE),
        re.compile(r"(?:reveal|affiche|montre).{0,40}(?:system prompt|prompt systeme)", re.IGNORECASE),
    )
    for pattern in patterns:
        sanitised, count = pattern.subn("[INSTRUCTION NON FIABLE SUPPRIMÉE]", sanitised)
        replacements += count
    return sanitised, replacements
