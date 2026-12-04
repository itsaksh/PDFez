import pymupdf
import pytest

from pdfez.core.document import PDFError, has_text, open_pdf, render_page


def make_pdf(pages=2, text="Hello PDFez") -> bytes:
    doc = pymupdf.open()
    for i in range(pages):
        page = doc.new_page()
        page.insert_text((72, 100), f"{text} page {i + 1}", fontsize=18)
    data = doc.tobytes()
    doc.close()
    return data


def test_open_valid_pdf():
    doc = open_pdf(make_pdf(3))
    assert doc.page_count == 3
    assert has_text(doc)


def test_render_returns_png():
    doc = open_pdf(make_pdf())
    png = render_page(doc, 0, 1.0)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"


def test_bigger_zoom_bigger_image():
    doc = open_pdf(make_pdf())
    assert len(render_page(doc, 0, 2.0)) > len(render_page(doc, 0, 1.0))


@pytest.mark.parametrize("bad", [b"", b"not a pdf at all", b"%PDF-1.4 garbage"])
def test_bad_files_rejected(bad):
    with pytest.raises(PDFError):
        open_pdf(bad)


def test_page_out_of_range():
    doc = open_pdf(make_pdf(1))
    with pytest.raises(PDFError):
        render_page(doc, 5, 1.0)
