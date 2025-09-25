Created as part of open knowledge initiatives by IIIT to support PDF optimization for cataloging workflows, especially in library and archival contexts.
# PDF Optimizer In-Place

This Python tool removes blank pages from PDF files and optionally reduces their file size by rebuilding them at lower resolution. It supports batch processing of entire folders and includes a GUI for ease of use.

---

## ✨ Features

- Detects and removes blank pages using text, drawing, link, and pixel analysis
- Optionally reduces file size by rebuilding pages at 150 DPI
- In-place overwriting of original files (with safety warnings)
- Batch processing with multithreading
- GUI built with `customtkinter`
- Logging to both file and GUI interface

---

## 🖥️ Requirements

- Python 3.8+
- `PyMuPDF` (`fitz`)
- `numpy`
- `customtkinter`

Install dependencies:

```bash
pip install pymupdf numpy customtkinter
# PDFtools
To remove_blank_spaces and extract_preview_pages
