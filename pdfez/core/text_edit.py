"""Real text editing: read text spans, remove old text from the PDF content, write new text.

How "replace" works (no white rectangles):
  1. add_redact_annot() marks the old text's area, with NO fill colour.
  2. apply_redactions() deletes the text operators inside that area from the page's
     content stream. Images and vector art are left alone.
  3. insert_text() writes the new text at the old baseline using the same font
     (re-using the embedded font when it has the needed glyphs, otherwise the closest
     standard font) with the same size and colour.
"""
import re
from dataclasses import dataclass

import pymupdf

from pdfez.core.document import PDFError
from pdfez.core.fonts import find_system_font, path_for_family

REDACT_KW = dict(
    images=pymupdf.PDF_REDACT_IMAGE_NONE,
    graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
    text=pymupdf.PDF_REDACT_TEXT_REMOVE,
)


@dataclass
class Span:
    page: int
    text: str
    bbox: tuple          # (x0, y0, x1, y1) in PDF points
    origin: tuple        # baseline start (x, y)
    font: str
    size: float
    color: tuple         # (r, g, b) each 0..1
    flags: int
    line_bbox: tuple
    line_index: int      # index of the line this span sits in
    block: int


# --------------------------------------------------------------------------- reading
def get_spans(page: pymupdf.Page) -> list[Span]:
    """Every non-empty text span on the page, in reading order."""
    spans: list[Span] = []
    data = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)
    line_counter = 0
    for b_no, block in enumerate(data["blocks"]):
        if block["type"] != 0:
            continue
        for line in block["lines"]:
            for s in line["spans"]:
                if not s["text"].strip():
                    continue
                spans.append(Span(
                    page=page.number, text=s["text"].replace("\u00a0", " "), bbox=tuple(s["bbox"]),
                    origin=tuple(s["origin"]), font=s["font"], size=s["size"],
                    color=tuple(pymupdf.sRGB_to_pdf(s["color"])), flags=s["flags"],
                    line_bbox=tuple(line["bbox"]), line_index=line_counter, block=b_no,
                ))
            line_counter += 1
    return spans


def span_at(spans: list[Span], x: float, y: float, tolerance: float = 2.0) -> Span | None:
    """The span under a point (PDF coordinates); smallest box wins if several overlap."""
    hits = [s for s in spans
            if s.bbox[0] - tolerance <= x <= s.bbox[2] + tolerance
            and s.bbox[1] - tolerance <= y <= s.bbox[3] + tolerance]
    if not hits:
        return None
    return min(hits, key=lambda s: (s.bbox[2] - s.bbox[0]) * (s.bbox[3] - s.bbox[1]))


def line_spans(spans: list[Span], span: Span) -> list[Span]:
    return [s for s in spans if s.line_index == span.line_index]


# --------------------------------------------------------------------------- fonts
def _base14_name(font: str, flags: int) -> str:
    n = font.lower()
    bold = "bold" in n or "black" in n or "heavy" in n or bool(flags & 16)
    italic = "italic" in n or "oblique" in n or bool(flags & 2)
    if "courier" in n or "mono" in n or "consol" in n or (flags & 8):
        fam = "co"
    elif any(k in n for k in ("times", "serif", "georgia", "garamond", "palatino",
                              "book", "roman", "minion", "cambria")) and "sans" not in n:
        fam = "ti"
    elif flags & 4 and not any(k in n for k in ("arial", "helvet", "calibri", "verdana", "sans")):
        fam = "ti"
    else:
        fam = "he"
    style = ("bi" if bold and italic else "bo" if bold else "it" if italic else None)
    codes = {
        "he": {None: "helv", "bo": "hebo", "it": "heit", "bi": "hebi"},
        "ti": {None: "tiro", "bo": "tibo", "it": "tiit", "bi": "tibi"},
        "co": {None: "cour", "bo": "cobo", "it": "coit", "bi": "cobi"},
    }
    return codes[fam][style]


def _embedded_font(doc: pymupdf.Document, page: pymupdf.Page, font: str, text: str,
                   flags: int = 0):
    """Return (font_buffer) of the span's embedded font if it can draw every char of text."""
    def norm(n):  # "ABCDEF+Arial-BoldMT" -> "arialboldmt"
        return re.sub(r"[^a-z0-9]", "", n.split("+")[-1].lower())

    def same_font(basefont: str) -> bool:
        a, b = norm(basefont), norm(font)
        if a == b:
            return True
        # loose match ("ArialMT" vs "Arial Regular") only for plain, non-bold/italic text
        return not (flags & 18) and len(a) >= 5 and a[:5] == b[:5]             and not any(k in a + b for k in ("bold", "italic", "oblique", "black"))

    for xref, ext, _t, basefont, *_ in page.get_fonts(full=True):
        if not same_font(basefont) or ext in ("n/a", "", None):
            continue
        try:
            _n, _e, _t2, buf = doc.extract_font(xref)
            if not buf:
                continue
            f = pymupdf.Font(fontbuffer=buf)
            if all(f.has_glyph(ord(c)) for c in text if not c.isspace()):
                return buf
        except Exception:
            continue
    return None


