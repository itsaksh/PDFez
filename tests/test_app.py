"""End-to-end UI tests using Streamlit's AppTest (no browser needed)."""
import pymupdf
from streamlit.testing.v1 import AppTest

from pdfez.core.document import open_pdf
from pathlib import Path

from tests.test_edit import sample

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def fresh(data=None):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["pdf"] = data or sample()
    at.session_state["name"] = "t.pdf"
    return at.run()


def pdf_text(at):
    d = open_pdf(at.session_state["pdf"])
    return "".join(p.get_text() for p in d)


def btn(at, label):
    return next(b for b in at.button if label in b.label)


def test_loads_clean():
    at = fresh()
    assert not at.exception


def test_edit_screen_renders_inline_editor():
    at = fresh()
    assert not at.exception
    assert any("Edit text" in r.options for r in at.radio)


def test_find_replace_ui():
    at = fresh()
    at.radio(key="section").set_value("🔎 Find & Replace").run()
    at.text_input[0].set_value("Second")
    at.text_input[1].set_value("Third")
    at.run()
    btn(at, "Replace all").click()
    at.run()
    assert "Third line here" in pdf_text(at) and "Second" not in pdf_text(at)


def test_delete_page_ui():
    d = pymupdf.open()
    for i in range(3):
        d.new_page().insert_text((72, 100), f"P{i + 1}", fontsize=20)
    at = fresh(d.tobytes())
    at.radio(key="section").set_value("📑 Pages").run()
    at.checkbox(key=next(c.key for c in at.checkbox if c.label == "Page 2")).check()
    at.run()
    btn(at, "Delete").click()
    at.run()
    assert not at.exception and "P2" not in pdf_text(at) and open_pdf(at.session_state["pdf"]).page_count == 2


def test_password_gate(monkeypatch):
    monkeypatch.setenv("PDFEZ_PASSWORD", "s3cret")
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert any("password protected" in c.value for c in at.caption)
    at.text_input[0].set_value("wrong")
    at.button[0].click()
    at.run()
    assert at.error
    assert not at.session_state["authed"] if "authed" in at.session_state else True
