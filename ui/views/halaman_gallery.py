# File: ui/views/halaman_gallery.py

import tkinter as tk
from tkinter import ttk
from config.styles import StyleConfig

# --- Import Controller & Components ---
from ui.controllers.gallery_controller import GalleryController
from ui.ui_components import create_scrollable_frame 

class HalamanGallery(ttk.Frame):
    """Halaman Galeri Foto - Dokumentasi Visual Pemeliharaan"""
    
    def __init__(self, parent, app_controller):
        super().__init__(parent)
        self.app_controller = app_controller
        self.controller = GalleryController(self, app_controller)
        self.configure(style="Background.TFrame")
        
        self._create_widgets()
        
        # Load data awal
        self.controller.load_master_data()
    
    def _create_widgets(self):
        # Main Container
        main_container = ttk.Frame(self, style="Background.TFrame")
        main_container.pack(fill="both", expand=True, padx=30, pady=20)
        
        self._create_header(main_container)
        self._create_controls(main_container)
        self._create_gallery_grid(main_container)
    
    def _create_header(self, parent):
        header_frame = ttk.Frame(parent, style="Background.TFrame")
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_container = ttk.Frame(header_frame, style="Background.TFrame")
        title_container.pack(anchor="center") 
        
        headline_frame = ttk.Frame(title_container, style="Background.TFrame")
        headline_frame.pack(anchor="center")

        try:
            bg_color = StyleConfig.BG_COLOR
        except AttributeError:
            bg_color = "#f0f0f0" 

        icon_lbl = ttk.Label(
            headline_frame, text="📷", font=("Segoe UI Emoji", 28), background=bg_color
        )
        icon_lbl.pack(side="left", padx=(0, 12))
        
        try: font_title = StyleConfig.FONT_TITLE
        except AttributeError: font_title = ("Arial", 18, "bold")

        title_lbl = ttk.Label(
            headline_frame, text="Galeri Foto Pemeliharaan", font=font_title, background=bg_color
        )
        title_lbl.pack(side="left")
        
        try: font_subtitle = StyleConfig.FONT_SUBTITLE
        except AttributeError: font_subtitle = ("Arial", 10)

        desc_lbl = ttk.Label(
            title_container,
            text="Dokumentasi visual kondisi alat sebelum dan sesudah pemeliharaan",
            font=font_subtitle, foreground="#666666", background=bg_color, justify="center"
        )
        desc_lbl.pack(anchor="center", pady=(5, 0))
    
    def _create_controls(self, parent):
        """Kontrol filter dan pencarian (Kategori DIHAPUS)"""
        controls_outer = ttk.Frame(parent, style="Card.TFrame", padding=2)
        controls_outer.pack(fill="x", pady=(0, 20))
        controls_frame = ttk.Frame(controls_outer, style="Card.TFrame", padding=15)
        controls_frame.pack(fill="x")
        
        # --- Frame Kiri (Search) ---
        left_frame = ttk.Frame(controls_frame, style="Card.TFrame")
        left_frame.pack(side="left", fill="x", expand=True, padx=(0, 15))
        ttk.Label(left_frame, text="🔍", font=("Segoe UI Emoji", 14), style="Card.TLabel").pack(side="left", padx=(0, 10))
        
        self.search_var = tk.StringVar()
        try: font_normal = StyleConfig.FONT_NORMAL
        except AttributeError: font_normal = ("Arial", 10)

        self.search_entry = ttk.Entry(left_frame, textvariable=self.search_var, font=font_normal, width=40)
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.search_entry.insert(0, "Cari foto...")
        
        # Binding Events Search
        self.search_entry.bind("<KeyRelease>", self.controller.on_search)
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in)
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out)
        
        # --- Frame Kanan (Filter Jenis Saja) ---
        right_frame = ttk.Frame(controls_frame, style="Card.TFrame")
        right_frame.pack(side="right")
        
        try: font_h3 = StyleConfig.FONT_H3
        except AttributeError: font_h3 = ("Arial", 10, "bold")

        # Filter Jenis Laporan
        ttk.Label(right_frame, text="📊 Jenis:", font=font_h3, style="Card.TLabel").pack(side="left", padx=(0, 8))
        self.jenis_var = tk.StringVar()
        jenis_combo = ttk.Combobox(
            right_frame,
            textvariable=self.jenis_var,
            values=["Semua", "WRSNG", "Accelerograph", "Intensitymeter", "Seismograph"],
            state="readonly",
            width=20
        )
        jenis_combo.set("Semua")
        jenis_combo.pack(side="left")
        jenis_combo.bind("<<ComboboxSelected>>", self.controller.on_filter_change)

    def _create_gallery_grid(self, parent):
        gallery_outer = ttk.Frame(parent, style="Card.TFrame", padding=2)
        gallery_outer.pack(fill="both", expand=True)
        
        gallery_card = ttk.Frame(gallery_outer, style="Card.TFrame", padding=20)
        gallery_card.pack(fill="both", expand=True)
        
        header = ttk.Frame(gallery_card, style="Card.TFrame")
        header.pack(fill="x", pady=(0, 15))
        
        ttk.Label(header, text="🖼️ Koleksi Foto", font=("Arial", 13, "bold"), style="Card.TLabel").pack(side="left")
        self.info_label = ttk.Label(header, text="", font=("Arial", 10), style="Card.TLabel", foreground="#666666")
        self.info_label.pack(side="right")
        ttk.Separator(gallery_card, orient="horizontal").pack(fill="x", pady=(0, 15))
        
        # Create Scrollable Frame
        self.grid_frame = create_scrollable_frame(gallery_card)
        
        # Fix Warna Background Canvas
        try:
            card_color = getattr(StyleConfig, 'CARD_COLOR', '#FFFFFF')
            canvas = self.grid_frame.master 
            canvas.configure(bg=card_color)
            self.grid_frame.configure(style="Card.TFrame")
        except Exception: pass

    def _on_search_focus_in(self, event):
        if self.search_entry.get() == "Cari foto...":
            self.search_entry.delete(0, tk.END)
            self.search_entry.config(foreground="#000000")
    
    def _on_search_focus_out(self, event):
        if not self.search_entry.get().strip():
            self.search_entry.insert(0, "Cari foto...")
            self.search_entry.config(foreground="#999999")

    def update_info_label(self, count):
        self.info_label.config(text=f"Menampilkan {count} foto")