def choose_font(doc, page, font: str, flags: int, text: str, bold=None, italic=None,
                force: bool = False):
    """Pick the best font for `text`. Returns (fontname_for_insert, fontbuffer_or_None, how)
    where how is "embedded" (the PDF's own font), "system" (same font from this computer)
    or "standard" (closest of Helvetica/Times/Courier)."""
    if bold is None and italic is None and not force:
        buf = _embedded_font(doc, page, font, text, flags)
        if buf:
            return f"emb{abs(hash(font)) % 10**8}", buf, "embedded"
    if force:   # the user picked this family in the font picker
        path = path_for_family(font, bool(bold), bool(italic))
    else:
        path = find_system_font(font, flags, bold, italic)
    if path:
        try:
            with open(path, "rb") as fh:
                buf = fh.read()
            f = pymupdf.Font(fontbuffer=buf)
            if all(f.has_glyph(ord(c)) for c in text if not c.isspace()):
                return f"sys{abs(hash(path)) % 10**8}", buf, "system"
        except Exception:
            pass
    name = font
    if bold is not None:
        name += " Bold" if bold else ""
        flags = (flags | 16) if bold else (flags & ~16)
    if italic is not None:
        name += " Italic" if italic else ""
        flags = (flags | 2) if italic else (flags & ~2)
    code = _base14_name(name, flags)
    missing = [c for c in text if not c.isspace() and not pymupdf.Font(code).has_glyph(ord(c))]
    if missing:
        raise PDFError(
            "This font cannot draw these characters: "
            + " ".join(sorted(set(missing))[:10])
            + ". Use Latin characters for now.")
    return code, None, "standard"


def _write(page, doc, text, origin, size, color, fontname, fontbuf):
    if fontbuf is not None:
        page.insert_font(fontname=fontname, fontbuffer=fontbuf)
    page.insert_text(pymupdf.Point(*origin), text, fontname=fontname,
                     fontsize=size, color=color)


# --------------------------------------------------------------------------- editing
def _redact(page: pymupdf.Page, rects: list[pymupdf.Rect]) -> None:
    for r in rects:
        page.add_redact_annot(r, fill=False)
    page.apply_redactions(**REDACT_KW)


def _inner(bbox) -> pymupdf.Rect:
    """Shrink a box slightly so neighbouring text is not caught by the redaction."""
    r = pymupdf.Rect(bbox)
    return pymupdf.Rect(r.x0 + 0.5, r.y0 + r.height * 0.2, r.x1 - 0.5, r.y1 - r.height * 0.2)


def delete_text(doc: pymupdf.Document, page_no: int, targets: list[Span]) -> None:
    _redact(doc[page_no], [_inner(s.bbox) for s in targets])


def _hex_char(h: str) -> str:
    """Hex UTF-16BE destination -> the single character it stands for ('' if not one char)."""
    if len(h) % 2:
        h = "0" + h
    ch = bytes.fromhex(h).decode("utf-16-be", "ignore")
    return ch if len(ch) == 1 else ""


def _parse_tounicode(data: bytes):
    """Read a font's ToUnicode CMap -> (bytes per code, {char: code}). Tolerant of odd input."""
    txt = data.decode("latin-1")
    cs = re.search(r"begincodespacerange\s*<([0-9A-Fa-f]+)>", txt)
    nbytes = len(cs.group(1)) // 2 if cs else 1
    cmap: dict[str, int] = {}
    for blk in re.findall(r"beginbfchar(.*?)endbfchar", txt, re.S):
        for line in blk.splitlines():
            m = re.match(r"\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", line)
            if m:
                ch = _hex_char(m.group(2))
                if ch:
                    cmap.setdefault(ch, int(m.group(1), 16))
    for blk in re.findall(r"beginbfrange(.*?)endbfrange", txt, re.S):
        for line in blk.splitlines():
            m = re.match(r"\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", line)
            if m:
                lo, hi = int(m.group(1), 16), int(m.group(2), 16)
                first = _hex_char(m.group(3))
                if first:
                    for k in range(lo, min(hi, lo + 0xFFFF) + 1):
                        cmap.setdefault(chr(ord(first) + k - lo), k)
                continue
            m = re.match(r"\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*\[(.*)\]", line)
            if m:  # array form: one destination per code
                lo = int(m.group(1), 16)
                for off, h in enumerate(re.findall(r"<([0-9A-Fa-f]+)>", m.group(3))):
                    ch = _hex_char(h)
                    if ch:
                        cmap.setdefault(ch, lo + off)
    return nbytes, cmap


