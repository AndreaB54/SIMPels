# File: config/styles.py

import platform
from tkinter import ttk

class StyleConfig:
    """
    Pusat konfigurasi tema aplikasi.
    Menangani warna dan font secara dinamis berdasarkan Sistem Operasi.
    """

    # --- 1. Color Palette (Sentralisasi Warna) ---
    BG_COLOR = "#F0F1F3"          # Background utama (Abu-abu sangat muda)
    SIDEBAR_COLOR = "#FFFFFF"     # Sidebar putih bersih
    CARD_COLOR = "#FFFFFF"        # Warna kartu/kontainer
    TEXT_COLOR = "#2C3E50"        # Text hampir hitam (Midnight Blue)
    
    # Semantic Colors (Warna dengan arti)
    PRIMARY_COLOR = "#0078D7"     # Biru Utama (BMKG Blue style)
    PRIMARY_HOVER = "#005A9E"     # Biru lebih gelap untuk hover
    
    DANGER_COLOR = "#E74C3C"      # Merah (Hapus/Error)
    DANGER_HOVER = "#C0392B"
    
    SUCCESS_COLOR = "#27AE60"     # Hijau (Simpan/Sukses)
    SUCCESS_HOVER = "#229954"
    
    WARNING_COLOR = "#F39C12"     # Oranye (Edit/Peringatan)
    WARNING_HOVER = "#D68910"
    
    TOOLBAR_BG = "#EAEAEA"        # Background tombol toolbar kecil
    TOOLBAR_HOVER = "#D5D5D5"

    # --- 2. Typography (Cross-Platform Fonts) ---
    # Deteksi OS untuk memilih font terbaik
    _system = platform.system()
    
    if _system == "Windows":
        FONT_FAMILY = "Segoe UI"
    elif _system == "Darwin": # macOS
        FONT_FAMILY = "San Francisco" # atau Helvetica Neue
    else: # Linux
        FONT_FAMILY = "FreeSans" # atau Helvetica/Arial
        
    # Fallback aman jika font sistem tidak terdeteksi
    # Tuple format: (Family, Size, Weight)
    FONT_NORMAL = (FONT_FAMILY, 10)
    FONT_BOLD = (FONT_FAMILY, 10, "bold")
    FONT_TITLE = (FONT_FAMILY, 20, "bold")
    FONT_SUBTITLE = (FONT_FAMILY, 12)
    
    # Heading Styles
    FONT_H1 = (FONT_FAMILY, 16, "bold")
    FONT_H2 = (FONT_FAMILY, 12, "bold")
    FONT_H3 = (FONT_FAMILY, 11, "bold")
    
    FONT_SMALL = (FONT_FAMILY, 9)

    # --- 3. Helper Method (Opsional) ---
    @classmethod
    def configure_ttk_theme(cls, style_instance: ttk.Style):
        """
        Menerapkan tema secara terpusat. 
        Dapat dipanggil dari app.py untuk mengurangi kode boilerplate di sana.
        """
        # Pilih tema dasar terbaik berdasarkan OS
        available_themes = style_instance.theme_names()
        if "clam" in available_themes:
            style_instance.theme_use("clam")
        elif "alt" in available_themes:
            style_instance.theme_use("alt")
        
        # Mapping Style Name -> Configuration Dict
        styles = {
            ".": {"font": cls.FONT_NORMAL, "background": cls.BG_COLOR},
            
            # Containers
            "Background.TFrame": {"background": cls.BG_COLOR},
            "Sidebar.TFrame": {"background": cls.SIDEBAR_COLOR},
            "Card.TFrame": {"background": cls.CARD_COLOR},
            "Entry.TFrame": {"background": cls.CARD_COLOR}, # Wrapper untuk entry
            
            # Labels
            "TLabel": {"background": cls.BG_COLOR, "foreground": cls.TEXT_COLOR},
            "Sidebar.TLabel": {"background": cls.SIDEBAR_COLOR, "foreground": cls.TEXT_COLOR},
            "Card.TLabel": {"background": cls.CARD_COLOR, "foreground": cls.TEXT_COLOR},
            "Bold.TLabel": {"font": cls.FONT_BOLD, "background": cls.CARD_COLOR},
            "H2.TLabel": {"font": cls.FONT_H2, "background": cls.SIDEBAR_COLOR},
            "H3.TLabel": {"font": cls.FONT_H3, "background": cls.CARD_COLOR},
            
            # Buttons (Base Config)
            "Accent.TButton": {"font": cls.FONT_BOLD, "foreground": "white", "background": cls.PRIMARY_COLOR},
            "Danger.TButton": {"font": cls.FONT_BOLD, "foreground": "white", "background": cls.DANGER_COLOR},
            "Success.TButton": {"font": cls.FONT_H3, "foreground": "white", "background": cls.SUCCESS_COLOR},
            "Warning.TButton": {"font": cls.FONT_H3, "foreground": "white", "background": cls.WARNING_COLOR},
            "Toolbar.TButton": {"font": cls.FONT_SMALL, "padding": 2, "relief": "flat", "background": cls.TOOLBAR_BG},
            "Exit.TButton": {"anchor": "center", "padding": 10, "font": (cls.FONT_FAMILY, 11)},
            
            # Sidebar Navigation Button
            "Sidebar.TButton": {
                "font": (cls.FONT_FAMILY, 12), 
                "padding": (15, 10), 
                "relief": "flat",
                "background": cls.SIDEBAR_COLOR, 
                "foreground": cls.TEXT_COLOR, 
                "anchor": "w"
            },
            "Submenu.TButton": {
                "font": (cls.FONT_FAMILY, 11), 
                "padding": (35, 8), 
                "relief": "flat",
                "background": cls.SIDEBAR_COLOR, 
                "foreground": cls.TEXT_COLOR, 
                "anchor": "w"
            }
        }

        # Apply Configurations
        for style_name, options in styles.items():
            style_instance.configure(style_name, **options)

        # Apply Hover Maps (Interaktivitas)
        cls._apply_maps(style_instance)

    @classmethod
    def _apply_maps(cls, style):
        """Internal helper untuk mapping state (Hover/Active)."""
        style.map("Sidebar.TButton", background=[("active", cls.BG_COLOR)])
        style.map("Submenu.TButton", background=[("active", cls.BG_COLOR)])
        
        style.map("Accent.TButton", background=[("active", cls.PRIMARY_HOVER)])
        style.map("Danger.TButton", background=[("active", cls.DANGER_HOVER)])
        style.map("Success.TButton", background=[("active", cls.SUCCESS_HOVER)])
        style.map("Warning.TButton", background=[("active", cls.WARNING_HOVER)])
        
        style.map("Toolbar.TButton", background=[("active", cls.TOOLBAR_HOVER)])
        style.map("Exit.TButton", background=[('active', cls.DANGER_COLOR)], foreground=[('active', 'white')])