# File: main.py
import tkinter as tk
from tkinter import messagebox
import traceback
import sys

# Import App dan Database
try:
    from app import App
    from services import database
except ImportError as e:
    # Tangkap error jika struktur folder salah atau dependensi kurang
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Critical Error", f"Gagal memuat modul utama.\nPastikan folder 'services' dan 'ui' ada.\n\nError: {e}")
    sys.exit(1)

def main():
    """Entry point utama aplikasi."""
    try:
        # 1. Inisialisasi Database
        # Menggunakan try-except spesifik untuk DB agar user tahu jika masalahnya di data
        try:
            print("INFO: Menginisialisasi database...")
            database.init_db()
            print("INFO: Database siap.")
        except Exception as db_err:
            raise RuntimeError(f"Gagal menginisialisasi database: {db_err}")

        # 2. Jalankan Aplikasi Utama
        app = App()
        app.mainloop()

    except Exception as e:
        # Global Error Catcher: Menangkap crash tak terduga agar window error tetap muncul
        error_msg = traceback.format_exc()
        print(error_msg) # Print ke terminal untuk developer
        
        # Tampilkan popup ke user (karena console mungkin tertutup di exe)
        error_root = tk.Tk()
        error_root.withdraw()
        messagebox.showerror("Fatal Error", f"Terjadi kesalahan fatal:\n{e}\n\nLog:\n{error_msg}")
        error_root.destroy()
        sys.exit(1)

if __name__ == "__main__":
    main()