def _code_for(cmap: dict, ch: str):
    """Font code for a character; a plain space may be stored as a no-break space."""
    if ch in cmap:
        return cmap[ch]
    if ch == " ":
        return cmap.get(" ")
    if ch == " ":
        return cmap.get(" ")
    return None


def _has_outline(buf: bytes):
    """Return f(gid)->bool telling whether a TrueType font has an outline for a glyph id
    (read straight from the 'loca' table; an empty entry means the glyph was stripped)."""
    import struct
    n_tables = struct.unpack(">H", buf[4:6])[0]
    tables = {}
    for i in range(n_tables):
        tag, _chk, off, length = struct.unpack(">4sIII", buf[12 + 16 * i: 28 + 16 * i])
        tables[tag] = (off, length)
    if b"loca" not in tables or b"head" not in tables or b"maxp" not in tables:
        return None
    long_fmt = struct.unpack(">h", buf[tables[b"head"][0] + 50: tables[b"head"][0] + 52])[0]
    n_glyphs = struct.unpack(">H", buf[tables[b"maxp"][0] + 4: tables[b"maxp"][0] + 6])[0]
    off = tables[b"loca"][0]
    if long_fmt:
        loca = struct.unpack(f">{n_glyphs + 1}I", buf[off: off + 4 * (n_glyphs + 1)])
    else:
        loca = [v * 2 for v in struct.unpack(f">{n_glyphs + 1}H", buf[off: off + 2 * (n_glyphs + 1)])]
    return lambda gid: 0 <= gid < n_glyphs and loca[gid + 1] > loca[gid]


def _glyphs_drawable(doc, xref: int, ext: str, encoding: str, cmap: dict, text: str) -> bool:
    """True only if the embedded font program really has an outline for every visible
    character (a subset font may list a character but have an empty glyph for it)."""
    if ext != "ttf" or not encoding.startswith("Identity"):
        return False        # only TrueType CID fonts with identity mapping are verified
    try:
        has = _has_outline(doc.extract_font(xref)[3])
        if has is None:
            return False
        for c in text:
            code = _code_for(cmap, c)
            if code is None or (not c.isspace() and not has(code)):
                return False
        return True
    except Exception:
        return False


def _original_font_plan(doc, page, font_name: str, text: str):
    """If the page's own (possibly subset) font contains every character of `text`,
    return what is needed to write with that exact font object; otherwise None."""
    def norm(n):
        return re.sub(r"[^a-z0-9]", "", n.split("+")[-1].lower())
    for xref, ext, ftype, basefont, refname, enc, *rest in page.get_fonts(full=True):
        if ftype == "Type3" or norm(basefont) != norm(font_name):
            continue
        if rest and rest[0] not in (0, page.xref):
            continue  # font lives inside a form XObject, not directly on the page
        try:
            m = re.search(r"/ToUnicode\s+(\d+)\s+0\s+R", doc.xref_object(xref))
            if not m:
                continue
            nbytes, cmap = _parse_tounicode(doc.xref_stream(int(m.group(1))))
        except Exception:
            continue
        if text and _glyphs_drawable(doc, xref, ext, enc or "", cmap, text):
            return dict(xref=xref, res=refname, nbytes=nbytes, cmap=cmap)
    return None


def _new_stream(doc, data: bytes) -> int:
    xref = doc.get_new_xref()
    doc.update_object(xref, "<<>>")
    doc.update_stream(xref, data)
    return xref


