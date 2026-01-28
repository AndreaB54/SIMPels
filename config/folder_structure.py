import os
import sys  # <--- Wajib import sys
from pathlib import Path

class FolderStructure:
    """Mengelola struktur folder untuk laporan."""

    def __init__(self):
        # --- PERBAIKAN BASE DIR ---
        # Cek apakah aplikasi berjalan sebagai executable (frozen/PyInstaller)
        if getattr(sys, 'frozen', False):
            # Jika .exe, base_dir adalah lokasi file .exe itu berada
            self.base_dir = Path(sys.executable).parent
        else:
            # Jika dijalankan sebagai script .py (development),
            # ambil parent dari folder config (file ini)
            self.base_dir = Path(__file__).parent.parent
        # --------------------------

        # Folder utama untuk Laporan
        self.laporan_dir = self.base_dir / "Laporan"
        self.laporan_wrsng_dir = self.laporan_dir / "Laporan WRSNG"
        self.laporan_seismograph_dir = self.laporan_dir / "Laporan Seismograph"
        self.laporan_accelerograph_dir = self.laporan_dir / "Laporan Accelerograph"
        self.laporan_intensitymeter_dir = self.laporan_dir / "Laporan Intensitymeter"

    def create_all_folders(self):
        """Membuat semua folder yang diperlukan."""
        folders = [
            # Folder Laporan
            self.laporan_dir,
            self.laporan_wrsng_dir,
            self.laporan_seismograph_dir,
            self.laporan_accelerograph_dir,
            self.laporan_intensitymeter_dir
        ]

        for folder in folders:
            try:
                folder.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                print(f"[Error] Gagal membuat folder {folder}: {e}")

        # Print lokasi agar Anda bisa memastikan lokasinya benar
        print(f"[FolderStructure] Lokasi penyimpanan laporan: {self.laporan_dir}")
        print("[FolderStructure] Semua folder laporan telah dibuat/diverifikasi")

    def get_laporan_folder(self, jenis_laporan):
        """
        Mendapatkan folder laporan berdasarkan jenis.
        """
        mapping = {
            "WRSNG": self.laporan_wrsng_dir,
            "Seismograph": self.laporan_seismograph_dir,
            "Accelerograph": self.laporan_accelerograph_dir,
            "Intensitymeter": self.laporan_intensitymeter_dir
        }
        return mapping.get(jenis_laporan, self.laporan_dir)

# Instance global
folder_structure = FolderStructure()