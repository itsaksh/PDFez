# PDFez

### 🌐 Website: [pdfezapp-gaccnizc.manus.space](https://pdfezapp-gaccnizc.manus.space)
Use PDFez in your browser with nothing to install. Or download the Windows app below.

**A free PDF editor for Windows, like a basic Adobe Acrobat.** Click any text in a PDF and type to change it, add new
text anywhere, find & replace, rotate / reorder / merge / split pages, and convert PDF ↔ images ↔ Word.
It works offline and your files never leave your computer. No subscription, no account, no watermark.

![PDFez editing a PDF](docs/images/02-click-text.png)

> ### ⬇ Download
> **Website (no install):** [pdfezapp-gaccnizc.manus.space](https://pdfezapp-gaccnizc.manus.space)
>
> **[PDFez-Setup.exe for Windows](https://github.com/itsaksh/PDFez/releases/latest/download/PDFez-Setup.exe)**
> &nbsp;·&nbsp; [All releases](https://github.com/itsaksh/PDFez/releases)
> &nbsp;·&nbsp; [Source code (zip)](https://github.com/itsaksh/PDFez/archive/refs/heads/main.zip)
> &nbsp;·&nbsp; [Full user guide](docs/USER_GUIDE.md)

## Contents
[Install](#install-30-seconds) · [Features](#features) · [How to use](#how-to-use-it-step-by-step) ·
[Privacy](#privacy-and-security) · [Limits](#known-limits) · [Build from source](#build-it-yourself) ·
[Website mode](#run-it-as-a-website) · [FAQ](#faq) · [License](#license)

## Install (30 seconds)
1. Download **[PDFez-Setup.exe](https://github.com/itsaksh/PDFez/releases/latest/download/PDFez-Setup.exe)** (about 155 MB).
2. Double-click it. If Windows shows "Windows protected your PC" (the app is not code-signed yet), click
   **More info → Run anyway**.
3. Click **Next** through the installer. No administrator rights needed.
4. Open **PDFez** from the Start menu or the Desktop shortcut.

Needs Windows 10 or 11 (64-bit) and Microsoft Edge or Chrome (Windows already includes Edge).
Uninstall from *Settings → Apps → Installed apps → PDFez*.

## Features

| | |
|---|---|
| **Edit text in place** | Click text on the page and type. Enter saves, Esc cancels, empty text deletes. The old text is really removed from the file, not covered by a white box. |
| **Keeps the original font** | Replacement text is written with the PDF's own embedded font for every letter it contains. Otherwise the same font installed on your PC is used, then the closest standard font (and you are told). |
| **Font type picker** | Pick any installed font for the selected text or for new text. |
| **Move & resize text** | Drag the dashed box to move text, drag a corner to scale it to fit a space. Re-edit any time. |
| **Add text anywhere** | Click on the page and type. Choose font, size, colour, bold, italic. |
| **Find & Replace** | Whole document or current page, with optional match case. |
| **Pages** | Rotate, delete, duplicate, move, add blank pages, custom order. |
| **Merge & Split** | Combine PDFs. Split by ranges (`1-3, 5, 7-`) or every page, as a ZIP. |
| **Convert** | PDF → PNG/JPG, images → PDF, Word (.docx) → PDF, PDF → Word. |
| **Undo / Redo** | Every change can be reversed. |
| **Zoom & navigate** | Zoom slider, Prev / Next, jump to page. |
| **Safe save** | Optional removal of scripts, attachments and metadata when you download. Your original file is never modified. |

## How to use it (step by step)

### 1. Open a PDF
Use **Open a PDF** on the left: click it or drag a file in. Use **Zoom** to resize the page and **Prev / Next** to
change page.

![Open a PDF](docs/images/01-edit.png)

### 2. Edit text
Pick **Edit → Edit text**, click the text, type the new text, press **Enter**. Press **Esc** to cancel. Clear all
the text and press Enter to delete it. Use **Undo** on the left if you change your mind.

![Click text to edit](docs/images/02-click-text.png)

### 3. Move, resize and re-edit
Click any text (including text you already edited) and a dashed box with corner handles appears.
* **Move:** drag the text, or drag the dashed border.
* **Resize / fit into a space:** drag a corner. The text scales with the box, so you can fit it into any gap.
* **Edit again:** click it again whenever you like. Edit, move and resize as many times as you want; Undo reverses each step.

![Move and resize](docs/images/09-move-resize.png)

### 4. Add new text
Choose **Add text**, set font, size, colour, bold or italic, click where it should go on the page, type, press Enter.

![Add text](docs/images/03-add-text.png)

### 5. Change the font
Leave **Font type** on *Keep original font* to match the existing text. To use another font, click the text and pick
one from **Font type**; it is applied to that text straight away.

### 6. Find & Replace
Type the text to find and its replacement, choose the whole document or only this page, click **Replace all**.

![Find and Replace](docs/images/04-find-replace.png)

### 7. Manage pages
Tick pages, then rotate, delete, duplicate or move them. **Add blank page** inserts an empty page. **Custom order**
(for example `2,1,1`) rebuilds the file in that order.

![Pages](docs/images/05-pages.png)

### 8. Merge and split
Add several PDFs to merge them into one, or enter ranges such as `1-3, 5, 7-` to split one PDF into several files.

![Merge and Split](docs/images/06-merge-split.png)

### 9. Convert
PDF to images, images to PDF, Word to PDF, PDF to Word.

![Convert](docs/images/07-convert.png)

### 10. Save
Click the red **Download edited PDF** button on the left. The file goes to your Downloads folder.

More detail and troubleshooting: **[docs/USER_GUIDE.md](docs/USER_GUIDE.md)**.

## Privacy and security
* The desktop app runs a private engine on your own computer, reachable only from that computer (127.0.0.1). Nothing
  is uploaded and no internet connection is needed.
* Files are processed in memory; PDFez keeps no copy.
* Uploads are validated (real PDF, size and page limits).
* Optional sanitise-on-download removes scripts, attachments and metadata.
* The website version supports a password (`PDFEZ_PASSWORD`) with brute-force throttling.

## Known limits
* **Scanned PDFs** are pictures of text, so there is nothing to edit until OCR is run
  (`pip install ocrmypdf`, then `ocrmypdf in.pdf out.pdf`).
* A word split across two differently-styled runs is not matched by Find & Replace.
* **Rotated pages** can't be edited inline (rotate them upright first). **Password-protected PDFs** are rejected for now.
* Word → PDF uses a built-in converter (headings, lists, tables, bold/italic). Install LibreOffice for best fidelity.
* Limits: 50 MB and 2000 pages per file.
* Not code-signed, so Windows SmartScreen may warn on first run.

## Build it yourself
```powershell
git clone https://github.com/itsaksh/PDFez.git
cd PDFez
install_windows.bat        # installs what it needs, builds PDFez.exe, adds a Desktop shortcut
```
Needs [Python 3.12](https://www.python.org/downloads/) (tick *Add python.exe to PATH*). First build takes 5–10 minutes.
To run without building an .exe, double-click `run_pdfez.bat`. To also build the setup file, install
[Inno Setup 6](https://jrsoftware.org/isdl.php) and run `powershell -File build_installer.ps1`.

## Run it as a website
A hosted copy is live at **https://pdfezapp-gaccnizc.manus.space**. The same app runs in a browser: `python -m streamlit run app.py`. For public hosting (Docker, HTTPS, password
protection) see **[DEPLOY.md](DEPLOY.md)**, which includes a ready-to-paste brief for an AI agent such as Manus.

## FAQ
**Is it really free?** Yes. No ads, accounts or watermarks.
**Does it upload my files?** No.
**The app does not open.** Wait about 10 seconds on first start. Details go to `%LOCALAPPDATA%\PDFez\error.log`;
please attach it to an [issue](https://github.com/itsaksh/PDFez/issues).
**"No text to edit".** The PDF is a scan; run OCR first.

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
| `pdfez_desktop.py` | Desktop launcher: starts the local engine and opens it in its own window |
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