def _write_original(page, plan, text, origin, size, color) -> None:
    """Append text to the page using the page's own font object (so it is the exact font).

    The new text goes in its own small content stream placed after the page's content,
    wrapped so the page's graphics state cannot leak into it.
    """
    doc = page.parent
    pt = pymupdf.Point(*origin) * ~page.transformation_matrix
    codes = "".join(format(_code_for(plan["cmap"], c), f"0{plan['nbytes'] * 2}X") for c in text)
    r, g, b = color
    res = f"PDFezF{plan['xref']}"
    if not any(f[0] == plan["xref"] and f[4] == res for f in page.get_fonts(full=True)):
        # redaction drops font resources nothing uses any more, so register it again
        doc.xref_set_key(page.xref, f"Resources/Font/{res}", f"{plan['xref']} 0 R")
    op = (f"q 0 Tc 0 Tw 100 Tz 0 Tr 0 Ts BT /{res} {size:.3f} Tf "
          f"{r:.4f} {g:.4f} {b:.4f} rg 1 0 0 1 {pt.x:.3f} {pt.y:.3f} Tm <{codes}> Tj ET Q\n")
    existing = page.get_contents()
    head = _new_stream(doc, b"q\n")
    tail = _new_stream(doc, b"\nQ\n")
    ours = _new_stream(doc, op.encode())
    refs = [head, *existing, tail, ours]
    doc.xref_set_key(page.xref, "Contents", "[" + " ".join(f"{x} 0 R" for x in refs) + "]")


def _prepare_writer(doc, page, span: Span, text: str, size, color, bold, italic, family,
                    origin=None):
    """Decide the font BEFORE redaction; returns (how, write_function)."""
    size = size or span.size
    color = color or span.color
    origin = origin or span.origin
    if bold is None and italic is None and not family:
        plan = _original_font_plan(doc, page, span.font, text)
        if plan:
            return "original", lambda: _write_original(page, plan, text, origin, size, color)
    fontname, buf, how = choose_font(doc, page, family or span.font, span.flags, text,
                                     bold, italic, force=bool(family))
    return how, lambda: _write(page, doc, text, origin, size, color, fontname, buf)


def replace_text(doc: pymupdf.Document, page_no: int, targets: list[Span], new_text: str,
                 size: float | None = None, color: tuple | None = None,
                 bold: bool | None = None, italic: bool | None = None,
                 family: str | None = None, origin: tuple | None = None) -> str:
    """Replace the targets (spans on one line) with new_text, styled like targets[0].

    Returns how the font was matched, best first: "original" (the PDF's own font object),
    "embedded", "system" (same font installed on this computer) or "standard" (closest of
    Helvetica/Times/Courier).
    """
    if not targets:
        raise PDFError("Nothing selected.")
    page = doc[page_no]
    how, write = _prepare_writer(doc, page, targets[0], new_text, size, color, bold, italic,
                                 family, origin) if new_text else ("original", None)
    _redact(page, [_inner(s.bbox) for s in targets])
    if write:
        write()
    return how


def transform_text(doc: pymupdf.Document, page_no: int, targets: list[Span], new_text: str,
                   new_x0: float, new_y0: float, scale: float = 1.0,
                   family: str | None = None) -> str:
    """Move the text so its box's top-left corner is at (new_x0, new_y0) (PDF points) and scale
    its font size by `scale`. The text is rewritten in its original font, so nothing is covered."""
    if not targets:
        raise PDFError("Nothing selected.")
    scale = max(0.1, min(float(scale), 20.0))
    x0 = min(s.bbox[0] for s in targets)
    y0 = min(s.bbox[1] for s in targets)
    first = targets[0]
    origin = (new_x0 + (first.origin[0] - x0) * scale, new_y0 + (first.origin[1] - y0) * scale)
    return replace_text(doc, page_no, targets, new_text, size=max(1.0, first.size * scale),
                        family=family, origin=origin)


def find_replace(doc: pymupdf.Document, find: str, replace: str,
                 match_case: bool = False, pages: list[int] | None = None) -> int:
    """Replace every occurrence of `find` inside text spans. Returns the number replaced.

    Each affected span is rewritten whole (so its font, size and colour are kept).
    Text split across two spans (e.g. by a style change) is not matched.
    """
    if not find:
        raise PDFError("Enter the text to find.")
    total = 0
    for p in (pages if pages is not None else range(doc.page_count)):
        page = doc[p]
        todo = []
        for s in get_spans(page):
            if match_case:
                new, count = s.text.replace(find, replace), s.text.count(find)
            else:
                new, count = re.subn(re.escape(find), lambda _m: replace, s.text,
                                     flags=re.IGNORECASE)
            if count:
                todo.append((s, new, count))
        if not todo:
            continue
        # choose fonts before redacting (needs the original font resources)
        plans = [(s, _prepare_writer(doc, page, s, new, None, None, None, None, None)
                  if new else None, n) for s, new, n in todo]
        _redact(page, [_inner(s.bbox) for s, *_ in plans])
        for s, plan, n in plans:
            if plan:
                plan[1]()
            total += n
    return total
