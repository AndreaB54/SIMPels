# File: ui/dialogs/tambah_penggantian.py

import tkinter as tk
from tkinter import ttk, messagebox
from config.styles import StyleConfig
from ui.widgets.autocomplete_entry import AutocompleteEntry

class TambahPenggantianDialog(tk.Toplevel):
    """Dialog modal untuk menambah data penggantian alat/suku cadang."""

    def __init__(self, parent, master_list=None):
        super().__init__(parent)
        self.transient(parent)
        self.grab_set()
        
        self.title("Tambah Penggantian Alat")
        # Sesuaikan ukuran agar muat field baru
        self.geometry("500x400")
        self.resizable(False, False)
        
        self.penggantian_baru = None
        self.master_list = master_list or []
        
        self.entries = {}
        
        self._setup_ui()
        self._center_window()
        self.wait_window()

    def _setup_ui(self):
        main_frame = ttk.Frame(self, padding=20, style="Card.TFrame")
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(1, weight=1)

        # Definisi Field (Label, Key, WidgetType)
        # WidgetType: 'auto' (Autocomplete), 'entry' (Biasa), 'number' (Angka)
        fields = [
            ("Nama Alat", "nama_alat", "auto"),
            ("Merk/Type", "merk_type", "entry"),  # <-- FIELD BARU V5.0
            ("Jumlah", "jumlah", "number"),
            ("S/N Baru", "sn_baru", "entry"),
            ("S/N Lama", "sn_lama", "entry"),
            ("Keterangan", "keterangan", "entry"),
        ]

        for idx, (label_text, key, w_type) in enumerate(fields):
            ttk.Label(main_frame, text=f"{label_text}:", style="Bold.TLabel").grid(
                row=idx, column=0, sticky="w", pady=8
            )
            
            if w_type == "auto":
                entry = AutocompleteEntry(
                    main_frame,
                    master_data=self.master_list,
                    display_key='nama_alat', # Kunci di tabel suku_cadang
                    font=StyleConfig.FONT_NORMAL
                )
            else:
                entry = ttk.Entry(main_frame, font=StyleConfig.FONT_NORMAL)
                if w_type == "number":
                    entry.insert(0, "1") # Default jumlah 1
            
            entry.grid(row=idx, column=1, sticky="ew", padx=(15, 0), pady=8)
            self.entries[key] = entry

        # Fokus ke nama alat
        self.entries["nama_alat"].focus_set()

        # Tombol
        btn_frame = ttk.Frame(main_frame, style="Card.TFrame")
        btn_frame.grid(row=len(fields), column=0, columnspan=2, sticky="e", pady=(25, 0))
        
        ttk.Button(btn_frame, text="Simpan", style="Accent.TButton", command=self._on_save).pack(side="right")
        ttk.Button(btn_frame, text="Batal", command=self.destroy).pack(side="right", padx=(0, 10))

    def _on_save(self):
        # Validasi sederhana
        nama = self.entries["nama_alat"].get().strip()
        if not nama:
            messagebox.showwarning("Validasi", "Nama alat tidak boleh kosong.", parent=self)
            return

        # Kumpulkan data
        data = {}
        for key, entry in self.entries.items():
            val = entry.get().strip()
            data[key] = val
        
        # Validasi jumlah
        try:
            qty = int(data.get('jumlah', 1))
            if qty < 1: raise ValueError
        except ValueError:
            data['jumlah'] = 1 # Fallback default

        self.penggantian_baru = data
        self.destroy()

    def _center_window(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"+{x}+{y}")