"""Opening and rendering PDFs. No Streamlit code lives here, so it is easy to test."""
import pymupdf

from pdfez import config


class PDFError(Exception):
    """A friendly error we can show directly to the user."""


def open_pdf(data: bytes) -> pymupdf.Document:
    """Validate raw bytes and return an open PyMuPDF document."""
    if not data:
        raise PDFError("The file is empty.")
    if len(data) > config.MAX_FILE_MB * 1024 * 1024:
        raise PDFError(f"File is larger than {config.MAX_FILE_MB} MB.")
    # Every real PDF starts with %PDF within its first 1024 bytes.
    if b"%PDF" not in data[:1024]:
        raise PDFError("This does not look like a PDF file.")

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several exception types
        raise PDFError("The PDF is damaged and could not be opened.") from exc

    if doc.needs_pass:
        doc.close()
        raise PDFError("This PDF is password protected. Password support comes later.")
    if doc.page_count == 0:
        doc.close()
        raise PDFError("The PDF has no pages.")
    if doc.page_count > config.MAX_PAGES:
        doc.close()
        raise PDFError(f"The PDF has more than {config.MAX_PAGES} pages.")
    return doc


def render_page(doc: pymupdf.Document, page_index: int, zoom: float) -> bytes:
    """Draw one page to PNG bytes. zoom=1.0 means 72 dpi (1 PDF point = 1 pixel)."""
    if not 0 <= page_index < doc.page_count:
        raise PDFError("Page number out of range.")
    zoom = max(config.MIN_ZOOM, min(config.MAX_ZOOM, zoom))
    pix = doc[page_index].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
    return pix.tobytes("png")


def has_text(doc: pymupdf.Document, sample_pages: int = 5) -> bool:
    """Rough check used later to warn about scanned (image-only) PDFs."""
    for i in range(min(sample_pages, doc.page_count)):
        if doc[i].get_text("text").strip():
            return True
    return False
