"""Session state helpers: the open PDF, undo history, and safe 'apply an edit' wrapper."""
import logging

import pymupdf
import streamlit as st

from pdfez.core import save
from pdfez.core.document import PDFError, open_pdf

log = logging.getLogger("pdfez")
MAX_UNDO = 15


def init() -> None:
    for key, val in dict(pdf=None, name="document.pdf", undo=[], redo=[], page=0,
                         sel=None, point=None, last_click=0, notice=None).items():
        st.session_state.setdefault(key, val)


def load(data: bytes, name: str) -> bool:
    try:
        doc = open_pdf(data)
    except PDFError as err:
        st.error(str(err))
        return False
    doc.close()
    st.session_state.update(pdf=data, name=save.safe_filename(name), undo=[], redo=[],
                            page=0, sel=None, point=None, last_click=0)
    return True


def doc() -> pymupdf.Document:
    return open_pdf(st.session_state.pdf)


def apply(fn, message: str | None = None, keep_page: bool = True) -> bool:
    """Run fn(doc) on a fresh copy of the PDF; commit the result and remember the old one.

    Errors are shown to the user and the PDF is left exactly as it was.
    """
    d = doc()
    try:
        result = fn(d)
        pages_after = d.page_count
        new = save.to_bytes(d, fast=True)
    except PDFError as err:
        st.error(str(err))
        return False
    except Exception:
        log.exception("edit failed")
        st.error("That edit could not be applied to this PDF.")
        return False
    finally:
        d.close()
    s = st.session_state
    s.undo.append(s.pdf)
    del s.undo[:-MAX_UNDO]
    s.redo.clear()
    s.pdf = new
    s.sel = s.point = None
    s.page = min(s.page, pages_after - 1) if keep_page else 0
    s.notice = message(result) if callable(message) else message
    return True


def undo() -> None:
    s = st.session_state
    if s.undo:
        s.redo.append(s.pdf)
        s.pdf = s.undo.pop()
        s.sel = s.point = None
        s.page = min(s.page, open_pdf(s.pdf).page_count - 1)


def redo() -> None:
    s = st.session_state
    if s.redo:
        s.undo.append(s.pdf)
        s.pdf = s.redo.pop()
        s.sel = s.point = None
        s.page = min(s.page, open_pdf(s.pdf).page_count - 1)
