import os

import pymupdf
import pytest

from pdfez.core import annotate, merge_split, pages, save, text_edit
from pdfez.core.document import PDFError, open_pdf

ARIAL = r"C:\Windows\Fonts\arial.ttf"


def sample(font="helv", fontfile=None, lines=("Hello World from PDFez", "Second line here")):
    doc = pymupdf.open()
    page = doc.new_page()
    kw = {"fontfile": fontfile, "fontname": "F0"} if fontfile else {"fontname": font}
    for i, t in enumerate(lines):
        page.insert_text((72, 100 + 30 * i), t, fontsize=16, color=(0, 0, 1), **kw)
    data = doc.tobytes()
    doc.close()
    return data


def text(doc, p=0):
    return doc[p].get_text()


def test_spans_found():
    doc = open_pdf(sample())
    spans = text_edit.get_spans(doc[0])
    assert [s.text for s in spans][0].startswith("Hello")
    s = text_edit.span_at(spans, 80, 95)
    assert s and "Hello" in s.text


def test_replace_really_removes_old_text():
    doc = open_pdf(sample())
    span = text_edit.get_spans(doc[0])[0]
    text_edit.replace_text(doc, 0, [span], "Howdy Partner")
    out = save.to_bytes(doc)
    d2 = open_pdf(out)
    assert "Howdy Partner" in text(d2)
    assert "Hello" not in text(d2)          # truly gone from content, not covered
    new = [s for s in text_edit.get_spans(d2[0]) if "Howdy" in s.text][0]
    assert abs(new.size - 16) < 0.1 and new.color[2] > 0.9   # size & blue colour kept
    assert "Second line here" in text(d2)   # neighbour untouched


def test_delete_text():
    doc = open_pdf(sample())
    span = text_edit.get_spans(doc[0])[1]
    text_edit.delete_text(doc, 0, [span])
    assert "Second" not in text(doc) and "Hello" in text(doc)


def test_find_replace_across_pages():
    d = pymupdf.open()
    for _ in range(3):
        d.new_page().insert_text((72, 100), "cat sat on the Cat mat", fontsize=14)
    doc = open_pdf(d.tobytes())
    n = text_edit.find_replace(doc, "cat", "dog")
    assert n == 6
    assert "cat" not in text(doc, 2).lower() and "dog sat on the dog mat" in text(doc, 2)
    doc2 = open_pdf(d.tobytes())
    assert text_edit.find_replace(doc2, "cat", "dog", match_case=True) == 3


def test_find_replace_empty_term():
    with pytest.raises(PDFError):
        text_edit.find_replace(open_pdf(sample()), "", "x")


@pytest.mark.skipif(not os.path.exists(ARIAL), reason="needs Windows Arial")
def test_embedded_font_reused_when_possible():
    doc = open_pdf(sample(fontfile=ARIAL))
    span = text_edit.get_spans(doc[0])[0]
    exact = text_edit.replace_text(doc, 0, [span], "Hello There")
    assert exact == "embedded"
    d2 = open_pdf(save.to_bytes(doc))
    assert "Hello There" in text(d2).replace("\u00a0", " ")


def test_unsupported_characters_error():
    doc = open_pdf(sample())
    span = text_edit.get_spans(doc[0])[0]
    with pytest.raises(PDFError):
        text_edit.replace_text(doc, 0, [span], "你好")


def test_style_override():
    doc = open_pdf(sample())
    span = text_edit.get_spans(doc[0])[0]
    text_edit.replace_text(doc, 0, [span], "Bold now", size=24, color=(1, 0, 0), bold=True)
    new = [s for s in text_edit.get_spans(doc[0]) if "Bold" in s.text][0]
    assert abs(new.size - 24) < 0.1 and new.color[0] > 0.9 and new.flags & 16


def test_add_text():
    doc = open_pdf(sample())
    annotate.add_text(doc, 0, (100, 300), "Brand new", size=20, color="#ff0000", bold=True)
    assert "Brand new" in text(doc)
    with pytest.raises(PDFError):
        annotate.add_text(doc, 0, (100, 300), "   ")
    with pytest.raises(PDFError):
        annotate.hex_to_rgb("red")


