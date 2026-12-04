import io

import docx
import pymupdf
import pytest

from pdfez.core import convert
from pdfez.core.document import PDFError, open_pdf
from tests.test_edit import make_multi


def make_docx() -> bytes:
    d = docx.Document()
    d.add_heading("Report Title", 1)
    d.add_paragraph("Some body text for the report.")
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "A", "B"
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def test_pdf_to_images_and_back():
    pdf = make_multi(3).tobytes()
    imgs = convert.pdf_to_images(pdf, "png", 72)
    assert len(imgs) == 3 and imgs[0][1][:4] == b"\x89PNG"
    jpgs = convert.pdf_to_images(pdf, "jpg", 72, pages=[1])
    assert jpgs[0][0] == "page_002.jpg"
    back = convert.images_to_pdf([i[1] for i in imgs] + [jpgs[0][1]])
    assert open_pdf(back).page_count == 4


def test_image_errors():
    with pytest.raises(PDFError):
        convert.images_to_pdf([b"not an image"])
    with pytest.raises(PDFError):
        convert.images_to_pdf([])
    with pytest.raises(PDFError):
        convert.pdf_to_images(make_multi(1).tobytes(), "gif")


def test_docx_to_pdf():
    pdf, engine = convert.docx_to_pdf(make_docx())
    d = open_pdf(pdf)
    txt = d[0].get_text()
    assert "Report Title" in txt and "body text" in txt
    with pytest.raises(PDFError):
        convert.docx_to_pdf(b"hello")


def test_pdf_to_docx():
    pdf, _ = convert.docx_to_pdf(make_docx())
    out = convert.pdf_to_docx(pdf)
    d = docx.Document(io.BytesIO(out))
    assert "Report Title" in "\n".join(p.text for p in d.paragraphs) + str(
        [c.text for t in d.tables for r in t.rows for c in r.cells])
