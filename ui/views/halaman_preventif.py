# File: ui/views/halaman_preventif.py

import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import os

# Import komponen-komponen lain dari project
from config.styles import StyleConfig

# --- FIX IMPORT MODUL PARENT ---
from ui import ui_components 

# Import Widget
from ui.widgets.autocomplete_entry import AutocompleteEntry

# --- FIX IMPORT CONTROLLER ---
from ui.controllers.preventif_controller import PreventifController


class HalamanPreventif(ttk.Frame):
    """View GABUNGAN untuk Laporan Accelerograph & Intensitymeter."""
    
    def __init__(self, parent, controller):
        """Inisialisasi HalamanPreventif."""
        super().__init__(parent, style="Background.TFrame")
        self.main_controller = controller 
        self.style = ttk.Style()
        
        self.controller = PreventifController(self, controller)
        ui_components.setup_locale()
        
        self.jenis_laporan_var = tk.StringVar()
        self.widgets_checklist = {} 
        
        self.buat_widgets()
        self.controller.load_data_into_ui()

    def buat_widgets(self):
        """Fungsi "Director" yang membangun dan menempatkan semua komponen UI."""
        scrollable_frame = ui_components.create_scrollable_frame(self)
        
        self.header_apk(scrollable_frame)
        self.pemilihan_laporan(scrollable_frame)
        self.informasi_tugas(scrollable_frame)
        
        # --- Section Petugas ---
        frame_petugas_container = ttk.Frame(scrollable_frame, style="Background.TFrame")
        frame_petugas_container.pack(fill="x")
        
        self.tabel_petugas = ui_components.create_petugas_section(
            frame_petugas_container, 
            self.controller, 
            show_nip=True 
        )

        self.form_checklist_kondisi(scrollable_frame)
        self.form_pelaksanaan_maintenance(scrollable_frame)
        
        # Section Penggantian Alat
        self.penggantian_alat_section(scrollable_frame)
        
        self.tombol_aksi(scrollable_frame)

    # --- HELPER KHUSUS: Label Wajib (*) ---
    def _buat_label_wajib(self, parent, text, row, col=0):
        container = ttk.Frame(parent, style="Card.TFrame")
        container.grid(row=row, column=col, sticky="w", pady=5)
        ttk.Label(container, text=text, style="Bold.TLabel").pack(side="left")
        try: bg = StyleConfig.CARD_COLOR
        except: bg = "white"
        tk.Label(container, text=" *", fg="red", bg=bg, font=("Arial", 12, "bold")).pack(side="left")

    def header_apk(self, parent):
        frame = ui_components.create_section_frame(parent, None) 
        ttk.Label(frame, text="Laporan Preventif Maintenance", font=StyleConfig.FONT_TITLE, style="Card.TLabel").pack()
        ttk.Label(frame, text="Accelerograph & Intensitymeter", font=StyleConfig.FONT_SUBTITLE, foreground="#7f8c8d", style="Card.TLabel").pack(pady=(5, 0))

    def pemilihan_laporan(self, parent):
        frame = ui_components.create_section_frame(parent, "Jenis Laporan")
        ttk.Label(frame, text="Pilih Jenis Laporan:", style="Bold.TLabel").pack(side="left", padx=(0, 20))
        combo_laporan = ttk.Combobox(frame, textvariable=self.jenis_laporan_var, values=["Accelerograph", "Intensitymeter"], state="readonly", font=StyleConfig.FONT_NORMAL)
        combo_laporan.pack(fill="x", expand=True, side="left")
        combo_laporan.bind("<<ComboboxSelected>>", self.controller.on_jenis_laporan_berubah)
        self.jenis_laporan_var.set("Accelerograph")

    # ======================================================
    # INFORMASI TUGAS
    # ======================================================
    def informasi_tugas(self, parent):
        frame = ui_components.create_section_frame(parent, "Informasi Tugas")
        frame.columnconfigure(1, weight=1)
        
        self.date_tanggal_spt = ui_components.create_datepicker_row(frame, "Tanggal Pelaksanaan", row=0)
        
        # [WAJIB] Nomor Surat Tugas (Tetap Wajib)
        self._buat_label_wajib(frame, "Nomor Surat Tugas", 1)
        self.entry_no_spt = ttk.Entry(frame, font=StyleConfig.FONT_NORMAL, width=50)
        self.entry_no_spt.grid(row=1, column=1, sticky="ew", pady=5, padx=(20, 0))
        
        # [WAJIB] Kode Site (Tetap Wajib)
        self._buat_label_wajib(frame, "Kode Site", 2)
        self.entry_kode_site = AutocompleteEntry(
            frame, master_data=[], display_key='kode_stasiun',
            on_select_callback=self.controller._on_kode_site_selected
        )
        self.entry_kode_site.grid(row=2, column=1, sticky="ew", pady=5, padx=(20, 0))

        # [WAJIB] Nama Site (Tetap Wajib)
        self._buat_label_wajib(frame, "Nama Site", 3)
        self.entry_nama_site = AutocompleteEntry(
            frame, master_data=[], display_key='nama_stasiun',
            on_select_callback=self.controller._on_nama_site_selected 
        )
        self.entry_nama_site.grid(row=3, column=1, sticky="ew", pady=5, padx=(20, 0))

        self.text_kerusakan = ui_components.create_richtext_row(frame, "Kerusakan", height=3, row=4)
        self.text_rekomendasi = ui_components.create_richtext_row(frame, "Rekomendasi", height=4, row=5)
        self.combo_status = ui_components.create_combo_row(frame, "Status", ["ON", "OFF"], row=6, label_style="Bold.TLabel")
        self.combo_status.set("ON")

    # ======================================================
    # CHECKLIST
    # ======================================================
    def form_checklist_kondisi(self, parent):
        ITEMS_CONFIG = [
            ("WRSNG", [("shelter", "Shelter"), ("sekitar_peralatan", "Sekitar Peralatan")]),
            ("Sistem Kelistrikan", [("stabilizer", "Stabilizer"), ("ups", "UPS"), ("baterai", "Baterai"), ("terminal_arrester", "Terminal Arrester"), ("lan_arrester", "LAN Arrester"), ("solar_panel", "Solar Panel"), ("regulator", "Regulator"), ("inverter", "Inverter")]),
            ("Sistem Komunikasi", [("modem_gsm", "Modem GSM"), ("antenna_yagi", "Antenna Yagi"), ("modem_vsat", "Modem VSAT"), ("antenna_vsat", "Antenna VSAT")]),
            ("Peralatan Seismik", [("sensor", "Sensor Accelerometer"), ("digitizer", "Digitizer"), ("gps", "GPS")])
        ]
        self._build_common_checklist_form(parent, "Checklist Kondisi Peralatan", self.widgets_checklist, ITEMS_CONFIG)

    # ======================================================
    # PELAKSANAAN MAINTENANCE
    # ======================================================
    def form_pelaksanaan_maintenance(self, parent):
        frame = ui_components.create_section_frame(parent, "Pelaksanaan Maintenance")
        frame.columnconfigure(1, weight=1)
        
        row_idx = 0
        def add_header(text, row):
            ttk.Label(frame, text=text, style="Bold.TLabel").grid(
                row=row, column=0, sticky="w", pady=(25, 5), columnspan=2)
            return row + 1

        row_idx = add_header("Pembersihan", row_idx)
        self.combo_clean_env = ui_components.create_combo_row(frame, "Pembersihan Lingkungan", ["Dilakukan", "Tidak Dilakukan"], row_idx); row_idx += 1
        self.combo_clean_eq = ui_components.create_combo_row(frame, "Pembersihan Peralatan", ["Dilakukan", "Tidak Dilakukan"], row_idx); row_idx += 1
        
        row_idx = add_header("Pengecekan Kelistrikan", row_idx)
        self.entry_token = ui_components.create_measurement_row(frame, "Sisa Token", "kWH", row_idx); row_idx += 1
        self.entry_volt_sumber = ui_components.create_measurement_row(frame, "Tegangan Sumber", "Volt", row_idx); row_idx += 1
        self.entry_volt_stab = ui_components.create_measurement_row(frame, "Tegangan Output Stabilizer", "Volt", row_idx); row_idx += 1
        self.entry_volt_ups = ui_components.create_measurement_row(frame, "Tegangan Output UPS", "Volt", row_idx); row_idx += 1
        self.entry_volt_baterai_avg = ui_components.create_measurement_row(frame, "Tegangan Baterai (Avg)", "Volt", row_idx); row_idx += 1
        self.text_baterai_detail = ui_components.create_richtext_row(frame, "Jumlah Baterai", height=4, row=row_idx, label_style="Card.TLabel"); row_idx += 1
        self.combo_ketahanan_ups = ui_components.create_combo_row(frame, "Ketahanan UPS", ["Baik", "Tidak Baik"], row_idx); row_idx += 1
        
        row_idx = add_header("Pengecekan Sistem Komunikasi", row_idx)
        self.combo_ping_modem = ui_components.create_combo_row(frame, "Ping IP Modem/Gateway", ["OK", "Gagal", "Tidak Ada"], row_idx); row_idx += 1
        self.combo_ping_digitizer = ui_components.create_combo_row(frame, "Ping IP Digitizer", ["OK", "Gagal", "Tidak Ada"], row_idx); row_idx += 1
        self.combo_ping_display = ui_components.create_combo_row(frame, "Ping PC Display", ["OK", "Gagal", "Tidak Ada"], row_idx); row_idx += 1
        self.combo_ping_server = ui_components.create_combo_row(frame, "Ping IP Server", ["OK", "Gagal", "Tidak Ada"], row_idx); row_idx += 1
        
        row_idx = add_header("Pengecekan Peralatan Seismik", row_idx)
        self.combo_leveling = ui_components.create_combo_row(frame, "Leveling Sensor", ["Dilakukan", "Tidak Dilakukan", "Tidak"], row_idx); row_idx += 1
        self.combo_slmon = ui_components.create_combo_row(frame, "Pengecekan SLMON Simora", ["ON", "OFF"], row_idx); row_idx += 1

    # ======================================================
    # PENGGANTIAN ALAT
    # ======================================================
    def penggantian_alat_section(self, parent):
        frame = ui_components.create_section_frame(parent, "Catatan Penggantian Alat (Suku Cadang)")
        btn_frame = ttk.Frame(frame, style="Card.TFrame")
        btn_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Button(btn_frame, text="+ Tambah Penggantian", command=self.controller.tambah_penggantian_alat, style="Accent.TButton").pack(side="left")
        ttk.Button(btn_frame, text="- Hapus Penggantian", command=self.controller.hapus_penggantian_alat, style="Danger.TButton").pack(side="left", padx=(10, 0))
        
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

    def tombol_aksi(self, parent):
        frame = ttk.Frame(parent, style="Background.TFrame")
        frame.pack(fill="x", padx=20, pady=20)
        ttk.Button(frame, text="📄 Generate Laporan", style="Success.TButton", command=self.controller.generate_laporan).pack(side="right", padx=5)
        ttk.Button(frame, text="💾 Simpan Semua Data", style="Warning.TButton", command=self.controller.simpan_draft).pack(side="right", padx=5)

    def refresh_tabel_petugas(self, petugas_list):
        ui_components.refresh_tabel_petugas_ui(self.tabel_petugas, petugas_list, show_nip=True)

    def refresh_tabel_penggantian(self, data_list):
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

    def _build_common_checklist_form(self, parent_frame, title, widget_dict, items_config):
        frame = ui_components.create_section_frame(parent_frame, title)
        frame.columnconfigure(0, weight=3); frame.columnconfigure(1, weight=2); frame.columnconfigure(2, weight=1); frame.columnconfigure(3, weight=2); frame.columnconfigure(4, weight=1)
        options = ["Baik", "Tidak Baik", "Tidak Ada"]
        row_idx = 0
        headers = ["Deskripsi", "Kondisi Sebelum", "Foto", "Kondisi Sesudah", "Foto"]
        for col, text in enumerate(headers):
            ttk.Label(frame, text=text, style="Bold.TLabel").grid(row=row_idx, column=col, sticky="w", pady=(0, 10), padx=5)
        row_idx += 1
        def add_header(text, row):
            lbl = ttk.Label(frame, text=text, style="Bold.TLabel")
            lbl.grid(row=row, column=0, columnspan=5, sticky="w", pady=(20, 5), padx=5)
            return row + 1
        w = widget_dict
        for header_text, items in items_config:
            row_idx = add_header(header_text, row_idx)
            for var_name, label_text in items:
                w[var_name] = self._buat_baris_checklist(frame, label_text, options, row_idx)
                row_idx += 1
        for item in w.values():
            item["combo_sebelum"].set("Baik")
            item["combo_sesudah"].set("Baik")

    def _buat_baris_checklist(self, parent, label_text, options, row):
        ttk.Label(parent, text=label_text, style="Card.TLabel").grid(row=row, column=0, sticky="w", padx=5, pady=2)
        combo_sebelum = ttk.Combobox(parent, values=options, state="readonly", width=12)
        combo_sebelum.grid(row=row, column=1, sticky="ew", padx=5, pady=2)
        frame_sebelum = ttk.Frame(parent, style="Card.TFrame")
        frame_sebelum.grid(row=row, column=2, sticky="ew", padx=5, pady=2)
        label_foto_sebelum = ttk.Label(frame_sebelum, text="No File", style="Card.TLabel", font=StyleConfig.FONT_SMALL)
        btn_sebelum = ttk.Button(frame_sebelum, text="📷", width=3, command=lambda: self.controller.upload_foto(label_foto_sebelum))
        btn_sebelum.pack(side="left")
        label_foto_sebelum.pack(side="left", fill="x", expand=True, padx=4)
        combo_sesudah = ttk.Combobox(parent, values=options, state="readonly", width=12)
        combo_sesudah.grid(row=row, column=3, sticky="ew", padx=5, pady=2)
        frame_sesudah = ttk.Frame(parent, style="Card.TFrame")
        frame_sesudah.grid(row=row, column=4, sticky="ew", padx=5, pady=2)
        label_foto_sesudah = ttk.Label(frame_sesudah, text="No File", style="Card.TLabel", font=StyleConfig.FONT_SMALL)
        btn_sesudah = ttk.Button(frame_sesudah, text="📷", width=3, command=lambda: self.controller.upload_foto(label_foto_sesudah))
        btn_sesudah.pack(side="left")
        label_foto_sesudah.pack(side="left", fill="x", expand=True, padx=4)
        return { "combo_sebelum": combo_sebelum, "label_sebelum": label_foto_sebelum, "combo_sesudah": combo_sesudah, "label_sesudah": label_foto_sesudah }

    def reset_all_fields(self):
        try:
            self.date_tanggal_spt.set_date(datetime.date.today()) 
            self.entry_no_spt.delete(0, tk.END)
            self.entry_kode_site.set_value("")
            self.entry_nama_site.set_value("")
            self.text_kerusakan.set_content("")
            self.text_rekomendasi.set_content("")
            self.combo_status.set("ON")
            self.refresh_tabel_petugas([]) 
            for item_widgets in self.widgets_checklist.values():
                item_widgets["combo_sebelum"].set("Baik")
                item_widgets["combo_sesudah"].set("Baik")
                item_widgets["label_sebelum"].config(text="No File")
                if hasattr(item_widgets["label_sebelum"], "file_path"): del item_widgets["label_sebelum"].file_path
                item_widgets["label_sesudah"].config(text="No File")
                if hasattr(item_widgets["label_sesudah"], "file_path"): del item_widgets["label_sesudah"].file_path
            self.combo_clean_env.set("Dilakukan")
            self.combo_clean_eq.set("Dilakukan")
            self.entry_token.delete(0, tk.END)
            self.entry_volt_sumber.delete(0, tk.END)
            self.entry_volt_stab.delete(0, tk.END)
            self.entry_volt_ups.delete(0, tk.END)
            self.entry_volt_baterai_avg.delete(0, tk.END)
            self.text_baterai_detail.set_content("")
            self.combo_ketahanan_ups.set("Baik")
            self.combo_ping_modem.set("OK")
            self.combo_ping_digitizer.set("OK")
            self.combo_ping_display.set("OK")
            self.combo_ping_server.set("OK")
            self.combo_leveling.set("Dilakukan")
            self.combo_slmon.set("ON")
            
            # Reset tabel penggantian
            self.refresh_tabel_penggantian([])
            
        except Exception as e:
            messagebox.showerror("Error", f"Gagal mereset form: {e}")