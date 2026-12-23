"""PDF text and metadata extraction using PyMuPDF (fitz)."""

from __future__ import annotations

import re
from pathlib import Path
import pymupdf as fitz  # PyMuPDF


class PDFExtractionError(Exception):
    """Raised when a PDF cannot be read or contains unusable content."""


def is_valid_pdf_bytes(file_path: Path) -> bool:
    """Check the PDF magic header bytes."""
    try:
        with open(file_path, "rb") as f:
            header = f.read(8)
        return b"%PDF-" in header
    except OSError:
        return False


def _clean_text(raw: str) -> str:
    """Normalize whitespace and fix common hyphenated line breaks."""
    text = raw.replace("\x00", " ")
    # Join words split across line breaks with hyphens: "trans-\nformer" -> "transformer"
    text = re.sub(r"([A-Za-z])-\s*\n\s*([a-z])", r"\1\2", text)
    # Collapse excessive spaces/tabs on lines
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse 3+ newlines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _guess_title(doc: fitz.Document, fallback_name: str, first_page_text: str) -> str:
    """Determine a clean paper title from PDF metadata or first page lines."""
    meta_title = (doc.metadata or {}).get("title", "") or ""
    meta_title = meta_title.strip()
    bad_titles = {"untitled", "microsoft word", "document", "latex", "paper"}
    if (
        len(meta_title) >= 8
        and meta_title.lower() not in bad_titles
        and not meta_title.lower().endswith(".pdf")
    ):
        return meta_title[:180]

    # Fall back to the first substantial non-header line on page 1
    lines = [line.strip() for line in first_page_text.splitlines() if line.strip()]
    for line in lines[:12]:
        lower = line.lower()
        if any(
            skip in lower
            for skip in (
                "arxiv:",
                "proceedings of",
                "preprint",
                "published as",
                "copyright",
                "http://",
                "https://",
                "doi:",
            )
        ):
            continue
        if 10 <= len(line) <= 180 and not line.isdigit():
            return line

    # Final fallback: prettified filename
    stem = Path(fallback_name).stem
    return re.sub(r"[_\-]+", " ", stem).strip().title() or "Untitled Research Paper"


def _guess_year(doc: fitz.Document, text: str) -> str:
    """Extract a likely publication year (2010-2026) from metadata or opening text."""
    meta_date = (doc.metadata or {}).get("creationDate", "") or ""
    match = re.search(r"(20[12]\d)", meta_date)
    if match:
        return match.group(1)
    sample = text[:2500]
    years = re.findall(r"\b(201\d|202[0-6])\b", sample)
    return years[0] if years else "N/A"


def extract_pdf_content(file_path: Path, original_filename: str, max_chars: int = 28000) -> dict:
    """
    Extract structured text and metadata from a PDF file using PyMuPDF.

    Returns a dictionary containing title, authors, year, page_count,
    word_count, char_count, full_text (trimmed for AI), preview_text, and warnings.
    """
    if not file_path.exists():
        raise PDFExtractionError("Uploaded file could not be found on disk.")

    if not is_valid_pdf_bytes(file_path):
        raise PDFExtractionError(f"'{original_filename}' is not a valid PDF document.")

    try:
        doc = fitz.open(str(file_path))
    except Exception as exc:
        raise PDFExtractionError(f"Could not open '{original_filename}': {exc}") from exc

    try:
        if doc.is_encrypted:
            raise PDFExtractionError(
                f"'{original_filename}' is password-protected. Please upload an unlocked PDF."
            )

        page_count = len(doc)
        if page_count == 0:
            raise PDFExtractionError(f"'{original_filename}' contains zero pages.")

        pages_text: list[str] = []
        for idx, page in enumerate(doc):
            try:
                content = page.get_text("text") or ""
            except Exception:
                content = ""
            cleaned = _clean_text(content)
            if cleaned:
                pages_text.append(f"[Page {idx + 1}]\n{cleaned}")

        combined = "\n\n".join(pages_text).strip()
        first_page_clean = pages_text[0].replace("[Page 1]\n", "", 1) if pages_text else ""

        warnings: list[str] = []
        if not combined or len(combined) < 50:
            warnings.append(
                "Very little selectable text was found. This PDF may be scanned images without OCR."
            )

        metadata = doc.metadata or {}
        title = _guess_title(doc, original_filename, first_page_clean)
        authors = (metadata.get("author") or "").strip() or "Not specified in PDF metadata"
        year = _guess_year(doc, combined)

        word_count = len(combined.split())
        char_count = len(combined)
        trimmed_for_ai = combined[:max_chars]
        if char_count > max_chars:
            warnings.append(
                f"Text trimmed from {char_count:,} to {max_chars:,} characters for structured analysis."
            )

        return {
            "title": title,
            "authors": authors,
            "year": year,
            "page_count": page_count,
            "word_count": word_count,
            "char_count": char_count,
            "full_text": trimmed_for_ai,
            "preview_text": combined[:1200],
            "warnings": warnings,
        }
    finally:
        doc.close()
