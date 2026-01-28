# File: app.py

import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import os
import locale
import platform

# --- 1. Import Shared Utils (Refactor: DRY) ---
from services.utils import get_resource_path

# --- 2. Import Konfigurasi ---
try:
    from config.styles import StyleConfig
    from config.folder_structure import folder_structure
except ImportError:
    # Fallback jika config hilang, agar app tidak crash total saat start
    class StyleConfig:
        BG_COLOR = "#f0f0f0"
        SIDEBAR_COLOR = "#333333"
        CARD_COLOR = "#ffffff"
        TEXT_COLOR = "#000000"
        PRIMARY_COLOR = "#0078D7"
        DANGER_COLOR = "#E74C3C"
        FONT_FAMILY = "Segoe UI"
        FONT_NORMAL = ("Segoe UI", 10)
        FONT_BOLD = ("Segoe UI", 10, "bold")
        FONT_H2 = ("Segoe UI", 12, "bold")
        FONT_H3 = ("Segoe UI", 11, "bold")

# --- 3. Import Halaman UI ---
from ui.views.halaman_form import HalamanForm
from ui.views.halaman_history import HalamanHistory
from ui.views.halaman_history_alat import HalamanHistoryAlat
from ui.views.halaman_preventif import HalamanPreventif
from ui.views.halaman_seismograph import HalamanSeismograph
from ui.views.halaman_gallery import HalamanGallery
from ui.views.halaman_about import HalamanAbout

# --- 4. Import Services ---
from services import db_service 

# --- Setup Locale ---
def setup_app_locale():
    try:
        # Coba set locale ke Indonesia untuk format tanggal/mata uang
        locale.setlocale(locale.LC_TIME, "id_ID.utf8")
    except locale.Error:
        try:
            locale.setlocale(locale.LC_TIME, "id_ID")
        except locale.Error:
            # Fallback diam-diam, gunakan default sistem
            pass

setup_app_locale()


