# File: ui/dialogs/tambah_petugas.py

import tkinter as tk
from tkinter import ttk, messagebox
from config.styles import StyleConfig
from ui.widgets.autocomplete_entry import AutocompleteEntry

class TambahPetugasDialog(tk.Toplevel):
    """Dialog modal untuk menambah data petugas baru."""
    
    def __init__(self, parent, master_list=None):
        super().__init__(parent)
        self.transient(parent)
        self.grab_set()
        
        self.title("Tambah Petugas")
        self.resizable(False, False)
        
        # Variabel hasil
        self.petugas_baru = None
        self.master_list = master_list or []

        # Setup UI
        self._setup_ui()
        self._center_window()
        
        # Tunggu window ditutup
        self.wait_window()

    def _setup_ui(self):
        main_frame = ttk.Frame(self, padding=20, style="Card.TFrame")
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(1, weight=1)

        # --- Input Nama (Autocomplete) ---
        ttk.Label(main_frame, text="Nama Petugas:", style="Bold.TLabel").grid(row=0, column=0, sticky="w", pady=5)
        
        self.entry_nama = AutocompleteEntry(
            main_frame,
            master_data=self.master_list,
            display_key='nama',
            on_select_callback=self._on_select_existing,
            font=StyleConfig.FONT_NORMAL,
            width=35
        )
        self.entry_nama.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=5)
        self.entry_nama.focus_set()

        # --- Input NIP ---
        ttk.Label(main_frame, text="NIP:", style="Bold.TLabel").grid(row=1, column=0, sticky="w", pady=5)
        
        self.entry_nip = ttk.Entry(main_frame, font=StyleConfig.FONT_NORMAL, width=35)
        self.entry_nip.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)

        # --- Tombol Aksi ---
        btn_frame = ttk.Frame(main_frame, style="Card.TFrame")
        btn_frame.grid(row=2, column=0, columnspan=2, sticky="e", pady=(20, 0))

        ttk.Button(btn_frame, text="Simpan", style="Accent.TButton", command=self._on_save).pack(side="right")
        ttk.Button(btn_frame, text="Batal", command=self.destroy).pack(side="right", padx=(0, 10))

    def _on_select_existing(self, data):
        """Auto-fill NIP jika nama sudah ada di master data."""
        if data and 'nip' in data:
            self.entry_nip.delete(0, tk.END)
            self.entry_nip.insert(0, data['nip'] or "")

    def _on_save(self):
        nama = self.entry_nama.get().strip()
        nip = self.entry_nip.get().strip()

        if not nama:
            messagebox.showwarning("Validasi", "Nama petugas wajib diisi.", parent=self)
            return

        self.petugas_baru = {"nama": nama, "nip": nip}
        self.destroy()

    def _center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"+{x}+{y}")