def make_multi(n):
    d = pymupdf.open()
    for i in range(n):
        d.new_page().insert_text((72, 100), f"Page{i + 1}", fontsize=20)
    return d


def order(doc):
    return [doc[i].get_text().strip() for i in range(doc.page_count)]


def test_page_ops():
    d = make_multi(4)
    pages.add_blank(d, 0)
    assert d.page_count == 5 and order(d)[1] == ""
    pages.delete_pages(d, [1])
    pages.move_page(d, 0, 3)
    assert order(d) == ["Page2", "Page3", "Page4", "Page1"]
    pages.rotate_pages(d, [0], 90)
    assert d[0].rotation == 90
    pages.duplicate_page(d, 0)
    assert d.page_count == 5
    with pytest.raises(PDFError):
        pages.delete_pages(d, list(range(5)))
    with pytest.raises(PDFError):
        pages.rotate_pages(d, [0], 45)
    with pytest.raises(PDFError):
        pages.reorder(d, [0, 0, 1, 2, 3])


def test_merge_split():
    a, b = make_multi(2).tobytes(), make_multi(3).tobytes()
    m = merge_split.merge([a, b])
    assert open_pdf(m).page_count == 5
    groups = merge_split.parse_ranges("1-2, 5", 5)
    parts = merge_split.split(m, groups)
    assert [open_pdf(p).page_count for p in parts] == [2, 1]
    assert merge_split.parse_ranges("3-", 5) == [[2, 3, 4]]
    for bad in ("0", "9", "3-1", "abc", ""):
        with pytest.raises(PDFError):
            merge_split.parse_ranges(bad, 5)
    assert merge_split.zip_parts(parts)[:2] == b"PK"
    with pytest.raises(PDFError):
        merge_split.merge([a])


def test_sanitize_and_filename():
    d = make_multi(1)
    d.embfile_add("x.txt", b"secret")
    d.set_metadata({"author": "Me"})
    save.sanitize(d)
    assert d.embfile_count() == 0 and not d.metadata.get("author")
    assert save.safe_filename("../../etc/pass wd?.PDF") == "pass wd.pdf"
    assert save.safe_filename("") == "document.pdf"


@pytest.mark.parametrize("rot", [0, 90, 180, 270])
def test_click_maps_back_to_span(rot):
    from pdfez.ui.render import click_to_pdf
    doc = open_pdf(sample())
    doc[0].set_rotation(rot)
    spans = text_edit.get_spans(doc[0])
    s = spans[0]
    zoom = 1.5
    c = pymupdf.Rect(s.bbox).tl + (pymupdf.Rect(s.bbox).br - pymupdf.Rect(s.bbox).tl) * 0.5
    px = c * doc[0].rotation_matrix * pymupdf.Matrix(zoom, zoom)
    pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
    click = dict(x=px.x, y=px.y, width=pix.width, height=pix.height)
    x, y = click_to_pdf(doc, 0, click, pix.width, zoom)
    assert text_edit.span_at(spans, x, y) is s or text_edit.span_at(spans, x, y).text == s.text


@pytest.mark.skipif(not os.path.exists(ARIAL), reason="needs Windows fonts")
def test_system_font_is_found_by_pdf_font_name():
    from pdfez.core import fonts
    assert fonts.family_key("ABCDEF+Arial-BoldMT") == "arial"
    assert fonts.family_key("TimesNewRomanPSMT") == "timesnewroman"
    assert fonts.family_key("Calibri-Bold") == "calibri"
    path = fonts.find_system_font("Arial-BoldMT", 0, None, None)
    assert path and path.lower().endswith("arialbd.ttf")
    doc = open_pdf(sample())
    name, buf, how = text_edit.choose_font(doc, doc[0], "Calibri-Italic", 0, "Hi there")
    assert how == "system" and buf
    name, buf, how = text_edit.choose_font(doc, doc[0], "SomeUnknownFont", 0, "Hi")
    assert how == "standard" and buf is None


