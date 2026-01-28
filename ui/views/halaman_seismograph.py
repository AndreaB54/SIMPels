# File: ui/views/halaman_seismograph.py

import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import os

from config.styles import StyleConfig

# --- FIX IMPORT UI COMPONENTS ---
from ui import ui_components 

# Import Widgets
from ui.widgets.autocomplete_entry import AutocompleteEntry

# --- FIX IMPORT CONTROLLER ---
from ui.controllers.seismograph_controller import SeismographController


class HalamanSeismograph(ttk.Frame):
    """View (UI) untuk Laporan Stasiun Seismik."""
    
    def __init__(self, parent, controller):
        """Inisialisasi frame HalamanSeismograph."""
        super().__init__(parent, style="Background.TFrame")
        self.main_controller = controller 
        self.style = ttk.Style()
        
        self.controller = SeismographController(self, controller)
        
        ui_components.setup_locale()
        
        # Inisialisasi container widget
        self.widgets_checklist = {} 
        self.regulator_entries = [] 
        self.baterai_entries = []   
        
        self.buat_widgets()
        self.controller.load_data_into_ui()

    def buat_widgets(self):
        """Membangun dan menempatkan semua komponen UI utama."""
        scrollable_frame = ui_components.create_scrollable_frame(self)
        
        self.header_apk(scrollable_frame)
        self.informasi_stasiun(scrollable_frame)
        self.informasi_tugas(scrollable_frame)
        self.form_checklist_kondisi(scrollable_frame) 
        self.form_kegiatan_maintenance(scrollable_frame)
        self.penggantian_alat_section(scrollable_frame) # Fitur baru
        self.form_rekomendasi(scrollable_frame)
        self.tombol_aksi(scrollable_frame)

    def header_apk(self, parent):
        frame = ui_components.create_section_frame(parent, None) 
        ttk.Label(frame, text="Laporan Preventif Maintenance", font=StyleConfig.FONT_TITLE, style="Card.TLabel").pack()
        ttk.Label(frame, text="Stasiun Seismik", font=StyleConfig.FONT_SUBTITLE, foreground="#7f8c8d", style="Card.TLabel").pack(pady=(5, 0))

    # --- HELPER KHUSUS: Label Wajib (*) ---
    def _buat_label_wajib(self, parent, text, row, col=0):
        container = ttk.Frame(parent, style="Card.TFrame")
        container.grid(row=row, column=col, sticky="w", pady=5)
        ttk.Label(container, text=text, style="Bold.TLabel").pack(side="left")
        try: bg = StyleConfig.CARD_COLOR
        except: bg = "white"
        tk.Label(container, text=" *", fg="red", bg=bg, font=("Arial", 12, "bold")).pack(side="left")

    # ======================================================
    # 1. INFORMASI STASIUN
    # ======================================================
    def informasi_stasiun(self, parent):
        frame = ui_components.create_section_frame(parent, "Informasi Stasiun")
        frame.columnconfigure(1, weight=1)
        
        self.entry_nama_upt = ui_components.create_form_row(frame, "Nama UPT Penanggung Jawab", row=0)
        
        ttk.Label(frame, text="Nama Stasiun Seismik", style="Bold.TLabel").grid(row=1, column=0, sticky="w", pady=5)
        self.entry_nama_stasiun = AutocompleteEntry(
            frame, master_data=[], display_key='nama_stasiun',
            on_select_callback=self.controller._on_stasiun_selected,
            font=StyleConfig.FONT_NORMAL
        )
        self.entry_nama_stasiun.grid(row=1, column=1, sticky="ew", pady=5, padx=(20, 0))

        # Kode Stasiun WAJIB (*)
        self._buat_label_wajib(frame, "Kode Stasiun Seismik", row=2)
        self.entry_kode_stasiun = AutocompleteEntry(
            frame, master_data=[], display_key='kode_stasiun',
            on_select_callback=self.controller._on_stasiun_selected,
            font=StyleConfig.FONT_NORMAL
        )
        self.entry_kode_stasiun.grid(row=2, column=1, sticky="ew", pady=5, padx=(20, 0))
        
        self.entry_koordinat = ui_components.create_form_row(frame, "Koordinat", row=3)
        self._setup_placeholder(self.entry_koordinat, "Lintang, Bujur, Elevasi")
        
        self.text_alamat = ui_components.create_richtext_row(frame, "Alamat Lengkap", height=4, row=4)
        
        ttk.Label(frame, text="Nama Kontak Person", style="Bold.TLabel").grid(row=5, column=0, sticky="w", pady=5)
        self.entry_kontak_person = AutocompleteEntry(
            frame, master_data=[], display_key='nama_kontak',
            on_select_callback=self.controller._on_kontak_person_selected,
            font=StyleConfig.FONT_NORMAL
        )
        self.entry_kontak_person.grid(row=5, column=1, sticky="ew", pady=5, padx=(20, 0))

        ttk.Label(frame, text="No. HP Kontak Person", style="Bold.TLabel").grid(row=6, column=0, sticky="w", pady=5)
        self.entry_kontak_hp = AutocompleteEntry(
            frame, master_data=[], display_key='no_hp',
            on_select_callback=self.controller._on_kontak_hp_selected,
            font=StyleConfig.FONT_NORMAL
        )
        self.entry_kontak_hp.grid(row=6, column=1, sticky="ew", pady=5, padx=(20, 0))
        
        # Tanggal Instalasi (Entry Biasa)
        self.entry_tgl_instalasi = ui_components.create_form_row(frame, "Tanggal Instalasi", row=7)
        self._setup_placeholder(self.entry_tgl_instalasi, "YYYY-MM-DD")

        self.combo_status_stasiun = ui_components.create_combo_row(
            frame, "Status Stasiun", ["Aktif", "Non-Aktif", "Tidak Diketahui"], row=8, label_style="Bold.TLabel"
        )
        self.combo_status_stasiun.set("Aktif")

    # ======================================================
    # 2. INFORMASI TUGAS
    # ======================================================
    def informasi_tugas(self, parent):
        frame = ui_components.create_section_frame(parent, "Informasi Tugas")
        frame.columnconfigure(1, weight=1)

        # Nomor Surat Tugas WAJIB (*)
        self._buat_label_wajib(frame, "Nomor Surat Tugas", row=0)
        self.entry_no_spt = ttk.Entry(frame, font=StyleConfig.FONT_NORMAL, width=50)
        self.entry_no_spt.grid(row=0, column=1, sticky="ew", pady=5, padx=(20, 0))
        
        self.date_pemeliharaan = ui_components.create_datepicker_row(frame, "Tanggal Pemeliharaan", row=1)
        
        frame_petugas = ttk.Frame(frame, style="Card.TFrame")
        frame_petugas.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(10,0))
        
        self.tabel_petugas = ui_components.create_petugas_section(
            frame_petugas, self.controller, show_nip=False
        )

    # ======================================================
    # 3. CHECKLIST KONDISI
    # ======================================================
    def form_checklist_kondisi(self, parent):
        frame = ui_components.create_section_frame(parent, "Checklist Kondisi Peralatan")
        frame.columnconfigure(0, weight=2); frame.columnconfigure(1, weight=2)
        frame.columnconfigure(2, weight=3); frame.columnconfigure(3, weight=3)
        
        row_idx = 0
        headers = ["Deskripsi", "Keterangan", "Foto Sebelum", "Foto Sesudah"]
        for col, text in enumerate(headers):
            ttk.Label(frame, text=text, style="Bold.TLabel").grid(
                row=row_idx, column=col, sticky="w", pady=(0, 10), padx=5)
        row_idx += 1
        
        w = self.widgets_checklist 
        w["shelter_1"] = self._buat_baris_checklist_seismo(frame, "Kondisi Shelter 4 Sisi", "Sisi 1 (Depan)", row_idx); row_idx += 1
        w["shelter_2"] = self._buat_baris_checklist_seismo(frame, "", "Sisi 2 (Kanan)", row_idx); row_idx += 1
        w["shelter_3"] = self._buat_baris_checklist_seismo(frame, "", "Sisi 3 (Belakang)", row_idx); row_idx += 1
        w["shelter_4"] = self._buat_baris_checklist_seismo(frame, "", "Sisi 4 (Kiri)", row_idx); row_idx += 1
        w["solar_cell"] = self._buat_baris_checklist_seismo(frame, "Kondisi Solar Cell", "", row_idx); row_idx += 1
        w["antenna"] = self._buat_baris_checklist_seismo(frame, "Kondisi Antenna Parabola", "", row_idx); row_idx += 1
        w["power_accu"] = self._buat_baris_checklist_seismo(frame, "Sistem Power", "Accu", row_idx); row_idx += 1
        w["power_pln"] = self._buat_baris_checklist_seismo(frame, "", "Listrik PLN (Jika Ada)", row_idx); row_idx += 1
        w["power_regulator"] = self._buat_baris_checklist_seismo(frame, "", "Solar Regulator", row_idx); row_idx += 1
        w["seismograf"] = self._buat_baris_checklist_seismo(frame, "Peralatan Seismik", "Seismograf", row_idx); row_idx += 1
        w["accelerometer"] = self._buat_baris_checklist_seismo(frame, "", "Accelerometer", row_idx); row_idx += 1
        w["modem"] = self._buat_baris_checklist_seismo(frame, "", "Modem Komunikasi", row_idx); row_idx += 1

    # ======================================================
    # 4. KEGIATAN MAINTENANCE
    # ======================================================
    def form_kegiatan_maintenance(self, parent):
        frame = ui_components.create_section_frame(parent, "Kegiatan Preventif Maintenance")
        frame.columnconfigure(1, weight=1)
        row_idx = 0
        
        def add_header(text, row):
            ttk.Label(frame, text=text, style="Bold.TLabel").grid(row=row, column=0, sticky="w", pady=(25, 5), columnspan=2)
            return row + 1

        row_idx = add_header("Pembersihan", row_idx)
        ops = ["Dilakukan", "Tidak Dilakukan", "Tidak Ada"]
        self.combo_clean_rumput = ui_components.create_combo_row(frame, "Rumput dan Dahan Pohon", ops, row_idx); row_idx += 1
        self.combo_clean_laba = ui_components.create_combo_row(frame, "Sarang Laba-laba", ops, row_idx); row_idx += 1
        self.combo_clean_parabola = ui_components.create_combo_row(frame, "Parabola dan Solar Cell", ops, row_idx); row_idx += 1
        self.combo_clean_regulator = ui_components.create_combo_row(frame, "Solar Regulator", ops, row_idx); row_idx += 1
        self.combo_clean_baterai = ui_components.create_combo_row(frame, "Baterai", ops, row_idx); row_idx += 1
        
        row_idx = add_header("Pengukuran Power", row_idx)
        # List Dinamis: Regulator
        self.frame_list_regulator = self._buat_grup_list_dinamis(
            frame, "Detail Pengukuran Regulator", row_idx, 
            self.tambah_regulator_entry, self.hapus_regulator_entry
        ); row_idx += 1
        
        # List Dinamis: Baterai
        self.frame_list_baterai = self._buat_grup_list_dinamis(
            frame, "Detail Pengukuran Baterai", row_idx, 
            self.tambah_baterai_entry, self.hapus_baterai_entry
        ); row_idx += 1
        
        self.entry_tegangan_pln = ui_components.create_measurement_row(frame, "Tegangan PLN", "Volt", row_idx); row_idx += 1
        self.entry_sisa_token = ui_components.create_measurement_row(frame, "Sisa Token", "kWH", row_idx); row_idx += 1

        row_idx = add_header("Pengecekan Digitizer & Sensor", row_idx)
        self.widget_foto_digitizer = self._buat_baris_foto_upload(frame, "Dokumentasi Digitizer", row=row_idx); row_idx += 1
        
        ops_yt = ["Tidak", "Ya"]
        self.combo_centering_bb = ui_components.create_combo_row(frame, "Centering Broadband", ops_yt, row_idx); row_idx += 1
        self.combo_leveling_bb = ui_components.create_combo_row(frame, "Leveling Sensor Broadband", ops_yt, row_idx); row_idx += 1
        self.combo_leveling_acc = ui_components.create_combo_row(frame, "Leveling Sensor Accelerometer", ops_yt, row_idx); row_idx += 1
        self.combo_kabel = ui_components.create_combo_row(frame, "Kondisi Kabel-Kabel", ["Baik", "Tidak Baik", "N/A"], row_idx); row_idx += 1

    # ======================================================
    # 5. PENGGANTIAN ALAT (Section Baru)
    # ======================================================
    def penggantian_alat_section(self, parent):
        # [PERBAIKAN] Gunakan create_section_frame standar
        frame = ui_components.create_section_frame(parent, "Catatan Penggantian Alat (Suku Cadang)")
        
        btn_frame = ttk.Frame(frame, style="Card.TFrame")
        btn_frame.pack(fill="x", pady=(0, 15))
        ttk.Button(btn_frame, text="+ Tambah Penggantian", command=self.controller.tambah_penggantian_alat, style="Accent.TButton").pack(side="left")
        ttk.Button(btn_frame, text="- Hapus Penggantian", command=self.controller.hapus_penggantian_alat, style="Danger.TButton").pack(side="left", padx=(10, 0))
        
        # Kolom Tabel dengan Merk/Type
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
    # 6. REKOMENDASI & TOMBOL AKSI
    # ======================================================
    def form_rekomendasi(self, parent):
        frame = ui_components.create_section_frame(parent, "Rekomendasi & Catatan")
        frame.columnconfigure(1, weight=1)
        self.text_rekomendasi = ui_components.create_richtext_row(frame, "Rekomendasi", height=4, row=0)
        self.text_catatan = ui_components.create_richtext_row(frame, "Catatan", height=3, row=1)

    def tombol_aksi(self, parent):
        frame = ttk.Frame(parent, style="Background.TFrame")
        frame.pack(fill="x", padx=20, pady=20)
        ttk.Button(frame, text="📄 Generate Laporan", style="Success.TButton", command=self.controller.generate_laporan).pack(side="right", padx=5)
        ttk.Button(frame, text="💾 Simpan Semua Data", style="Warning.TButton", command=self.controller.simpan_draft).pack(side="right", padx=5)

    # ======================================================
    # LOGIKA REFRESH & CALLBACK (YANG SEBELUMNYA HILANG)
    # ======================================================

    def tambah_regulator_entry(self):
        """Callback untuk menambah widget pengukuran regulator baru."""
        main_frame, nomor = self._tambah_frame_dinamis(self.frame_list_regulator, self.regulator_entries, "Regulator")
        entry_panel, label_foto_panel = self._buat_baris_pengukuran_foto(main_frame, "Input Panel:")
        entry_baterai, label_foto_baterai = self._buat_baris_pengukuran_foto(main_frame, "Input Baterai:")
        entry_beban, label_foto_beban = self._buat_baris_pengukuran_foto(main_frame, "Output Beban:")
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=(10,5))
        
        self.regulator_entries.append({
            "frame": main_frame,
            "panel": entry_panel, "foto_panel": label_foto_panel,
            "baterai": entry_baterai, "foto_baterai": label_foto_baterai,
            "beban": entry_beban, "foto_beban": label_foto_beban
        })

    def hapus_regulator_entry(self):
        self._hapus_entry_dinamis(self.regulator_entries)

    def tambah_baterai_entry(self):
        """Callback untuk menambah widget pengukuran baterai baru."""
        main_frame, nomor = self._tambah_frame_dinamis(self.frame_list_baterai, self.baterai_entries, None)
        entry_volt, label_foto_volt = self._buat_baris_pengukuran_foto(main_frame, f"Baterai {nomor} (Volt):")
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=(10,5))
        
        self.baterai_entries.append({
            "frame": main_frame,
            "entry_volt": entry_volt,
            "foto_volt": label_foto_volt
        })

    def hapus_baterai_entry(self):
        self._hapus_entry_dinamis(self.baterai_entries)

    def refresh_tabel_petugas(self, petugas_list):
        ui_components.refresh_tabel_petugas_ui(self.tabel_petugas, petugas_list, show_nip=False)

    def refresh_tabel_penggantian(self, data_list):
        for item in self.tabel_penggantian.get_children():
            self.tabel_penggantian.delete(item)
        for i, data in enumerate(data_list, start=1):
            values = (i, data.get("nama_alat"), data.get("merk_type", "-"), data.get("jumlah"), data.get("sn_baru"), data.get("sn_lama"), data.get("keterangan"))
            self.tabel_penggantian.insert("", "end", values=values)

    def reset_ui_fields(self):
        print("Mer-reset UI HalamanSeismograph...")
        self.entry_nama_upt.delete(0, tk.END)
        self.entry_nama_stasiun.set_value("")
        self.entry_kode_stasiun.set_value("")
        self.entry_koordinat.delete(0, tk.END) 
        self._setup_placeholder(self.entry_koordinat, "Lintang, Bujur, Elevasi")
        self.text_alamat.set_content("")
        self.entry_kontak_person.set_value("")
        self.entry_kontak_hp.set_value("")
        
        self.entry_tgl_instalasi.delete(0, tk.END)
        self._setup_placeholder(self.entry_tgl_instalasi, "YYYY-MM-DD")
        
        self.combo_status_stasiun.set("Aktif")
        self.entry_no_spt.delete(0, tk.END)
        self.date_pemeliharaan.set_date(datetime.date.today())
        self.refresh_tabel_petugas([])

        for item_widgets in self.widgets_checklist.values():
            item_widgets["label_sebelum"].config(text="No File")
            if hasattr(item_widgets["label_sebelum"], "file_path"): del item_widgets["label_sebelum"].file_path
            item_widgets["label_sesudah"].config(text="No File")
            if hasattr(item_widgets["label_sesudah"], "file_path"): del item_widgets["label_sesudah"].file_path
        
        self.combo_clean_rumput.set("Dilakukan")
        self.combo_clean_laba.set("Dilakukan")
        self.combo_clean_parabola.set("Dilakukan")
        self.combo_clean_regulator.set("Dilakukan")
        self.combo_clean_baterai.set("Dilakukan")
        
        while self.regulator_entries: self._hapus_entry_dinamis(self.regulator_entries)
        while self.baterai_entries: self._hapus_entry_dinamis(self.baterai_entries)
            
        self.entry_tegangan_pln.delete(0, tk.END)
        self.entry_sisa_token.delete(0, tk.END)
        
        self.widget_foto_digitizer["label_foto"].config(text="No File")
        if hasattr(self.widget_foto_digitizer["label_foto"], "file_path"): del self.widget_foto_digitizer["label_foto"].file_path
            
        self.combo_centering_bb.set("Tidak")
        self.combo_leveling_bb.set("Tidak")
        self.combo_leveling_acc.set("Tidak")
        self.combo_kabel.set("Baik")
        
        self.text_rekomendasi.set_content("")
        self.text_catatan.set_content("")
        self.refresh_tabel_penggantian([])

    # ======================================================
    # HELPER INTERNAL
    # ======================================================
    def _setup_placeholder(self, entry, placeholder_text):
        placeholder_color = "grey"
        try: default_color = entry.cget("foreground")
        except: default_color = 'black'
        if not default_color or default_color == placeholder_color: default_color = 'black'
        
        def on_focus_in(event):
            if entry.get() == placeholder_text:
                entry.delete(0, tk.END)
                entry.config(foreground=default_color)
        
        def on_focus_out(event):
            if not entry.get():
                entry.insert(0, placeholder_text)
                entry.config(foreground=placeholder_color)

        entry.insert(0, placeholder_text)
        entry.config(foreground=placeholder_color)
        entry.bind("<FocusIn>", on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)
        entry.placeholder = placeholder_text

    def _buat_grup_upload_foto(self, parent_frame, button_text="📷 Upload", button_width=10):
        frame = ttk.Frame(parent_frame, style="Card.TFrame")
        label_foto = ttk.Label(frame, text="No File", style="Card.TLabel", font=StyleConfig.FONT_SMALL)
        btn = ttk.Button(frame, text=button_text, width=button_width,
                         command=lambda lbl=label_foto: self.controller.upload_foto(lbl))
        btn.pack(side="left", padx=(0, 5))
        label_foto.pack(side="left", fill="x", expand=True, padx=4)
        return frame, label_foto

    def _buat_grup_list_dinamis(self, parent, label_text, row, tambah_cmd, hapus_cmd):
        ttk.Label(parent, text=label_text, style="Bold.TLabel").grid(row=row, column=0, sticky="nw", pady=5)
        main_frame = ttk.Frame(parent, style="Card.TFrame")
        main_frame.grid(row=row, column=1, sticky="ew", padx=(20, 0), pady=5)
        btn_frame = ttk.Frame(main_frame, style="Card.TFrame")
        btn_frame.pack(fill="x")
        nama_item = label_text.split(' ')[-1] 
        ttk.Button(btn_frame, text=f"+ Tambah {nama_item}", style="Accent.TButton", command=tambah_cmd).pack(side="left", pady=(0, 10))
        ttk.Button(btn_frame, text=f"- Hapus {nama_item}", style="Danger.TButton", command=hapus_cmd).pack(side="left", padx=10, pady=(0, 10))
        list_frame = ttk.Frame(main_frame, style="Card.TFrame")
        list_frame.pack(fill="both", expand=True)
        return list_frame 

    def _hapus_entry_dinamis(self, entry_list):
        if entry_list:
            entry_set = entry_list.pop()
            entry_set["frame"].destroy()

    def _tambah_frame_dinamis(self, list_frame, entry_list, title_prefix):
        nomor = len(entry_list) + 1
        main_frame = ttk.Frame(list_frame, style="Card.TFrame")
        main_frame.pack(fill="x", pady=5, side="top")
        if title_prefix:
            ttk.Label(main_frame, text=f"{title_prefix} {nomor}", style="Bold.TLabel").pack(anchor="w", padx=5, pady=(0,5))
        return main_frame, nomor

    def _buat_baris_checklist_seismo(self, parent, label_text, sub_label_text, row):
        ttk.Label(parent, text=label_text, style="Card.TLabel").grid(row=row, column=0, sticky="w", padx=5, pady=2)
        ttk.Label(parent, text=sub_label_text, style="Card.TLabel").grid(row=row, column=1, sticky="w", padx=5, pady=2)
        frame_sebelum, label_foto_sebelum = self._buat_grup_upload_foto(parent)
        frame_sebelum.grid(row=row, column=2, sticky="ew", padx=5, pady=2)
        frame_sesudah, label_foto_sesudah = self._buat_grup_upload_foto(parent)
        frame_sesudah.grid(row=row, column=3, sticky="ew", padx=5, pady=2)
        return { "label_sebelum": label_foto_sebelum, "label_sesudah": label_foto_sesudah }
    
    def _buat_baris_pengukuran_foto(self, parent, label_text):
        row_frame = ttk.Frame(parent, style="Card.TFrame")
        row_frame.pack(fill="x", pady=2, padx=5)
        ttk.Label(row_frame, text=label_text, style="Card.TLabel", width=12, anchor="w").pack(side="left", padx=(0, 5))
        entry = ttk.Entry(row_frame, width=8, font=StyleConfig.FONT_SMALL)
        entry.pack(side="left")
        label_foto = ttk.Label(row_frame, text="No File", style="Card.TLabel", font=StyleConfig.FONT_SMALL)
        btn_foto = ttk.Button(row_frame, text="📷", width=3, command=lambda lbl=label_foto: self.controller.upload_foto(lbl))
        btn_foto.pack(side="left", padx=(10, 5))
        label_foto.pack(side="left", fill="x", expand=True, padx=4)
        return entry, label_foto

    def _buat_baris_foto_upload(self, parent, label_text, row):
        ttk.Label(parent, text=label_text, style="Card.TLabel").grid(row=row, column=0, sticky="w", padx=5, pady=2)
        frame_foto = ttk.Frame(parent, style="Card.TFrame")
        frame_foto.grid(row=row, column=1, sticky="ew", padx=(20, 0), pady=2)
        label_foto = ttk.Label(frame_foto, text="No File", style="Card.TLabel", font=StyleConfig.FONT_SMALL)
        btn_foto = ttk.Button(frame_foto, text="📷 Upload Foto", width=15, command=lambda: self.controller.upload_foto(label_foto))
        btn_foto.pack(side="left")
        label_foto.pack(side="left", fill="x", expand=True, padx=10)
        return {"label_foto": label_foto}