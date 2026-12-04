# PDFez User Guide

Everything you need to install and use PDFez, step by step. No technical knowledge required.

## Contents
1. [What is PDFez?](#1-what-is-pdfez)
2. [Download and install](#2-download-and-install)
3. [Open a PDF](#3-open-a-pdf)
4. [Edit text](#4-edit-text)
5. [Add new text](#5-add-new-text)
6. [Change the font](#6-change-the-font)
7. [Find & Replace](#7-find--replace)
8. [Pages](#8-pages-rotate-delete-duplicate-move-add)
9. [Merge & Split](#9-merge--split)
10. [Convert](#10-convert)
11. [Save your work](#11-save-your-work)
12. [Troubleshooting & FAQ](#12-troubleshooting--faq)
13. [Other ways to get PDFez](#13-other-ways-to-get-pdfez)

---

## 1. What is PDFez?
A free Windows app to edit PDF files, like a basic Adobe Acrobat. It runs on your own computer, works offline, and
never uploads your files anywhere. No account, no subscription, no watermark.

| You can | How |
|---|---|
| Change existing text | Click it on the page and type |
| Add new text anywhere | Add text mode, click, type |
| Keep the original font | Automatic |
| Pick another font, size, colour | Font type / size / colour pickers |
| Find & replace across the whole file | Find & Replace tab |
| Rotate, delete, duplicate, reorder, add pages | Pages tab |
| Merge several PDFs, split one into many | Merge & Split tab |
| PDF ⇄ images, PDF ⇄ Word | Convert tab |

## 2. Download and install

**Step 1.** Download the installer:
**[PDFez-Setup.exe](https://github.com/itsaksh/PDFez/releases/latest/download/PDFez-Setup.exe)** (about 155 MB).
All versions are listed on the [Releases page](https://github.com/itsaksh/PDFez/releases).

**Step 2.** Double-click the downloaded `PDFez-Setup.exe`.

**Step 3.** Windows may show a blue "Windows protected your PC" box, because the app is not code-signed.
Click **More info**, then **Run anyway**. This is normal for new free apps.

**Step 4.** Click **Next** through the installer. It does not need administrator rights. Tick *Create a desktop
shortcut* if you want one.

**Step 5.** Open **PDFez** from the Start menu or the desktop icon. A PDFez window opens after a few seconds.

**To uninstall:** Windows *Settings → Apps → Installed apps → PDFez → Uninstall*.

Requirements: Windows 10 or 11 (64-bit), and Microsoft Edge or Google Chrome (Windows already includes Edge).

## 3. Open a PDF
Use the **Open a PDF** box on the left: click it and choose a file, or drag a PDF onto it.
Use **Zoom** on the left to enlarge or shrink the page, and **Prev / Next** or the page number box to move
between pages.

![Edit screen](images/01-edit.png)

## 4. Edit text
1. Make sure the **Edit** tab and **Edit text** are selected.
2. **Click the text** you want to change. A red outline appears around it.
3. Type the new text.
4. Press **Enter** to save, **Esc** to cancel. Clear all the text and press Enter to **delete** it.

The old text is truly removed from the file, not hidden behind a white box.

![Click text to edit](images/02-click-text.png)

Tip: **Undo / Redo** on the left reverse any change.

### Move, resize and fit text
After you click text, a dashed box with corner handles appears.
* **Move:** drag the text itself, or drag the dashed border.
* **Resize / fit into a space:** drag a corner handle. The text grows or shrinks with the box, so you can fit it into any gap.
* **Edit again:** click it any time. You can edit, move and resize the same text as often as you like; **Undo** steps back.

![Move and resize](images/09-move-resize.png)

## 5. Add new text
1. Choose **Add text** above the page.
2. Pick the font, size, colour, bold and italic in the toolbar.
3. Click where you want the text on the page and type. Press **Enter** to place it.

![Add text](images/03-add-text.png)

## 6. Change the font
* **Keep original font** (default): the replacement text uses the same font as the text you clicked. If that font
  does not contain a letter you typed, PDFez uses the same font installed on your PC, then the closest standard
  font, and tells you.
* To use a different font: click the text, then choose a font from **Font type**. It applies to the selected text
  immediately.

## 7. Find & Replace
Open the **Find & Replace** tab, type what to find and what to replace it with, choose *whole document* or
*current page*, and click **Replace all**. Tick *Match case* if you need it.

![Find and Replace](images/04-find-replace.png)

## 8. Pages (rotate, delete, duplicate, move, add)
Open the **Pages** tab. Tick one or more pages, then use **Rotate left / right, Delete, Duplicate, Move earlier /
later**. **Add blank page** inserts an empty page of the size you pick. **Custom order** takes a list such as
`2,1,1` to rebuild the file in that order.

![Pages](images/05-pages.png)

## 9. Merge & Split
* **Merge:** add several PDFs, arrange them, click Merge.
* **Split:** type ranges such as `1-3, 5, 7-` or choose "every page". You get a ZIP of the pieces.

![Merge and Split](images/06-merge-split.png)

## 10. Convert
* **PDF → images:** PNG or JPG, one picture per page (ZIP).
* **Images → PDF:** choose several pictures, get one PDF.
* **Word (.docx) → PDF** and **PDF → Word (.docx)**.

![Convert](images/07-convert.png)

## 11. Save your work
Click the red **Download edited PDF** button on the left. Your browser-style window saves it to your Downloads
folder. "Remove scripts, attachments & metadata" is ticked by default for privacy; untick it to keep everything.
Your original file is never changed.

## 12. Troubleshooting & FAQ

**The app does not open.** Wait 10 seconds on first start. Then check the log at
`%LOCALAPPDATA%\PDFez\error.log` (paste that into Explorer's address bar) and open an
[issue](https://github.com/itsaksh/PDFez/issues) with its contents.

**Windows SmartScreen blocks the installer.** Click *More info → Run anyway*. The source code is public, and you can
build the installer yourself (section 13).

**"There is no text to edit".** The PDF is a scan (a picture of a page). Run OCR first, e.g. `pip install ocrmypdf`
then `ocrmypdf in.pdf out.pdf`.

**Some letters look different after editing.** The PDF's font did not contain that letter. PDFez falls back to the
installed font, then a standard one, and shows a message.

**Can I edit a password-protected PDF?** Not yet. Remove the password in another tool first.

**Rotated pages can't be edited.** Rotate them upright in the Pages tab first.

**Is my file uploaded anywhere?** No. The desktop app runs a private engine on your computer
(address 127.0.0.1 only) and never contacts the internet to process files.

**Limits:** 50 MB and 2000 pages per file.

## 13. Other ways to get PDFez

**Build the installer yourself from source** (needs [Python 3.12](https://www.python.org/downloads/), tick
*Add python.exe to PATH*; and optionally [Inno Setup 6](https://jrsoftware.org/isdl.php) for the setup file):
```powershell
git clone https://github.com/itsaksh/PDFez.git
cd PDFez
install_windows.bat
```
This creates `PDFez.exe` and a desktop shortcut. To build `PDFez-Setup.exe` too, run
`powershell -File build_installer.ps1`.

**Just run it without installing:** after cloning, double-click `run_pdfez.bat`.

**Download the source as a zip:** https://github.com/itsaksh/PDFez/archive/refs/heads/main.zip

**Run it as a website:** see [DEPLOY.md](../DEPLOY.md) (Docker, free hosts, and a ready-to-paste brief for an AI
agent such as Manus).
