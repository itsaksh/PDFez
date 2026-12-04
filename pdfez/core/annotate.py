"""Adding brand-new text to a page."""
import pymupdf

from pdfez.core.document import PDFError
from pdfez.core.fonts import path_for_family

FONT_FAMILIES = {
    "Helvetica (sans)": ("helv", "hebo", "heit", "hebi"),
    "Times (serif)": ("tiro", "tibo", "tiit", "tibi"),
    "Courier (mono)": ("cour", "cobo", "coit", "cobi"),
}


def hex_to_rgb(value: str) -> tuple:
    value = value.lstrip("#")
    if len(value) != 6:
        raise PDFError("Colour must look like #RRGGBB.")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def add_text(doc: pymupdf.Document, page_no: int, point: tuple, text: str,
             family: str = "Helvetica (sans)", size: float = 14, color: str = "#000000",
             bold: bool = False, italic: bool = False) -> None:
    """Write `text` with its baseline-left at `point` (PDF coordinates). Multi-line allowed.
    `family` is one of FONT_FAMILIES or the name of any font installed on this computer."""
    if not text.strip():
        raise PDFError("Enter some text to add.")
    page = doc[page_no]
    if family in FONT_FAMILIES:
        base, b, i, bi = FONT_FAMILIES[family]
        code = bi if bold and italic else b if bold else i if italic else base
        font, buf = pymupdf.Font(code), None
    else:
        path = path_for_family(family, bold, italic)
        if not path:
            raise PDFError("That font is not installed on this computer.")
        with open(path, "rb") as fh:
            buf = fh.read()
        font = pymupdf.Font(fontbuffer=buf)
        code = f"usr{abs(hash(path)) % 10**8}"
    bad = [c for c in text if c not in "\n\t " and not font.has_glyph(ord(c))]
    if bad:
        raise PDFError("This font cannot draw: " + " ".join(sorted(set(bad))[:10]))
    if buf is not None:
        page.insert_font(fontname=code, fontbuffer=buf)
    page.insert_text(pymupdf.Point(*point), text, fontname=code, fontsize=size,
                     color=hex_to_rgb(color))
