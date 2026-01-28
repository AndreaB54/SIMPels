# File: ui/controllers/preventif_controller.py

import os
import datetime
from tkinter import messagebox, filedialog

# --- Import Services (Backend) ---
from services import db_service
from services.generate_laporan_preventif import GenerateLaporanPreventif
from config.folder_structure import folder_structure

# --- Import Dialogs (UI Components) ---
from ui.dialogs.tambah_petugas import TambahPetugasDialog
try:
    from ui.dialogs.tambah_penggantian import TambahPenggantianDialog
except ImportError:
    TambahPenggantianDialog = None

class PreventifController:
    """
    Controller untuk Halaman Preventif (Accelerograph & Intensitymeter).
    Menangani logika bisnis, validasi input, dan komunikasi database.
    """
    
    def __init__(self, view, main_controller):
        self.view = view
        self.main_controller = main_controller
        
        # Cache Data Master
        self.master_petugas_list = []
        self.master_stasiun_list = []
        self.master_suku_cadang_list = []
        
        # State Form Laporan
        self.current_edit_id = None
        self.petugas_list = []
        self.list_penggantian_data = []
        self.current_report_type = "Accelerograph"
        
        # Inisialisasi Awal
        self.load_master_data()
        self.reset_form_data(reset_ui=False)

    def load_master_data(self):
        """
        Interface Broadcast: Memuat ulang data master dari DB.
        """
        self.master_petugas_list = db_service.get_all_petugas()
        self.master_stasiun_list = db_service.get_all_stasiun()
        self.master_suku_cadang_list = db_service.get_all_suku_cadang()

    def load_data_into_ui(self):
        """Mengisi opsi autocomplete di View."""
        if hasattr(self.view, 'entry_kode_site'):
            self.view.entry_kode_site.set_options(self.master_stasiun_list)
        if hasattr(self.view, 'entry_nama_site'):
            self.view.entry_nama_site.set_options(self.master_stasiun_list)

    # =========================================================================
    # 1. EVENT HANDLERS (Autocomplete & UI Logic)
    # =========================================================================
    
    def _on_kode_site_selected(self, data):
        """Auto-fill Nama Site saat Kode Site dipilih."""
        if data: 
            self.view.entry_nama_site.set_value(data.get('nama_stasiun', ''))
    
    def _on_nama_site_selected(self, data):
        """Auto-fill Kode Site saat Nama Site dipilih."""
        if data: 
            self.view.entry_kode_site.set_value(data.get('kode_stasiun', ''))

    def on_jenis_laporan_berubah(self, event=None):
        """Reset form jika jenis laporan (Accel/Intensity) berubah."""
        new_type = self.view.jenis_laporan_var.get()
        if new_type != self.current_report_type:
            self.reset_form_data(reset_ui=True)
            self.current_report_type = new_type

    def reset_form_data(self, reset_ui=True):
        """Membersihkan state controller dan UI."""
        self.petugas_list = []
        self.list_penggantian_data = []
        self.current_edit_id = None
        
        if reset_ui and hasattr(self.view, 'reset_all_fields'):
            self.view.reset_all_fields()

    # =========================================================================
    # 2. CRUD HELPER (Petugas & Penggantian)
    # =========================================================================

    def tambah_petugas(self):
        """Menambah petugas ke list sementara dan DB master jika baru."""
        dialog = TambahPetugasDialog(self.view, master_list=self.master_petugas_list)
        if dialog.petugas_baru:
            p = dialog.petugas_baru
            p_db = db_service.add_petugas(p['nama'], p.get('nip'))
            
            if not any(x['petugas_id'] == p_db['petugas_id'] for x in self.petugas_list):
                self.petugas_list.append(p_db)
                self.view.refresh_tabel_petugas(self.petugas_list)
                
                if not any(x['petugas_id'] == p_db['petugas_id'] for x in self.master_petugas_list):
                    self.main_controller.broadcast_master_data_update()

    def hapus_petugas(self):
        """Menghapus petugas dari tabel UI."""
        sel = self.view.tabel_petugas.selection()
        if sel:
            index = self.view.tabel_petugas.index(sel[0])
            self.petugas_list.pop(index)
            self.view.refresh_tabel_petugas(self.petugas_list)

    def tambah_penggantian_alat(self):
        """Menambah item penggantian suku cadang."""
        if not TambahPenggantianDialog: return
        dialog = TambahPenggantianDialog(self.view, master_list=self.master_suku_cadang_list)
        if dialog.penggantian_baru:
            self.list_penggantian_data.append(dialog.penggantian_baru)
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

    def hapus_penggantian_alat(self):
        """Menghapus item penggantian."""
        sel = self.view.tabel_penggantian.selection()
        if sel:
            index = self.view.tabel_penggantian.index(sel[0])
            self.list_penggantian_data.pop(index)
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

    def upload_foto(self, target_label):
        """Dialog upload foto sederhana."""
        path = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.jpeg *.png")])
        if path:
            target_label.config(text=os.path.basename(path))
            target_label.file_path = path

    # =========================================================================
    # 3. CORE LOGIC: COLLECT DATA
    # =========================================================================

    def _collect_data(self):
        """Mengumpulkan semua data dari widget UI menjadi dictionary."""
        # 1. Info Umum & Tanggal
        try:
            tgl_obj = self.view.date_tanggal_spt.get_date()
            tgl_db = tgl_obj.strftime('%Y-%m-%d')
        except:
            tgl_db = datetime.date.today().strftime('%Y-%m-%d')

        info_umum = {
            "tanggal_spt": tgl_db,
            "no_spt": self.view.entry_no_spt.get().strip(),
            "kode_site": self.view.entry_kode_site.get().strip(),
            "nama_site": self.view.entry_nama_site.get().strip(),
            "kerusakan": self.view.text_kerusakan.get_content(),
            "rekomendasi": self.view.text_rekomendasi.get_content(),
            "status": self.view.combo_status.get()
        }
        
        # Validasi Wajib
        if not info_umum['no_spt'] or not info_umum['kode_site']:
            messagebox.showwarning("Validasi Gagal", "Nomor SPT dan Kode Site wajib diisi!")
            return None

        # Auto-add stasiun ke master jika belum ada (Fitur Smart Save)
        db_service.add_stasiun_if_not_exist(info_umum['kode_site'], info_umum['nama_site'])

        # 2. Checklist Kondisi
        checklist = {}
        for key, w in self.view.widgets_checklist.items():
            checklist[key] = {
                "kondisi_sebelum": w["combo_sebelum"].get(),
                "foto_sebelum_path": getattr(w["label_sebelum"], "file_path", ""),
                "kondisi_sesudah": w["combo_sesudah"].get(),
                "foto_sesudah_path": getattr(w["label_sesudah"], "file_path", "")
            }

        # 3. Pelaksanaan Maintenance
        pelaksanaan = {
            "clean_env": self.view.combo_clean_env.get(),
            "clean_eq": self.view.combo_clean_eq.get(),
            "token": self.view.entry_token.get().strip(),
            "volt_sumber": self.view.entry_volt_sumber.get().strip(),
            "volt_stab": self.view.entry_volt_stab.get().strip(),
            "volt_ups": self.view.entry_volt_ups.get().strip(),
            "volt_baterai_avg": self.view.entry_volt_baterai_avg.get().strip(),
            "baterai_detail": self.view.text_baterai_detail.get_content(),
            "ketahanan_ups": self.view.combo_ketahanan_ups.get(),
            "ping_modem": self.view.combo_ping_modem.get(),
            "ping_digitizer": self.view.combo_ping_digitizer.get(),
            "ping_display": self.view.combo_ping_display.get(),
            "ping_server": self.view.combo_ping_server.get(),
            "leveling": self.view.combo_leveling.get(),
            "slmon": self.view.combo_slmon.get()
        }

        # Return Paket Lengkap
        return {
            "metadata": {"tipe_laporan": self.view.jenis_laporan_var.get()},
            "info_umum": info_umum,
            "petugas": self.petugas_list,
            "pelaksanaan": pelaksanaan,
            "checklist_kondisi": checklist,
            "penggantian_alat": self.list_penggantian_data
        }

    # =========================================================================
    # 4. AKSI: SIMPAN & GENERATE
    # =========================================================================

    def simpan_draft(self):
        """Simpan ke database saja."""
        data = self._collect_data()
        if not data: return
        
        try:
            if self.current_edit_id:
                # Mode Update
                success, result = db_service.update_laporan_preventif(self.current_edit_id, data)
            else:
                # Mode Insert Baru
                success, result = db_service.save_laporan_preventif(data)
            
            if success:
                messagebox.showinfo("Sukses", "Draft Laporan berhasil disimpan.")
                # Refresh halaman history & gallery
                self.main_controller.broadcast_master_data_update()
                self.reset_form_data(reset_ui=True)
            else:
                messagebox.showerror("Gagal", f"Gagal menyimpan ke database: {result}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Terjadi kesalahan sistem: {e}")

    def generate_laporan(self):
        """Simpan ke DB + Generate PDF."""
        data = self._collect_data()
        if not data: return
        
        # --- FIX PENAMAAN FILE OTOMATIS BERDASARKAN JENIS LAPORAN ---
        jenis_laporan = data['metadata']['tipe_laporan']
        kode_site = data['info_umum']['kode_site']
        tanggal_spt = data['info_umum']['tanggal_spt']
        
        # Format: Laporan_Jenis_KodeSite_Tanggal.pdf
        initial_file_name = f"Laporan_{jenis_laporan}_{kode_site}_{tanggal_spt}.pdf"

        # Dialog Pilih Lokasi Simpan dengan folder yang sesuai
        laporan_folder = folder_structure.get_laporan_folder(jenis_laporan)
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialdir=str(laporan_folder),
            initialfile=initial_file_name,
            title="Simpan Laporan PDF"
        )
        if not path: return
        
        try:
            # 1. Simpan DB Dulu
            if self.current_edit_id:
                success, lid = db_service.update_laporan_preventif(self.current_edit_id, data)
            else:
                success, lid = db_service.save_laporan_preventif(data)
            
            if success:
                # 2. Generate PDF
                gen = GenerateLaporanPreventif(path, data)
                if gen.generate():
                    # 3. Update Path PDF di DB
                    db_service.update_laporan_pdf_path(lid, path)
                    
                    messagebox.showinfo("Sukses", "Laporan PDF berhasil dibuat dan disimpan.")
                    self.main_controller.broadcast_master_data_update()
                    self.reset_form_data(reset_ui=True)
                else:
                    messagebox.showwarning("Peringatan", "Data tersimpan di DB, namun gagal membuat PDF.")
            else:
                messagebox.showerror("Gagal", f"Gagal menyimpan ke database: {lid}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Terjadi kesalahan sistem: {str(e)}")

    # =========================================================================
    # 5. MODE EDIT (Load Data)
    # =========================================================================

    def _get_output_path(self, mode='pdf'):
        """Helper untuk dialog 'Save As' (PDF atau JSON)."""
        # (Opsional jika ingin digunakan kembali)
        pass

    def load_data_for_edit(self, data):
        """Mengisi UI dengan data dari database untuk diedit."""
        self.reset_form_data(reset_ui=True)
        self.current_edit_id = data.get('laporan_id')
        
        # Set Jenis Laporan
        self.view.jenis_laporan_var.set(data.get('jenis_laporan', 'Accelerograph'))
        self.current_report_type = data.get('jenis_laporan', 'Accelerograph')
        
        # 1. Info Umum
        try:
            d = datetime.datetime.strptime(data.get('tanggal_spt'), '%Y-%m-%d').date()
            self.view.date_tanggal_spt.set_date(d)
        except: pass
        
        v = self.view
        v.entry_no_spt.insert(0, data.get('no_spt',''))
        v.entry_kode_site.set_value(data.get('kode_site',''))
        v.entry_nama_site.set_value(data.get('nama_site',''))
        v.text_kerusakan.set_content(data.get('kerusakan',''))
        v.text_rekomendasi.set_content(data.get('rekomendasi',''))
        v.combo_status.set(data.get('status','ON'))
        
        # 2. Petugas
        self.petugas_list = data.get('petugas', [])
        v.refresh_tabel_petugas(self.petugas_list)
        
        # 3. Penggantian Alat
        self.list_penggantian_data = data.get('penggantian_alat', [])
        v.refresh_tabel_penggantian(self.list_penggantian_data)
        
        # 4. Checklist Kondisi
        ck = data.get('checklist_kondisi', {})
        for key, w in v.widgets_checklist.items():
            if key in ck:
                w['combo_sebelum'].set(ck[key].get('kondisi_sebelum', 'Baik'))
                w['combo_sesudah'].set(ck[key].get('kondisi_sesudah', 'Baik'))
                
                # Helper set path label
                path_seb = ck[key].get('foto_sebelum_path')
                if path_seb and os.path.exists(path_seb):
                    w['label_sebelum'].config(text=os.path.basename(path_seb))
                    w['label_sebelum'].file_path = path_seb
                
                path_ses = ck[key].get('foto_sesudah_path')
                if path_ses and os.path.exists(path_ses):
                    w['label_sesudah'].config(text=os.path.basename(path_ses))
                    w['label_sesudah'].file_path = path_ses

        # 5. Pelaksanaan Maintenance (Mapping Manual)
        v.combo_clean_env.set(data.get('clean_env', 'Dilakukan'))
        v.combo_clean_eq.set(data.get('clean_eq', 'Dilakukan'))
        v.entry_token.insert(0, data.get('token', ''))
        v.entry_volt_sumber.insert(0, data.get('volt_sumber', ''))
        v.entry_volt_stab.insert(0, data.get('volt_stab', ''))
        v.entry_volt_ups.insert(0, data.get('volt_ups', ''))
        v.entry_volt_baterai_avg.insert(0, data.get('volt_baterai_avg', ''))
        v.text_baterai_detail.set_content(data.get('baterai_detail', ''))
        v.combo_ketahanan_ups.set(data.get('ketahanan_ups', 'Baik'))
        v.combo_ping_modem.set(data.get('ping_modem', 'OK'))
        v.combo_ping_digitizer.set(data.get('ping_digitizer', 'OK'))
        v.combo_ping_display.set(data.get('ping_display', 'OK'))
        v.combo_ping_server.set(data.get('ping_server', 'OK'))
        v.combo_leveling.set(data.get('leveling', 'Dilakukan'))
        v.combo_slmon.set(data.get('slmon', 'ON'))
        
        messagebox.showinfo("Mode Edit", f"Laporan {data.get('kode_site')} siap diedit.")