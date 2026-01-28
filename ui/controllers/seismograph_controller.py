# File: ui/controllers/seismograph_controller.py

import os
import datetime
import traceback
import tkinter as tk
from tkinter import messagebox, filedialog

# --- Import Services (Backend) ---
from services import db_service
from services.generate_laporan_seismo import GenerateLaporanSeismo
from config.folder_structure import folder_structure

# --- Import Dialogs (UI Components) ---
from ui.dialogs.tambah_petugas import TambahPetugasDialog
try:
    from ui.dialogs.tambah_penggantian import TambahPenggantianDialog
except ImportError:
    TambahPenggantianDialog = None

class SeismographController:
    """
    Controller untuk Halaman Seismograph.
    Menangani logika bisnis, validasi input, dan komunikasi database.
    """
    
    def __init__(self, view, main_controller): 
        self.view = view 
        self.main_controller = main_controller 
        
        # Cache Data Master
        self.master_petugas = []
        self.master_stasiun = []
        self.master_kontak = [] 
        self.master_suku_cadang = []
        
        # State Data Laporan
        self.current_edit_id = None
        self.selected_stasiun_id = None 
        self.petugas_list = []
        self.list_penggantian_data = []

        # Inisialisasi
        self.load_master_data()
        self.reset_form_data(reset_ui=False)

    # =========================================================================
    # 1. MANAGEMENT DATA MASTER & STATE
    # =========================================================================
    def load_master_data(self):
        """Memuat data referensi dari database ke memori."""
        self.master_petugas = db_service.get_all_petugas()
        self.master_stasiun = db_service.get_all_stasiun()
        self.master_kontak = db_service.get_all_kontak()
        self.master_suku_cadang = db_service.get_all_suku_cadang()

    def load_data_into_ui(self):
        """Mengisi autocomplete dropdown dengan data master."""
        # Mapping Widget UI -> Data Master
        mapping = [
            (self.view.entry_kode_stasiun, self.master_stasiun),
            (self.view.entry_nama_stasiun, self.master_stasiun),
            (self.view.entry_kontak_person, self.master_kontak),
            (self.view.entry_kontak_hp, self.master_kontak)
        ]
        for widget, data in mapping:
            if hasattr(widget, 'set_options'):
                widget.set_options(data)

    def reset_form_data(self, reset_ui=True):
        """Mereset state controller dan membersihkan UI."""
        self.petugas_list = [] 
        self.list_penggantian_data = []
        self.current_edit_id = None 
        self.selected_stasiun_id = None
        
        if reset_ui and hasattr(self.view, 'reset_ui_fields'):
            self.view.reset_ui_fields()
            self._refresh_tables()

    def _refresh_tables(self):
        """Helper untuk refresh tabel UI."""
        if hasattr(self.view, 'refresh_tabel_petugas'):
            self.view.refresh_tabel_petugas(self.petugas_list)
        if hasattr(self.view, 'refresh_tabel_penggantian'):
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

    # =========================================================================
    # 2. EVENT HANDLERS (AUTOCOMPLETE)
    # =========================================================================
    def _on_stasiun_selected(self, data):
        """Handler saat user memilih stasiun dari dropdown."""
        if not data: return
        self.selected_stasiun_id = data.get('stasiun_id')
        
        # --- HELPER: Set Value Aman (Fix Crash NoneType) ---
        def set_val(widget, value):
            # Pastikan value tidak None
            if value is None: value = ""
            val_str = str(value)

            if hasattr(widget, 'set_value'): 
                widget.set_value(val_str)
            elif hasattr(widget, 'delete'): 
                widget.delete(0, tk.END)
                widget.insert(0, val_str)
        # ---------------------------------------------------

        set_val(self.view.entry_kode_stasiun, data.get('kode_stasiun'))
        set_val(self.view.entry_nama_stasiun, data.get('nama_stasiun'))
        set_val(self.view.entry_nama_upt, data.get('nama_upt'))
        
        # Koordinat & Tgl Instalasi
        self.view.entry_koordinat.delete(0, tk.END)
        self.view.entry_koordinat.insert(0, data.get('koordinat') or '')
        self.view.entry_koordinat.config(foreground='black')

        self.view.entry_tgl_instalasi.delete(0, tk.END)
        self.view.entry_tgl_instalasi.insert(0, data.get('tgl_instalasi') or '')
        self.view.entry_tgl_instalasi.config(foreground='black')

        # RichText & Combo
        self.view.text_alamat.set_content(data.get('alamat') or '')
        self.view.combo_status_stasiun.set(data.get('status_stasiun') or 'Aktif')
        
        # Kontak
        set_val(self.view.entry_kontak_person, data.get('nama_kontak'))
        set_val(self.view.entry_kontak_hp, data.get('no_hp'))

    def _on_kontak_person_selected(self, data):
        if data and data.get('no_hp'):
            self.view.entry_kontak_hp.set_value(data['no_hp'])

    def _on_kontak_hp_selected(self, data):
        if data and data.get('nama_kontak'):
            self.view.entry_kontak_person.set_value(data['nama_kontak'])

    # =========================================================================
    # 3. FITUR TAMBAHAN (PETUGAS, PENGGANTIAN, FOTO)
    # =========================================================================
    def tambah_petugas(self):
        dialog = TambahPetugasDialog(self.view, master_list=self.master_petugas)
        if not dialog.petugas_baru: return

        p_baru = dialog.petugas_baru
        if not p_baru.get("nama"):
            messagebox.showwarning("Warning", "Nama petugas wajib diisi.")
            return

        # Simpan ke DB (atau get existing)
        p_db = db_service.add_petugas(p_baru["nama"], p_baru.get("nip"))
        if not p_db:
            messagebox.showerror("Error", "Gagal menyimpan petugas.")
            return

        # Cek Duplikasi di List Lokal
        if any(p['petugas_id'] == p_db['petugas_id'] for p in self.petugas_list):
            messagebox.showinfo("Info", "Petugas sudah ada di daftar.")
            return

        self.petugas_list.append(p_db)
        self.view.refresh_tabel_petugas(self.petugas_list)
        
        # Broadcast jika ini petugas baru di master
        if not any(p['petugas_id'] == p_db['petugas_id'] for p in self.master_petugas):
            if hasattr(self.main_controller, 'broadcast_master_data_update'):
                self.main_controller.broadcast_master_data_update()

    def hapus_petugas(self):
        sel = self.view.tabel_petugas.selection()
        if not sel: return
        idx = self.view.tabel_petugas.index(sel[0])
        self.petugas_list.pop(idx)
        self.view.refresh_tabel_petugas(self.petugas_list)

    def tambah_penggantian_alat(self):
        if not TambahPenggantianDialog: return
        dialog = TambahPenggantianDialog(self.view, master_list=self.master_suku_cadang)
        if dialog.penggantian_baru:
            self.list_penggantian_data.append(dialog.penggantian_baru)
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

    def hapus_penggantian_alat(self):
        sel = self.view.tabel_penggantian.selection()
        if not sel: return
        idx = self.view.tabel_penggantian.index(sel[0])
        if messagebox.askyesno("Konfirmasi", "Hapus item penggantian ini?"):
            self.list_penggantian_data.pop(idx)
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

    def upload_foto(self, target_label):
        path = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.jpeg *.png")])
        if path:
            target_label.config(text=os.path.basename(path))
            target_label.file_path = path

    # =========================================================================
    # 4. LOGIKA UTAMA: SIMPAN & GENERATE
    # =========================================================================
    def _resolve_station_id(self, kode, nama):
        """Mencari ID stasiun. Jika tidak ada, buat baru otomatis."""
        kode = kode.strip()
        nama = nama.strip()
        if not kode: return None

        # 1. Cek Cache
        for s in self.master_stasiun:
            if s['kode_stasiun'].lower() == kode.lower():
                return s['stasiun_id']

        # 2. Cek DB & Create New (Atomic operation di service)
        print(f"[Seismo] Resolving station: {kode}")
        added, s_data = db_service.add_stasiun_if_not_exist(kode, nama)
        if s_data:
            return s_data['stasiun_id']
        
        return None

    def _process_and_save(self, generate_pdf=False):
        """Orkestrator penyimpanan data."""
        # 1. Collect Data
        payload = self._collect_all_data_from_ui()
        if not payload: return 

        # 2. Prepare Output Path (If PDF)
        output_path = ""
        if generate_pdf:
            output_path = self._get_pdf_output_path()
            if not output_path: return

        try:
            # 3. Resolve Station ID
            final_stasiun_id = self.selected_stasiun_id
            # Jika user mengetik manual (bukan pilih dropdown), resolve ID-nya
            if not final_stasiun_id:
                final_stasiun_id = self._resolve_station_id(
                    payload['info_stasiun']['kode_stasiun'],
                    payload['info_stasiun']['nama_stasiun']
                )

            if not final_stasiun_id:
                messagebox.showwarning("Gagal", "Gagal memproses ID Stasiun. Pastikan kode stasiun valid.")
                return

            # 4. Save to DB
            laporan_id = None
            if self.current_edit_id:
                print(f"[Seismo] Updating ID: {self.current_edit_id}")
                success, res = db_service.update_laporan_seismo(self.current_edit_id, payload, final_stasiun_id)
                if success: laporan_id = self.current_edit_id
            else:
                print("[Seismo] Saving New Laporan...")
                success, res = db_service.save_laporan_seismo(payload, final_stasiun_id)
                if success: laporan_id = res

            if not success:
                raise Exception(f"Database Error: {res}")

            # 5. Generate PDF
            if generate_pdf:
                gen = GenerateLaporanSeismo(output_path, payload)
                if gen.generate():
                    db_service.update_laporan_pdf_path(laporan_id, output_path)
                    messagebox.showinfo("Sukses", f"Laporan PDF berhasil dibuat.")
                else:
                    messagebox.showwarning("Info", "Data tersimpan, tapi PDF gagal dibuat.")
            else:
                messagebox.showinfo("Sukses", "Draft Laporan tersimpan.")

            # 6. Cleanup & Broadcast
            if hasattr(self.main_controller, 'broadcast_master_data_update'):
                self.main_controller.broadcast_master_data_update()
            self.reset_form_data(reset_ui=True)

        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Error", f"Terjadi kesalahan: {e}")

    def simpan_draft(self):
        self._process_and_save(generate_pdf=False)

    def generate_laporan(self):
        self._process_and_save(generate_pdf=True)

    def _get_pdf_output_path(self):
        """Helper dialog save as."""
        kode = self.view.entry_kode_stasiun.get().strip() or "SITE"
        try:
            tgl_obj = self.view.date_pemeliharaan.get_date() 
            tgl = tgl_obj.strftime("%Y-%m-%d")
        except:
            tgl = "DATE"
        
        fname = f"Laporan_Seismo_{kode}_{tgl}.pdf"
        laporan_folder = folder_structure.get_laporan_folder("Seismograph")
        return filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialdir=str(laporan_folder),
            initialfile=fname,
            title="Simpan Laporan Seismograph"
        )

    # =========================================================================
    # 5. DATA COLLECTION (UI -> DICT)
    # =========================================================================
    def _collect_all_data_from_ui(self):
        """Mengumpulkan seluruh data dari UI menjadi dictionary terstruktur."""
        # Validasi Dasar
        if not self.view.entry_kode_stasiun.get().strip() or not self.view.entry_no_spt.get().strip():
            messagebox.showwarning("Validasi", "Kode Stasiun dan No. SPT wajib diisi.")
            return None

        # Helper clean get
        def get_clean(entry):
            val = entry.get().strip()
            # Cek placeholder (jika view menggunakan placeholder)
            if val in ["Lintang, Bujur, Elevasi", "YYYY-MM-DD"]:
                return ""
            return val

        # 1. Info Stasiun
        info_stasiun = {
            "nama_upt": self.view.entry_nama_upt.get().strip(),
            "nama_stasiun": self.view.entry_nama_stasiun.get().strip(),
            "kode_stasiun": self.view.entry_kode_stasiun.get().strip(),
            "koordinat": get_clean(self.view.entry_koordinat),
            "alamat": self.view.text_alamat.get_content(),
            "kontak_person": self.view.entry_kontak_person.get().strip(),
            "kontak_hp": self.view.entry_kontak_hp.get().strip(),
            "tgl_instalasi": get_clean(self.view.entry_tgl_instalasi),
            "status_stasiun": self.view.combo_status_stasiun.get(),
        }

        # 2. Info Tugas
        try:
            tgl_mt = self.view.date_pemeliharaan.get_date().strftime('%Y-%m-%d')
        except:
            tgl_mt = datetime.date.today().strftime('%Y-%m-%d')

        info_tugas = {
            "no_spt": self.view.entry_no_spt.get().strip(),
            "tgl_pemeliharaan": tgl_mt,
            "petugas": self.petugas_list
        }

        # 3. Kegiatan & Pengukuran
        # Handle Token PLN (Optional field)
        token_pln = ""
        if hasattr(self.view, 'entry_sisa_token'):
            token_pln = self.view.entry_sisa_token.get().strip()

        kegiatan = {
            "clean_rumput": self.view.combo_clean_rumput.get(),
            "clean_laba": self.view.combo_clean_laba.get(),
            "clean_parabola": self.view.combo_clean_parabola.get(),
            "clean_regulator": self.view.combo_clean_regulator.get(),
            "clean_baterai": self.view.combo_clean_baterai.get(),
            "data_regulator": self._collect_dynamic_list(self.view.regulator_entries, ['panel', 'baterai', 'beban']),
            "data_baterai": self._collect_dynamic_list(self.view.baterai_entries, ['entry_volt'], map_keys={'entry_volt': 'volt'}),
            "tegangan_pln": self.view.entry_tegangan_pln.get().strip(),
            "token_pln": token_pln,
            "foto_digitizer": getattr(self.view.widget_foto_digitizer["label_foto"], "file_path", ""),
            "centering_bb": self.view.combo_centering_bb.get(),
            "leveling_bb": self.view.combo_leveling_bb.get(),
            "leveling_acc": self.view.combo_leveling_acc.get(),
            "kabel": self.view.combo_kabel.get(),
        }

        # 4. Checklist & Rekomendasi
        checklist = self._collect_checklist(self.view.widgets_checklist)
        rekomendasi = {
            "rekomendasi": self.view.text_rekomendasi.get_content(),
            "catatan": self.view.text_catatan.get_content(),
        }

        return {
            "metadata": {"tipe_laporan": "Seismograph"},
            "info_stasiun": info_stasiun,
            "info_tugas": info_tugas,
            "checklist_kondisi": checklist,
            "kegiatan": kegiatan,
            "rekomendasi": rekomendasi,
            "penggantian_alat": self.list_penggantian_data
        }

    def _collect_dynamic_list(self, entries, keys, map_keys=None):
        """Mengumpulkan data dari baris input dinamis (Regulator/Baterai)."""
        result = []
        for entry_set in entries:
            item = {}
            for k in keys:
                if k in entry_set and hasattr(entry_set[k], 'get'):
                    final_key = map_keys[k] if map_keys and k in map_keys else k
                    item[final_key] = entry_set[k].get().strip()
                foto_key = f"foto_{k}".replace('entry_', '')
                if foto_key in entry_set:
                    item[f"foto_{final_key}" if map_keys else foto_key] = getattr(entry_set[foto_key], "file_path", "")
            result.append(item)
        return result

    def _collect_checklist(self, widgets):
        data = {}
        for key, w in widgets.items():
            data[key] = {
                "foto_sebelum_path": getattr(w["label_sebelum"], "file_path", ""),
                "foto_sesudah_path": getattr(w["label_sesudah"], "file_path", "")
            }
        return data

    # =========================================================================
    # 6. DATA POPULATION (DB -> UI) - Untuk Edit Mode
    # =========================================================================
    def load_data_for_edit(self, data):
        """Mengisi UI dari data dictionary (Edit Mode)."""
        try:
            self.reset_form_data(reset_ui=True)
            self.current_edit_id = data.get('laporan_id')
            self.selected_stasiun_id = data.get('stasiun_id')
            
            # 1. Stasiun Info
            self._fill_stasiun_ui(data)
            
            # 2. Tugas Info
            self.view.entry_no_spt.insert(0, data.get('no_spt_seismo', ''))
            try:
                dt = datetime.datetime.strptime(data.get('tgl_pemeliharaan', ''), '%Y-%m-%d').date()
                self.view.date_pemeliharaan.set_date(dt)
            except: pass

            self.petugas_list = data.get('petugas', [])
            self.view.refresh_tabel_petugas(self.petugas_list)

            # 3. Kegiatan (Checklist & Dynamic Lists)
            self._fill_checklist_ui(data.get('checklist_kondisi', {}))
            self._fill_kegiatan_ui(data)
            
            # 4. Penggantian
            self.list_penggantian_data = data.get('penggantian_alat', [])
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

            # 5. Rekomendasi
            self.view.text_rekomendasi.set_content(data.get('rekomendasi', ''))
            self.view.text_catatan.set_content(data.get('catatan', ''))

            msg = f"Mode Edit: {data.get('kode_site', 'Laporan')}"
            messagebox.showinfo("Loaded", msg)

        except Exception as e:
            traceback.print_exc()
            messagebox.showerror("Error Load", f"Gagal memuat data: {e}")

    def _fill_stasiun_ui(self, data):
        v = self.view
        v.entry_nama_upt.delete(0, tk.END); v.entry_nama_upt.insert(0, data.get('nama_upt') or '')
        v.entry_nama_stasiun.set_value(data.get('nama_stasiun', ''))
        v.entry_kode_stasiun.set_value(data.get('kode_stasiun', ''))
        v.text_alamat.set_content(data.get('alamat', ''))
        v.entry_kontak_person.set_value(data.get('nama_kontak', ''))
        v.entry_kontak_hp.set_value(data.get('no_hp', ''))
        v.combo_status_stasiun.set(data.get('status_stasiun', 'Aktif'))
        
        # Handle Placeholder entries
        v.entry_koordinat.delete(0, tk.END)
        v.entry_koordinat.insert(0, data.get('koordinat', ''))
        v.entry_tgl_instalasi.delete(0, tk.END)
        v.entry_tgl_instalasi.insert(0, data.get('tgl_instalasi', ''))

    def _fill_checklist_ui(self, ck_data):
        for key, w in self.view.widgets_checklist.items():
            if key in ck_data:
                item = ck_data[key]
                self._set_label_file(w["label_sebelum"], item.get('foto_sebelum_path'))
                self._set_label_file(w["label_sesudah"], item.get('foto_sesudah_path'))

    def _fill_kegiatan_ui(self, data):
        v = self.view
        # Kebersihan
        v.combo_clean_rumput.set(data.get('clean_rumput', 'Dilakukan'))
        v.combo_clean_laba.set(data.get('clean_laba', 'Dilakukan'))
        v.combo_clean_parabola.set(data.get('clean_parabola', 'Dilakukan'))
        v.combo_clean_regulator.set(data.get('clean_regulator', 'Dilakukan'))
        v.combo_clean_baterai.set(data.get('clean_baterai', 'Dilakukan'))
        
        # Kelistrikan
        v.entry_tegangan_pln.insert(0, data.get('tegangan_pln', ''))
        if hasattr(v, 'entry_sisa_token'):
            v.entry_sisa_token.insert(0, data.get('token_pln', '')) 

        # Digitizer
        self._set_label_file(v.widget_foto_digitizer["label_foto"], data.get('foto_digitizer_path'))
        v.combo_centering_bb.set(data.get('centering_bb', 'Tidak'))
        v.combo_leveling_bb.set(data.get('leveling_bb', 'Tidak'))
        v.combo_leveling_acc.set(data.get('leveling_acc', 'Tidak'))
        v.combo_kabel.set(data.get('kabel', 'Baik'))

        # Dynamic Lists
        for r in data.get('data_regulator', []):
            v.tambah_regulator_entry()
            es = v.regulator_entries[-1]
            es['panel'].insert(0, r.get('panel', ''))
            es['baterai'].insert(0, r.get('baterai', ''))
            es['beban'].insert(0, r.get('beban', ''))
            self._set_label_file(es['foto_panel'], r.get('foto_panel_path'))
            self._set_label_file(es['foto_baterai'], r.get('foto_baterai_path'))
            self._set_label_file(es['foto_beban'], r.get('foto_beban_path'))
            
        for b in data.get('data_baterai', []):
            v.tambah_baterai_entry()
            es = v.baterai_entries[-1]
            es['entry_volt'].insert(0, b.get('volt', ''))
            self._set_label_file(es['foto_volt'], b.get('foto_volt_path'))

    def _set_label_file(self, label, path):
        """Helper update label file."""
        if path and os.path.exists(path):
            label.config(text=os.path.basename(path))
            label.file_path = path
        else:
            label.config(text="No File")
            label.file_path = ""