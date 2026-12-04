"""Format conversion: PDF <-> images, images -> PDF, Word <-> PDF. All free, all offline.

Word -> PDF uses LibreOffice if it is installed (best fidelity); otherwise a built-in
converter (mammoth + PyMuPDF) that handles headings, paragraphs, lists, tables and bold/italic.
"""
import io
import os
import shutil
import subprocess
import tempfile

import pymupdf

from pdfez import config
from pdfez.core.document import PDFError, open_pdf

MAX_PIXELS = 100_000_000
IMAGE_TYPES = ["png", "jpg", "jpeg", "bmp", "gif", "tif", "tiff", "webp"]


# ------------------------------------------------------------------ PDF -> images
def pdf_to_images(data: bytes, fmt: str = "png", dpi: int = 150,
                  pages: list[int] | None = None) -> list[tuple[str, bytes]]:
    if fmt not in ("png", "jpg"):
        raise PDFError("Image format must be png or jpg.")
    if not 36 <= dpi <= 600:
        raise PDFError("DPI must be between 36 and 600.")
    doc = open_pdf(data)
    try:
        out = []
        for p in (pages if pages is not None else range(doc.page_count)):
            pix = doc[p].get_pixmap(dpi=dpi, alpha=False)
            if pix.width * pix.height > MAX_PIXELS:
                raise PDFError("That page would be too large at this DPI. Lower the DPI.")
            out.append((f"page_{p + 1:03d}.{fmt}", pix.tobytes("jpeg" if fmt == "jpg" else "png")))
        return out
    finally:
        doc.close()


# ------------------------------------------------------------------ images -> PDF
def images_to_pdf(images: list[bytes]) -> bytes:
    if not images:
        raise PDFError("Choose at least one image.")
    out = pymupdf.open()
    try:
        for raw in images:
            try:
                pix = pymupdf.Pixmap(raw)  # validates it really is an image
            except Exception:
                raise PDFError("One of the files is not a readable image.")
            if pix.width * pix.height > MAX_PIXELS:
                raise PDFError("An image is too large.")
            img_doc = pymupdf.open(stream=raw, filetype=_sniff(raw))
            pdf_bytes = img_doc.convert_to_pdf()
            img_doc.close()
            part = pymupdf.open("pdf", pdf_bytes)
            out.insert_pdf(part)
            part.close()
            if out.page_count > config.MAX_PAGES:
                raise PDFError("Too many images.")
        return out.tobytes(garbage=3, deflate=True)
    finally:
        out.close()


def _sniff(raw: bytes) -> str:
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if raw[:3] == b"\xff\xd8\xff":
        return "jpg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    if raw[:3] == b"GIF":
        return "gif"
    if raw[:2] == b"BM":
        return "bmp"
    if raw[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    raise PDFError("Unsupported image type.")


# ------------------------------------------------------------------ Word -> PDF
def _soffice() -> str | None:
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    for p in (r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"):
        if os.path.exists(p):
            return p
    return None


def docx_to_pdf(data: bytes) -> tuple[bytes, str]:
    """Returns (pdf_bytes, engine_used)."""
    if not data.startswith(b"PK"):
        raise PDFError("That is not a .docx file (old .doc files: save as .docx first).")
    exe = _soffice()
    if exe:
        try:
            return _docx_libreoffice(exe, data), "LibreOffice"
        except Exception:
            pass  # fall back to the built-in converter
    return _docx_builtin(data), "built-in"


def _docx_libreoffice(exe: str, data: bytes) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.docx")
        with open(src, "wb") as f:
            f.write(data)
        subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", tmp, src],
                       check=True, timeout=120, capture_output=True,
                       env={**os.environ, "HOME": tmp})
        with open(os.path.join(tmp, "in.pdf"), "rb") as f:
            return f.read()


def _docx_builtin(data: bytes) -> bytes:
    import mammoth
    try:
        html = mammoth.convert_to_html(io.BytesIO(data)).value
    except Exception:
        raise PDFError("The Word file could not be read.")
    css = ("body{font-family:sans-serif;font-size:11pt} h1{font-size:20pt} h2{font-size:16pt} "
           "h3{font-size:13pt} table{border-collapse:collapse} td,th{border:1px solid #888;padding:3px}")
    story = pymupdf.Story(html=f"<body>{html or '<p></p>'}</body>", user_css=css,
                          archive=pymupdf.Archive("."))
    buf = io.BytesIO()
    writer = pymupdf.DocumentWriter(buf)
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (56, 56, -56, -56)
    more = True
    pages = 0
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
        pages += 1
        if pages > config.MAX_PAGES:
            raise PDFError("The document is too long.")
    writer.close()
    return buf.getvalue()


# ------------------------------------------------------------------ PDF -> Word
def pdf_to_docx(data: bytes) -> bytes:
    from pdf2docx import Converter
    doc = open_pdf(data)  # validate first
    doc.close()
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, "in.pdf"), os.path.join(tmp, "out.docx")
        with open(src, "wb") as f:
            f.write(data)
        cv = Converter(src)
        try:
            cv.convert(dst)
        except Exception:
            raise PDFError("This PDF could not be converted to Word (scanned PDFs need OCR first).")
        finally:
            cv.close()
        with open(dst, "rb") as f:
            return f.read()
