import tkinter as tk
from tkinter import ttk
import os
import sys 
from PIL import Image, ImageTk, ImageEnhance 

# --- HELPER FUNCTION UNTUK PATH (DUPLIKASI LOKAL UNTUK MENGHINDARI ATTRIBUTE ERROR) ---
def get_resource_path(relative_path):
    """
    Dapatkan path absolut ke resource, baik saat mode development
    maupun saat sudah dibuild menjadi exe/binary (PyInstaller).
    """
    try:
        # PyInstaller stores data in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # Normal execution
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)
# --------------------------------------------------------------------------------------

class HalamanAbout(ttk.Frame):
    """
    Halaman 'About' (Tentang Aplikasi).
    Menampilkan informasi versi, deskripsi, dan pengembang dengan desain card yang lebih cantik.
    """

    def __init__(self, parent, controller):
        super().__init__(parent, style="Background.TFrame") 
        self.controller = controller
        
        # Coba import style konfigurasi; gunakan dummy jika gagal
        try:
            from config.styles import StyleConfig 
            self.cfg = StyleConfig
        except ImportError:
            self.cfg = type('DummyConfig', (object,), {
                'CARD_COLOR': 'white', 
                'FONT_TITLE': ('Segoe UI', 20, 'bold'),
                'FONT_H3': ('Segoe UI', 12, 'bold'),
                'FONT_NORMAL': ('Segoe UI', 10),
                'TEXT_COLOR': '#2c3e50'
            })() 

        # Variabel untuk menahan referensi gambar agar tidak ter-garbage-collected
        self.logo_image_ref = None 

        # Konfigurasi agar halaman mengisi seluruh ruang yang tersedia
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.create_widgets()

    def create_widgets(self):
        """Membuat dan menempatkan widget di halaman About."""

        # Frame utama (Card) di tengah
        self.card_frame = ttk.Frame(self, style="Card.TFrame", padding=(40, 40))
        # Penempatan card di grid utama (terpusat)
        self.card_frame.grid(row=0, column=0, padx=50, pady=50, sticky="")
        self.card_frame.grid_rowconfigure(0, weight=0)
        self.card_frame.grid_columnconfigure(0, weight=1)

        # Container internal untuk menahan semua konten dalam Card
        content_container = ttk.Frame(self.card_frame, style="Card.TFrame")
        content_container.pack(expand=True, fill="both")

        row_idx = 0
        
        # Memuat dan menampilkan logo
        self._load_logo(content_container, row_idx)
        row_idx += 1
        
        # Label judul aplikasi ("SIMPels")
        ttk.Label(
            content_container, 
            text="SIMPels", 
            font=self.cfg.FONT_TITLE,
            background=self.cfg.CARD_COLOR,
            foreground=self.cfg.TEXT_COLOR
        ).grid(row=row_idx, column=0, pady=(10, 0), sticky="n")
        row_idx += 1

        # Label subjudul (Nama Lengkap Aplikasi)
        ttk.Label(
            content_container, 
            text="Sistem Informasi Manajemen Pemeliharaan Instrumen", 
            font=self.cfg.FONT_H3, 
            background=self.cfg.CARD_COLOR,
            foreground=self.cfg.TEXT_COLOR
        ).grid(row=row_idx, column=0, pady=(0, 20), sticky="n")
        row_idx += 1
        
        # Deskripsi panjang aplikasi
        info_text = (
            "Aplikasi desktop ini dikembangkan untuk mendokumentasikan dan memonitor aktivitas "
            "pemeliharaan peralatan seismik dan non-seismik di lingkungan BMKG. "
            "\n"
            "SIMPels bertujuan untuk memastikan catatan rutin dan preventif tercatat secara terstruktur dan terpusat."
        )
        ttk.Label(
            content_container, 
            text=info_text, 
            style="Card.TLabel", 
            wraplength=500, 
            justify=tk.CENTER
        ).grid(row=row_idx, column=0, pady=(10, 30), padx=20, sticky="n")
        row_idx += 1
        
        # Garis pemisah horizontal
        ttk.Separator(content_container, orient="horizontal").grid(row=row_idx, column=0, sticky="ew", pady=10, padx=20)
        row_idx += 1

        # Judul bagian "PROYEK"
        ttk.Label(
            content_container,
            text="PROYEK",
            font=self.cfg.FONT_NORMAL + ('bold',),
            foreground="#0078D7", 
            background=self.cfg.CARD_COLOR
        ).grid(row=row_idx, column=0, pady=(10, 5), sticky="n")
        row_idx += 1

        # Baris detail proyek: Nama Proyek & Tahun
        ttk.Label(
            content_container,
            text="🎓  Proyek Magang (Tahun 2025)", 
            style="Card.TLabel",
            anchor="center"
        ).grid(row=row_idx, column=0, sticky="n")
        row_idx += 1
        
        # Baris detail proyek: Fakultas
        ttk.Label(
            content_container,
            text="Fakultas Teknologi Informasi", 
            style="Card.TLabel",
            anchor="center"
        ).grid(row=row_idx, column=0, sticky="n")
        row_idx += 1
        
        # Baris detail proyek: Universitas
        ttk.Label(
            content_container,
            text="Universitas Kristen Duta Wacana", 
            style="Card.TLabel",
            anchor="center"
        ).grid(row=row_idx, column=0, sticky="n")
        row_idx += 1


        # Garis pemisah horizontal
        ttk.Separator(content_container, orient="horizontal").grid(row=row_idx, column=0, sticky="ew", pady=10, padx=20)
        row_idx += 1
        
        # Judul bagian "PENGEMBANG"
        ttk.Label(
            content_container,
            text="PENGEMBANG",
            font=self.cfg.FONT_NORMAL + ('bold',),
            foreground="#27AE60", 
            background=self.cfg.CARD_COLOR
        ).grid(row=row_idx, column=0, pady=(10, 5), sticky="n")
        row_idx += 1
        
        # Baris detail pengembang: Nama
        ttk.Label(
            content_container, 
            text="👤  Andrea Marie Baikole", 
            style="Card.TLabel",
            anchor="center"
        ).grid(row=row_idx, column=0, sticky="n")
        row_idx += 1
        
        # Baris detail pengembang: Email
        ttk.Label(
            content_container, 
            text="📧  andrea.marie@ti.ukdw.ac.id", 
            style="Card.TLabel",
            anchor="center"
        ).grid(row=row_idx, column=0, sticky="n")
        row_idx += 1
        
        # Informasi versi dan hak cipta (copyright)
        ttk.Label(
            content_container, 
            text="\nVersi: 1.0 | © 2025 BMKG Stasiun Geofisika Sleman\n", 
            style="Card.TLabel", 
            font=self.cfg.FONT_NORMAL + ('italic',),
            foreground="#AAB7B8" 
        ).grid(row=row_idx, column=0, pady=(20, 0), sticky="n")
        
        
    def _load_logo(self, parent_frame, row):
        """
        Helper untuk memuat dan menampilkan logo dengan mempertahankan rasio aspek.
        Fungsi get_resource_path dipanggil sebagai fungsi global.
        """
        try:
            # Memanggil fungsi helper path
            logo_path = get_resource_path(os.path.join("assets", "logo_aplikasi.png"))
            
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(1.1) 
                
                # Menghitung dimensi baru secara proporsional untuk menghindari strech
                original_width, original_height = img.size
                aspect_ratio = original_width / original_height

                MAX_HEIGHT = 100 
                new_width = int(MAX_HEIGHT * aspect_ratio)
                new_height = MAX_HEIGHT

                MAX_WIDTH = 200 
                if new_width > MAX_WIDTH:
                    new_width = MAX_WIDTH
                    new_height = int(MAX_WIDTH / aspect_ratio)

                # Resize gambar
                img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                self.logo_image_ref = ImageTk.PhotoImage(img_resized)
                
                logo_label = ttk.Label(
                    parent_frame, 
                    image=self.logo_image_ref, 
                    style="Card.TLabel"
                )
                logo_label.grid(row=row, column=0, pady=(0, 10), sticky="s")
            else:
                # Placeholder jika gambar tidak ditemukan
                ttk.Label(
                    parent_frame, 
                    text="[LOGO APLIKASI BMKG]", 
                    font=self.cfg.FONT_H3,
                    background=self.cfg.CARD_COLOR,
                    foreground=self.cfg.TEXT_COLOR
                ).grid(row=row, column=0, pady=(0, 10), sticky="s")
                print(f"Warning: Logo not found at {logo_path} for HalamanAbout.")
                
        except Exception as e: 
            # Menampilkan error di UI jika pemuatan gambar gagal
            print(f"Error loading logo in HalamanAbout: {e}")
            ttk.Label(parent_frame, text=f"[LOGO APLIKASI BMKG (Error: {type(e).__name__})]", font=self.cfg.FONT_H3, background=self.cfg.CARD_COLOR).grid(row=row, column=0, pady=(0, 10), sticky="s")
            