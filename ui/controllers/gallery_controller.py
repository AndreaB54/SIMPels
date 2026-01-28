# File: ui/controllers/gallery_controller.py

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import os
import threading
import queue
import math
from services import db_service
from config.styles import StyleConfig

class GalleryController:
    """
    Controller Galeri dengan Background Threading.
    """
    
    def __init__(self, view, app_controller):
        self.view = view
        self.app_controller = app_controller
        
        self.all_photos = []  
        self.filtered_photos = [] 
        
        self.current_page = 1
        self.items_per_page = 12 
        self.total_pages = 1
        
        self.pil_cache = {}       
        self.tk_image_cache = {}  
        self.img_queue = queue.Queue() 
        self.stop_event = threading.Event() 
        self.card_widgets = {}    
        
        self.search_timer = None
        self._queue_loop_running = False

    def load_master_data(self):
        print("[GalleryController] Memuat ulang foto dari DB...")
        try:
            self.all_photos = db_service.get_all_photos()
            self._apply_filters_now()
        except Exception as e:
            print(f"[Gallery Error] Gagal memuat data: {e}")
            
        if not self._queue_loop_running:
            self._check_queue()

    def load_data_into_ui(self):
        pass

    # --- Event Handlers ---

    def on_search(self, event=None):
        if self.search_timer:
            self.view.after_cancel(self.search_timer)
        self.search_timer = self.view.after(500, self._apply_filters_now)
    
    def on_filter_change(self, event=None):
        self._apply_filters_now()
        
    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self._render_gallery()

    def next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self._render_gallery()
    
    # --- Core Logic ---

    def _apply_filters_now(self):
        """Melakukan filtering data (KATEGORI DIHAPUS)."""
        self.stop_event.set()
        
        # Ambil input
        if hasattr(self.view, 'search_var'):
            search_text = self.view.search_var.get().lower().strip()
            if search_text == "cari foto...": search_text = ""
        else:
            search_text = ""
        
        jenis_ui = self.view.jenis_var.get()
        
        # Mulai filter dari semua data
        results = self.all_photos
        
        # 1. Filter Jenis Laporan
        if jenis_ui != "Semua":
            results = [p for p in results if p['jenis_laporan'] == jenis_ui]
            
        # 2. Filter Search Text
        if search_text:
            results = [
                p for p in results 
                if search_text in (str(p.get('keterangan','')) + str(p.get('lokasi',''))).lower()
            ]
            
        self.filtered_photos = results
        
        # Hitung Halaman
        self.total_pages = math.ceil(len(results) / self.items_per_page)
        if self.total_pages < 1: self.total_pages = 1
        
        self.current_page = 1
        if hasattr(self.view, 'update_info_label'):
            self.view.update_info_label(len(results))
        
        self._render_gallery()

    def _render_gallery(self):
        for widget in self.view.grid_frame.winfo_children():
            widget.destroy()
        self.card_widgets.clear()
        
        if not self.filtered_photos:
            tk.Label(self.view.grid_frame, text="📭 Tidak ada foto yang cocok", bg="white", fg="#999").pack(pady=50)
            return

        start_idx = (self.current_page - 1) * self.items_per_page
        end_idx = start_idx + self.items_per_page
        page_photos = self.filtered_photos[start_idx:end_idx]
        
        content_frame = tk.Frame(self.view.grid_frame, bg="white")
        content_frame.pack(fill="both", expand=True)
        cols = 3
        
        for idx, photo in enumerate(page_photos):
            row = idx // cols
            col = idx % cols
            
            raw_path = photo.get('file_path', '')
            path = os.path.abspath(raw_path) if raw_path else ""
            
            if path in self.tk_image_cache:
                card = self._build_ui(content_frame, photo, self.tk_image_cache[path])
            else:
                card, img_lbl = self._build_ui(content_frame, photo, is_loading=True)
                self.card_widgets[idx] = img_lbl
            
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

        for i in range(cols):
            content_frame.grid_columnconfigure(i, weight=1)
            
        self._render_pagination_controls()

        self.stop_event.clear()
        threading.Thread(target=self._background_loader, args=(page_photos,), daemon=True).start()

    def _render_pagination_controls(self):
        pag_frame = tk.Frame(self.view.grid_frame, bg="white", pady=15)
        pag_frame.pack(fill="x")
        
        state_prev = "normal" if self.current_page > 1 else "disabled"
        tk.Button(pag_frame, text="<< Sebelumnya", command=self.prev_page, state=state_prev).pack(side="left", padx=20)
        
        tk.Label(pag_frame, text=f"Halaman {self.current_page} / {self.total_pages}", bg="white").pack(side="left", expand=True)
        
        state_next = "normal" if self.current_page < self.total_pages else "disabled"
        tk.Button(pag_frame, text="Selanjutnya >>", command=self.next_page, state=state_next).pack(side="right", padx=20)

    # --- Threading Workers ---

    def _background_loader(self, photos_to_load):
        for idx, photo in enumerate(photos_to_load):
            if self.stop_event.is_set(): break
            
            raw_path = photo.get('file_path', '')
            path = os.path.abspath(raw_path) if raw_path else ""
            
            if path in self.pil_cache or not path: continue
            
            try:
                if os.path.exists(path):
                    img = Image.open(path)
                    img.thumbnail((250, 150), Image.Resampling.BILINEAR)
                    self.img_queue.put((idx, path, img))
                else:
                    self.img_queue.put((idx, path, None))
            except Exception:
                self.img_queue.put((idx, path, None))

    def _check_queue(self):
        self._queue_loop_running = True
        try:
            for _ in range(5):
                idx, path, pil_img = self.img_queue.get_nowait()
                
                if pil_img:
                    self.pil_cache[path] = pil_img
                    tk_img = ImageTk.PhotoImage(pil_img)
                    self.tk_image_cache[path] = tk_img
                    
                    if idx in self.card_widgets:
                        try:
                            lbl = self.card_widgets[idx]
                            lbl.config(image=tk_img, text="", bg="white")
                            lbl.image = tk_img
                        except: pass
                else:
                    if idx in self.card_widgets:
                        try:
                            self.card_widgets[idx].config(text="⚠️ File Missing", fg="red")
                        except: pass

        except queue.Empty:
            pass
            
        self.view.after(100, self._check_queue)

    def _build_ui(self, parent, photo, img_obj=None, is_loading=False):
        """Helper membuat layout kartu foto."""
        
        # Frame Luar
        outer = ttk.Frame(parent, style="Card.TFrame", padding=1)
        card = tk.Frame(outer, bg="white", padx=10, pady=10)
        card.pack(fill="both", expand=True)
        
        # Header (Label Kategori tetap ditampilkan sebagai INFO, bukan filter)
        header = tk.Frame(card, bg="white")
        header.pack(fill="x", pady=(0,5))
        
        cat = photo.get('kategori','')
        cat_color = {'sebelum':'#E74C3C','sesudah':'#27AE60','dokumentasi':'#8E44AD'}.get(cat, '#95A5A6')
        
        tk.Label(header, text=cat.upper() if cat else "FOTO", bg=cat_color, fg="white", font=("Arial", 7, "bold"), padx=4, pady=2).pack(side="left")
        
        tgl_raw = photo.get('tanggal','-')
        tgl = tgl_raw.split()[0] if tgl_raw else "-"
        tk.Label(header, text=tgl, bg="white", fg="#999", font=("Arial", 8)).pack(side="right")
        
        # Area Gambar
        f_img = tk.Frame(card, bg="#F0F0F0", height=150)
        f_img.pack(fill="both", expand=True, pady=5)
        f_img.pack_propagate(False)
        
        lbl = tk.Label(f_img, bg="#F0F0F0")
        if is_loading:
            lbl.config(text="⏳ Memuat...", fg="#666")
        else:
            if img_obj:
                lbl.config(image=img_obj)
                lbl.image = img_obj
            else:
                lbl.config(text="⚠️ Tidak Ditemukan", fg="#E74C3C")
        lbl.pack(expand=True, fill="both")
        
        # Footer
        txt = photo.get('keterangan','-') or '-'
        if len(txt) > 25: txt = txt[:22] + "..."
        tk.Label(card, text=txt, font=("Arial", 9, "bold"), bg="white", anchor="w").pack(fill="x")
        
        loc = photo.get('lokasi','-') or '-'
        if len(loc) > 30: loc = loc[:27] + "..."
        tk.Label(card, text=f"📍 {loc}", font=("Arial", 8), fg="#666", bg="white", anchor="w").pack(fill="x")
        
        if is_loading: return outer, lbl
        return outer