# File: ui/dialogs/tambah_kegiatan.py

import tkinter as tk
from tkinter import ttk, messagebox
from config.styles import StyleConfig
from services.data_service import get_pekerjaan
from ui.widgets.rich_text_editor import RichTextEditor

class DialogTambahKegiatan(tk.Toplevel):
    """Dialog modal untuk menambah kegiatan dengan deskripsi Rich Text."""

    def __init__(self, parent, callback):
        super().__init__(parent)
        self.callback = callback
        
        self.transient(parent)
        self.grab_set()
        self.title("Tambah Kegiatan")
        self.geometry("650x500")
        
        self.pekerjaan_list = get_pekerjaan() + ["Lainnya..."]
        
        self._setup_ui()
        self._center_window()

    def _setup_ui(self):
        main_frame = ttk.Frame(self, padding=20, style="Card.TFrame")
        main_frame.pack(fill="both", expand=True)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)

        # --- Judul Kegiatan ---
        ttk.Label(main_frame, text="Judul Kegiatan:", style="Bold.TLabel").grid(row=0, column=0, sticky="nw", pady=5)
        
        self.combo_judul = ttk.Combobox(
            main_frame, 
            values=self.pekerjaan_list, 
            state="readonly",
            font=StyleConfig.FONT_NORMAL
        )
        self.combo_judul.grid(row=0, column=1, sticky="ew", padx=(10,0), pady=5)
        self.combo_judul.bind("<<ComboboxSelected>>", self._on_judul_change)
        if self.pekerjaan_list: self.combo_judul.current(0)

        # Entry Judul Lainnya (Hidden by default)
        self.entry_judul_lain = ttk.Entry(main_frame, font=StyleConfig.FONT_NORMAL)
        
        # --- Deskripsi (Rich Text) ---
        ttk.Label(main_frame, text="Deskripsi:", style="Bold.TLabel").grid(row=2, column=0, sticky="nw", pady=10)
        
        self.editor = RichTextEditor(main_frame, height=15)
        self.editor.grid(row=2, column=1, sticky="nsew", padx=(10,0), pady=10)

        # --- Tombol ---
        btn_frame = ttk.Frame(main_frame, style="Card.TFrame")
        btn_frame.grid(row=3, column=1, sticky="e", pady=10)
        
        ttk.Button(btn_frame, text="Simpan", style="Accent.TButton", command=self._on_save).pack(side="right")
        ttk.Button(btn_frame, text="Batal", command=self.destroy).pack(side="right", padx=(0, 10))

    def _on_judul_change(self, event):
        if self.combo_judul.get() == "Lainnya...":
            self.entry_judul_lain.grid(row=1, column=1, sticky="ew", padx=(10,0), pady=(0,5))
            self.entry_judul_lain.focus_set()
        else:
            self.entry_judul_lain.grid_remove()

    def _on_save(self):
        judul = self.combo_judul.get()
        if judul == "Lainnya...":
            judul = self.entry_judul_lain.get().strip()
        
        if not judul:
            messagebox.showwarning("Validasi", "Judul kegiatan tidak boleh kosong.", parent=self)
            return

        # Ambil data rich text (list of tuples)
        desc_data = self.editor.get_content_with_tags()
        
        # Kirim data kembali ke parent via callback
        self.callback({
            "title": judul,
            "description_data": desc_data
        })
        self.destroy()

    def _center_window(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"+{x}+{y}")