"""Draw a page to a PIL image with optional text-box overlays, and map clicks back to PDF space."""
import io

import pymupdf
import streamlit as st
from PIL import Image, ImageDraw


def page_image(doc: pymupdf.Document, pno: int, zoom: float, boxes=(), selected=None,
               marker=None) -> Image.Image:
    page = doc[pno]
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
    img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    to_px = page.rotation_matrix * pymupdf.Matrix(zoom, zoom)
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    for b in boxes:
        r = pymupdf.Rect(b) * to_px
        d.rectangle([r.x0, r.y0, r.x1, r.y1], outline=(40, 110, 220, 150), width=1)
    if selected:
        r = pymupdf.Rect(selected) * to_px
        d.rectangle([r.x0 - 2, r.y0 - 2, r.x1 + 2, r.y1 + 2],
                    outline=(215, 55, 63, 255), fill=(215, 55, 63, 50), width=2)
    if marker:
        p = pymupdf.Point(*marker) * to_px
        d.ellipse([p.x - 6, p.y - 6, p.x + 6, p.y + 6], outline=(215, 55, 63, 255),
                  fill=(215, 55, 63, 120), width=2)
    return Image.alpha_composite(img.convert("RGBA"), over).convert("RGB")


def click_to_pdf(doc: pymupdf.Document, pno: int, click: dict, img_w: int, zoom: float):
    """Convert a click on the displayed image into PDF page coordinates."""
    scale = img_w / max(click["width"], 1)
    p = pymupdf.Point(click["x"] * scale / zoom, click["y"] * scale / zoom)
    p = p * doc[pno].derotation_matrix
    return p.x, p.y


@st.cache_data(show_spinner=False, max_entries=300)
def thumbnail(_data: bytes, key: str, pno: int) -> bytes:
    d = pymupdf.open(stream=_data, filetype="pdf")
    try:
        return d[pno].get_pixmap(matrix=pymupdf.Matrix(0.25, 0.25), alpha=False).tobytes("png")
    finally:
        d.close()
