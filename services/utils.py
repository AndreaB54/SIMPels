# File: services/utils.py
import os
import sys

def get_resource_path(relative_path):
    """
    Mengembalikan path absolut ke resource, kompatibel dengan
    mode development dan PyInstaller (_MEIPASS).
    """
    try:
        # PyInstaller membuat folder temp _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # Mode normal: gunakan path absolut dari folder root project
        # Asumsi: utils.py ada di folder 'services/', jadi root adalah parent-nya
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    return os.path.join(base_path, relative_path)

def format_rupiah(angka):
    """Contoh helper future-proof jika nanti butuh format angka."""
    return f"Rp {angka:,.0f}".replace(",", ".")