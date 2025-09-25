
# This file is part of OKI - IIIT Project
# Copy (CC0) [2025] [Krupal Kasyap]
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

import os
import threading
import queue
import traceback
import json
from datetime import datetime
from tkinter import (Tk, Button, Label, Frame, Entry, filedialog,
                   scrolledtext, ttk, messagebox, HORIZONTAL, VERTICAL,
                   StringVar, BooleanVar, IntVar)
from PIL import Image, UnidentifiedImageError, ExifTags
import tempfile

SUPPORTED_EXTENSIONS = ('.tif', '.tiff', '.jpg', '.jpeg', '.png', '.bmp', '.webp', '.gif')

class PdfConverterApp(Tk):
    def __init__(self):
        super().__init__()
        self.title("Enhanced Image to PDF Converter V7") # Version updated
        self.geometry("900x800")
        self.minsize(800, 700)
        
        # Initialize variables
        self.log_queue = queue.Queue()
        self.is_processing = False
        self.current_thread = None
        
        # StringVars for UI binding
        self.input_dir_var = StringVar()
        self.output_dir_var = StringVar()
        # NEW: StringVar for subfolder names
        self.subfolder_names_var = StringVar()
        self.author_var = StringVar()
        self.publisher_var = StringVar()
        self.library_var = StringVar()
        self.copyright_var = StringVar()
        self.quality_var = IntVar(value=85)
        self.dpi_var = IntVar(value=150)
        self.preserve_structure_var = BooleanVar(value=True)
        self.create_single_pdf_var = BooleanVar(value=False)
        
        # Load settings
        self.load_settings()
        
        self.setup_styles()
        self.create_widgets()
        self.center_window()
        self.check_log_queue()
        
        # Bind close event
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_styles(self):
        """Configure modern UI styles"""
        style = ttk.Style(self)
        style.theme_use('clam')
        
        # Configure styles
        style.configure('Title.TLabel', font=('Segoe UI', 14, 'bold'), foreground='#2c3e50')
        style.configure('Heading.TLabel', font=('Segoe UI', 12, 'bold'), foreground='#34495e')
        style.configure('Info.TLabel', font=('Segoe UI', 10), foreground='#7f8c8d')
        style.configure('Success.TLabel', font=('Segoe UI', 10, 'bold'), foreground='#27ae60')
        style.configure('Error.TLabel', font=('Segoe UI', 10, 'bold'), foreground='#e74c3c')
        
        style.configure('Action.TButton', font=('Segoe UI', 11, 'bold'), padding=(10, 8))
        style.configure('Secondary.TButton', font=('Segoe UI', 10), padding=(8, 6))
        
        # Progress bar style
        style.configure("Custom.Horizontal.TProgressbar",
                       troughcolor='#ecf0f1', background='#3498db',
                       borderwidth=0, lightcolor='#3498db', darkcolor='#3498db')
    
    def center_window(self):
        """Center the window on screen"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Create and layout all UI components"""
        # Create main container with scrollbar
        main_canvas = ttk.Frame(self)
        main_canvas.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Title
        title_label = ttk.Label(main_canvas, text="🖼️ Enhanced Image to PDF Converter", 
                               style='Title.TLabel')
        title_label.pack(pady=(0, 20))
        
        # Create notebook for organized tabs
        notebook = ttk.Notebook(main_canvas)
        notebook.pack(fill="both", expand=True)
        
        # Main conversion tab
        main_tab = ttk.Frame(notebook)
        notebook.add(main_tab, text="📁 Conversion")
        
        # Settings tab
        settings_tab = ttk.Frame(notebook)
        notebook.add(settings_tab, text="⚙️ Settings")
        
        # Metadata tab
        metadata_tab = ttk.Frame(notebook)
        notebook.add(metadata_tab, text="📝 Metadata")
        
        # Create main tab content
        self.create_main_tab(main_tab)
        
        # Create settings tab content
        self.create_settings_tab(settings_tab)
        
        # Create metadata tab content
        self.create_metadata_tab(metadata_tab)
    
    def create_main_tab(self, parent):
        """Create main conversion interface"""
        # Directory Selection
        dir_frame = ttk.LabelFrame(parent, text="📂 Directory Selection", padding=15)
        dir_frame.pack(fill="x", pady=(0, 15))
        dir_frame.columnconfigure(1, weight=1)
        
        # MODIFIED: Label text changed
        ttk.Label(dir_frame, text="Main Folder:", style='Heading.TLabel').grid(
            row=0, column=0, sticky="w", pady=(0, 5))
        
        input_frame = ttk.Frame(dir_frame)
        input_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        input_frame.columnconfigure(0, weight=1)
        
        self.input_dir_entry = ttk.Entry(input_frame, textvariable=self.input_dir_var, 
                                        font=('Segoe UI', 11))
        self.input_dir_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        ttk.Button(input_frame, text="Browse", command=self.select_input,
                  style='Secondary.TButton').grid(row=0, column=1)

        # NEW: Section for specifying subfolder names
        ttk.Label(dir_frame, text="Subfolder Names (comma-separated):", style='Heading.TLabel').grid(
            row=2, column=0, sticky="w", pady=(5, 5))
        ttk.Label(dir_frame, text="(Leave empty to process all subfolders)", 
                 style='Info.TLabel').grid(row=2, column=1, sticky="w", padx=(10, 0))
        
        subfolder_frame = ttk.Frame(dir_frame)
        subfolder_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        subfolder_frame.columnconfigure(0, weight=1)
        
        self.subfolder_entry = ttk.Entry(subfolder_frame, textvariable=self.subfolder_names_var,
                                         font=('Segoe UI', 11))
        self.subfolder_entry.grid(row=0, column=0, sticky="ew")
        
        # MODIFIED: Grid row updated for output directory
        ttk.Label(dir_frame, text="Output Directory:", style='Heading.TLabel').grid(
            row=4, column=0, sticky="w", pady=(5, 5))
        ttk.Label(dir_frame, text="(Leave empty to use input directory)", 
                 style='Info.TLabel').grid(row=4, column=1, sticky="w", padx=(10, 0))
        
        output_frame = ttk.Frame(dir_frame)
        output_frame.grid(row=5, column=0, columnspan=3, sticky="ew") # MODIFIED: Row updated
        output_frame.columnconfigure(0, weight=1)
        
        self.output_dir_entry = ttk.Entry(output_frame, textvariable=self.output_dir_var,
                                         font=('Segoe UI', 11))
        self.output_dir_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        ttk.Button(output_frame, text="Browse", command=self.select_output,
                  style='Secondary.TButton').grid(row=0, column=1)
        
        # Processing Options
        options_frame = ttk.LabelFrame(parent, text="🔧 Processing Options", padding=15)
        options_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Checkbutton(options_frame, text="Preserve folder structure in output",
                       variable=self.preserve_structure_var).pack(anchor="w", pady=2)
        
        ttk.Checkbutton(options_frame, text="Create single PDF from all images",
                       variable=self.create_single_pdf_var).pack(anchor="w", pady=2)
        
        # Progress Section
        progress_frame = ttk.LabelFrame(parent, text="📊 Progress", padding=15)
        progress_frame.pack(fill="x", pady=(0, 15))
        
        self.progress_var = StringVar(value="Ready to start conversion...")
        self.progress_label = ttk.Label(progress_frame, textvariable=self.progress_var,
                                       style='Info.TLabel')
        self.progress_label.pack(anchor="w", pady=(0, 10))
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate',
                                           style="Custom.Horizontal.TProgressbar")
        self.progress_bar.pack(fill="x", pady=(0, 10))
        
        # Control Buttons
        button_frame = ttk.Frame(progress_frame)
        button_frame.pack(fill="x")
        
        self.start_button = ttk.Button(button_frame, text="🚀 Start Conversion",
                                      command=self.start_conversion,
                                      style='Action.TButton')
        self.start_button.pack(side="left", padx=(0, 10))
        
        self.stop_button = ttk.Button(button_frame, text="⏹️ Stop",
                                     command=self.stop_conversion,
                                     style='Secondary.TButton', state="disabled")
        self.stop_button.pack(side="left", padx=(0, 10))
        
        ttk.Button(button_frame, text="📋 Clear Log",
                  command=self.clear_log,
                  style='Secondary.TButton').pack(side="left")
        
        # Log Display
        log_frame = ttk.LabelFrame(parent, text="📝 Conversion Log", padding=10)
        log_frame.pack(fill="both", expand=True)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame, height=12, font=('Consolas', 10), wrap="word",
            bg='#2c3e50', fg='#ecf0f1', insertbackground='white'
        )
        self.log_text.pack(fill="both", expand=True)
        
        # Configure log text tags for colored output
        self.log_text.tag_configure("success", foreground="#27ae60")
        self.log_text.tag_configure("error", foreground="#e74c3c")
        self.log_text.tag_configure("warning", foreground="#f39c12")
        self.log_text.tag_configure("info", foreground="#3498db")
    
    def create_settings_tab(self, parent):
        """Create settings interface"""
        settings_scroll = ttk.Frame(parent)
        settings_scroll.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Image Quality Settings
        quality_frame = ttk.LabelFrame(settings_scroll, text="🎨 Image Quality", padding=15)
        quality_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(quality_frame, text="JPEG Quality:", style='Heading.TLabel').pack(anchor="w")
        ttk.Label(quality_frame, text="Higher values = better quality, larger file size", 
                 style='Info.TLabel').pack(anchor="w", pady=(0, 5))
        
        quality_control_frame = ttk.Frame(quality_frame)
        quality_control_frame.pack(fill="x", pady=5)
        
        self.quality_scale = ttk.Scale(quality_control_frame, from_=1, to=95, 
                                      variable=self.quality_var, orient=HORIZONTAL)
        self.quality_scale.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.quality_value_label = ttk.Label(quality_control_frame, text="85")
        self.quality_value_label.pack(side="right")
        
        self.quality_scale.configure(command=self.update_quality_label)
        
        # DPI Settings
        dpi_frame = ttk.LabelFrame(settings_scroll, text="📐 Resolution Settings", padding=15)
        dpi_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(dpi_frame, text="Target DPI:", style='Heading.TLabel').pack(anchor="w")
        ttk.Label(dpi_frame, text="Images wider than A4 at this DPI will be resized", 
                 style='Info.TLabel').pack(anchor="w", pady=(0, 5))
        
        dpi_control_frame = ttk.Frame(dpi_frame)
        dpi_control_frame.pack(fill="x", pady=5)
        
        self.dpi_scale = ttk.Scale(dpi_control_frame, from_=72, to=300, 
                                  variable=self.dpi_var, orient=HORIZONTAL)
        self.dpi_scale.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.dpi_value_label = ttk.Label(dpi_control_frame, text="150")
        self.dpi_value_label.pack(side="right")
        
        self.dpi_scale.configure(command=self.update_dpi_label)
        
        # Supported Formats
        formats_frame = ttk.LabelFrame(settings_scroll, text="📄 Supported Formats", padding=15)
        formats_frame.pack(fill="x", pady=(0, 15))
        
        formats_text = "Supported image formats: " + ", ".join(SUPPORTED_EXTENSIONS)
        ttk.Label(formats_frame, text=formats_text, style='Info.TLabel', wraplength=400).pack(anchor="w")
        
        # Settings Actions
        actions_frame = ttk.Frame(settings_scroll)
        actions_frame.pack(fill="x", pady=10)
        
        ttk.Button(actions_frame, text="💾 Save Settings", 
                  command=self.save_settings,
                  style='Secondary.TButton').pack(side="left", padx=(0, 10))
        
        ttk.Button(actions_frame, text="🔄 Reset to Defaults", 
                  command=self.reset_settings,
                  style='Secondary.TButton').pack(side="left")
    
    def create_metadata_tab(self, parent):
        """Create metadata input interface"""
        metadata_scroll = ttk.Frame(parent)
        metadata_scroll.pack(fill="both", expand=True, padx=15, pady=15)
        
        ttk.Label(metadata_scroll, text="📝 PDF Metadata Information", 
                 style='Title.TLabel').pack(pady=(0, 20))
        
        ttk.Label(metadata_scroll, text="This information will be embedded in all generated PDF files", 
                 style='Info.TLabel').pack(pady=(0, 20))
        
        # Metadata input fields
        metadata_frame = ttk.Frame(metadata_scroll)
        metadata_frame.pack(fill="x")
        metadata_frame.columnconfigure(1, weight=1)
        
        fields = [
            ("Author:", self.author_var, "Person or organization who created the document"),
            ("Publisher:", self.publisher_var, "Organization that published the document"),
            ("Library:", self.library_var, "Library or collection name"),
            ("Copyright:", self.copyright_var, "Copyright information (e.g., © 2024 Your Name)")
        ]
        
        for i, (label_text, variable, help_text) in enumerate(fields):
            ttk.Label(metadata_frame, text=label_text, style='Heading.TLabel').grid(
                row=i*3, column=0, sticky="w", pady=(10, 2))
            
            ttk.Label(metadata_frame, text=help_text, style='Info.TLabel').grid(
                row=i*3+1, column=0, columnspan=2, sticky="w", pady=(0, 5))
            
            entry = ttk.Entry(metadata_frame, textvariable=variable, font=('Segoe UI', 11))
            entry.grid(row=i*3+2, column=0, columnspan=2, sticky="ew", pady=(0, 5))
        
        # Metadata preview
        preview_frame = ttk.LabelFrame(metadata_scroll, text="🔍 Metadata Preview", padding=15)
        preview_frame.pack(fill="x", pady=20)
        
        self.metadata_preview = ttk.Label(preview_frame, text="", style='Info.TLabel', 
                                         wraplength=500, justify="left")
        self.metadata_preview.pack(fill="x")
        
        # Update preview when metadata changes
        for _, var, _ in fields:
            var.trace('w', self.update_metadata_preview)
        
        self.update_metadata_preview()
    
    def update_quality_label(self, value):
        """Update quality value label"""
        self.quality_value_label.config(text=str(int(float(value))))
    
    def update_dpi_label(self, value):
        """Update DPI value label"""
        self.dpi_value_label.config(text=str(int(float(value))))
    
    def update_metadata_preview(self, *args):
        """Update metadata preview"""
        metadata = self.get_metadata()
        preview_text = ""
        for key, value in metadata.items():
            if value:
                preview_text += f"{key.title()}: {value}\n"
        
        if not preview_text:
            preview_text = "No metadata entered"
        
        self.metadata_preview.config(text=preview_text.strip())
    
    def get_metadata(self):
        """Get current metadata values"""
        return {
            'author': self.author_var.get().strip(),
            'publisher': self.publisher_var.get().strip(),
            'library': self.library_var.get().strip(),
            'copyright': self.copyright_var.get().strip()
        }
    
    def select_input(self):
        """Select input directory"""
        directory = filedialog.askdirectory(title="Select Main Folder") # MODIFIED: Title changed
        if directory:
            self.input_dir_var.set(directory)
    
    def select_output(self):
        """Select output directory"""
        directory = filedialog.askdirectory(title="Select Output Directory")
        if directory:
            self.output_dir_var.set(directory)
    
    # MODIFIED: Logic to handle subfolder input
    def start_conversion(self):
        """Start the PDF conversion process"""
        input_dir = self.input_dir_var.get().strip()
        
        if not input_dir:
            messagebox.showerror("Error", "Please select a main folder")
            return
        
        if not os.path.exists(input_dir):
            messagebox.showerror("Error", "Main folder does not exist")
            return
        
        output_dir = self.output_dir_var.get().strip()
        if output_dir and not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir, exist_ok=True)
            except:
                messagebox.showerror("Error", "Cannot create output directory")
                return
        
        # NEW: Get and parse the subfolder names
        subfolder_str = self.subfolder_names_var.get().strip()
        target_subfolders = [name.strip() for name in subfolder_str.split(',') if name.strip()]
        
        # Disable start button and enable stop button
        self.is_processing = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        
        # Clear previous logs
        self.clear_log()
        
        # Start processing in a separate thread
        self.current_thread = threading.Thread(
            target=self.run_conversion,
            args=(input_dir, output_dir, target_subfolders), # MODIFIED: Pass subfolders to thread
            daemon=True
        )
        self.current_thread.start()
    
    # MODIFIED: Accept target_subfolders argument
    def run_conversion(self, input_dir, output_dir, target_subfolders):
        """Run the conversion process in a separate thread"""
        try:
            metadata = self.get_metadata()
            quality = self.quality_var.get()
            dpi = self.dpi_var.get()
            
            self.log_queue.put(("info", f"🚀 Starting conversion process..."))
            self.log_queue.put(("info", f"📁 Input: {input_dir}"))
            self.log_queue.put(("info", f"📁 Output: {output_dir or input_dir}"))
            if target_subfolders:
                self.log_queue.put(("info", f"🎯 Targeting subfolders: {', '.join(target_subfolders)}"))
            self.log_queue.put(("info", f"🎨 Quality: {quality}, DPI: {dpi}"))
            self.log_queue.put(("info", f"📝 Metadata: {len([v for v in metadata.values() if v])} fields set"))
            self.log_queue.put(("info", "=" * 60))
            
            # Process the directory
            total_pdfs, total_skipped = process_input_directory(
                input_dir, output_dir, quality, dpi, metadata,
                self.log_queue, self.update_progress,
                target_subfolders, # MODIFIED: Pass subfolders to processing function
                create_single_pdf=self.create_single_pdf_var.get(),
                preserve_structure=self.preserve_structure_var.get()
            )
            
            self.log_queue.put(("success", f"🎉 Conversion completed successfully!"))
            self.log_queue.put(("info", f"📊 PDFs created: {total_pdfs}"))
            self.log_queue.put(("info", f"⚠️ Images skipped: {total_skipped}"))
            
        except Exception as e:
            self.log_queue.put(("error", f"❌ Error during conversion: {str(e)}"))
            self.log_queue.put(("error", traceback.format_exc()))
        finally:
            # Re-enable buttons
            self.is_processing = False
            self.after(0, self.conversion_finished)
    
    def stop_conversion(self):
        """Stop the conversion process"""
        self.is_processing = False
        self.log_queue.put(("warning", "🛑 Stopping conversion process..."))
        self.conversion_finished()
    
    def conversion_finished(self):
        """Clean up after conversion is finished"""
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.progress_var.set("Conversion finished")
        self.progress_bar.config(value=100)
    
    def update_progress(self, percentage):
        """Update progress bar and label"""
        self.after(0, lambda: self.progress_bar.config(value=percentage))
        self.after(0, lambda: self.progress_var.set(f"Processing... {percentage:.1f}%"))
    
    def clear_log(self):
        """Clear the log display"""
        self.log_text.delete(1.0, "end")
    
    def log_message(self, message, tag="info"):
        """Add message to log with appropriate formatting"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}\n"
        
        self.log_text.insert("end", formatted_message, tag)
        self.log_text.see("end")
        self.update_idletasks()
    
    def check_log_queue(self):
        """Check for new log messages and display them"""
        try:
            while not self.log_queue.empty():
                message = self.log_queue.get_nowait()
                if isinstance(message, tuple):
                    tag, text = message
                    self.log_message(text, tag)
                else:
                    # Handle old format messages
                    tag = "info"
                    if "ERROR" in message or "❌" in message:
                        tag = "error"
                    elif "✅" in message or "🎉" in message:
                        tag = "success"
                    elif "⚠️" in message or "WARNING" in message:
                        tag = "warning"
                    
                    self.log_message(message, tag)
        except queue.Empty:
            pass
        
        # Schedule next check
        self.after(100, self.check_log_queue)
    
    def save_settings(self):
        """Save current settings to file"""
        settings = {
            'quality': self.quality_var.get(),
            'dpi': self.dpi_var.get(),
            'preserve_structure': self.preserve_structure_var.get(),
            'create_single_pdf': self.create_single_pdf_var.get(),
            'author': self.author_var.get(),
            'publisher': self.publisher_var.get(),
            'library': self.library_var.get(),
            'copyright': self.copyright_var.get()
        }
        
        try:
            settings_file = os.path.join(os.path.expanduser("~"), ".pdf_converter_settings.json")
            with open(settings_file, 'w') as f:
                json.dump(settings, f, indent=2)
            messagebox.showinfo("Success", "Settings saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
    
    def load_settings(self):
        """Load settings from file"""
        try:
            settings_file = os.path.join(os.path.expanduser("~"), ".pdf_converter_settings.json")
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    settings = json.load(f)
                
                self.quality_var.set(settings.get('quality', 85))
                self.dpi_var.set(settings.get('dpi', 150))
                self.preserve_structure_var.set(settings.get('preserve_structure', True))
                self.create_single_pdf_var.set(settings.get('create_single_pdf', False))
                self.author_var.set(settings.get('author', ''))
                self.publisher_var.set(settings.get('publisher', ''))
                self.library_var.set(settings.get('library', ''))
                self.copyright_var.set(settings.get('copyright', ''))
        except Exception as e:
            pass  # Use defaults if loading fails
    
    def reset_settings(self):
        """Reset settings to defaults"""
        if messagebox.askyesno("Reset Settings", "Are you sure you want to reset all settings to defaults?"):
            self.quality_var.set(85)
            self.dpi_var.set(150)
            self.preserve_structure_var.set(True)
            self.create_single_pdf_var.set(False)
            self.author_var.set('')
            self.publisher_var.set('')
            self.library_var.set('')
            self.copyright_var.set('')
    
    def on_closing(self):
        """Handle application closing"""
        if self.is_processing:
            if messagebox.askyesno("Exit", "Conversion is in progress. Do you want to stop and exit?"):
                self.stop_conversion()
                self.destroy()
        else:
            self.destroy()

def is_grayscale(img_obj):
    """Check if image is grayscale"""
    if img_obj.mode in ('L', '1'):
        return True
    if img_obj.mode == 'RGB':
        # Sample a smaller version for performance
        thumb = img_obj.copy()
        thumb.thumbnail((100, 100))
        extrema = thumb.getextrema()
        # Check if all RGB channels have the same values
        return all(extrema[i][0] == extrema[i][1] for i in range(3))
    return False

def process_image(img_obj, dpi):
    """Process and resize image if needed"""
    if dpi and dpi > 0:
        # Calculate max width in pixels for A4 page at given DPI
        max_width_pixels = int(dpi * 8.27)  # A4 width in inches * DPI
        
        if img_obj.width > max_width_pixels:
            # Resize maintaining aspect ratio
            aspect_ratio = img_obj.height / img_obj.width
            new_height = int(max_width_pixels * aspect_ratio)
            img_obj = img_obj.resize((max_width_pixels, new_height), Image.Resampling.LANCZOS)
    
    # Convert to appropriate mode
    return img_obj.convert('L') if is_grayscale(img_obj) else img_obj.convert('RGB')

def convert_folder_to_pdf(parent_path, subfolder_name, output_dir, quality, dpi, metadata, 
                         log_queue, log_file_path, skipped_file_path):
    """Convert all images in a folder to a single PDF"""
    subfolder_path = os.path.join(parent_path, subfolder_name)
    log_queue.put(("info", f"📁 Processing: {subfolder_name}..."))
    
    try:
        # Get all supported image files
        all_files = os.listdir(subfolder_path)
        image_files = sorted([f for f in all_files if f.lower().endswith(SUPPORTED_EXTENSIONS)])
        
        if not image_files:
            log_queue.put(("warning", f"⚠️ No supported images found in '{subfolder_name}'"))
            return 0, 0
            
    except FileNotFoundError:
        log_queue.put(("error", f"❌ Folder not found: '{subfolder_path}'"))
        return 0, 0
    except Exception as e:
        log_queue.put(("error", f"❌ Error accessing folder '{subfolder_name}': {e}"))
        return 0, 0
    
    valid_images = []
    skipped_count = 0
    
    # Process each image file
    for img_file in image_files:
        img_path = os.path.join(subfolder_path, img_file)
        try:
            with Image.open(img_path) as img:
                # Handle multi-frame TIFF files
                if img.format == 'TIFF' and hasattr(img, 'n_frames') and img.n_frames > 1:
                    for i in range(img.n_frames):
                        img.seek(i)
                        valid_images.append(process_image(img.copy(), dpi))
                else:
                    valid_images.append(process_image(img.copy(), dpi))
                    
        except (UnidentifiedImageError, OSError, Exception) as e:
            # Log skipped file
            with open(skipped_file_path, "a", encoding="utf-8") as skip_log:
                skip_log.write(f"{img_path} - Error: {e}\n")
            skipped_count += 1
            log_queue.put(("warning", f"⚠️ Skipped '{img_file}': {e}"))
    
    if not valid_images:
        log_queue.put(("warning", f"⚠️ No valid images found in '{subfolder_name}'"))
        return 0, skipped_count
    
    # Create PDF
    try:
        pdf_name = f"{subfolder_name}.pdf"
        if os.path.basename(parent_path):
            pdf_name = f"{os.path.basename(parent_path)}_{subfolder_name}.pdf"
        
        output_path = output_dir or parent_path
        os.makedirs(output_path, exist_ok=True)
        pdf_path = os.path.join(output_path, pdf_name)
        
        # Prepare metadata for PDF
        keywords_str = ""
        if metadata.get('publisher'):
            keywords_str += f"Publisher: {metadata['publisher']}, "
        if metadata.get('library'):
            keywords_str += f"Library: {metadata['library']}, "
        if metadata.get('copyright'):
            keywords_str += f"Copyright: {metadata['copyright']}"
        keywords_str = keywords_str.rstrip(', ')
        
        # Save PDF with metadata
        pdf_kwargs = {
            'save_all': True,
            'append_images': valid_images[1:] if len(valid_images) > 1 else [],
            'quality': quality,
            'optimize': True,
            'subsampling': 2
        }
        
        # Add metadata if provided
        if metadata.get('author'):
            pdf_kwargs['title'] = pdf_name
            pdf_kwargs['author'] = metadata['author']
        if keywords_str:
            pdf_kwargs['keywords'] = keywords_str
        
        valid_images[0].save(pdf_path, **pdf_kwargs)
        
        log_queue.put(("success", f"✅ Created: {pdf_name} ({len(valid_images)} images)"))
        
        # Log to file
        with open(log_file_path, "a", encoding="utf-8") as log:
            log.write(f"Created PDF: {pdf_path} ({len(valid_images)} images)\n")
        
        return 1, skipped_count
        
    except Exception as e:
        log_queue.put(("error", f"❌ Error creating '{pdf_name}': {e}"))
        return 0, skipped_count

# MODIFIED: Entire function updated to handle target_subfolders
def process_input_directory(main_dir, output_dir, quality, dpi, metadata, log_queue, 
                           progress_callback, target_subfolders, create_single_pdf=False, 
                           preserve_structure=True):
    """Process all folders in the input directory"""
    total_pdfs = 0
    total_skipped_images = 0
    
    # Set up logging
    log_dir = output_dir if output_dir else main_dir
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file_path = os.path.join(log_dir, f"pdf_creation_log_{timestamp}.txt")
    skipped_file_path = os.path.join(log_dir, f"skipped_images_{timestamp}.log")
    
    try:
        with open(log_file_path, "w", encoding="utf-8") as log_file:
            log_file.write(f"PDF Creation Log - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            log_file.write("=" * 60 + "\n\n")
            log_file.write(f"Input Directory: {main_dir}\n")
            log_file.write(f"Output Directory: {output_dir or main_dir}\n")
            log_file.write(f"Quality: {quality}, DPI: {dpi}\n")
            log_file.write(f"Metadata: {metadata}\n\n")
        
        with open(skipped_file_path, "w", encoding="utf-8") as skip_file:
            skip_file.write(f"Skipped Images Log - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            skip_file.write("=" * 60 + "\n\n")
            
    except PermissionError:
        log_queue.put(("error", f"❌ Cannot create log files in '{log_dir}'. Permission denied."))
        progress_callback(100)
        return 0, 0
    
    # Discover processing tasks
    tasks = []
    log_queue.put(("info", f"🔍 Scanning directory: {main_dir}"))
    
    try:
        if create_single_pdf:
            # Single PDF mode - collect all images from specified or all subfolders
            all_images = []
            folders_to_scan = []
            if target_subfolders:
                for name in target_subfolders:
                    path = os.path.join(main_dir, name)
                    if os.path.isdir(path):
                        folders_to_scan.append(path)
                    else:
                        log_queue.put(("warning", f"⚠️ Specified subfolder not found: {name}"))
            else: # Scan everything if no subfolders are specified
                for root, _, _ in os.walk(main_dir):
                    folders_to_scan.append(root)
            
            for folder in folders_to_scan:
                for file in sorted(os.listdir(folder)):
                    if file.lower().endswith(SUPPORTED_EXTENSIONS):
                        full_path = os.path.join(folder, file)
                        if os.path.isfile(full_path):
                            all_images.append(full_path)
            
            if all_images:
                tasks.append(('single_pdf', all_images))
        else:
            # Multiple PDF mode - one PDF per folder
            subfolders_to_process = []
            if target_subfolders:
                subfolders_to_process = target_subfolders
            else: # If no subfolders specified, find all subdirectories with images
                # First, check main directory itself for images
                if any(f.lower().endswith(SUPPORTED_EXTENSIONS) for f in os.listdir(main_dir) if os.path.isfile(os.path.join(main_dir, f))):
                    tasks.append((os.path.dirname(main_dir), os.path.basename(main_dir)))
                # Then, get all subdirectories
                subfolders_to_process = [f for f in os.listdir(main_dir) if os.path.isdir(os.path.join(main_dir, f))]

            for subfolder_name in sorted(subfolders_to_process):
                subfolder_path = os.path.join(main_dir, subfolder_name)
                
                if not os.path.isdir(subfolder_path):
                    log_queue.put(("warning", f"⚠️ Subfolder '{subfolder_name}' not found, skipping."))
                    continue
                
                # Check for images in the subfolder
                try:
                    if any(f.lower().endswith(SUPPORTED_EXTENSIONS) for f in os.listdir(subfolder_path)):
                        tasks.append((main_dir, subfolder_name))
                except Exception as e:
                    log_queue.put(("error", f"Could not access subfolder '{subfolder_name}': {e}"))
                    
    except Exception as e:
        log_queue.put(("error", f"❌ Error scanning directory: {e}"))
        progress_callback(100)
        return 0, 0
    
    if not tasks:
        log_queue.put(("warning", "⚠️ No folders with supported images found based on your selection."))
        progress_callback(100)
        return 0, 0
    
    log_queue.put(("info", f"📊 Found {len(tasks)} task(s) to process"))
    
    # Process tasks
    for i, task in enumerate(tasks):
        if create_single_pdf:
            # Handle single PDF creation
            _, image_paths = task
            created, skipped = create_single_pdf_from_images(
                image_paths, main_dir, output_dir, quality, dpi, metadata,
                log_queue, log_file_path, skipped_file_path
            )
        else:
            # Handle individual folder processing
            parent_path, subfolder_name = task
            created, skipped = convert_folder_to_pdf(
                parent_path, subfolder_name, output_dir, quality, dpi, metadata,
                log_queue, log_file_path, skipped_file_path
            )
        
        total_pdfs += created
        total_skipped_images += skipped
        
        # Update progress
        progress = ((i + 1) * 100) / len(tasks)
        progress_callback(progress)
    
    # Final summary
    log_queue.put(("info", "=" * 60))
    log_queue.put(("success", f"🎉 Processing completed!"))
    log_queue.put(("info", f"📄 Total PDFs created: {total_pdfs}"))
    log_queue.put(("info", f"⚠️ Total images skipped: {total_skipped_images}"))
    log_queue.put(("info", f"📝 Detailed logs saved to: {log_dir}"))
    
    return total_pdfs, total_skipped_images

def create_single_pdf_from_images(image_paths, base_dir, output_dir, quality, dpi, metadata,
                                 log_queue, log_file_path, skipped_file_path):
    """Create a single PDF from all provided image paths"""
    log_queue.put(("info", f"📄 Creating single PDF from {len(image_paths)} images..."))
    
    valid_images = []
    skipped_count = 0
    
    # Process each image
    for img_path in image_paths: # No longer need to sort here, as it's sorted during discovery
        try:
            with Image.open(img_path) as img:
                # Handle multi-frame images
                if img.format == 'TIFF' and hasattr(img, 'n_frames') and img.n_frames > 1:
                    for i in range(img.n_frames):
                        img.seek(i)
                        valid_images.append(process_image(img.copy(), dpi))
                else:
                    valid_images.append(process_image(img.copy(), dpi))
                    
        except Exception as e:
            with open(skipped_file_path, "a", encoding="utf-8") as skip_log:
                skip_log.write(f"{img_path} - Error: {e}\n")
            skipped_count += 1
            log_queue.put(("warning", f"⚠️ Skipped '{os.path.basename(img_path)}': {e}"))
    
    if not valid_images:
        log_queue.put(("warning", "⚠️ No valid images found for single PDF"))
        return 0, skipped_count
    
    try:
        # Create output PDF name
        base_name = os.path.basename(base_dir)
        pdf_name = f"{base_name}_combined.pdf"
        output_path = output_dir or base_dir
        os.makedirs(output_path, exist_ok=True)
        pdf_path = os.path.join(output_path, pdf_name)
        
        # Prepare metadata
        keywords_str = ""
        if metadata.get('publisher'):
            keywords_str += f"Publisher: {metadata['publisher']}, "
        if metadata.get('library'):
            keywords_str += f"Library: {metadata['library']}, "
        if metadata.get('copyright'):
            keywords_str += f"Copyright: {metadata['copyright']}"
        keywords_str = keywords_str.rstrip(', ')
        
        # Save PDF
        pdf_kwargs = {
            'save_all': True,
            'append_images': valid_images[1:] if len(valid_images) > 1 else [],
            'quality': quality,
            'optimize': True,
            'subsampling': 2
        }
        
        if metadata.get('author'):
            pdf_kwargs['title'] = pdf_name
            pdf_kwargs['author'] = metadata['author']
        if keywords_str:
            pdf_kwargs['keywords'] = keywords_str
            
        valid_images[0].save(pdf_path, **pdf_kwargs)
        
        log_queue.put(("success", f"✅ Created single PDF: {pdf_name} ({len(valid_images)} images)"))
        
        with open(log_file_path, "a", encoding="utf-8") as log:
            log.write(f"Created single PDF: {pdf_path} ({len(valid_images)} images)\n")
        
        return 1, skipped_count
        
    except Exception as e:
        log_queue.put(("error", f"❌ Error creating single PDF: {e}"))
        return 0, skipped_count

def main():
    """Main application entry point"""
    try:
        # Create and run the application
        app = PdfConverterApp()
        app.mainloop()
    except Exception as e:
        print(f"Critical error starting application: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    main()