Created as part of open knowledge initiatives by IIIT to support PDF optimization for cataloging workflows, especially in library and archival contexts.

**Image to PDF converter with significant improvements:**
Modern UI with Tabbed Interface

Main Tab: Directory selection, processing options, progress tracking, and live log
Settings Tab: Quality/DPI controls with real-time value display
Metadata Tab: Complete metadata input with live preview

2. Complete Metadata Support

Author, Publisher, Library, Copyright fields
Real-time metadata preview
Embedded in PDF properties for professional documents

3. Enhanced Large Operation Handling

Threaded Processing: Non-blocking UI during conversion
Real-time Progress: Live progress bar and percentage display
Detailed Logging: Timestamped logs with color coding (success/error/warning)
Stop Function: Ability to cancel long-running operations
Memory Management: Efficient image processing for large batches

4. Advanced Processing Options

Single PDF Mode: Combine all images into one document
Preserve Structure: Maintain folder organization in output
Smart Resizing: A4-optimized with DPI control
Multi-format Support: Added WebP and GIF support
Multi-frame TIFF: Proper handling of multi-page TIFFs

5. Professional Features

Settings Persistence: Save/load user preferences
Comprehensive Logging: Detailed processing logs and error reports
Error Recovery: Graceful handling of corrupted images
File Validation: Pre-processing image verification
Timestamped Outputs: Organized log files with timestamps

6. User Experience Improvements

Visual Feedback: Color-coded console with emojis
Help Text: Contextual information throughout the interface
Progress Tracking: Real-time status updates
Responsive Design: Resizable interface with proper layout management
Error Prevention: Input validation and user guidance

7. Technical Enhancements

Performance Optimization: Efficient memory usage for large image sets
Cross-platform Compatibility: Works on Windows, Mac, and Linux
Modern Python Standards: Type hints, proper exception handling
Scalable Architecture: Modular design for easy maintenance

📁 Usage Scenarios

Document Digitization: Perfect for scanning physical documents with proper metadata
Archive Processing: Batch convert entire photo collections
Library Management: Add publisher/library information for institutional use
Copyright Documentation: Embed copyright information in generated PDFs

The enhanced version handles large operations smoothly with proper progress feedback and maintains professional metadata standards for document management systems.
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
