"""PDFez - free PDF editor. Run with:  streamlit run app.py"""
import hashlib

import streamlit as st

from pdfez import __version__, config
from pdfez.core import annotate, convert, fonts, merge_split, pages, save, text_edit
from pdfez.core.document import PDFError, has_text, open_pdf
from pdfez.ui import auth, state
from pdfez.ui.editor import group_spans, page_editor
from pdfez.ui.render import thumbnail

st.set_page_config(page_title="PDFez - Free PDF Editor", page_icon="📄", layout="wide")
st.markdown("""
<style>
  header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
  [data-testid="stStatusWidget"], #MainMenu, footer {display:none !important; height:0}
  [data-testid="stAppViewContainer"] {background:#F4F5F7}
  .brand {font-size:1.5rem;font-weight:800;color:#D7373F;letter-spacing:-.5px}
  .brand span {color:#1F2430}
  [data-testid="stSidebar"] {background:#fff;border-right:1px solid #DDE0E6}
  .stTabs [data-baseweb="tab-list"] {gap:4px;background:#fff;padding:4px 8px;border-radius:8px;
      border:1px solid #DDE0E6}
  .stTabs [aria-selected="true"] {color:#D7373F}
  div[data-testid="stImage"] img, iframe {box-shadow:0 2px 12px rgba(0,0,0,.18)}
  .block-container {padding-top:1rem !important; max-width:100%}
</style>""", unsafe_allow_html=True)

auth.require_login()
state.init()
S = st.session_state

# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown('<div class="brand">PDF<span>ez</span></div>', unsafe_allow_html=True)
    st.caption(f"Free PDF editor · v{__version__} · files stay in memory, never saved on the server")
    up = st.file_uploader("Open a PDF", type=["pdf"], key="uploader")
    if up is not None and S.get("loaded_id") != up.file_id:
        S.loaded_id = up.file_id
        state.load(up.getvalue(), up.name)

    if S.pdf:
        c1, c2 = st.columns(2)
        c1.button("↶ Undo", disabled=not S.undo, on_click=state.undo, width="stretch")
        c2.button("↷ Redo", disabled=not S.redo, on_click=state.redo, width="stretch")
        st.divider()
        zoom = st.slider("Zoom", config.MIN_ZOOM, config.MAX_ZOOM, config.DEFAULT_ZOOM, 0.25)
        clean = st.checkbox("Remove scripts, attachments & metadata on download", value=True,
                            help="Strips JavaScript, embedded files and author info.")

        @st.cache_data(show_spinner=False, max_entries=3)
        def _download_bytes(data: bytes, clean_flag: bool) -> bytes:
            d = open_pdf(data)
            if clean_flag:
                save.sanitize(d)
            out = save.to_bytes(d)
            d.close()
            return out

        st.download_button("⬇ Download edited PDF", _download_bytes(S.pdf, clean),
                           file_name=S.name, mime="application/pdf", type="primary",
                           width="stretch")

if S.notice:
    st.toast(S.notice, icon="✅")
    S.notice = None

# A radio instead of st.tabs: Streamlit runs the code of EVERY tab on every click, but only the
# chosen section here - much faster (e.g. page thumbnails are only built on the Pages screen).
SECTIONS = ["✏️ Edit", "🔎 Find & Replace", "📑 Pages", "🧩 Merge & Split", "🔄 Convert", "ℹ️ Help"]
section = st.radio("Section", SECTIONS, horizontal=True, label_visibility="collapsed", key="section")
if S.get("_rev_for") is not S.pdf:           # hash the PDF once per change, not on every click
    S._rev_for = S.pdf
    S._rev = hashlib.md5(S.pdf).hexdigest()[:10] if S.pdf else ""

