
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

# --- 1. Core PDF Processing Logic (Updated for In-Place Overwriting) ---

# Configure a logger. A GUI handler will be added in the App class.
# THIS IS THE LINE THAT HAS BEEN FIXED
logging.basicConfig(level=logging.INFO, format='%(message)s', handlers=[logging.FileHandler('pdf_processing.log', 'w', encoding='utf-8')])
logger = logging.getLogger(__name__)

class PDFBlankPageRemover:
    def is_page_blank(self, page, std_dev_threshold=2.5):
        """
        Checks if a page is blank using a combination of metadata and pixel analysis.
        A low standard deviation in pixel values indicates a blank or near-blank page.
        """
        # Fast check for any text, drawings, or links
        if page.get_text() or page.get_drawings() or page.get_links():
            return False

        # Slower, more reliable pixel analysis
        try:
            pix = page.get_pixmap(dpi=20, alpha=False)
            if pix.width == 0 or pix.height == 0:
                return True
            
            # Convert pixel data to a NumPy array for efficient statistical analysis
            img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            
            # Calculate the standard deviation of the pixel values
            std_dev = np.std(img_array)
            
            # If standard deviation is very low, the page has uniform color (it's blank)
            return std_dev < std_dev_threshold
        except Exception as e:
            logger.warning(f"Pixel analysis failed for page {page.number + 1}: {e}")
            return False # Be safe, assume not blank on error

    def process_single_pdf(self, pdf_path, reduce_size=False, dpi=150):
        """
        Processes a single PDF to remove blank pages and optionally reduce its size.
        The original file is overwritten upon successful processing.
        """
        stats = {'original_pages': 0, 'final_pages': 0, 'blank_pages_removed': 0, 'size_before': 0, 'size_after': 0}
        
        # Define a temporary file path for safe writing
        temp_output_path = pdf_path.with_suffix(pdf_path.suffix + ".tmp")

        try:
            stats['size_before'] = pdf_path.stat().st_size
            doc = fitz.open(pdf_path)
            stats['original_pages'] = len(doc)
            
            if stats['original_pages'] == 0:
                doc.close()
                return stats

            pages_to_keep_indices = [p.number for p in doc if not self.is_page_blank(p)]
            stats['blank_pages_removed'] = stats['original_pages'] - len(pages_to_keep_indices)
            stats['final_pages'] = len(pages_to_keep_indices)

            # If no changes are needed and size reduction is not requested, skip saving.
            if stats['blank_pages_removed'] == 0 and not reduce_size:
                logger.info(f"No changes needed for {pdf_path.name}. Skipping file write.")
                stats['size_after'] = stats['size_before']
                doc.close()
                return stats
            
            if not reduce_size:
                # Just remove pages and save with optimization
                doc.select(pages_to_keep_indices)
                doc.save(temp_output_path, garbage=4, deflate=True, clean=True)
            else:
                # Rebuild the PDF from lower-res images for maximum size reduction
                new_doc = fitz.open()
                for page_index in pages_to_keep_indices:
                    page = doc.load_page(page_index)
                    pix = page.get_pixmap(dpi=dpi)
                    new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
                    new_page.insert_image(page.rect, pixmap=pix)
                new_doc.save(temp_output_path, garbage=4, deflate=True, clean=True)
                new_doc.close()

            doc.close()
            stats['size_after'] = temp_output_path.stat().st_size

            # Safely replace the original file with the processed temporary file
            pdf_path.unlink()  # Delete original
            temp_output_path.rename(pdf_path)  # Rename temp file to original name

            return stats
        except Exception as e:
            logger.error(f"Failed to process {pdf_path.name}: {e}")
            # Clean up the temporary file if it exists
            if temp_output_path.exists():
                temp_output_path.unlink()
            return None

    def batch_process(self, input_folder, reduce_size, max_workers=4):
        """Processes a whole folder of PDFs in parallel, overwriting original files."""
        input_path = Path(input_folder)
        
        pdf_files = sorted(list(input_path.glob("*.pdf")))
        if not pdf_files:
            logger.warning(f"No PDF files found in '{input_folder}'")
            return

        logger.info(f"Found {len(pdf_files)} PDFs. Starting in-place processing...")
        total_blank_removed, total_size_before, total_size_after = 0, 0, 0
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_file = {
                executor.submit(self.process_single_pdf, pdf, reduce_size): pdf 
                for pdf in pdf_files
            }
            
            for future in as_completed(future_to_file):
                pdf_file = future_to_file[future]
                try:
                    result = future.result()
                    if result:
                        logger.info(
                            f"✓ Processed {pdf_file.name}: "
                            f"Removed {result['blank_pages_removed']} of {result['original_pages']} pages."
                        )
                        total_blank_removed += result['blank_pages_removed']
                        total_size_before += result['size_before']
                        total_size_after += result['size_after']
                except Exception as e:
                    logger.error(f"✗ Exception processing {pdf_file.name}: {e}")
        
        size_reduction_mb = (total_size_before - total_size_after) / (1024 * 1024)
        logger.info("\n" + "="*50)
        logger.info("🎉 PROCESSING COMPLETE 🎉")
        logger.info(f"Total blank pages removed: {total_blank_removed}")
        logger.info(f"Total size reduction: {size_reduction_mb:.2f} MB")
        logger.info(f"Files have been updated in: {input_folder}")
        logger.info("="*50)


