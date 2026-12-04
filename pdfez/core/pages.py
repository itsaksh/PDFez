"""Page-level operations. Page numbers here are 0-based."""
import pymupdf

from pdfez.core.document import PDFError

PAGE_SIZES = {"A4": (595, 842), "Letter": (612, 792), "Legal": (612, 1008)}


def _check(doc, idx):
    if not 0 <= idx < doc.page_count:
        raise PDFError("Page number out of range.")


def add_blank(doc: pymupdf.Document, after: int, size: str = "A4") -> None:
    """Insert a blank page after page `after` (-1 puts it first)."""
    w, h = PAGE_SIZES[size]
    doc.new_page(pno=after + 1, width=w, height=h)


def delete_pages(doc: pymupdf.Document, indices: list[int]) -> None:
    idx = sorted(set(indices))
    for i in idx:
        _check(doc, i)
    if len(idx) >= doc.page_count:
        raise PDFError("A PDF needs at least one page; you cannot delete them all.")
    doc.delete_pages(idx)


def move_page(doc: pymupdf.Document, src: int, dest: int) -> None:
    """Move page `src` so it ends up at position `dest`."""
    _check(doc, src)
    _check(doc, dest)
    order = list(range(doc.page_count))
    order.insert(dest, order.pop(src))
    doc.select(order)


def reorder(doc: pymupdf.Document, order: list[int]) -> None:
    if sorted(order) != list(range(doc.page_count)):
        raise PDFError("The new order must list every page exactly once.")
    doc.select(order)


def rotate_pages(doc: pymupdf.Document, indices: list[int], degrees: int) -> None:
    if degrees % 90:
        raise PDFError("Rotation must be a multiple of 90 degrees.")
    for i in indices:
        _check(doc, i)
        doc[i].set_rotation((doc[i].rotation + degrees) % 360)


def duplicate_page(doc: pymupdf.Document, idx: int) -> None:
    _check(doc, idx)
    doc.fullcopy_page(idx, idx + 1)
