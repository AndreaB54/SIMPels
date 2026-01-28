# File: ui/ui_components.py

import tkinter as tk
from tkinter import ttk
import platform 
import locale

from tkcalendar import DateEntry
from config.styles import StyleConfig 
from ui.widgets.rich_text_editor import RichTextEditor 

def create_scrollable_frame(parent):
    """Membuat frame konten yang bisa di-scroll."""
    try:
        bg = StyleConfig.BG_COLOR
        canvas = tk.Canvas(parent, highlightthickness=0, bg=bg)
        scrollable_frame = ttk.Frame(canvas, style="Background.TFrame")
    except (NameError, AttributeError, tk.TclError):
        bg = "white"
        canvas = tk.Canvas(parent, highlightthickness=0, bg=bg)
        scrollable_frame = ttk.Frame(canvas)

    scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

    def _on_mouse_wheel(event):
        if platform.system() == 'Linux':
            if event.num == 4: canvas.yview_scroll(-1, "units")
            elif event.num == 5: canvas.yview_scroll(1, "units")
        else:
            if event.delta != 0:
                scroll_val = -1 * (event.delta // 40) 
                canvas.yview_scroll(scroll_val, "units")

    def _bind_widgets(event):
        canvas.bind_all("<MouseWheel>", _on_mouse_wheel, add=True)
        scrollable_frame.bind_all("<MouseWheel>", _on_mouse_wheel, add=True)
        if platform.system() == 'Linux':
            canvas.bind_all("<Button-4>", _on_mouse_wheel, add=True)
            canvas.bind_all("<Button-5>", _on_mouse_wheel, add=True)

    def _unbind_widgets(event):
        canvas.unbind_all("<MouseWheel>")
        scrollable_frame.unbind_all("<MouseWheel>")
        if platform.system() == 'Linux':
            canvas.unbind_all("<Button-4>")
            canvas.unbind_all("<Button-5>")

    canvas.bind('<Enter>', _bind_widgets)
    scrollable_frame.bind('<Enter>', _bind_widgets)
    canvas.bind('<Leave>', _unbind_widgets)
    scrollable_frame.bind('<Leave>', _unbind_widgets)

    def _configure_width(event):
        canvas.itemconfig(window_id, width=event.width)

    canvas.bind("<Configure>", _configure_width, add='+') 
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    return scrollable_frame

def create_section_frame(parent, title):
    """Membuat frame 'kartu' (card) dengan judul opsional."""
    try:
        card_frame = ttk.Frame(parent, padding=25, style="Card.TFrame")
    except tk.TclError:
        card_frame = ttk.Frame(parent, padding=25, borderwidth=1, relief="solid")

    card_frame.pack(fill="x", expand=True, padx=20, pady=10)

    if title:
        try:
            header = ttk.Label(card_frame, text=title, style="H3.TLabel")
        except tk.TclError:
            header = ttk.Label(card_frame, text=title, font=("Arial", 14, "bold"))
        header.pack(fill="x", anchor="w", pady=(0, 15))

    try:
        content_frame = ttk.Frame(card_frame, style="Card.TFrame")
    except tk.TclError:
        content_frame = ttk.Frame(card_frame)

    content_frame.pack(fill="both", expand=True)
    return content_frame

def create_form_row(parent, label_text, row):
    """Membuat baris form standar (Label + Entry)."""
    try:
        ttk.Label(parent, text=label_text, style="Bold.TLabel").grid(
            row=row, column=0, sticky="w", pady=5
        )
    except tk.TclError:
        ttk.Label(parent, text=label_text, font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky="w", pady=5
        )

    try:
        font_normal = StyleConfig.FONT_NORMAL
    except (NameError, AttributeError):
        font_normal = ("Arial", 10)

    entry = ttk.Entry(parent, font=font_normal, width=50) 
    entry.grid(row=row, column=1, sticky="ew", pady=5, padx=(20, 0))
    return entry

# ======================================================
# FUNGSI HELPER 
# ======================================================

def setup_locale():
    try:
        locale.setlocale(locale.LC_TIME, 'id_ID.UTF-8')
    except locale.Error:
        try:
            locale.setlocale(locale.LC_TIME, 'Indonesian_Indonesia')
        except locale.Error:
            print("Peringatan: Locale 'id_ID' tidak ditemukan.")

def create_richtext_row(parent, label_text, height, row, label_style="Bold.TLabel"):
    """
    [MODIFIED] Membuat editor text TAPI toolbar disembunyikan.
    Input tetap muncul dan fitur shortcut (Ctrl+B/I/U) tetap jalan.
    """
    ttk.Label(parent, text=label_text, style=label_style).grid(
        row=row, column=0, sticky="nw", pady=5
    )
    
    editor = RichTextEditor(parent, height=height)
    
    # --- LOGIKA MENYEMBUNYIKAN TOOLBAR ---
    # Toolbar adalah child widget pertama (index 0) di dalam RichTextEditor.
    # Kotak Input adalah child kedua (index 1).
    try:
        children = editor.winfo_children()
        if len(children) >= 2:
            toolbar = children[0]  # Toolbar (Tombol B/I/U)
            text_container = children[1] # Kotak Input (Text + Border)
            
            # 1. Sembunyikan Toolbar
            toolbar.pack_forget() 
            
            # 2. [PENTING] Pastikan Kotak Input mengambil alih ruang
            # Kita paksa pack ulang agar dia expand mengisi ruang kosong
            text_container.pack(fill="both", expand=True)
            
    except Exception as e:
        print(f"Warning: Gagal menyembunyikan toolbar: {e}")
    # -------------------------------------
    
    # Grid editor utama ke form
    editor.grid(row=row, column=1, sticky="nsew", pady=5, padx=(20, 0))
    
    return editor

def create_combo_row(parent, label_text, values, row, label_style="Card.TLabel"):
    ttk.Label(parent, text=label_text, style=label_style).grid(
        row=row, column=0, sticky="w", pady=5
    )
    combo = ttk.Combobox(parent, values=values, state="readonly", font=StyleConfig.FONT_NORMAL)
    combo.grid(row=row, column=1, sticky="ew", pady=5, padx=(20, 0))
    if values:
        combo.set(values[0])
    return combo

def create_datepicker_row(parent, label_text, row, label_style="Bold.TLabel"):
    ttk.Label(parent, text=label_text, style=label_style).grid(
        row=row, column=0, sticky="w", pady=5
    )
    date_entry = DateEntry(parent, width=12, background=StyleConfig.PRIMARY_COLOR,
                           foreground='white', borderwidth=2,
                           date_pattern='dd-MM-yyyy',
                           locale='id_ID',
                           state="readonly")
    date_entry.grid(row=row, column=1, sticky="w", pady=5, padx=(20, 0))
    return date_entry

def create_measurement_row(parent, label_text, unit, row, label_style="Card.TLabel"):
    ttk.Label(parent, text=label_text, style=label_style).grid(
        row=row, column=0, sticky="w", pady=5
    )
    entry_frame = ttk.Frame(parent, style="Card.TFrame")
    entry_frame.grid(row=row, column=1, sticky="ew", padx=(20, 0), pady=5)
    
    entry = ttk.Entry(entry_frame, width=15, font=StyleConfig.FONT_NORMAL)
    entry.pack(side="left") 
    
    ttk.Label(entry_frame, text=unit, style="Card.TLabel").pack(side="left", padx=5)
    return entry

# ======================================================
# KOMPONEN UI KOMPLEKS
# ======================================================

def create_petugas_section(parent, controller, show_nip=True):
    frame = create_section_frame(parent, "Petugas Pelaksana")
    
    btn_frame = ttk.Frame(frame, style="Card.TFrame")
    btn_frame.pack(fill="x", pady=(0, 15))
    
    ttk.Button(btn_frame, text="+ Tambah Petugas", 
               command=controller.tambah_petugas, 
               style="Accent.TButton").pack(side="left")
    ttk.Button(btn_frame, text="- Hapus Petugas", 
               command=controller.hapus_petugas, 
               style="Danger.TButton").pack(side="left", padx=(10, 0))
               
    if show_nip:
        columns = ("No", "Nama", "NIP")
        col_config = {
            "No": {"width": 40, "anchor": "center"},
            "Nama": {"width": 250, "anchor": "w"},
            "NIP": {"width": 150, "anchor": "w"}
        }
    else:
        columns = ("No", "Nama")
        col_config = {
            "No": {"width": 40, "anchor": "center"},
            "Nama": {"width": 250, "anchor": "w"}
        }

    tabel_petugas = ttk.Treeview(frame, columns=columns, show="headings", height=4)
    for nama_kolom, props in col_config.items():
        tabel_petugas.heading(nama_kolom, text=nama_kolom)
        tabel_petugas.column(nama_kolom, width=props["width"], anchor=props["anchor"])
    
    tabel_petugas.pack(fill="both", expand=True)
    return tabel_petugas

def refresh_tabel_petugas_ui(tabel_widget, petugas_list, show_nip=True):
    for item in tabel_widget.get_children():
        tabel_widget.delete(item)
    
    for i, petugas in enumerate(petugas_list, start=1):
        if show_nip:
            values = (i, petugas.get("nama"), petugas.get("nip"))
        else:
            values = (i, petugas.get("nama"))
        tabel_widget.insert("", "end", values=values)