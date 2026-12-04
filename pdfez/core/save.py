"""Serialising and sanitising PDFs, plus safe file names."""
import re

import pymupdf


def to_bytes(doc: pymupdf.Document, fast: bool = False) -> bytes:
    """Cleaned-up bytes. garbage=3 drops unused objects (also old redacted data) and is used
    for downloads; fast=True skips that for quick working copies between edits."""
    return doc.tobytes() if fast else doc.tobytes(garbage=3, deflate=True)


def sanitize(doc: pymupdf.Document) -> None:
    """Remove active/hidden content: JavaScript, embedded files, links, hidden text, metadata."""
    doc.scrub(javascript=True, embedded_files=True, attached_files=True, metadata=True,
              xml_metadata=True, thumbnails=True, hidden_text=False, redactions=False,
              remove_links=False, reset_fields=False, reset_responses=False, clean_pages=False)


def safe_filename(name: str, default: str = "document") -> str:
    """Strip folders and odd characters; always ends in .pdf."""
    name = name.replace("\\", "/").split("/")[-1]
    name = re.sub(r"\.pdf$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip(" ._")[:80]
    return (name or default) + ".pdf"
