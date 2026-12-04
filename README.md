# PDFez

**A free PDF editor for Windows.** Click any text in a PDF and type to change it, add new text, find & replace,
reorder / rotate / merge / split pages, and convert PDF ↔ images ↔ Word. Works offline. Your files never leave
your computer. No subscription, no account, no API keys.

> **[⬇ Download PDFez for Windows](https://github.com/itsaksh/PDFez/releases/latest/download/PDFez-Setup.exe)**
> &nbsp;·&nbsp; [All releases](https://github.com/itsaksh/PDFez/releases)
> &nbsp;·&nbsp; [Source code (zip)](https://github.com/itsaksh/PDFez/archive/refs/heads/main.zip)

![PDFez editing a PDF](docs/images/02-click-text.png)

**Full step-by-step guide with pictures: [docs/USER_GUIDE.md](docs/USER_GUIDE.md)**

## Install (30 seconds)

1. Download **[PDFez-Setup.exe](https://github.com/itsaksh/PDFez/releases/latest/download/PDFez-Setup.exe)**.
2. Run it. If Windows SmartScreen says "unknown publisher", click **More info → Run anyway**
   (the app is not code-signed yet).
3. Open **PDFez** from the Start menu or the Desktop shortcut. That's it. No admin rights needed.

Needs Windows 10/11 (Microsoft Edge or Chrome, which Windows already has). Uninstall from *Settings → Apps*.

### Prefer to build it yourself?
```powershell
git clone https://github.com/itsaksh/PDFez.git
cd PDFez
install_windows.bat        # installs what it needs, builds PDFez.exe, adds a Desktop shortcut
```
Needs [Python 3.12](https://www.python.org/downloads/) (tick *Add python.exe to PATH*). First build ≈ 5–10 minutes.
Just want to run it without building an .exe? Double-click `run_pdfez.bat`.

## What it does

| | |
|---|---|
| **Edit text** | Click text on the page and type. Enter saves, Esc cancels, empty text deletes. The old text is really removed from the PDF (not covered with a white box). |
| **Keeps the font** | Replacement text is written with the PDF's own embedded font for every letter that font contains. Otherwise the same font installed on your PC is used, then the closest standard font (and you're told). |
| **Font type** | Pick any installed font for selected text or new text. |
| **Add text** | Click anywhere on the page and type. Choose font, size, colour, bold, italic. |
| **Find & Replace** | Whole document or current page, match case optional. |
| **Pages** | Rotate, delete, duplicate, move, add blank pages, custom order. |
| **Merge & Split** | Combine PDFs; split by ranges (`1-3, 5, 7-`) or every page; ZIP download. |
| **Convert** | PDF → PNG/JPG, images → PDF, Word (.docx) → PDF, PDF → Word. |
| **Safe by design** | Undo/Redo, files processed in memory, optional removal of scripts/attachments/metadata on download. |

### More screenshots
| Pages | Merge & Split | Convert |
|---|---|---|
| ![Pages](docs/images/05-pages.png) | ![Merge](docs/images/06-merge-split.png) | ![Convert](docs/images/07-convert.png) |

## Known limits (honest list)
* Scanned PDFs are pictures of text, so there is nothing to edit until OCR is run (`pip install ocrmypdf`, then
  `ocrmypdf in.pdf out.pdf`).
* A word split across two differently-styled runs isn't matched by Find & Replace.
* Rotated pages can't be edited inline (rotate them upright first). Password-protected PDFs are rejected for now.
* Word → PDF uses a built-in converter (headings, lists, tables, bold/italic). Install LibreOffice for best fidelity.
* Not code-signed, so Windows SmartScreen may warn on first run.

## Run it as a website (optional)
The same app runs in a browser: `python -m streamlit run app.py`. For hosting it publicly (Docker, HTTPS, password
protection) see **[DEPLOY.md](DEPLOY.md)**, which also has a ready-to-paste brief for an AI agent such as Manus.

## For developers
```powershell
python -m venv .venv; .\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest -q          # automated tests
.\.venv\Scripts\python -m streamlit run app.py
powershell -File build_exe.ps1               # -> dist\PDFez\PDFez.exe
powershell -File build_installer.ps1         # -> release\PDFez-Setup.exe (needs Inno Setup 6)
```
| Path | Purpose |
|---|---|
| `pdfez_desktop.py` | Desktop launcher: starts the local engine (127.0.0.1 only) and opens it in its own window |
| `app.py` | The screens |
| `pdfez/core/` | PDF logic: `text_edit`, `fonts`, `annotate`, `pages`, `merge_split`, `convert`, `save`, `document` |
| `pdfez/ui/` | Login gate, session + undo, inline page editor (`frontend/index.html`) |
| `installer/pdfez.iss`, `build_*.ps1`, `.github/workflows/` | Installer and build automation |
| `Dockerfile`, `docker-compose.yml`, `deploy/` | Website hosting |

Built with [PyMuPDF](https://pymupdf.readthedocs.io/), [Streamlit](https://streamlit.io/),
[pdf2docx](https://github.com/ArtifexSoftware/pdf2docx) and [mammoth](https://github.com/mwilliamson/python-mammoth).

## License
[GNU AGPL-3.0](LICENSE). PDFez uses PyMuPDF, which is AGPL-3.0, so PDFez is released under the same license.
Copyright © 2026 itsaksh.
