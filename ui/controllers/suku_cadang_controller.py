# File: ui/controllers/suku_cadang_controller.py

import os
import platform
import subprocess
from tkinter import messagebox
from services import db_service

class SukuCadangController:
    def __init__(self, view, main_controller):
        self.view = view
        self.main_controller = main_controller
        self.all_data = [] 
        
        # Daftarkan diri ke sistem broadcast App agar auto-refresh
        if hasattr(self.main_controller, 'register_refresh_callback'):
            self.main_controller.register_refresh_callback(self.load_master_data)

    def load_master_data(self):
        """Broadcast Receiver: Ambil data terbaru dari DB."""
        try:
            # Ambil semua data riwayat penggantian
            self.all_data = db_service.get_all_riwayat_penggantian()
            # Terapkan filter yang sedang aktif
            self._apply_filters()
        except Exception as e:
            print(f"[SukuCadang] Gagal load data: {e}")

    def load_data(self): 
        # Alias untuk kompatibilitas pemanggilan manual dari View
        self.load_master_data()

    def on_filter_or_search_change(self, event=None):
        """Handler saat user mengetik search atau ganti filter."""
        self._apply_filters()

    def _apply_filters(self):
        """Logika inti penyaringan data."""
        search_query = self.view.get_search_text()
        filter_type = self.view.get_filter_type()
        
        filtered_list = []
        
        for item in self.all_data:
            # Ambil jenis laporan dari record database
            db_jenis = str(item.get('jenis_laporan', '')).strip()
            
            # --- 1. LOGIKA FILTER JENIS (PERBAIKAN UTAMA) ---
            match_type = True
            
            if filter_type == "Semua Jenis":
                match_type = True
                
            elif filter_type == "Laporan WRSNG":
                # Mapping: UI "Laporan WRSNG" -> DB "WRSNG"
                if db_jenis != 'WRSNG': match_type = False
                
            elif filter_type == "Accelerograph":
                if db_jenis != 'Accelerograph': match_type = False
                
            elif filter_type == "Intensitymeter":
                if db_jenis != 'Intensitymeter': match_type = False
                
            elif filter_type == "Seismograph":
                if db_jenis != 'Seismograph': match_type = False
            
            else:
                # Fallback untuk tipe lain
                if db_jenis != filter_type: match_type = False
            
            if not match_type:
                continue # Skip jika jenis laporan tidak cocok

            # --- 2. LOGIKA SEARCH ---
            if search_query:
                # Cari di semua kolom teks yang relevan
                blob = (
                    f"{item.get('nama_alat', '')} "
                    f"{item.get('sn_baru', '')} "
                    f"{item.get('lokasi', '')} "
                    f"{item.get('merk_type', '')} "
                    f"{item.get('keterangan', '')}"
                ).lower()
                
                if search_query not in blob:
                    continue # Skip jika teks tidak ditemukan
            
            # Jika lolos semua filter, masukkan ke hasil
            filtered_list.append(item)
            
        # Update tampilan tabel
        self.refresh_treeview(filtered_list)

    def refresh_treeview(self, data_list):
        """Menggambar ulang tabel."""
        tree = self.view.tree
        for item in tree.get_children():
            tree.delete(item)

        for i, item in enumerate(data_list):
            tag = "evenrow" if i % 2 == 0 else "oddrow"

            # Format tanggal sederhana (ambil YYYY-MM-DD saja)
            raw_date = item.get('tanggal', '')
            tgl = raw_date.split(' ')[0] if raw_date else "-"

            # Cek apakah PDF tersedia
            pdf_path = item.get('file_pdf_path')
            if pdf_path and os.path.exists(pdf_path):
                buka_text = "📄 Buka PDF"
            else:
                buka_text = "-"

            values = (
                i + 1,
                tgl,
                item.get('lokasi', '-'),
                item.get('nama_alat', '-'),
                item.get('merk_type', '-'),
                item.get('jumlah', 1),
                item.get('sn_baru', '-'),
                buka_text
            )
            # Gunakan laporan_id sebagai iid agar bisa di-retrieve saat diklik
            laporan_id = item.get('laporan_id')
            tree.insert("", "end", iid=laporan_id, values=values, tags=(tag,))

    def handle_tree_click(self, event):
        """Menangani klik pada tabel untuk membuka PDF."""
        region = self.view.tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        column_id = self.view.tree.identify_column(event.x)
        laporan_id = self.view.tree.identify_row(event.y)
        if not laporan_id:
            return

        # Kolom ke-8 adalah kolom aksi_buka
        if column_id == "#8":
            self.open_laporan(int(laporan_id))

    def open_laporan(self, laporan_id):
        """Membuka file PDF laporan."""
        item = next((i for i in self.all_data if i['laporan_id'] == laporan_id), None)
        if not item:
            return

        path = item.get('file_pdf_path')
        if not path or not os.path.exists(path):
            messagebox.showinfo("Draft", "Laporan ini belum di-generate PDF.\nSilakan buka dari halaman Riwayat Laporan untuk generate PDF terlebih dahulu.")
            return

        try:
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            messagebox.showerror("Error", f"Gagal membuka file: {e}")