"""Document loading and deterministic chunking."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


class DocumentError(ValueError):
    """Raised when a course document cannot be read."""


@dataclass(frozen=True, slots=True)
class DocumentChunk:
    chunk_id: str
    text: str
    source_name: str
    page: int | None = None

    @property
    def origin(self) -> str:
        if self.page is None:
            return self.source_name
        return f"{self.source_name}, page {self.page}"


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    source_name: str,
    *,
    page: int | None = None,
    max_words: int = 120,
    overlap_words: int = 25,
    id_offset: int = 0,
) -> list[DocumentChunk]:
    if max_words < 20:
        raise ValueError("max_words doit être au moins égal à 20.")
    if overlap_words < 0 or overlap_words >= max_words:
        raise ValueError("overlap_words doit être positif et inférieur à max_words.")

    words = clean_text(text).split()
    if not words:
        return []

    step = max_words - overlap_words
    chunks: list[DocumentChunk] = []
    start = 0
    while start < len(words):
        end = min(start + max_words, len(words))
        chunk_number = id_offset + len(chunks) + 1
        chunks.append(
            DocumentChunk(
                chunk_id=f"C{chunk_number}",
                text=" ".join(words[start:end]),
                source_name=source_name,
                page=page,
            )
        )
        if end == len(words):
            break
        start += step
    return chunks


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentError("Le fichier texte utilise un encodage non reconnu.")


def load_document_bytes(filename: str, data: bytes) -> list[DocumentChunk]:
    suffix = Path(filename).suffix.casefold()
    if suffix in {".txt", ".md"}:
        return chunk_text(_decode_text(data), filename)
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise DocumentError("Installez pypdf pour lire les documents PDF.") from exc

        from io import BytesIO

        try:
            reader = PdfReader(BytesIO(data))
        except Exception as exc:  # pypdf exposes several parser-specific exceptions
            raise DocumentError("Le PDF n'a pas pu être ouvert.") from exc

        chunks: list[DocumentChunk] = []
        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            page_chunks = chunk_text(
                page_text,
                filename,
                page=page_number,
                id_offset=len(chunks),
            )
            chunks.extend(page_chunks)
        if not chunks:
            raise DocumentError(
                "Aucun texte n'a été extrait. Le PDF est peut-être scanné et nécessite un OCR."
            )
        return chunks
    raise DocumentError("Format non pris en charge. Utilisez un fichier PDF, TXT ou MD.")
