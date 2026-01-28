# File: ui/controllers/form_function.py

import os
import datetime
import locale
from tkinter import messagebox, filedialog, simpledialog

# Import Services yang sudah direfactor
from services import db_service
from services.generate_laporan import GenerateLaporan
from config.folder_structure import folder_structure

# Import Dialogs
from ui.dialogs.tambah_petugas import TambahPetugasDialog
from ui.dialogs.tambah_kegiatan import DialogTambahKegiatan
try:
    from ui.dialogs.tambah_penggantian import TambahPenggantianDialog
except ImportError:
    TambahPenggantianDialog = None

class FormFunction:
    """Controller Laporan WRSNG."""
    
    def __init__(self, view, main_controller):
        self.view = view
        self.main_controller = main_controller
        
        # Cache Data Master
        self.master_petugas_list = []
        self.master_lokasi_list = []
        self.master_suku_cadang_list = []
        
        # State Laporan
        self.current_edit_id = None
        
        # Init
        self.load_master_data()
        self.reset_form_data(reset_ui=False)

    def load_master_data(self):
        """Interface Broadcast: Reload master data dari DB."""
        self.master_petugas_list = db_service.get_all_petugas()
        self.master_lokasi_list = db_service.get_all_lokasi()
        self.master_suku_cadang_list = db_service.get_all_suku_cadang()

    def load_data_into_ui(self):
        """Mengisi autocomplete lokasi."""
        if hasattr(self.view, 'entry_tempat'):
            self.view.entry_tempat.set_options(self.master_lokasi_list)

    def reset_form_data(self, reset_ui=True):
        self.petugas_list = []
        self.list_penggantian_data = []
        self.dokumentasi_peralatan_list = []
        self.dokumentasi_kegiatan_list = []
        self.path_surat_tugas = ""
        self.path_checklist_kunjungan = ""
        self.current_edit_id = None
        
        if reset_ui and hasattr(self.view, 'reset_ui_fields'):
            self.view.reset_ui_fields()

    # --- File Selection ---
    def pilih_file_surat_tugas(self):
        path = filedialog.askopenfilename(filetypes=[("PDF", "*.pdf"), ("Images", "*.jpg *.png")])
        if path:
            self.path_surat_tugas = path
            self.view.label_surat_tugas.config(text=os.path.basename(path))

    def hapus_file_surat_tugas(self):
        self.path_surat_tugas = ""
        self.view.label_surat_tugas.config(text="Tidak ada file")

    def pilih_file_checklist(self):
        path = filedialog.askopenfilename(filetypes=[("PDF", "*.pdf"), ("Images", "*.jpg *.png")])
        if path:
            self.path_checklist_kunjungan = path
            self.view.label_checklist.config(text=os.path.basename(path))

    def hapus_file_checklist(self):
        self.path_checklist_kunjungan = ""
        self.view.label_checklist.config(text="Tidak ada file")

    # --- CRUD Petugas ---
    def tambah_petugas(self):
        dialog = TambahPetugasDialog(self.view, master_list=self.master_petugas_list)
        if dialog.petugas_baru:
            p = dialog.petugas_baru
            # Simpan ke Master Petugas
            p_db = db_service.add_petugas(p['nama'], p.get('nip'))
            
            # Cek duplikasi di laporan saat ini
            if not any(x['petugas_id'] == p_db['petugas_id'] for x in self.petugas_list):
                self.petugas_list.append(p_db)
                self.view.refresh_tabel_petugas(self.petugas_list)
                
                # Broadcast jika petugas ini baru di master
                if not any(x['petugas_id'] == p_db['petugas_id'] for x in self.master_petugas_list):
                    self.main_controller.broadcast_master_data_update()

    def hapus_petugas(self):
        sel = self.view.tabel_petugas.selection()
        if sel:
            idx = self.view.tabel_petugas.index(sel[0])
            self.petugas_list.pop(idx)
            self.view.refresh_tabel_petugas(self.petugas_list)

    # --- CRUD Kegiatan & Penggantian ---
    def tambah_kegiatan(self):
        def cb(data):
            if data: self.view.tambah_kegiatan_ui(data['title'], data.get('description_data'))
        DialogTambahKegiatan(self.view, cb)

    def tambah_penggantian_alat(self):
        if not TambahPenggantianDialog: return
        dialog = TambahPenggantianDialog(self.view, master_list=self.master_suku_cadang_list)
        if dialog.penggantian_baru:
            self.list_penggantian_data.append(dialog.penggantian_baru)
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

    def hapus_penggantian_alat(self):
        sel = self.view.tabel_penggantian.selection()
        if sel:
            idx = self.view.tabel_penggantian.index(sel[0])
            self.list_penggantian_data.pop(idx)
            self.view.refresh_tabel_penggantian(self.list_penggantian_data)

    # --- Dokumentasi ---
    def tambah_dokumentasi_gambar(self, list_key, table_widget):
        target_list = getattr(self, list_key)
        path = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.png")])
        if path:
            # FIX: Key di sini adalah 'title', pastikan konsisten dengan view
            judul = simpledialog.askstring("Judul", "Judul Gambar:", parent=self.view) or os.path.basename(path)
            target_list.append({"path": path, "title": judul})
            self.view.refresh_tabel_dokumentasi(target_list, table_widget)

    def hapus_dokumentasi_gambar(self, list_key, table_widget):
        target_list = getattr(self, list_key)
        sel = table_widget.selection()
        if sel:
            idx = table_widget.index(sel[0])
            target_list.pop(idx)
            self.view.refresh_tabel_dokumentasi(target_list, table_widget)

    # --- Save & Generate Logic ---
    def _collect_data(self):
        # 1. Simpan Lokasi Baru ke Master
        lokasi = self.view.entry_tempat.get().strip()
        if lokasi:
            db_service.add_lokasi(lokasi)

        # 2. Format Tanggal
        try:
            date_obj = self.view.date_waktu.get_date()
            raw_date = date_obj.strftime("%Y-%m-%d")
            fmt_date = date_obj.strftime("%A, %d %B %Y")
        except:
            raw_date = datetime.date.today().strftime("%Y-%m-%d")
            fmt_date = raw_date

        # 3. Ambil Kegiatan dari UI
        kegiatan_list = []
        for note in getattr(self.view, 'maintenance_notes', []):
            kegiatan_list.append({'title': note.title, 'description': note.editor.get_content()})

        return {
            'nomor_surat': self.view.entry_surat.get().strip(),
            'kegiatan_utama': self.view.entry_kegiatan.get().strip(),
            'tempat': lokasi,
            'waktu': fmt_date,
            'raw_date': raw_date,
            'petugas': self.petugas_list,
            'kegiatan_pemeliharaan': kegiatan_list,
            'penggantian_alat': self.list_penggantian_data,
            'dokumentasi_peralatan': self.dokumentasi_peralatan_list,
            'dokumentasi_kegiatan': self.dokumentasi_kegiatan_list,
            'file_surat_tugas': self.path_surat_tugas,
            'file_checklist_kunjungan': self.path_checklist_kunjungan
        }

    def simpan_draft(self):
        data = self._collect_data()
        if not data['nomor_surat']:
            messagebox.showwarning("Warning", "Nomor surat wajib diisi")
            return

        try:
            if self.current_edit_id:
                res = db_service.update_laporan_umum(self.current_edit_id, data)
            else:
                res = db_service.save_laporan_umum(data)
            
            if res:
                messagebox.showinfo("Sukses", "Data tersimpan.")
                self.main_controller.broadcast_master_data_update()
                self.reset_form_data(reset_ui=True)
        except Exception as e:
            messagebox.showerror("Error", f"Gagal simpan: {e}")

    def generate_laporan_pdf(self):
        data = self._collect_data()
        if not data['nomor_surat']: 
            return messagebox.showwarning("Warning", "Nomor surat wajib diisi")

        # --- FIX: GENERATE NAMA FILE OTOMATIS ---
        try:
            # Ambil Tempat & Tanggal
            tempat_raw = data.get('tempat', 'Lokasi')
            tgl_raw = data.get('raw_date', 'DATE')
            
            # Sanitasi nama file (ganti spasi dgn _, hapus karakter aneh)
            tempat_clean = "".join([c if c.isalnum() else "_" for c in tempat_raw])
            
            # Format: Laporan_WRSNG_Jakarta_2023-10-27.pdf
            default_filename = f"Laporan_WRSNG_{tempat_clean}_{tgl_raw}.pdf"
        except:
            default_filename = "Laporan_WRSNG.pdf"

        # Buka dialog save dengan initialfile dan initialdir
        laporan_folder = folder_structure.get_laporan_folder("WRSNG")
        save_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialdir=str(laporan_folder),
            initialfile=default_filename,
            title="Simpan Laporan PDF"
        )
        
        if not save_path: return

        try:
            # Simpan DB dulu
            if self.current_edit_id:
                success, lid = db_service.update_laporan_umum(self.current_edit_id, data)
            else:
                success, lid = db_service.save_laporan_umum(data)
            
            if success:
                gen = GenerateLaporan(save_path, data)
                if gen.generate():
                    db_service.update_laporan_pdf_path(lid, save_path)
                    messagebox.showinfo("Sukses", "PDF Berhasil dibuat.")
                    self.main_controller.broadcast_master_data_update()
                    self.reset_form_data(reset_ui=True)
                else:
                    messagebox.showwarning("Warning", "DB Tersimpan, PDF Gagal.")
        except Exception as e:
            messagebox.showerror("Error", f"Terjadi kesalahan: {e}")

    def load_data_for_edit(self, data):
        self.reset_form_data(reset_ui=True)
        self.current_edit_id = data.get('laporan_id')
        
        v = self.view
        v.entry_surat.insert(0, data.get('nomor_surat', ''))
        v.entry_kegiatan.insert(0, data.get('kegiatan_utama', ''))
        v.entry_tempat.set_value(data.get('tempat', ''))
        
        try:
            d = datetime.datetime.strptime(data.get('raw_date'), '%Y-%m-%d').date()
            v.date_waktu.set_date(d)
        except: pass

        self.path_surat_tugas = data.get('file_surat_tugas_path', '')
        self.path_checklist_kunjungan = data.get('file_checklist_path', '')
        v.label_surat_tugas.config(text=os.path.basename(self.path_surat_tugas) if self.path_surat_tugas else "Tidak ada file")
        v.label_checklist.config(text=os.path.basename(self.path_checklist_kunjungan) if self.path_checklist_kunjungan else "Tidak ada file")

        self.petugas_list = data.get('petugas', [])
        v.refresh_tabel_petugas(self.petugas_list)
        
        self.list_penggantian_data = data.get('penggantian_alat', [])
        v.refresh_tabel_penggantian(self.list_penggantian_data)
        
        self.dokumentasi_peralatan_list = data.get('dokumentasi_peralatan', [])
        v.refresh_tabel_dokumentasi(self.dokumentasi_peralatan_list, v.tabel_peralatan)
        
        self.dokumentasi_kegiatan_list = data.get('dokumentasi_kegiatan', [])
        v.refresh_tabel_dokumentasi(self.dokumentasi_kegiatan_list, v.tabel_kegiatan)

        for k in data.get('kegiatan_pemeliharaan', []):
            v.tambah_kegiatan_ui(k.get('title'), k.get('description'))
            
        messagebox.showinfo("Edit Mode", "Data laporan dimuat.")