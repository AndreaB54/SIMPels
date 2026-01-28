# File: ui/widgets/maintenance_note.py

import tkinter as tk
from tkinter import ttk
from config.styles import StyleConfig
from .rich_text_editor import RichTextEditor 

class MaintenanceNoteItem(ttk.Frame):
    """Widget 'kartu' untuk item kegiatan pemeliharaan."""
    
    _styles_configured = False

    def __init__(self, parent, title_text, on_delete=None):
        if not MaintenanceNoteItem._styles_configured:
            self._setup_styles()
        
        super().__init__(parent, style="Card.TFrame", padding=15)
        self.title = title_text
        self.on_delete_callback = on_delete
        
        self._create_widgets()
        self._bind_events()
        self.editor.text_area.bind("<KeyRelease>", self._adjust_editor_height)
        self.after(10, self._adjust_editor_height)

    @classmethod
    def _setup_styles(cls):
        style = ttk.Style()
        # Menggunakan Danger Color dari Config
        style.configure("Delete.TButton", padding=0, relief="flat", background=StyleConfig.CARD_COLOR)
        style.map("Delete.TButton",
                  background=[('active', StyleConfig.DANGER_COLOR)],
                  foreground=[('active', 'white')])
        cls._styles_configured = True

    def _create_widgets(self):
        header_frame = ttk.Frame(self, style="Card.TFrame")
        header_frame.pack(fill="x", anchor="w", pady=(0, 5))

        ttk.Label(header_frame, text=self.title, style="Bold.TLabel").pack(side="left", fill="x", expand=True)

        if self.on_delete_callback:
            ttk.Button(
                header_frame, text="✖", command=self._request_delete,
                style="Delete.TButton", width=3
            ).pack(side="right")

        self.editor = RichTextEditor(self, height=1)
        self.editor.pack(fill="both", expand=True)

    def _adjust_editor_height(self, event=None):
        try:
            line_count = int(self.editor.text_area.index('end-1c').split('.')[0])
            self.editor.text_area.config(height=max(1, min(line_count, 15)))
        except tk.TclError: pass

    def _bind_events(self):
        def bind_recursive(widget, event, callback):
            widget.bind(event, callback)
            for child in widget.winfo_children(): bind_recursive(child, event, callback)
        bind_recursive(self, "<FocusIn>", self._on_focus_in)
        bind_recursive(self, "<FocusOut>", self._on_focus_out)

    def _on_focus_in(self, event):
        if self.winfo_exists(): self.configure(style="SelectedCard.TFrame")

    def _on_focus_out(self, event):
        self.after_idle(self._check_focus)

    def _check_focus(self):
        if not self.winfo_exists(): return
        focus_widget = self.winfo_toplevel().focus_get()
        if focus_widget is None or not self._is_descendant(focus_widget):
            self.configure(style="Card.TFrame")

    def _is_descendant(self, widget):
        curr = widget
        while curr:
            if curr == self: return True
            curr = curr.master
        return False

    def _request_delete(self):
        if self.on_delete_callback: self.on_delete_callback(self)

    def get_content_with_tags(self):
        return {
            "title": self.title,
            "description_data": self.editor.get_content_with_tags() 
        }

    def set_content_with_tags(self, description_data):
        if description_data:
            self.editor.set_content_with_tags(description_data)
            self.after(10, self._adjust_editor_height)