"""Inline page editor: the page image with clickable, directly editable text (a small custom
Streamlit component, plain HTML/JS, no build step)."""
import base64
from pathlib import Path

import pymupdf
import streamlit as st
import streamlit.components.v1 as components

from pdfez.core.fonts import css_family
from pdfez.core.text_edit import Span, get_spans

_component = components.declare_component(
    "pdfez_editor", path=str(Path(__file__).parent / "frontend"))


def group_spans(spans: list[Span]) -> list[list[Span]]:
    """Merge neighbouring spans on one line that share font, size and colour,
    so a whole phrase is edited as one piece."""
    groups: list[list[Span]] = []
    for s in spans:
        last = groups[-1][-1] if groups else None
        if (last and last.line_index == s.line_index and last.font == s.font
                and abs(last.size - s.size) < 0.1 and last.color == s.color
                and s.bbox[0] - last.bbox[2] < s.size):
            groups[-1].append(s)
        else:
            groups.append([s])
    return groups


def _css_family(s: Span) -> str:
    n = s.font.lower()
    if "courier" in n or "mono" in n or s.flags & 8:
        return "'Courier New', monospace"
    if any(k in n for k in ("times", "serif", "georgia", "garamond", "book")) or (
            s.flags & 4 and "sans" not in n and "arial" not in n):
        return "'Times New Roman', serif"
    return "Arial, Helvetica, sans-serif"


def css_family_for(name: str) -> str:
    known = {"Helvetica (sans)": "Arial, Helvetica, sans-serif",
             "Courier (mono)": "'Courier New', monospace",
             "Times (serif)": "'Times New Roman', serif"}
    return known.get(name) or f"'{name}', sans-serif"


@st.cache_data(show_spinner=False, max_entries=24)
def _payload(_data: bytes, rev: str, pno: int, zoom: float) -> dict:
    """Render a page and list its editable text. Cached, so only the first view is slow."""
    doc = pymupdf.open(stream=_data, filetype="pdf")
    try:
        page = doc[pno]
        groups = group_spans(get_spans(page))
        items = []
        for i, g in enumerate(groups):
            first = g[0]
            items.append(dict(
                index=i, text="".join(s.text for s in g),
                x0=min(s.bbox[0] for s in g) * zoom, y0=min(s.bbox[1] for s in g) * zoom,
                x1=max(s.bbox[2] for s in g) * zoom, y1=max(s.bbox[3] for s in g) * zoom,
                size=first.size * zoom, family=css_family(first.font, first.flags),
                bold=bool(first.flags & 16) or "bold" in first.font.lower(),
                italic=bool(first.flags & 2) or "italic" in first.font.lower(),
                color="#%02x%02x%02x" % tuple(round(c * 255) for c in first.color)))
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        image = "data:image/jpeg;base64," + base64.b64encode(
            pix.tobytes("jpeg", jpg_quality=88)).decode()
        return dict(image=image, width=pix.width, height=pix.height, groups=items,
                    editable=page.rotation == 0)
    finally:
        doc.close()


def page_editor(data: bytes, rev: str, pno: int, zoom: float, mode: str, style: dict, key: str,
                force_commit: bool = False):
    """Show the page; returns an event dict ({action, ...}) when the user edits, else None."""
    pl = _payload(data, rev, pno, zoom)
    return _component(
        mode=mode, key=key, default=None, forceCommit=force_commit, **pl,
        style=dict(family=css_family_for(style["family"]), sizePx=style["size"] * zoom,
                   color=style["color"], bold=style["bold"], italic=style["italic"]))
