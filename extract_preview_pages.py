
# This file is part of [OKI-IIIT Project]
# Copyright (C) [2025] [Krupal Kasyap]
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If
import fitz  # PyMuPDF
import numpy as np
import os
import sys
import threading
import logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import customtkinter as ctk
from tkinter import filedialog, END, messagebox

# --- 1. Core PDF Processing Logic (Updated for new 3-step sequence) ---

logging.basicConfig(level=logging.INFO, format='%(message)s', handlers=[logging.FileHandler('pdf_processing.log', 'w', encoding='utf-8')])
logger = logging.getLogger(__name__)

class PDFProcessor:
    def is_page_blank(self, page, std_dev_threshold=2.5):
        """Checks if a page is blank using pixel analysis."""
        if page.get_text() or page.get_drawings() or page.get_links():
            return False
        try:
            pix = page.get_pixmap(dpi=20, alpha=False)
            if pix.width == 0 or pix.height == 0: return True
            img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            return np.std(img_array) < std_dev_threshold
        except Exception as e:
            logger.warning(f"Pixel analysis failed for page {page.number + 1}: {e}")
            return False

    def process_single_pdf(self, input_pdf_path, output_pdf_path, reduce_size=False, dpi=150):
        """
        Processes a PDF using the new 3-step logic:
        1. Remove all blank pages from the entire document.
        2. Select the first 6 and last 4 pages from the non-blank result.
        3. Save the final selection to a new file.
        """
        stats = {'original_pages': 0, 'non_blank_pages': 0, 'final_pages': 0, 'size_before': 0, 'size_after': 0}
        
        try:
            stats['size_before'] = input_pdf_path.stat().st_size
            doc = fitz.open(input_pdf_path)
            stats['original_pages'] = len(doc)

            if stats['original_pages'] == 0:
                doc.close()
                return stats

            # --- STEP 1: Remove Blanks (from the entire document) ---
            # Create a list of page numbers for all non-blank pages.
            non_blank_indices = [p.number for p in doc if not self.is_page_blank(p)]
            stats['non_blank_pages'] = len(non_blank_indices)

            if stats['non_blank_pages'] == 0:
                logger.warning(f"No non-blank pages found in {input_pdf_path.name}. Skipping.")
                doc.close()
                return stats

            # --- STEP 2: Select Pages (from the non-blank list) ---
            # Use a set to automatically handle overlap in short documents.
            final_indices_to_keep = set()
            
            # Get first 6 from the non-blank list
            final_indices_to_keep.update(non_blank_indices[:min(6, stats['non_blank_pages'])])
            
            # Get last 4 from the non-blank list
            final_indices_to_keep.update(non_blank_indices[max(0, stats['non_blank_pages'] - 4):])
            
            # The final list of page numbers to select from the original document
            final_pages_to_select = sorted(list(final_indices_to_keep))
            stats['final_pages'] = len(final_pages_to_select)

            if not final_pages_to_select:
                logger.warning(f"Selection resulted in an empty document for {input_pdf_path.name}. Skipping.")
                doc.close()
                return stats

            # --- STEP 3: Save to New Location ---
            output_pdf_path.parent.mkdir(parents=True, exist_ok=True)

            if not reduce_size:
                doc.select(final_pages_to_select)
                doc.save(output_pdf_path, garbage=4, deflate=True, clean=True)
            else:
                new_doc = fitz.open()
                for page_index in final_pages_to_select:
                    page = doc.load_page(page_index)
                    pix = page.get_pixmap(dpi=dpi)
                    new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
                    new_page.insert_image(page.rect, pixmap=pix)
                new_doc.save(output_pdf_path, garbage=4, deflate=True, clean=True)
                new_doc.close()

            doc.close()
            stats['size_after'] = output_pdf_path.stat().st_size
            return stats

        except Exception as e:
            logger.error(f"Failed to process {input_pdf_path.name}: {e}")
            return None

    def batch_process(self, input_folder, output_folder, reduce_size, max_workers=4):
        """Processes a folder of PDFs using the new selection logic."""
        input_path = Path(input_folder)
        output_path = Path(output_folder)
        output_path.mkdir(parents=True, exist_ok=True)

        pdf_files = sorted(list(input_path.glob("*.pdf")))
        if not pdf_files:
            logger.warning(f"No PDF files found in '{input_folder}'")
            return

        logger.info(f"Found {len(pdf_files)} PDFs. Starting process...")
        total_size_before, total_size_after = 0, 0
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_file = {}
            for pdf in pdf_files:
                new_filename = f"{pdf.stem}skb.pdf"
                output_pdf_path = output_path / new_filename
                future = executor.submit(self.process_single_pdf, pdf, output_pdf_path, reduce_size)
                future_to_file[future] = pdf
            
            for future in as_completed(future_to_file):
                pdf_file = future_to_file[future]
                try:
                    result = future.result()
                    if result:
                        logger.info(
                            f"✓ Processed {pdf_file.name}: "
                            f"Original ({result['original_pages']}) -> Non-Blank ({result['non_blank_pages']}) -> Final ({result['final_pages']}) pages."
                        )
                        total_size_before += result['size_before']
                        total_size_after += result['size_after']
                except Exception as e:
                    logger.error(f"✗ Exception processing {pdf_file.name}: {e}")
        
        size_reduction_mb = (total_size_before - total_size_after) / (1024 * 1024) if total_size_before > 0 else 0
        logger.info("\n" + "="*50)
        logger.info("🎉 PROCESSING COMPLETE 🎉")
        logger.info(f"Total size reduction: {size_reduction_mb:.2f} MB")
        logger.info(f"New files saved in: {output_folder}")
        logger.info("="*50)

