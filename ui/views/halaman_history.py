# File: ui/views/halaman_history.py

import tkinter as tk
from tkinter import ttk, messagebox
import os
import platform
import subprocess 
import datetime

from config.styles import StyleConfig

# --- FIX IMPORT UI COMPONENTS ---
# Mengimpor modul ui (parent package)
# Karena file ini ada di ui/views/, maka 'ui' adalah parent dari parent-nya.
# Namun dalam Python module system, 'from ui' merujuk ke root package 'ui'.
from ui import ui_components 

# --- FIX IMPORT CONTROLLER ---
from ui.controllers.history_controller import HistoryController

class HalamanHistory(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = HistoryController(self, controller) 
        self.configure(style="Background.TFrame")

        self.search_placeholder = "Cari berdasarkan Nama, Jenis, atau ID Laporan..."
        self.search_has_placeholder = True # Lacak status placeholder

        self._create_widgets()
        self.controller.post_ui_creation_setup()

    def _create_widgets(self):
        """Fungsi utama untuk membuat dan menata semua widget di halaman ini."""

        # --- Container Utama dengan Padding ---
        main_container = ttk.Frame(self, style="Background.TFrame")
        main_container.pack(fill="both", expand=True, padx=30, pady=20)

        # --- 1. Header Section ---
        header_frame = ttk.Frame(main_container, style="Background.TFrame")
        header_frame.pack(fill="x", pady=(0, 20))
        
        # Gunakan frame terpisah untuk teks agar mudah di-center
        title_text_frame = ttk.Frame(header_frame, style="Background.TFrame")
        title_text_frame.pack() # Pack di tengah (default)
        
        ttk.Label(
            title_text_frame, 
            text="Riwayat Laporan Pemeliharaan", 
            font=StyleConfig.FONT_TITLE, 
            style="Background.TLabel"
        ).pack()
        
        ttk.Label(
            title_text_frame,
            text="Kelola dan akses semua laporan pemeliharaan yang telah dibuat",
            font=StyleConfig.FONT_NORMAL,
            style="Background.TLabel",
            foreground="#666666"
        ).pack(pady=(5, 0))

        # --- 2. Controls Section (Search & Filter) ---
        controls_container = ttk.Frame(main_container, style="Background.TFrame")
        controls_container.pack(fill="x", pady=(0, 20))
        
        # Search Frame (kiri)
        search_outer = ttk.Frame(controls_container, style="Card.TFrame", padding=2)
        search_outer.pack(side="left", fill="x", expand=True, padx=(0, 15))
        
        search_frame = ttk.Frame(search_outer, style="Card.TFrame", padding=(10, 8))
        search_frame.pack(fill="both", expand=True)
        
        search_icon_label = ttk.Label(
            search_frame, 
            text="🔍", 
            style="Card.TLabel",
            font=("Segoe UI Emoji", 14)
        )
        search_icon_label.pack(side="left", padx=(0, 10))
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(
            search_frame, 
            textvariable=self.search_var,
            font=StyleConfig.FONT_NORMAL
        )
        self.search_entry.pack(side="left", fill="x", expand=True)
        
        # Bind events ke fungsi placeholder di View
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in)
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out)
        self.search_entry.bind("<KeyRelease>", self.controller.on_search_typing) 
        self.search_entry.bind("<Return>", self.controller.on_search_typing)

        # Filter Frame (kanan)
        filter_outer = ttk.Frame(controls_container, style="Card.TFrame", padding=2)
        filter_outer.pack(side="right")
        
        filter_frame = ttk.Frame(filter_outer, style="Card.TFrame", padding=(10, 8))
        filter_frame.pack(fill="both")
        
        ttk.Label(
            filter_frame,
            text="🎯",
            style="Card.TLabel",
            font=("Segoe UI Emoji", 14)
        ).pack(side="left", padx=(0, 8))
        
        ttk.Label(
            filter_frame,
            text="Filter:",
            style="Card.TLabel",
            font=("Arial", 10, "bold")
        ).pack(side="left", padx=(0, 10))
        
        filter_options = [
            "Semua Laporan",
            "Laporan WRSNG",
            "Accelerograph",
            "Intensitymeter",
            "Seismograph"
        ]
        self.filter_combobox = ttk.Combobox(
            filter_frame,
            values=filter_options,
            state="readonly", 
            font=StyleConfig.FONT_NORMAL,
            width=25
        )
        self.filter_combobox.set(filter_options[0])
        self.filter_combobox.pack(side="left")
        self.filter_combobox.bind("<<ComboboxSelected>>", self.controller.on_filter_select)

        # --- 3. Table Section ---
        table_outer = ttk.Frame(main_container, style="Card.TFrame", padding=2)
        table_outer.pack(fill="both", expand=True)
        
        table_card = ttk.Frame(table_outer, style="Card.TFrame", padding=25)
        table_card.pack(fill="both", expand=True)
        
        # Table Header
        table_header = ttk.Frame(table_card, style="Card.TFrame")
        table_header.pack(fill="x", pady=(0, 10))
        
        header_left = ttk.Frame(table_header, style="Card.TFrame")
        header_left.pack(side="left")
        
        ttk.Label(
            header_left,
            text="📋",
            style="Card.TLabel",
            font=("Segoe UI Emoji", 16)
        ).pack(side="left", padx=(0, 10))
        
        ttk.Label(
            header_left,
            text="Daftar Laporan",
            font=("Arial", 13, "bold"),
            style="Card.TLabel"
        ).pack(side="left")
        
        # Table Container
        table_container = ttk.Frame(table_card, style="Card.TFrame")
        table_container.pack(fill="both", expand=True)
        
        scrollbar = ttk.Scrollbar(table_container)
        scrollbar.pack(side="right", fill="y")

        self.tree = ttk.Treeview(
            table_container,
            columns=("no", "nama_laporan", "jenis", "tanggal_pemeliharaan", "tanggal_update", "aksi_buka", "aksi_edit"),
            show="headings",
            yscrollcommand=scrollbar.set,
            height=15
        )
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.tree.yview)

        # Konfigurasi Kolom
        columns_config = {
            "no": {"text": "No", "width": 50, "anchor": "center"},
            "nama_laporan": {"text": "📄 Nama Laporan", "width": 400, "anchor": "w"},
            "jenis": {"text": "📊 Jenis Laporan", "width": 150, "anchor": "w"},
            "tanggal_pemeliharaan": {"text": "🔧 Tgl. Pemeliharaan", "width": 200, "anchor": "center"},
            "tanggal_update": {"text": "🔄 Tgl. Diperbarui", "width": 200, "anchor": "center"},
            "aksi_buka": {"text": "👁️ Buka", "width": 90, "anchor": "center"},
            "aksi_edit": {"text": "✏️ Edit", "width": 90, "anchor": "center"}
        }
        
        for col, config in columns_config.items():
            self.tree.heading(col, text=config["text"])
            self.tree.column(col, width=config["width"], anchor=config["anchor"], stretch=(col == "nama_laporan"))

        # Styling
        self.tree.tag_configure("oddrow", background="#FFFFFF")
        self.tree.tag_configure("evenrow", background="#F8F9FA")
        
        style = ttk.Style()
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"), background="#F0F0F0")
        style.configure("Treeview", rowheight=35, font=StyleConfig.FONT_NORMAL)
        
        # Bind events
        self.tree.bind("<Button-1>", self.controller.handle_tree_click)
        
        # Footer info (Tips)
        footer_frame = ttk.Frame(main_container, style="Background.TFrame")
        footer_frame.pack(fill="x", pady=(15, 0))
        
        tips_frame = ttk.Frame(footer_frame, style="Card.TFrame", padding=12)
        tips_frame.pack(fill="x")
        
        ttk.Label(
            tips_frame,
            text="💡",
            style="Card.TLabel",
            font=("Segoe UI Emoji", 12)
        ).pack(side="left", padx=(0, 10))
        
        ttk.Label(
            tips_frame,
            text="Tips: Klik pada kolom 'Buka' untuk melihat laporan, atau 'Edit' untuk mengubah data",
            font=("Arial", 9),
            style="Card.TLabel",
            foreground="#666666"
        ).pack(side="left")

    def _set_placeholder(self):
        """Set placeholder text"""
        self.search_entry.delete(0, tk.END)
        self.search_entry.insert(0, self.search_placeholder)
        self.search_entry.config(foreground="#999999")
        self.search_has_placeholder = True

    def _on_search_focus_in(self, event):
        """Hapus placeholder saat focus"""
        if self.search_has_placeholder:
            self.search_entry.delete(0, tk.END)
            self.search_entry.config(foreground="#000000")
            self.search_has_placeholder = False

    def _on_search_focus_out(self, event):
        """Tampilkan placeholder saat tidak ada input"""
        if not self.search_entry.get() or self.search_entry.get().strip() == "":
            self._set_placeholder()

    def _on_search_key_release(self, event):
        """
        Saat user mengetik, panggil controller HANYA JIKA
        itu bukan placeholder.
        """
        # Panggil controller HANYA jika placeholder tidak ada
        if not self.search_has_placeholder:
            self.controller.on_search_typing(event)
    
    def get_search_text(self):
        """Mendapatkan teks search yang sebenarnya (bukan placeholder)"""
        if self.search_has_placeholder:
            return ""
        return self.search_entry.get().strip()

    def update_info_label(self, count):
        """Update label info jumlah laporan (jika ada widget badge, opsional)"""
        pass # Placeholder untuk menghindari error jika controller memanggilnya