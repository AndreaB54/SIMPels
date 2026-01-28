# File: ui/views/halaman_form.py

import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import os
from PIL import Image, ImageTk
from tkcalendar import DateEntry

# Import komponen-komponen lain dari project
# Pastikan config.styles ada di folder root/config
from config.styles import StyleConfig

# Import Widgets (Asumsi folder ui/widgets sejajar dengan ui/views)
from ui.widgets.autocomplete_entry import AutocompleteEntry
from ui.widgets.maintenance_note import MaintenanceNoteItem 

# Import Services
from services import db_service 

# --- FIX IMPORT UI COMPONENTS ---
# Mengimpor modul ui_components yang berada di folder parent 'ui'
from ui import ui_components 

# --- FIX IMPORT CONTROLLER ---
# Mengimpor controller yang berada di folder 'ui/controllers'
from ui.controllers.form_function import FormFunction 

class HalamanForm(ttk.Frame):
    """
    View untuk Laporan WRSNG.
    """
    
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.main_controller = controller 
        self.style = ttk.Style()
        
        # Inisialisasi Controller
        self.controller = FormFunction(self, controller)
        
        # Setup Locale untuk format tanggal Indonesia
        ui_components.setup_locale()

        self.maintenance_notes = []
        self.current_peralatan_preview = None
        self.current_kegiatan_preview = None

        self.buat_widgets()
        
        # Load data awal (misal: autocomplete lokasi)
        self.controller.load_data_into_ui()

    def buat_widgets(self):
        # Menggunakan helper dari ui_components
        scrollable_frame = ui_components.create_scrollable_frame(self)
        
        self.header_apk(scrollable_frame)
        self.informasi_surat(scrollable_frame)
        
        # Section Petugas
        self.petugas_section(scrollable_frame)

        self.kegiatan_pemeliharaan(scrollable_frame)
        self.penggantian_alat_section(scrollable_frame)
        self.dokumentasi_peralatan_section(scrollable_frame)
        self.dokumentasi_kegiatan_section(scrollable_frame)
        self._create_action_buttons(scrollable_frame)

    # --- HELPER INTERNAL VIEW ---
    def _buat_label_wajib(self, parent, text, row, col=0):
        container = ttk.Frame(parent, style="Card.TFrame")
        container.grid(row=row, column=col, sticky="w", pady=5)
        ttk.Label(container, text=text, style="Bold.TLabel").pack(side="left")
        try: bg = StyleConfig.CARD_COLOR
        except: bg = "white"
        tk.Label(container, text=" *", fg="red", bg=bg, font=("Arial", 12, "bold")).pack(side="left")

    def _buat_header_wajib(self, parent, text):
        """Membuat Judul Section dengan tanda Bintang Merah."""
        container = ttk.Frame(parent, style="Card.TFrame")
        container.pack(fill="x", anchor="w", pady=(0, 15))
        
        try: style_h3 = "H3.TLabel"
        except: style_h3 = "Bold.TLabel"
        
        ttk.Label(container, text=text, style=style_h3).pack(side="left")
        
        try: bg = StyleConfig.CARD_COLOR
        except: bg = "white"
        tk.Label(container, text=" *", fg="red", bg=bg, font=("Arial", 14, "bold")).pack(side="left")

    # ======================================================
    # SECTION 1: INFORMASI SURAT TUGAS
    # ======================================================
    def informasi_surat(self, parent):
        frame = ui_components.create_section_frame(parent, "Informasi Surat Tugas")
        frame.columnconfigure(1, weight=1)
        
        self._buat_label_wajib(frame, "Nomor Surat Tugas", 0)
        self.entry_surat = ttk.Entry(frame, font=StyleConfig.FONT_NORMAL, width=50)
        self.entry_surat.grid(row=0, column=1, sticky="ew", pady=5, padx=(20, 0))

        self.entry_kegiatan = ui_components.create_form_row(frame, "Kegiatan:", 1)
        
        self._buat_label_wajib(frame, "Tempat", 2)
        # Autocomplete Entry untuk Lokasi
        self.entry_tempat = AutocompleteEntry(
            frame, master_data=[], display_key='nama_lokasi',
            on_select_callback=None, font=StyleConfig.FONT_NORMAL
        )
        self.entry_tempat.grid(row=2, column=1, sticky="ew", padx=(20, 0), pady=5)
        
        self._buat_label_wajib(frame, "Waktu", 3)
        self.date_waktu = DateEntry(
            frame, width=12, background=StyleConfig.PRIMARY_COLOR,
            foreground='white', borderwidth=2,
            date_pattern='dd-MM-yyyy', locale='id_ID', state="readonly"
        )
        self.date_waktu.grid(row=3, column=1, sticky="w", pady=5, padx=(20, 0))

        # Uploaders
        ttk.Label(frame, text="Upload Surat Tugas:", style="Bold.TLabel").grid(row=4, column=0, sticky="w", pady=(15, 5))
        self.uploader_surat_tugas = self._buat_single_file_uploader(
            frame, row=4,
            select_command=self.controller.pilih_file_surat_tugas,
            remove_command=self.controller.hapus_file_surat_tugas
        )
        self.label_surat_tugas = self.uploader_surat_tugas["label"]
        
        ttk.Label(frame, text="Upload Checklist:", style="Bold.TLabel").grid(row=5, column=0, sticky="w", pady=5)
        self.uploader_checklist = self._buat_single_file_uploader(
            frame, row=5,
            select_command=self.controller.pilih_file_checklist,
            remove_command=self.controller.hapus_file_checklist
        )
        self.label_checklist = self.uploader_checklist["label"]

    # ======================================================
    # SECTION 2: PETUGAS
    # ======================================================
    def petugas_section(self, parent):
        frame = ttk.Frame(parent, padding=25, style="Card.TFrame")
        frame.pack(fill="x", expand=True, padx=20, pady=10)
        
        self._buat_header_wajib(frame, "Petugas Pelaksana")

        btn_frame = ttk.Frame(frame, style="Card.TFrame")
        btn_frame.pack(fill="x", pady=(0, 15))
        ttk.Button(btn_frame, text="+ Tambah Petugas", command=self.controller.tambah_petugas, style="Accent.TButton").pack(side="left")
        ttk.Button(btn_frame, text="- Hapus Petugas", command=self.controller.hapus_petugas, style="Danger.TButton").pack(side="left", padx=(10, 0))

        columns = ("No", "Nama", "NIP")
        self.tabel_petugas = ttk.Treeview(frame, columns=columns, show="headings", height=4)
        self.tabel_petugas.heading("No", text="No"); self.tabel_petugas.column("No", width=40, anchor="center")
        self.tabel_petugas.heading("Nama", text="Nama"); self.tabel_petugas.column("Nama", width=250, anchor="w")
        self.tabel_petugas.heading("NIP", text="NIP"); self.tabel_petugas.column("NIP", width=150, anchor="w")
        self.tabel_petugas.pack(fill="both", expand=True)

    # ======================================================
    # SECTION 3: KEGIATAN & PENGGANTIAN
    # ======================================================
    def kegiatan_pemeliharaan(self, parent):
        frame = ui_components.create_section_frame(parent, None) 
        self._buat_header_wajib(frame, "Kegiatan Pemeliharaan")
        
        button_frame = ttk.Frame(frame, style="Card.TFrame")
        button_frame.pack(fill="x", pady=(0, 15))
        ttk.Button(button_frame, text="+ Tambah Kegiatan", command=self.controller.tambah_kegiatan, style="Accent.TButton").pack(side="left")
        
        self.kegiatan_container = ttk.Frame(frame, style="Card.TFrame")
        self.kegiatan_container.pack(fill="both", expand=True)

    def penggantian_alat_section(self, parent):
        frame = ui_components.create_section_frame(parent, "Catatan Penggantian Alat (Suku Cadang)")
        
        btn_frame = ttk.Frame(frame, style="Card.TFrame")
        btn_frame.pack(fill="x", pady=(0, 15))
        ttk.Button(btn_frame, text="+ Tambah Penggantian", command=self.controller.tambah_penggantian_alat, style="Accent.TButton").pack(side="left")
        ttk.Button(btn_frame, text="- Hapus Penggantian", command=self.controller.hapus_penggantian_alat, style="Danger.TButton").pack(side="left", padx=(10, 0))
        
        # Tabel dengan Kolom Merk/Type
        kolom = ("No", "Nama Alat", "Merk/Type", "Jumlah", "S/N Baru", "S/N Lama", "Keterangan")
        self.tabel_penggantian = ttk.Treeview(frame, columns=kolom, show="headings", height=4)
        
        kolom_config = {
            "No": {"width": 30, "anchor": "center"},
            "Nama Alat": {"width": 130, "anchor": "w"},
            "Merk/Type": {"width": 100, "anchor": "w"}, 
            "Jumlah": {"width": 50, "anchor": "center"},
            "S/N Baru": {"width": 100, "anchor": "w"},
            "S/N Lama": {"width": 100, "anchor": "w"},
            "Keterangan": {"width": 150, "anchor": "w"}
        }
        for nama_kolom, props in kolom_config.items():
            self.tabel_penggantian.heading(nama_kolom, text=nama_kolom)
            self.tabel_penggantian.column(nama_kolom, width=props["width"], anchor=props["anchor"])
        self.tabel_penggantian.pack(fill="both", expand=True)

    # ======================================================
    # SECTION 4: DOKUMENTASI
    # ======================================================
    def _buat_dokumentasi_gambar_section_generic(self, parent, title, data_list_key, preview_attr_name):
        frame = ui_components.create_section_frame(parent, title)
        btn_frame = ttk.Frame(frame, style="Card.TFrame")
        btn_frame.pack(fill="x", pady=(0, 15))
        content_frame = ttk.Frame(frame, style="Card.TFrame")
        content_frame.pack(fill="both", expand=True)
        content_frame.columnconfigure(0, weight=1); content_frame.columnconfigure(1, weight=0); content_frame.columnconfigure(2, weight=1) 
        
        tabel = ttk.Treeview(content_frame, columns=("No", "Judul Gambar", "Nama File"), show="headings", height=5)
        tabel.grid(row=0, column=0, sticky="nsew", padx=(0, 2))
        kolom_config = {"No": {"width": 30, "anchor": "center"}, "Judul Gambar": {"width": 150, "anchor": "w"}, "Nama File": {"width": 200, "anchor": "w"}}
        for nama_kolom, props in kolom_config.items():
            tabel.heading(nama_kolom, text=nama_kolom)
            tabel.column(nama_kolom, width=props["width"], anchor=props["anchor"])
            
        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=tabel.yview)
        scrollbar.grid(row=0, column=1, sticky="ns") 
        tabel.config(yscrollcommand=scrollbar.set)
        
        preview_label = ttk.Label(content_frame, text="Tidak ada gambar dipilih", background=self.style.lookup("Card.TFrame", "background"), anchor="center")
        preview_label.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        
        ttk.Button(btn_frame, text="+ Tambah Gambar", style="Accent.TButton", command=lambda dt=data_list_key, tbl=tabel: self.controller.tambah_dokumentasi_gambar(dt, tbl)).pack(side="left")
        ttk.Button(btn_frame, text="- Hapus Gambar", style="Danger.TButton", command=lambda dt=data_list_key, tbl=tabel: self.controller.hapus_dokumentasi_gambar(dt, tbl)).pack(side="left", padx=(10, 0))
        
        tabel.bind("<<TreeviewSelect>>", lambda event, dl_key=data_list_key, pl=preview_label, pa_name=preview_attr_name: self._show_dokumentasi_preview(event, dl_key, pl, pa_name))
        return tabel

    def dokumentasi_peralatan_section(self, parent):
        self.tabel_peralatan = self._buat_dokumentasi_gambar_section_generic(parent, "Dokumentasi Peralatan", "dokumentasi_peralatan_list", "current_peralatan_preview")

    def dokumentasi_kegiatan_section(self, parent):
        self.tabel_kegiatan = self._buat_dokumentasi_gambar_section_generic(parent, "Dokumentasi Kegiatan Pemeliharaan", "dokumentasi_kegiatan_list", "current_kegiatan_preview")

    # ======================================================
    # HELPER UMUM & TOMBOL AKSI
    # ======================================================
    def header_apk(self, parent):
        frame = ui_components.create_section_frame(parent, None)
        ttk.Label(frame, text="Laporan Pemeliharaan Mandiri", font=StyleConfig.FONT_TITLE, style="Card.TLabel").pack()
        ttk.Label(frame, text="Warning Receiver System New Generation (WRS NG)", font=StyleConfig.FONT_SUBTITLE, foreground="#7f8c8d", style="Card.TLabel").pack(pady=(5, 0))

    def _buat_single_file_uploader(self, parent, row, select_command, remove_command):
        container = ttk.Frame(parent, style="Card.TFrame")
        container.grid(row=row, column=1, sticky="ew", padx=(20, 0), pady=5)
        container.grid_columnconfigure(0, weight=0); container.grid_columnconfigure(1, weight=0); container.grid_columnconfigure(2, weight=1) 
        file_label = ttk.Label(container, text="", style="Card.TLabel", wraplength=350, font=StyleConfig.FONT_SMALL)
        file_label.grid(row=0, column=0, sticky="w") 
        button_group = ttk.Frame(container, style="Card.TFrame")
        button_group.grid(row=0, column=1, sticky="w", padx=(5, 0)) 
        button_group.columnconfigure(0, weight=0); button_group.columnconfigure(1, weight=0)
        select_btn = ttk.Button(button_group, text="➕", style="Accent.TButton", width=3, command=select_command)
        select_btn.grid(row=0, column=0, sticky="w") 
        remove_btn = ttk.Button(button_group, text="✖️", style="Danger.TButton", width=3, command=remove_command)
        return { "label": file_label, "remove_btn": remove_btn, "select_btn": select_btn, "container": container } 

    def _create_action_buttons(self, parent):
        frame = ttk.Frame(parent, style="Background.TFrame")
        frame.pack(fill="x", padx=20, pady=20)
        ttk.Button(frame, text="📄 Generate Laporan", style="Warning.TButton", command=self.controller.generate_laporan_pdf).pack(side="right")
        ttk.Button(frame, text="💾 Simpan Draft", style="Success.TButton", command=self.controller.simpan_draft).pack(side="right", padx=10)

    # --- CALLBACKS DARI CONTROLLER ---
    def tambah_kegiatan_ui(self, title_text, description_data=None):
        """Callback saat user menambah kegiatan baru."""
        note_item = MaintenanceNoteItem(parent=self.kegiatan_container, title_text=title_text, on_delete=self.handle_delete_kegiatan)
        note_item.pack(fill="x", pady=(0, 10))
        if description_data: note_item.set_content_with_tags(description_data)
        self.maintenance_notes.append(note_item)
        note_item.editor.focus()

    def handle_delete_kegiatan(self, note_item_to_delete):
        if messagebox.askyesno("Konfirmasi Hapus", f"Yakin ingin menghapus kegiatan '{note_item_to_delete.title}'?"):
            self.maintenance_notes.remove(note_item_to_delete)
            note_item_to_delete.destroy()

    # --- FUNGSI REFRESH UI (Dipanggil Controller) ---
    def refresh_tabel_petugas(self, petugas_list):
        ui_components.refresh_tabel_petugas_ui(self.tabel_petugas, petugas_list, show_nip=True)

    def refresh_tabel_penggantian(self, data_list):
        """Mengisi ulang data tabel penggantian alat."""
        for item in self.tabel_penggantian.get_children(): 
            self.tabel_penggantian.delete(item)
        for i, data in enumerate(data_list, start=1):
            values = (
                i, 
                data.get("nama_alat"), 
                data.get("merk_type", "-"), 
                data.get("jumlah"), 
                data.get("sn_baru"), 
                data.get("sn_lama"), 
                data.get("keterangan")
            )
            self.tabel_penggantian.insert("", "end", values=values)

    def refresh_tabel_dokumentasi(self, data_list, tabel_widget):
        for item in tabel_widget.get_children(): 
            tabel_widget.delete(item)
        for i, img_data in enumerate(data_list, start=1):
            file_name = os.path.basename(img_data.get("file_path", img_data.get("path", "")))
            tabel_widget.insert("", "end", values=(i, img_data.get("judul", file_name), file_name))

    def _show_dokumentasi_preview(self, event, data_list_key, preview_label, preview_attr_name):
        data_list = getattr(self.controller, data_list_key)
        tabel_widget = event.widget
        selected_item = tabel_widget.selection()
        if not selected_item: return
        item_index = tabel_widget.index(selected_item[0])
        if item_index >= len(data_list): return
        image_path = data_list[item_index].get("file_path") or data_list[item_index].get("path")
        try:
            original_image = Image.open(image_path)
            original_image.thumbnail((200, 200), Image.Resampling.LANCZOS)
            image_tk = ImageTk.PhotoImage(original_image)
            setattr(self, preview_attr_name, image_tk) 
            preview_label.config(image=image_tk, text="")
        except Exception as e:
            preview_label.config(image=None, text=f"Gagal memuat:\n{e}")
            setattr(self, preview_attr_name, None)

    def reset_ui_fields(self):
        """Mereset semua input field ke kondisi awal."""
        print("Mer-reset UI HalamanForm...")
        self.entry_surat.delete(0, 'end')
        self.entry_kegiatan.delete(0, 'end')
        self.entry_tempat.set_value("") 
        self.date_waktu.set_date(datetime.date.today())
        
        self.uploader_surat_tugas["label"].config(text="Tidak ada file dipilih.")
        self.uploader_surat_tugas["remove_btn"].grid_forget()
        self.uploader_checklist["label"].config(text="Tidak ada file dipilih.")
        self.uploader_checklist["remove_btn"].grid_forget()
        
        self.refresh_tabel_petugas([])
        
        # Bersihkan widget kegiatan
        for widget in self.kegiatan_container.winfo_children(): 
            widget.destroy()
        self.maintenance_notes.clear()
        
        self.refresh_tabel_penggantian([])
        self.refresh_tabel_dokumentasi([], self.tabel_peralatan)
        self.refresh_tabel_dokumentasi([], self.tabel_kegiatan)