# --- 2. GUI Application Class (No changes needed) ---

class GuiHandler(logging.Handler):
    """Redirects log messages to the GUI's textbox."""
    def __init__(self, textbox):
        super().__init__()
        self.textbox = textbox

    def emit(self, record):
        msg = self.format(record) + "\n"
        self.textbox.after(0, lambda: self.append_text(msg))

    def append_text(self, text):
        self.textbox.configure(state="normal")
        self.textbox.insert(END, text)
        self.textbox.see(END)
        self.textbox.configure(state="disabled")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("PDF Page Selector & Cleaner")
        self.geometry("800x600")
        ctk.set_appearance_mode("System")
        self.grid_columnconfigure(1, weight=1)

        # --- Widgets ---
        self.input_label = ctk.CTkLabel(self, text="Input Folder:")
        self.input_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        self.input_entry = ctk.CTkEntry(self, placeholder_text="Select folder with original PDFs")
        self.input_entry.grid(row=0, column=1, padx=10, pady=(20, 10), sticky="ew")
        self.input_browse_button = ctk.CTkButton(self, text="Browse...", width=100, command=self.browse_input)
        self.input_browse_button.grid(row=0, column=2, padx=20, pady=(20, 10))

        self.output_label = ctk.CTkLabel(self, text="Output Folder:")
        self.output_label.grid(row=1, column=0, padx=20, pady=10, sticky="w")
        self.output_entry = ctk.CTkEntry(self, placeholder_text="Select folder to save new PDFs")
        self.output_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        self.output_browse_button = ctk.CTkButton(self, text="Browse...", width=100, command=self.browse_output)
        self.output_browse_button.grid(row=1, column=2, padx=20, pady=10)
        
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=2, column=0, columnspan=3, padx=20, pady=10, sticky="w")
        self.reduce_size_checkbox = ctk.CTkCheckBox(self.options_frame, text="Reduce File Size (Rebuilds PDF at 150 DPI, smaller but lower quality)")
        self.reduce_size_checkbox.pack(pady=10, padx=10)
        
        self.process_button = ctk.CTkButton(self, text="✨ Start Processing", height=40, command=self.start_processing)
        self.process_button.grid(row=3, column=0, columnspan=3, padx=20, pady=20)
        
        self.status_textbox = ctk.CTkTextbox(self, state="disabled", font=("Courier New", 12))
        self.status_textbox.grid(row=4, column=0, columnspan=3, padx=20, pady=(10, 20), sticky="nsew")
        self.grid_rowconfigure(4, weight=1)

        gui_handler = GuiHandler(self.status_textbox)
        gui_handler.setFormatter(logging.Formatter('%(message)s'))
        logger.addHandler(gui_handler)
        logger.setLevel(logging.INFO)

    def browse_input(self):
        path = filedialog.askdirectory(title="Select Input Folder")
        if path: self.input_entry.delete(0, END); self.input_entry.insert(0, path)

    def browse_output(self):
        path = filedialog.askdirectory(title="Select Output Folder")
        if path: self.output_entry.delete(0, END); self.output_entry.insert(0, path)

    def start_processing(self):
        input_folder = self.input_entry.get()
        output_folder = self.output_entry.get()
        reduce_size = self.reduce_size_checkbox.get() == 1

        if not input_folder or not output_folder:
            messagebox.showerror("Error", "Please select both an input and an output folder.")
            return
            
        processing_thread = threading.Thread(
            target=self.run_batch_process,
            args=(input_folder, output_folder, reduce_size),
            daemon=True
        )
        processing_thread.start()

    def run_batch_process(self, input_folder, output_folder, reduce_size):
        self.process_button.configure(state="disabled", text="⚙️ Processing...")
        try:
            processor = PDFProcessor()
            processor.batch_process(input_folder, output_folder, reduce_size)
        except Exception as e:
            logger.error(f"A critical error occurred: {e}")
        finally:
            self.process_button.configure(state="normal", text="✨ Start Processing")

if __name__ == "__main__":
    if sys.platform.startswith('win'):
        import multiprocessing
        multiprocessing.freeze_support()
    
    app = App()
    app.mainloop()