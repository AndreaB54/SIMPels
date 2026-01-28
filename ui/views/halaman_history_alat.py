# File: ui/views/halaman_history_alat.py

import tkinter as tk
from tkinter import ttk
from config.styles import StyleConfig

# --- FIX IMPORT ---
# Mengimpor controller dari folder 'ui/controllers'
from ui.controllers.suku_cadang_controller import SukuCadangController

class HalamanHistoryAlat(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = SukuCadangController(self, controller) 
        self.configure(style="Background.TFrame")

        self.search_placeholder = "Cari Alat, SN, atau Kode Site..."
        self.search_has_placeholder = True

        self._create_widgets()
        
        self.controller.load_data()

    def _on_show(self, event):
        """Dipanggil otomatis saat halaman ini ditampilkan."""
        # Memuat data terbaru dari database setiap kali halaman dibuka
        self.controller.load_data()

    def _create_widgets(self):
        main_container = ttk.Frame(self, style="Background.TFrame")
        main_container.pack(fill="both", expand=True, padx=30, pady=20)

        # --- 1. Header Section ---
        header_frame = ttk.Frame(main_container, style="Background.TFrame")
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_frame = ttk.Frame(header_frame, style="Background.TFrame")
        title_frame.pack()
        
        ttk.Label(title_frame, text="Riwayat Penggantian Suku Cadang", 
                  font=StyleConfig.FONT_TITLE, style="Background.TLabel").pack()
        ttk.Label(title_frame, text="Monitoring distribusi dan penggantian alat di seluruh site",
                  font=StyleConfig.FONT_NORMAL, style="Background.TLabel", foreground="#666666").pack(pady=(5, 0))

        # --- 2. Controls Section (Search & Filter) ---
        controls_container = ttk.Frame(main_container, style="Background.TFrame")
        controls_container.pack(fill="x", pady=(0, 15))
        
        # A. Search Bar (Kiri)
        search_outer = ttk.Frame(controls_container, style="Card.TFrame", padding=2)
        search_outer.pack(side="left", fill="x", expand=True, padx=(0, 15)) 
        
        search_frame = ttk.Frame(search_outer, style="Card.TFrame", padding=(10, 8))
        search_frame.pack(fill="both", expand=True)
        
        ttk.Label(search_frame, text="🔍", style="Card.TLabel", font=("Segoe UI Emoji", 12)).pack(side="left", padx=(0, 10))
        
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, font=StyleConfig.FONT_NORMAL)
        self.search_entry.pack(side="left", fill="x", expand=True)
        
        # Bind events
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in)
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out)
        self.search_entry.bind("<KeyRelease>", self.controller.on_filter_or_search_change) # Panggil controller saat mengetik
        self._set_placeholder()

        # B. Filter Combobox (Kanan)
        filter_outer = ttk.Frame(controls_container, style="Card.TFrame", padding=2)
        filter_outer.pack(side="right")
        
        filter_frame = ttk.Frame(filter_outer, style="Card.TFrame", padding=(10, 8))
        filter_frame.pack(fill="both")
        
        ttk.Label(filter_frame, text="Filter:", style="Card.TLabel", font=("Arial", 10, "bold")).pack(side="left", padx=(0, 10))
        
        self.filter_var = tk.StringVar()
        self.combo_filter = ttk.Combobox(
            filter_frame, 
            textvariable=self.filter_var,
            state="readonly",
            font=StyleConfig.FONT_NORMAL,
            width=20
        )
        # Opsi filter (pastikan match dengan database)
        self.combo_filter['values'] = ("Semua Jenis", "Seismograph", "Accelerograph", "Intensitymeter", "Laporan WRSNG")
        self.combo_filter.set("Semua Jenis")
        self.combo_filter.pack(side="left")
        
        # Panggil controller saat filter berubah
        self.combo_filter.bind("<<ComboboxSelected>>", self.controller.on_filter_or_search_change)

        # --- 3. Tabel Riwayat ---
        table_outer = ttk.Frame(main_container, style="Card.TFrame", padding=2)
        table_outer.pack(fill="both", expand=True)
        
        table_card = ttk.Frame(table_outer, style="Card.TFrame", padding=20)
        table_card.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(table_card)
        scrollbar.pack(side="right", fill="y")

        # Definisi Kolom (tambah kolom aksi_buka untuk buka PDF)
        cols = ("no", "tanggal", "kode_site", "nama_alat", "merk", "jumlah", "sn_baru", "aksi_buka")

        self.tree = ttk.Treeview(
            table_card,
            columns=cols,
            show="headings",
            yscrollcommand=scrollbar.set,
            height=15
        )
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.tree.yview)

        # Config Header
        self.tree.heading("no", text="No"); self.tree.column("no", width=40, anchor="center")
        self.tree.heading("tanggal", text="Tanggal"); self.tree.column("tanggal", width=100, anchor="center")
        self.tree.heading("kode_site", text="Lokasi / Site"); self.tree.column("kode_site", width=150, anchor="w")
        self.tree.heading("nama_alat", text="Nama Alat"); self.tree.column("nama_alat", width=180, anchor="w")
        self.tree.heading("merk", text="Merk/Type"); self.tree.column("merk", width=120, anchor="w")
        self.tree.heading("jumlah", text="Jml"); self.tree.column("jumlah", width=50, anchor="center")
        self.tree.heading("sn_baru", text="S/N Baru"); self.tree.column("sn_baru", width=120, anchor="center")
        self.tree.heading("aksi_buka", text="👁️ Buka PDF"); self.tree.column("aksi_buka", width=100, anchor="center")

        # Bind click event untuk membuka PDF
        self.tree.bind("<Button-1>", self.controller.handle_tree_click)

        self.tree.tag_configure("oddrow", background="#FFFFFF")
        self.tree.tag_configure("evenrow", background="#F8F9FA")

    # --- Helper Placeholder & Getters ---
    def _set_placeholder(self):
        self.search_entry.delete(0, tk.END)
        self.search_entry.insert(0, self.search_placeholder)
        self.search_entry.config(foreground="#999999")
        self.search_has_placeholder = True

    def _on_search_focus_in(self, event):
        if self.search_has_placeholder:
            self.search_entry.delete(0, tk.END)
            self.search_entry.config(foreground="#000000")
            self.search_has_placeholder = False

    def _on_search_focus_out(self, event):
        if not self.search_entry.get().strip():
            self._set_placeholder()
            
    def get_search_text(self):
        """Mengembalikan teks pencarian bersih (mengabaikan placeholder)."""
        if self.search_has_placeholder:
            return ""
        return self.search_entry.get().strip().lower()
    
    def get_filter_type(self):
        """Mengembalikan nilai filter yang dipilih."""
        return self.combo_filter.get()