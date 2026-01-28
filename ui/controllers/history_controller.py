# File: ui/controllers/history_controller.py

import os
import platform
import subprocess 
import datetime
from tkinter import messagebox
from services import db_service

class HistoryController:
    """Controller untuk HalamanHistory. Menangani logika data riwayat."""

    def __init__(self, view, main_controller):
        self.view = view
        self.main_controller = main_controller

        self.all_laporan_data = []
        # Placeholder text disimpan di sini untuk referensi logika pencarian
        self.search_placeholder = "Cari berdasarkan Nama, Jenis, atau ID Laporan..."

    def post_ui_creation_setup(self):
        """Dipanggil oleh View SETELAH semua widget dibuat."""
        self.load_master_data()

    def load_master_data(self):
        """
        Mengambil data terbaru dari DB via Service Layer.
        Dipanggil otomatis oleh App saat broadcast update terjadi.
        """
        try:
            print("[HistoryController] Memuat ulang data...")
            self.all_laporan_data = db_service.get_all_laporan_history()
            self.refresh_treeview(self.all_laporan_data)
        except Exception as e:
            print(f"[HistoryError] Gagal load data: {e}")

    def load_data_into_ui(self):
        """Interface wajib untuk broadcast sistem."""
        pass

    def refresh_treeview(self, data_list):
        tree = self.view.tree
        for item in tree.get_children():
            tree.delete(item)
            
        for i, item in enumerate(data_list):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            laporan_id = item['laporan_id']
            jenis = item.get('jenis_laporan', 'Laporan')
            
            # --- LOGIKA PENAMAAN OTOMATIS (VIRTUAL FILENAME) ---
            # 1. Ambil data mentah
            pdf_path = item.get('file_pdf_path')
            lokasi_raw = item.get('display_name', 'Lokasi') # Ini berisi Kode Site atau Nama Tempat
            
            # 2. Ambil Tanggal (Format YYYY-MM-DD)
            created_at = item.get('created_at', '')
            try:
                # Ambil tanggalnya saja (YYYY-MM-DD)
                tgl_clean = created_at.split(' ')[0]
            except ValueError:
                tgl_clean = "DATE"

            # Format tanggal update dan pemeliharaan
            updated_at = item.get('updated_at', '')
            updated_str = updated_at if updated_at else "-"

            tanggal_pemeliharaan = item.get('tanggal_pemeliharaan', '')
            pemeliharaan_str = tanggal_pemeliharaan if tanggal_pemeliharaan else "-"

            # 3. Tentukan Nama Tampilan (Display Name)
            if pdf_path and os.path.exists(pdf_path):
                # KASUS A: File PDF sudah ada -> Pakai nama file aslinya
                display_name = os.path.basename(pdf_path)
                buka_text = "📄 Buka PDF"
            else:
                # KASUS B: Masih Draft -> Generate Nama Virtual yg Mirip Format PDF
                # Sanitasi nama lokasi (hilangkan spasi/karakter aneh)
                lokasi_clean = "".join([c if c.isalnum() else "_" for c in lokasi_raw])
                
                # Format: [DRAFT]_Jenis_Lokasi_Tanggal
                display_name = f"[DRAFT] {jenis}_{lokasi_clean}_{tgl_clean}"
                buka_text = "-" # Tidak bisa dibuka karena file belum ada

            edit_text = "✏️ Edit"
            
            tree.insert(
                "", "end",
                iid=laporan_id,
                values=(i + 1, display_name, jenis, pemeliharaan_str, updated_str, buka_text, edit_text),
                tags=(tag,)
            )

    # --- Search & Filter ---

    def on_search_typing(self, event=None):
        query = self.view.get_search_text()
        
        if not query:
            self.refresh_treeview(self.all_laporan_data)
            return

        filtered = [
            item for item in self.all_laporan_data
            if (query in str(item.get('display_name', '')).lower() or
                query in str(item.get('jenis_laporan', '')).lower() or
                query in str(item.get('laporan_id', '')).lower())
        ]
        self.refresh_treeview(filtered)

    def on_filter_select(self, event=None):
        filter_by = self.view.filter_combobox.get()
        if filter_by == "Semua Laporan":
            self.refresh_treeview(self.all_laporan_data)
        else:
            jenis_map = {
                "Laporan WRSNG": "WRSNG",
                "Accelerograph": "Accelerograph",
                "Intensitymeter": "Intensitymeter",
                "Seismograph": "Seismograph"
            }
            target_jenis = jenis_map.get(filter_by, filter_by)
            filtered = [item for item in self.all_laporan_data if item.get('jenis_laporan') == target_jenis]
            self.refresh_treeview(filtered)

    # --- Actions ---

    def handle_tree_click(self, event):
        region = self.view.tree.identify("region", event.x, event.y)
        if region != "cell": return
            
        column_id = self.view.tree.identify_column(event.x)
        laporan_id = self.view.tree.identify_row(event.y)
        if not laporan_id: return

        if column_id == "#6":
            self.open_laporan(int(laporan_id))
        elif column_id == "#7":
            self.edit_laporan(int(laporan_id))

    def open_laporan(self, laporan_id):
        item = next((i for i in self.all_laporan_data if i['laporan_id'] == laporan_id), None)
        if not item: return
            
        path = item.get('file_pdf_path')
        if not path or not os.path.exists(path):
            messagebox.showinfo("Draft", "Ini adalah draft (belum di-generate PDF).\nSilakan klik 'Edit' lalu 'Generate Laporan' untuk membuat file PDF.")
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

    def edit_laporan(self, laporan_id):
        item = next((i for i in self.all_laporan_data if i['laporan_id'] == laporan_id), None)
        if item and hasattr(self.main_controller, 'navigate_to_edit_form'):
            self.main_controller.navigate_to_edit_form(laporan_id, item['jenis_laporan'])

    def delete_laporan(self, laporan_id):
        if messagebox.askyesno("Hapus", "Yakin ingin menghapus laporan ini secara permanen?"):
            if db_service.delete_laporan_by_id(laporan_id):
                messagebox.showinfo("Sukses", "Laporan dihapus.")
                self.load_master_data()
            else:
                messagebox.showerror("Gagal", "Gagal menghapus dari database.")