class App(tk.Tk):
    """
    Kelas Aplikasi Utama (Root Window).
    Mengatur jendela utama, layout, style, dan navigasi halaman.
    """

    # Struktur Navigasi
    PAGES = [
        {
            "name": "Laporan Preventif",
            "icon": "🔧",
            "sub_pages": [
                {"class": HalamanForm, "name": "WRS NG", "icon": "📝"},
                {"class": HalamanPreventif, "name": "Accelero/Intensity", "icon": "🌍"},
                {"class": HalamanSeismograph, "name": "Seismograph", "icon": "〰️"},
            ],
        },
        {"class": HalamanHistory, "name": "Riwayat Laporan", "icon": "📚"},
        {"class": HalamanHistoryAlat, "name": "Riwayat Suku Cadang", "icon": "⚙️"},
        {"class": HalamanGallery, "name": "Galeri Foto", "icon": "📷"},  
        {"class": HalamanAbout, "name": "About", "icon": "🌐"},
    ]

    def __init__(self):
        super().__init__()
        self.title("SIMPels - Sistem Informasi Manajemen Pemeliharaan Instrumen")

        # Konfigurasi Layar (Fullscreen / Zoomed)
        self._setup_window_geometry()

        # Load Icon Aplikasi
        self._setup_window_icon()

        # Buat struktur folder untuk laporan dan foto
        try:
            folder_structure.create_all_folders()
        except Exception as e:
            print(f"[App] Gagal membuat folder structure: {e}")

        # State Management
        self.controllers_list = []
        self.pages = {}
        self.refresh_callbacks = []

        # Inisialisasi UI
        self.setup_styles()
        self.create_widgets()

    def _setup_window_geometry(self):
        """Mengatur ukuran dan state window."""
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        # Default 80% layar jika tidak zoomed
        init_width = int(screen_width * 0.8)
        init_height = int(screen_height * 0.8)
        self.geometry(f"{init_width}x{init_height}")

        # Auto Maximize
        if platform.system() == "Windows":
            self.state("zoomed")
        else:
            self.attributes("-zoomed", True)

    def _setup_window_icon(self):
        """Memuat icon window dengan aman."""
        try:
            # Menggunakan get_resource_path yang sudah direfactor
            icon_path = get_resource_path(os.path.join("assets", "logo_aplikasi.png"))
            if os.path.exists(icon_path):
                app_icon = tk.PhotoImage(file=icon_path)
                self.iconphoto(False, app_icon)
        except Exception as e:
            print(f"Warning: Could not load window icon: {e}")

    def setup_styles(self):
        """Mengkonfigurasi style ttk menggunakan konfigurasi terpusat."""
        style = ttk.Style()
        
        # Panggil fungsi konfigurasi otomatis dari styles.py
        # Ini menggantikan semua definisi manual yang panjang sebelumnya
        try:
            StyleConfig.configure_ttk_theme(style)
        except AttributeError:
            print("Warning: Menggunakan fallback styles manual.")
            style.theme_use("clam")

    # --- Core Logic Methods ---

    def register_refresh_callback(self, callback_func):
        if callback_func not in self.refresh_callbacks:
            self.refresh_callbacks.append(callback_func)

    def broadcast_master_data_update(self):
        """Memberitahu seluruh komponen aplikasi untuk memuat ulang data."""
        print("[App] Broadcasting data update...")
        
        # Update Controllers Legacy
        for controller in self.controllers_list:
            if hasattr(controller, 'load_master_data'):
                try: controller.load_master_data()
                except Exception as e: print(f"Error updating master data: {e}")
            
            if hasattr(controller, 'load_data_into_ui'):
                try: controller.load_data_into_ui()
                except Exception as e: print(f"Error updating UI data: {e}")
        
        # Update Registered Callbacks
        for callback in self.refresh_callbacks:
            try: callback()
            except Exception as e: print(f"Error in refresh callback: {e}")

    def show_page(self, PageClass, is_edit=False):
        """Menampilkan halaman yang diminta."""
        if PageClass not in self.pages:
            self._create_single_page(PageClass)
        
        page = self.pages[PageClass]
        # Daftar halaman yang merupakan Formulir Input
        FORM_PAGES = [HalamanForm, HalamanPreventif, HalamanSeismograph]

        # Jika membuka halaman Form dan BUKAN mode edit -> Paksa Reset (Bersihkan)
        if not is_edit and PageClass in FORM_PAGES:
            if hasattr(page, 'controller') and hasattr(page.controller, 'reset_form_data'):
                print(f"[App] Force Reset form for {PageClass.__name__}")
                page.controller.reset_form_data(reset_ui=True)
            
        page.tkraise()

    def navigate_to_edit_form(self, laporan_id, jenis_laporan):
        """Routing cerdas untuk mode edit."""
        print(f"[App] Navigating to EDIT: ID={laporan_id}, Type={jenis_laporan}")
        
        # Mapping Jenis Laporan -> (PageClass, DB Getter Function)
        route_map = {
            "WRSNG": (HalamanForm, db_service.get_laporan_umum_for_edit),
            "Accelerograph": (HalamanPreventif, db_service.get_laporan_preventif_for_edit),
            "Intensitymeter": (HalamanPreventif, db_service.get_laporan_preventif_for_edit),
            "Seismograph": (HalamanSeismograph, db_service.get_laporan_seismo_for_edit)
        }

        if jenis_laporan not in route_map:
            messagebox.showerror("Error", f"Jenis laporan '{jenis_laporan}' tidak didukung.")
            return

        PageClass, db_function = route_map[jenis_laporan]
        
        try:
            # Pastikan halaman dibuat dulu
            if PageClass not in self.pages:
                self._create_single_page(PageClass)

            target_controller = self.pages[PageClass].controller
            data_to_edit = db_function(laporan_id)

            if data_to_edit:
                target_controller.load_data_for_edit(data_to_edit)
                self.show_page(PageClass, is_edit=True)
            else:
                messagebox.showerror("Error", "Data laporan tidak ditemukan di database.")

        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat mode edit: {e}")
            print(e)

    # --- Widget Creation Methods ---

    def create_widgets(self):
        main_container = ttk.Frame(self, style="Background.TFrame")
        main_container.pack(fill="both", expand=True)
        main_container.grid_rowconfigure(0, weight=1)
        main_container.grid_columnconfigure(1, weight=1)

        sidebar = self._create_sidebar(main_container)
        sidebar.grid(row=0, column=0, sticky="nsw")

        self.content_frame = self._create_content_frame(main_container)
        self.content_frame.grid(row=0, column=1, sticky="nsew")

        # Load Halaman Awal (About)
        DefaultPage = HalamanAbout
        self._create_single_page(DefaultPage)
        self.pages[DefaultPage].tkraise()
        
        # Lazy Load halaman sisanya agar startup cepat
        self.after(100, self._load_remaining_pages)

    def _create_single_page(self, PageClass):
        if PageClass in self.pages: return
        try:
            page = PageClass(self.content_frame, self)
            self.pages[PageClass] = page
            if hasattr(page, 'controller'):
                self.controllers_list.append(page.controller)
            page.grid(row=0, column=0, sticky="nsew")
            page.lower()
        except Exception as e:
            print(f"Error creating page {PageClass.__name__}: {e}")

    def _load_remaining_pages(self):
        """Memuat halaman di background (non-blocking)."""
        DefaultPage = HalamanAbout
        pages_to_load = []
        
        for page_info in self.PAGES:
            if "class" in page_info and page_info["class"] != DefaultPage:
                pages_to_load.append(page_info["class"])
            elif "sub_pages" in page_info:
                for sub in page_info["sub_pages"]:
                    pages_to_load.append(sub["class"])
        
        self._load_pages_sequentially(pages_to_load, 0)

    def _load_pages_sequentially(self, pages_list, index):
        if index >= len(pages_list): return
        self._create_single_page(pages_list[index])
        # Lanjut ke halaman berikutnya setelah jeda singkat (agar UI tidak freeze)
        self.after(50, lambda: self._load_pages_sequentially(pages_list, index + 1))

    def _create_content_frame(self, parent):
        frame = ttk.Frame(parent, style="Background.TFrame")
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        return frame

    def _create_sidebar(self, parent):
        sidebar = ttk.Frame(parent, style="Sidebar.TFrame", width=260)
        sidebar.pack_propagate(False) 

        # Tombol Keluar di Bawah
        exit_frame = ttk.Frame(sidebar, style="Sidebar.TFrame")
        exit_frame.pack(side="bottom", fill="x", padx=20, pady=20)
        ttk.Button(exit_frame, text="🚪  Keluar", command=self.quit, style="Exit.TButton").pack(fill="x")
        
        # Menu Atas
        top_frame = ttk.Frame(sidebar, style="Sidebar.TFrame")
        top_frame.pack(side="top", fill="x")

        # Logo
        self._render_logo(top_frame)

        # Generate Menu
        for page_info in self.PAGES:
            if "class" in page_info:
                PageClass = page_info["class"]
                btn = ttk.Button(
                    top_frame, text=f"{page_info['icon']}   {page_info['name']}",
                    command=lambda p=PageClass: self.show_page(p),
                    style="Sidebar.TButton",
                )
                btn.pack(fill="x", padx=20, pady=5)

            elif "sub_pages" in page_info:
                self._create_submenu(top_frame, page_info)
        
        return sidebar

    def _render_logo(self, parent):
        try:
            logo_path = get_resource_path(os.path.join("assets", "logo_bmkg.png"))
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                base_width = 130 
                w_percent = (base_width / float(img.size[0]))
                h_size = int((float(img.size[1]) * float(w_percent)))
                img_resized = img.resize((base_width, h_size), Image.Resampling.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(img_resized)
                
                cont = ttk.Frame(parent, style="Sidebar.TFrame")
                cont.pack(pady=(30, 10), padx=10)
                ttk.Label(cont, image=self.logo_image, style="Sidebar.TLabel").pack()
                ttk.Label(cont, text="STASIUN GEOFISIKA SLEMAN", style="Sidebar.TLabel", font=("Arial", 10, "bold"), wraplength=220, justify="center").pack(pady=(10, 0))
            else:
                ttk.Label(parent, text="BMKG\nSTASIUN GEOFISIKA SLEMAN", style="H2.TLabel", justify="center").pack(pady=30)
        except Exception:
            ttk.Label(parent, text="BMKG", style="H2.TLabel").pack(pady=30)

    def _create_submenu(self, parent, page_info):
        base_text = f"{page_info['icon']}   {page_info['name']}   ARROW"
        menu_btn = ttk.Button(
            parent, text=base_text.replace("ARROW", "▼"),
            style="Sidebar.TButton",
        )
        menu_btn.pack(fill="x", padx=20, pady=5)
        submenu_frame = ttk.Frame(parent, style="Sidebar.TFrame")
        menu_btn["command"] = lambda: self.toggle_submenu(submenu_frame, menu_btn, base_text)
        
        for sub in page_info["sub_pages"]:
            ttk.Button(
                submenu_frame, text=f"{sub['icon']}   {sub['name']}",
                command=lambda p=sub["class"]: self.show_page(p),
                style="Submenu.TButton",
            ).pack(fill="x")

    def toggle_submenu(self, frame, button, base_text):
        if frame.winfo_viewable():
            frame.pack_forget()
            button.config(text=base_text.replace("ARROW", "▼"))
        else:
            frame.pack(fill="x", after=button)
            button.config(text=base_text.replace("ARROW", "▲"))