# ----------------------------------------------------------------------------- merge & split
if section == "🧩 Merge & Split":
    st.subheader("Merge PDFs")
    files = st.file_uploader("Choose two or more PDFs (order = upload order)", type=["pdf"],
                             accept_multiple_files=True, key="merge_files")
    if st.button("Merge", disabled=len(files or []) < 2):
        try:
            merged = merge_split.merge([f.getvalue() for f in files])
            st.session_state.merged = merged
        except PDFError as e:
            st.error(str(e))
    if S.get("merged"):
        st.success(f"Merged PDF ready ({len(S.merged) / 1024:.0f} KB).")
        m1, m2 = st.columns(2)
        m1.download_button("⬇ Download merged.pdf", S.merged, "merged.pdf", "application/pdf")
        if m2.button("Open it in the editor"):
            state.load(S.merged, "merged.pdf")
            S.merged = None
            st.rerun()

    st.divider()
    st.subheader("Split the open PDF")
    if not S.pdf:
        st.info("Open a PDF first (sidebar).")
    else:
        d = state.doc()
        n = d.page_count
        d.close()
        how = st.radio("Split by", ["Page ranges", "Every page"], horizontal=True)
        spec = st.text_input("Ranges (1-based)", "1-2, 3-", disabled=how == "Every page",
                             help="Each comma-separated range becomes its own PDF, e.g. 1-3,5,7-")
        if st.button("Split"):
            try:
                groups = (merge_split.split_every_page(S.pdf) if how == "Every page"
                          else merge_split.parse_ranges(spec, n))
                parts = merge_split.split(S.pdf, groups)
                S.split_zip = merge_split.zip_parts(parts, save.safe_filename(S.name)[:-4])
                S.split_n = len(parts)
            except PDFError as e:
                st.error(str(e))
        if S.get("split_zip"):
            st.success(f"Created {S.split_n} PDF(s).")
            st.download_button("⬇ Download ZIP", S.split_zip, "split_pdfs.zip", "application/zip")