def test_css_family_uses_real_font_name():
    from pdfez.core.fonts import css_family
    assert css_family("ABCDEF+TimesNewRomanPSMT", 0).startswith("'Times New Roman'")
    assert css_family("Calibri-Bold", 0).endswith("sans-serif")
    assert css_family("CourierNewPSMT", 0).endswith("monospace")


def test_font_picker_add_and_replace():
    from pdfez.core import fonts
    fams = fonts.list_families()
    if "Arial" not in fams:
        pytest.skip("needs Arial installed")
    doc = open_pdf(sample())
    annotate.add_text(doc, 0, (100, 300), "Picked font", family="Arial", size=18)
    sp = [s for s in text_edit.get_spans(doc[0]) if "Picked" in s.text][0]
    assert "Arial" in sp.font
    span = text_edit.get_spans(doc[0])[0]
    text_edit.replace_text(doc, 0, [span], "Now Times", family="Times New Roman")
    sp = [s for s in text_edit.get_spans(doc[0]) if "Now" in s.text][0]
    assert "Times" in sp.font
    with pytest.raises(PDFError):
        annotate.add_text(doc, 0, (1, 1), "x", family="No Such Font 123")


@pytest.mark.skipif(not os.path.exists(ARIAL), reason="needs Windows Arial")
def test_subset_font_is_reused_exactly():
    d = pymupdf.open()
    page = d.new_page()
    page.insert_text((72, 100), "Hello World", fontsize=20, fontfile=ARIAL, fontname="F0")
    d.subset_fonts()                                   # real-world: PDF keeps only used glyphs
    doc = open_pdf(d.tobytes())
    span = text_edit.get_spans(doc[0])[0]
    how = text_edit.replace_text(doc, 0, [span], "Hello Hold")     # letters all in the subset
    assert how == "original"
    out = open_pdf(save.to_bytes(doc))
    assert "Hello Hold" in text(out).replace("\u00a0", " ")
    new = [s for s in text_edit.get_spans(out[0]) if "Hold" in s.text][0]
    assert new.font == span.font and abs(new.size - 20) < 0.1   # SAME font object, same size
    assert abs(new.origin[0] - span.origin[0]) < 0.5 and abs(new.origin[1] - span.origin[1]) < 0.5
    # a letter that is not in the subset falls back to the same family installed on the PC
    doc2 = open_pdf(d.tobytes())
    how2 = text_edit.replace_text(doc2, 0, [text_edit.get_spans(doc2[0])[0]], "Hello Zebra")
    assert how2 in ("system", "standard")


def _dark_pixels(page, rect):
    pix = page.get_pixmap(clip=pymupdf.Rect(rect), dpi=100, alpha=False)
    return sum(1 for i in range(0, len(pix.samples), pix.n) if pix.samples[i] < 100)


@pytest.mark.skipif(not os.path.exists(ARIAL), reason="needs Windows Arial")
def test_reused_font_actually_draws_and_survives_many_edits():
    d = pymupdf.open()
    page = d.new_page()
    page.insert_text((72, 100), "Hello World", fontsize=20, fontfile=ARIAL, fontname="F0")
    page.insert_text((72, 200), "World Hello", fontsize=20, fontfile=ARIAL, fontname="F0")
    d.subset_fonts()
    data = d.tobytes()
    for new in ("Hello Hold", "Hold Hello", "Hold Hold"):         # several edits in a row
        doc = open_pdf(data)
        first = text_edit.get_spans(doc[0])[0]
        assert text_edit.replace_text(doc, 0, [first], new) == "original"
        data = save.to_bytes(doc, fast=True)
    doc = open_pdf(save.to_bytes(open_pdf(data)))
    spans = text_edit.get_spans(doc[0])
    assert len(spans) == 2 and all(s.font == spans[0].font for s in spans)   # one font throughout
    for s in spans:
        assert _dark_pixels(doc[0], s.bbox) > 50                  # really visible, not blank