# --- 2. GUI Application Class (Simplified for In-Place Operations) ---

class GuiHandler(logging.Handler):
    """Redirects log messages to the GUI's textbox in a thread-safe way."""
    def __init__(self, textbox):
        super().__init__()
        self.textbox = textbox

    def emit(self, record):
        msg = self.format(record) + "\n"
        # Use lambda to capture current msg value
        self.textbox.after(0, lambda: self.append_text(msg))

    def append_text(self, text):
        self.textbox.configure(state="normal")
        self.textbox.insert(END, text)
        self.textbox.see(END)
        self.textbox.configure(state="disabled")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("PDF In-Place Optimizer")
        self.geometry("750x550")
        ctk.set_appearance_mode("System")
        self.grid_columnconfigure(1, weight=1)

        # --- Widgets ---
        self.input_label = ctk.CTkLabel(self, text="PDF Folder:")
        self.input_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        self.input_entry = ctk.CTkEntry(self, placeholder_text="Select the folder containing your PDFs")
        self.input_entry.grid(row=0, column=1, padx=10, pady=(20, 10), sticky="ew")
        self.input_browse_button = ctk.CTkButton(self, text="Browse...", width=100, command=self.browse_input)
        self.input_browse_button.grid(row=0, column=2, padx=20, pady=(20, 10))

        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=1, column=0, columnspan=3, padx=20, pady=10, sticky="nsew")
        self.reduce_size_checkbox = ctk.CTkCheckBox(self.options_frame, text="Reduce File Size (Rebuilds PDF at 150 DPI, smaller but lower quality)")
        self.reduce_size_checkbox.pack(pady=10, padx=10, anchor="w")
        
        self.process_button = ctk.CTkButton(self, text="✨ Start Processing & Overwrite Files", height=40, command=self.start_processing)
        self.process_button.grid(row=2, column=0, columnspan=3, padx=20, pady=20)
        
        self.status_textbox = ctk.CTkTextbox(self, state="disabled", font=("Courier New", 12))
        self.status_textbox.grid(row=3, column=0, columnspan=3, padx=20, pady=(10, 20), sticky="nsew")
        self.grid_rowconfigure(3, weight=1)

        # --- Configure Logging to GUI ---
        gui_handler = GuiHandler(self.status_textbox)
        gui_handler.setFormatter(logging.Formatter('%(message)s'))
        logger.addHandler(gui_handler)
        logger.setLevel(logging.INFO)

    def browse_input(self):
        path = filedialog.askdirectory(title="Select Folder with PDFs")
        if path:
            self.input_entry.delete(0, END)
            self.input_entry.insert(0, path)

    def start_processing(self):
        input_folder = self.input_entry.get()
        reduce_size = self.reduce_size_checkbox.get() == 1

        if not input_folder:
            messagebox.showerror("Error", "Please select a folder containing your PDFs.")
            return

        # Warning dialog
        if not messagebox.askyesno(
            "Confirm Overwrite",
            "This will permanently modify and overwrite the original PDF files in the selected folder.\n\n"
            "It is highly recommended to have a backup of your files before proceeding.\n\n"
            "Do you want to continue?",
            icon='warning'
        ):
            return # User clicked 'No'

        processing_thread = threading.Thread(
            target=self.run_batch_process,
            args=(input_folder, reduce_size),
            daemon=True
        )
        processing_thread.start()

    def run_batch_process(self, input_folder, reduce_size):
        self.process_button.configure(state="disabled", text="⚙️ Processing...")
        self.input_browse_button.configure(state="disabled")
        try:
            remover = PDFBlankPageRemover()
            remover.batch_process(input_folder, reduce_size)
        except Exception as e:
            logger.error(f"A critical error occurred: {e}")
        finally:
            self.process_button.configure(state="normal", text="✨ Start Processing & Overwrite Files")
            self.input_browse_button.configure(state="normal")


if __name__ == "__main__":
    # Ensures the script runs correctly if bundled into an .exe
    if sys.platform.startswith('win'):
        import multiprocessing
        multiprocessing.freeze_support()
    
    app = App()
    app.mainloop()