# ----------------------------------------------------------------------------- convert
if section == "🔄 Convert":
    c_in, c_out = st.columns(2)
    with c_in:
        st.subheader("Create a PDF from…")
        imgs = st.file_uploader("Images (PNG, JPG, WEBP, TIFF…)", type=convert.IMAGE_TYPES,
                                accept_multiple_files=True, key="img2pdf")
        if st.button("Images → PDF", disabled=not imgs):
            try:
                S.conv_out = (convert.images_to_pdf([f.getvalue() for f in imgs]),
                              "images.pdf", "application/pdf")
            except PDFError as e:
                st.error(str(e))
        word = st.file_uploader("Word document (.docx)", type=["docx"], key="docx2pdf")
        if st.button("Word → PDF", disabled=word is None):
            try:
                with st.spinner("Converting…"):
                    pdf_bytes, engine = convert.docx_to_pdf(word.getvalue())
                S.conv_out = (pdf_bytes, save.safe_filename(word.name), "application/pdf")
                st.caption(f"Converted with {engine} engine.")
            except PDFError as e:
                st.error(str(e))
    with c_out:
        st.subheader("Convert the open PDF to…")
        if not S.pdf:
            st.info("Open a PDF first (sidebar).")
        else:
            fmt = st.radio("Image format", ["png", "jpg"], horizontal=True)
            dpi = st.slider("Resolution (DPI)", 72, 300, 150, 12)
            if st.button("PDF → Images (ZIP)"):
                try:
                    with st.spinner("Rendering…"):
                        files_ = convert.pdf_to_images(S.pdf, fmt, dpi)
                    import io, zipfile
                    buf = io.BytesIO()
                    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                        for n_, b_ in files_:
                            z.writestr(n_, b_)
                    S.conv_out = (buf.getvalue(), "pdf_images.zip", "application/zip")
                except PDFError as e:
                    st.error(str(e))
            if st.button("PDF → Word (.docx)"):
                try:
                    with st.spinner("Converting…"):
                        out_ = convert.pdf_to_docx(S.pdf)
                    S.conv_out = (out_, S.name[:-4] + ".docx",
                                  "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
                except PDFError as e:
                    st.error(str(e))
    if S.get("conv_out"):
        data_, name_, mime_ = S.conv_out
        st.success(f"Ready: {name_} ({len(data_) / 1024:.0f} KB)")
        d1, d2 = st.columns(2)
        d1.download_button("⬇ Download " + name_, data_, name_, mime_, type="primary")
        if mime_ == "application/pdf" and d2.button("Open in editor"):
            state.load(data_, name_)
            S.conv_out = None
            st.rerun()

if section == "ℹ️ Help":
    st.markdown("""
**Editing text** - open the *Edit* tab, click any text on the page, change it, press *Apply*.
The old text is removed from the PDF itself (not covered by a white box) and new text is written in the
same font where possible.

**Font notes** - if the PDF only embeds part of a font, new letters may be drawn in the closest
standard font (Helvetica/Times/Courier). Text outside Latin characters needs an embedded font.

**Scanned PDFs** are pictures of text; there is nothing to edit until OCR is run. Free option:
`pip install ocrmypdf` then `ocrmypdf scan.pdf searchable.pdf`, and open the result here.

**Privacy** - files are processed in memory and never written to disk on the server.
""")

if not S.pdf:
    if section in SECTIONS[:3]:
        st.info("👈 Open a PDF from the sidebar to begin.")
    st.stop()

doc = state.doc()
total = doc.page_count
rev = S._rev
S.page = max(0, min(S.page, total - 1))

# ----------------------------------------------------------------------------- Edit tab
if section == "✏️ Edit":
    nav = st.columns([1, 1, 2, 5])
    nav[0].button("◀ Prev", disabled=S.page <= 0, on_click=lambda: S.update(page=S.page - 1,
                  sel=None, point=None), width="stretch")
    nav[1].button("Next ▶", disabled=S.page >= total - 1, on_click=lambda: S.update(
        page=S.page + 1, sel=None, point=None), width="stretch")
    jump = nav[2].number_input("Page", 1, total, S.page + 1, label_visibility="collapsed")
    if jump - 1 != S.page:
        S.update(page=jump - 1, sel=None, point=None)
        st.rerun()
    nav[3].markdown(f"**{S.name}** — page {S.page + 1} of {total}")
    if not has_text(doc):
        st.warning("This PDF looks scanned (no selectable text). Run OCR first - see the Help tab.")

    @st.cache_resource(show_spinner="Reading installed fonts…")
    def font_choices() -> list[str]:
        return list(annotate.FONT_FAMILIES) + fonts.list_families()

    bar = st.columns([2, 2, 1, 1, 1, 1])
    mode = bar[0].radio("Tool", ["Edit text", "Add text"], horizontal=True,
                        label_visibility="collapsed")
    style = dict(family="Helvetica (sans)", size=14.0, color="#000000", bold=False, italic=False)
    edit_family = None
    if mode == "Edit text":
        pick = bar[1].selectbox("Font type", ["Keep original font"] + font_choices(),
                                help="Keep original font retains the exact font of the text.")
        edit_family = None if pick == "Keep original font" else pick
    else:
        style["family"] = bar[1].selectbox("Font type", font_choices(),
                                           label_visibility="collapsed")
        style["size"] = bar[2].number_input("Size", 4.0, 200.0, 14.0, 1.0,
                                            label_visibility="collapsed")
        style["color"] = bar[3].color_picker("Colour", "#000000", label_visibility="collapsed")
        style["bold"] = bar[4].checkbox("Bold")
        style["italic"] = bar[5].checkbox("Italic")

    ev = page_editor(S.pdf, rev, S.page, zoom, "edit" if mode == "Edit text" else "add",
                     style, key=f"ed_{S.page}_{rev}_{zoom}_{mode}",
                     force_commit=edit_family is not None)
    # Choosing a font while text is selected applies it to that text straight away.
    if edit_family != S.get("last_pick"):
        S.last_pick = edit_family
        sel = S.get("sel")
        if edit_family and sel and sel["page"] == S.page and sel["rev"] == rev:
            grp = group_spans(text_edit.get_spans(doc[S.page]))[sel["group"]]
            cur = "".join(s_.text for s_ in grp)
            pno = S.page
            S.sel = None
            if state.apply(lambda d: text_edit.replace_text(d, pno, grp, cur, family=edit_family),
                           "Font applied."):
                st.rerun()
    if ev and ev.get("id") != S.get("last_event"):
        S.last_event = ev["id"]
        pno = S.page
        groups = group_spans(text_edit.get_spans(doc[pno]))
        if ev["action"] == "select":
            S.sel = dict(page=pno, rev=rev, group=ev["group"])
            ok = False
        elif ev["action"] == "transform":
            targets = groups[ev["group"]]
            cur_text = "".join(s_.text for s_ in targets)
            text = ev["text"] if ev.get("text") is not None else cur_text
            nx, ny, sc = ev["x0"] / zoom, ev["y0"] / zoom, float(ev["scale"])
            if text.strip():
                ok = state.apply(lambda d: text_edit.transform_text(
                    d, pno, targets, text, nx, ny, sc, family=edit_family),
                    "Text moved." if abs(sc - 1) < 1e-3 else "Text resized.")
            else:
                ok = state.apply(lambda d: text_edit.delete_text(d, pno, targets), "Text deleted.")
        elif ev["action"] == "replace":
            targets, text = groups[ev["group"]], ev["text"]
            if text.strip():
                ok = state.apply(lambda d: text_edit.replace_text(d, pno, targets, text, family=edit_family),
                                 lambda how: "Text changed." if (how != "standard" or edit_family) else
                                 "Text changed. Original font isn't on this PC, so the closest "
                                 "standard font was used.")
            else:
                ok = state.apply(lambda d: text_edit.delete_text(d, pno, targets), "Text deleted.")
        else:
            x, y = ev["x"] / zoom, ev["y"] / zoom + style["size"] * 0.85  # top-left -> baseline
            ok = state.apply(lambda d: annotate.add_text(
                d, pno, (x, y), ev["text"], style["family"], style["size"], style["color"],
                style["bold"], style["italic"]), "Text added.")
        if ok:
            S.sel = None
            st.rerun()

# ----------------------------------------------------------------------------- Find & Replace
if section == "🔎 Find & Replace":
    f1, f2 = st.columns(2)
    needle = f1.text_input("Find")
    repl = f2.text_input("Replace with")
    o1, o2 = st.columns(2)
    case = o1.checkbox("Match case")
    scope = o2.radio("Where", ["All pages", "Current page"], horizontal=True)
    plist = None if scope == "All pages" else [S.page]
    if needle:
        count = sum(
            (s.text if case else s.text.lower()).count(needle if case else needle.lower())
            for p in (plist or range(total)) for s in text_edit.get_spans(doc[p]))
        st.write(f"**{count}** match(es) found.")
    if st.button("Replace all", type="primary", disabled=not needle):
        if state.apply(lambda d: text_edit.find_replace(d, needle, repl, case, plist),
                       lambda n: f"Replaced {n} occurrence(s)."):
            st.rerun()
    st.caption("Words split across two differently-styled runs are not matched.")

# ----------------------------------------------------------------------------- Pages
if section == "📑 Pages":
    key = rev
    tb = st.columns(6)
    chosen = []
    cols_per_row = 6
    for row_start in range(0, total, cols_per_row):
        cols = st.columns(cols_per_row)
        for i in range(row_start, min(row_start + cols_per_row, total)):
            with cols[i - row_start]:
                st.image(thumbnail(S.pdf, key, i), width="stretch")
                if st.checkbox(f"Page {i + 1}", key=f"pick_{key}_{i}"):
                    chosen.append(i)
    st.write(f"Selected: {', '.join(str(i + 1) for i in chosen) or 'none'}")
    a = st.columns(6)
    if a[0].button("⟲ Rotate left", disabled=not chosen):
        state.apply(lambda d: pages.rotate_pages(d, chosen, -90), "Rotated.") and st.rerun()
    if a[1].button("⟳ Rotate right", disabled=not chosen):
        state.apply(lambda d: pages.rotate_pages(d, chosen, 90), "Rotated.") and st.rerun()
    if a[2].button("🗑 Delete", disabled=not chosen):
        state.apply(lambda d: pages.delete_pages(d, chosen), "Pages deleted.") and st.rerun()
    if a[3].button("⧉ Duplicate", disabled=len(chosen) != 1):
        state.apply(lambda d: pages.duplicate_page(d, chosen[0]), "Page duplicated.") and st.rerun()
    if a[4].button("↑ Move earlier", disabled=len(chosen) != 1 or chosen[0] == 0):
        state.apply(lambda d: pages.move_page(d, chosen[0], chosen[0] - 1), "Moved.") and st.rerun()
    if a[5].button("↓ Move later", disabled=len(chosen) != 1 or chosen[0] == total - 1):
        state.apply(lambda d: pages.move_page(d, chosen[0], chosen[0] + 1), "Moved.") and st.rerun()

    st.divider()
    g = st.columns([2, 2, 2, 3])
    pos = g[0].number_input("Insert after page (0 = at start)", 0, total, total)
    size = g[1].selectbox("Size", list(pages.PAGE_SIZES))
    if g[2].button("➕ Add blank page"):
        state.apply(lambda d: pages.add_blank(d, pos - 1, size), "Blank page added.") and st.rerun()
    new_order = g[3].text_input("Custom order", placeholder=f"e.g. {total},1-{total - 1}",
                                help="Type every page once, in the order you want.")
    if new_order and st.button("Apply custom order"):
        try:
            order = [p for grp in merge_split.parse_ranges(new_order, total) for p in grp]
            state.apply(lambda d: pages.reorder(d, order), "Pages rearranged.") and st.rerun()
        except PDFError as e:
            st.error(str(e))

doc.close()