def test_page_with_offset_cropbox_keeps_position():
    d = pymupdf.open()
    page = d.new_page(width=600, height=800)
    page.insert_text((100, 150), "Offset page", fontsize=18)
    page.set_cropbox(pymupdf.Rect(50, 60, 550, 700))
    doc = open_pdf(d.tobytes())
    span = text_edit.get_spans(doc[0])[0]
    text_edit.replace_text(doc, 0, [span], "Moved? no")
    new = [s for s in text_edit.get_spans(doc[0]) if "Moved" in s.text][0]
    assert abs(new.origin[0] - span.origin[0]) < 0.6 and abs(new.origin[1] - span.origin[1]) < 0.6


def test_find_replace_two_spans_same_page_and_undo_safe():
    d = pymupdf.open()
    page = d.new_page()
    page.insert_text((72, 100), "alpha beta", fontsize=14)
    page.insert_text((72, 140), "beta gamma", fontsize=14)
    doc = open_pdf(d.tobytes())
    assert text_edit.find_replace(doc, "beta", "delta") == 2
    t = text(doc)
    assert "alpha delta" in t and "delta gamma" in t and "beta" not in t


def test_empty_and_whitespace_edits_do_not_crash():
    doc = open_pdf(sample())
    span = text_edit.get_spans(doc[0])[0]
    text_edit.replace_text(doc, 0, [span], "")          # same as delete
    assert "Hello" not in text(doc)
    doc2 = open_pdf(sample())
    span2 = text_edit.get_spans(doc2[0])[0]
    text_edit.replace_text(doc2, 0, [span2], "   spaced   ")
    assert "spaced" in text(doc2)


def test_move_text_removes_old_and_places_new():
    doc = open_pdf(sample())
    span = text_edit.get_spans(doc[0])[0]
    x0, y0 = span.bbox[0], span.bbox[1]
    text_edit.transform_text(doc, 0, [span], span.text, x0 + 100, y0 + 200, 1.0)
    spans = text_edit.get_spans(doc[0])
    moved = [s for s in spans if s.text.startswith("Hello")]
    assert len(moved) == 1                       # old copy is gone, not covered
    assert abs(moved[0].bbox[0] - (x0 + 100)) < 1.5
    assert abs(moved[0].bbox[1] - (y0 + 200)) < 1.5
    assert abs(moved[0].size - span.size) < 0.1
    assert "Second line here" in text(doc)


def test_resize_text_scales_font_and_keeps_corner():
    doc = open_pdf(sample())
    span = text_edit.get_spans(doc[0])[0]
    x0, y0 = span.bbox[0], span.bbox[1]
    text_edit.transform_text(doc, 0, [span], span.text, x0, y0, 1.5)
    new = [s for s in text_edit.get_spans(doc[0]) if s.text.startswith("Hello")][0]
    assert abs(new.size - span.size * 1.5) < 0.2
    assert abs(new.bbox[0] - x0) < 1.5 and abs(new.bbox[1] - y0) < 2.5
    assert (new.bbox[2] - new.bbox[0]) > (span.bbox[2] - span.bbox[0]) * 1.4


def test_move_keeps_original_embedded_font():
    doc = open_pdf(sample(fontfile=ARIAL))
    span = text_edit.get_spans(doc[0])[0]
    how = text_edit.transform_text(doc, 0, [span], span.text, 150, 300, 0.8)
    assert how in ("original", "embedded")
    assert "Hello World" in text(doc).replace(" ", " ")


def test_edited_text_can_be_edited_moved_resized_again():
    doc = open_pdf(sample(fontfile=ARIAL))
    get = lambda: [s for s in text_edit.get_spans(doc[0]) if s.text != "Second line here"]
    text_edit.replace_text(doc, 0, get(), "First edit")
    text_edit.transform_text(doc, 0, get(), "First edit", 200, 200, 1.5)
    text_edit.replace_text(doc, 0, get(), "Second edit")
    text_edit.transform_text(doc, 0, get(), "Second edit", 100, 300, 0.7)
    out = open_pdf(save.to_bytes(doc))
    t = out[0].get_text().replace(" ", " ")
    assert "Second edit" in t and "First edit" not in t and "Hello" not in t
    s = [x for x in text_edit.get_spans(out[0]) if x.text.startswith("Second edit")][0]
    assert abs(s.bbox[0] - 100) < 2 and abs(s.size - 16 * 1.5 * 0.7) < 0.3
