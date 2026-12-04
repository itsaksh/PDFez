"""Merge several PDFs and split one PDF into parts. Everything stays in memory."""
import io
import zipfile

import pymupdf

from pdfez import config
from pdfez.core.document import PDFError, open_pdf


def parse_ranges(spec: str, page_count: int) -> list[list[int]]:
    """'1-3, 5, 7-' -> [[0,1,2],[4],[6..end]]  (input is 1-based, output 0-based)."""
    groups = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        try:
            if "-" in part:
                a, b = part.split("-", 1)
                start = int(a) if a else 1
                end = int(b) if b else page_count
            else:
                start = end = int(part)
        except ValueError:
            raise PDFError(f"Cannot understand '{part}'. Use something like 1-3,5,7-")
        if start < 1 or end > page_count or start > end:
            raise PDFError(f"Range '{part}' is outside 1-{page_count}.")
        groups.append(list(range(start - 1, end)))
    if not groups:
        raise PDFError("Enter at least one page range.")
    return groups


def merge(files: list[bytes]) -> bytes:
    if len(files) < 2:
        raise PDFError("Choose at least two PDFs to merge.")
    if sum(len(f) for f in files) > config.MAX_FILE_MB * 1024 * 1024 * 2:
        raise PDFError("The combined files are too large.")
    out = pymupdf.open()
    try:
        for data in files:
            src = open_pdf(data)
            out.insert_pdf(src)
            src.close()
            if out.page_count > config.MAX_PAGES:
                raise PDFError(f"The merged PDF would exceed {config.MAX_PAGES} pages.")
        return out.tobytes(garbage=3, deflate=True)
    finally:
        out.close()


def split(data: bytes, groups: list[list[int]]) -> list[bytes]:
    src = open_pdf(data)
    parts = []
    try:
        for g in groups:
            part = pymupdf.open()
            for p in g:
                part.insert_pdf(src, from_page=p, to_page=p)
            parts.append(part.tobytes(garbage=3, deflate=True))
            part.close()
    finally:
        src.close()
    return parts


def split_every_page(data: bytes) -> list[list[int]]:
    src = open_pdf(data)
    n = src.page_count
    src.close()
    return [[i] for i in range(n)]


def zip_parts(parts: list[bytes], base: str = "part") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i, p in enumerate(parts, 1):
            z.writestr(f"{base}_{i:03d}.pdf", p)
    return buf.getvalue()
