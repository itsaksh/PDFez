"""Find the same font on the user's computer, so replaced text keeps the original look
even when the PDF only contains a partial (subset) copy of the font."""
import functools
import glob
import json
import os
import re

import pymupdf

_STYLE_WORDS = ("bolditalic", "boldoblique", "bold", "italic", "oblique", "regular",
                "medium", "normal", "semibold", "demi")


def _dirs() -> list[str]:
    home = os.path.expanduser("~")
    return [r"C:\Windows\Fonts", os.path.join(home, r"AppData\Local\Microsoft\Windows\Fonts"),
            "/usr/share/fonts", "/Library/Fonts", "/System/Library/Fonts",
            os.path.join(home, "Library/Fonts")]


def family_key(name: str) -> str:
    """'ABCDEF+Arial-BoldMT' -> 'arial';  'Calibri Light Italic' -> 'calibrilight'."""
    n = name.split("+")[-1].lower()
    n = re.sub(r"[^a-z0-9]", "", n)
    n = re.sub(r"(psmt|mt|ps)$", "", n)
    changed = True
    while changed:
        changed = False
        for w in _STYLE_WORDS:
            if n.endswith(w) and len(n) > len(w):
                n, changed = n[: -len(w)], True
    return n


def style_of(name: str, flags: int = 0) -> tuple[bool, bool]:
    n = name.lower()
    return (("bold" in n or "black" in n or "heavy" in n or bool(flags & 16)),
            ("italic" in n or "oblique" in n or bool(flags & 2)))


def display_name(name: str) -> str:
    """'Calibri Bold Italic' -> 'Calibri'  (family name shown in the font picker)."""
    words = name.replace("-", " ").split()
    while len(words) > 1 and words[-1].lower() in ("bold", "italic", "oblique", "regular",
                                                   "medium", "normal", "semibold", "demi"):
        words.pop()
    return " ".join(words)


def _cache_file() -> str:
    base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    return os.path.join(base, "PDFez", "fonts_index.json")


@functools.lru_cache(maxsize=1)
def font_index() -> list[dict]:
    """[{path, family, bold, italic}] for every .ttf/.otf on this machine (cached on disk)."""
    files = []
    for d in _dirs():
        for pat in ("*.ttf", "*.otf", "*.TTF", "*.OTF"):
            files += glob.glob(os.path.join(d, "**", pat), recursive=True)
    files = sorted(set(files))
    try:
        with open(_cache_file(), encoding="utf8") as f:
            cached = json.load(f)
        if cached.get("count") == len(files) and cached.get("v") == 2:
            return cached["fonts"]
    except Exception:
        pass
    fonts = []
    for path in files:
        try:
            name = pymupdf.Font(fontfile=path).name
        except Exception:
            continue
        b, i = style_of(name)
        fonts.append(dict(path=path, family=family_key(name), bold=b, italic=i,
                          light="light" in name.lower(), display=display_name(name)))
    try:
        os.makedirs(os.path.dirname(_cache_file()), exist_ok=True)
        with open(_cache_file(), "w", encoding="utf8") as f:
            json.dump({"v": 2, "count": len(files), "fonts": fonts}, f)
    except Exception:
        pass
    return fonts


def find_system_font(pdf_font: str, flags: int, bold: bool | None, italic: bool | None):
    """Path of the installed font that matches the PDF font and style, or None."""
    fam = family_key(pdf_font)
    if not fam:
        return None
    b0, i0 = style_of(pdf_font, flags)
    want_b = b0 if bold is None else bold
    want_i = i0 if italic is None else italic
    cands = [f for f in font_index() if f["family"] == fam]
    if not cands:
        return None
    for f in cands:  # exact style, preferring non-"light" cuts
        if f["bold"] == want_b and f["italic"] == want_i and not f["light"]:
            return f["path"]
    for f in cands:
        if f["bold"] == want_b and f["italic"] == want_i:
            return f["path"]
    return None


def css_family(pdf_font: str, flags: int) -> str:
    """CSS font-family for the in-page editor: the real font name first, generic last."""
    clean = pdf_font.split("+")[-1]
    clean = re.sub(r"[-,](Bold|Italic|Oblique|Regular|BoldItalic).*$", "", clean)
    clean = re.sub(r"(PSMT|MT)$", "", clean)
    spaced = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", clean)
    n = pdf_font.lower()
    if "courier" in n or "mono" in n or "consol" in n or flags & 8:
        generic = "monospace"
    elif any(k in n for k in ("times", "serif", "georgia", "garamond", "palatino", "book",
                              "cambria", "minion")) and "sans" not in n or (
            flags & 4 and not any(k in n for k in ("arial", "helvet", "calibri", "verdana"))):
        generic = "serif"
    else:
        generic = "sans-serif"
    names = [f"'{x}'" for x in dict.fromkeys([spaced, clean]) if x]
    return ", ".join(names + [generic])


def list_families() -> list[str]:
    """Font families installed on this computer (for the font picker)."""
    return sorted({f["display"] for f in font_index() if not f["display"].startswith("@")},
                  key=str.lower)


def path_for_family(display: str, bold: bool = False, italic: bool = False) -> str | None:
    """Installed font file for a picker choice (exact style if present, else regular)."""
    cands = [f for f in font_index() if f["display"] == display]
    for want in ((bold, italic), (False, False)):
        for f in cands:
            if (f["bold"], f["italic"]) == want and not f["light"]:
                return f["path"]
    return cands[0]["path"] if cands else None
