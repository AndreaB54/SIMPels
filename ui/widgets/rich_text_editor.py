# File: ui/widgets/rich_text_editor.py

import tkinter as tk
from tkinter import ttk
from tkinter.font import Font
import re
from functools import cmp_to_key
from config.styles import StyleConfig
from .tooltip import ToolTip 

class RichTextEditor(ttk.Frame):
    """Editor teks dengan styling Bold/Italic/Underline dan Auto-List."""

    _INDENT = "    "
    _SPACING_AFTER_PREFIX = "    "
    _BULLET_CHAR = "•"
    _RE_AUTO_NUMBER_LIST = re.compile(r"^\s*(\d+)\.\s*$")
    _RE_EXISTING_BULLET_LIST = re.compile(r"^(\s*)•.*$")
    _RE_EXISTING_NUMBER_LIST = re.compile(r"^(\s*)(\d+)\.(.*)$")
    _RE_BULLET_PREFIX_ONLY = re.compile(r"^\s*•\s*$")
    _RE_NUMBER_PREFIX_ONLY = re.compile(r"^\s*\d+\.\s*$")
    SUPPORTED_TAGS = ["bold", "italic", "underline"]

    def __init__(self, parent, height=5, **kwargs):
        super().__init__(parent, **kwargs)
        self.style = ttk.Style()
        self.style.configure("RichText.TFrame", background=self.style.lookup("TFrame", "background"))
        self.configure(style="RichText.TFrame")
        self._active_formats = set()
        
        self._create_widgets(height)
        self._configure_text_tags()
        self._bind_events()

    def _create_widgets(self, height):
        # 1. Toolbar Frame
        toolbar = ttk.Frame(self, style="RichText.TFrame")
        toolbar.pack(fill="x", anchor="w", pady=(0, 2))

        buttons = {
            "B": (self._toggle_bold, "Bold (Ctrl+B)"),
            "I": (self._toggle_italic, "Italic (Ctrl+I)"),
            "U": (self._toggle_underline, "Underline (Ctrl+U)"),
        }

        for text, (command, tooltip_text) in buttons.items():
            btn = ttk.Button(toolbar, text=text, command=command, style="Toolbar.TButton", width=3)
            btn.pack(side="left", padx=(0, 2))
            ToolTip(btn, tooltip_text)

        # 2. Text Container
        text_container = ttk.Frame(self)
        text_container.pack(fill="both", expand=True)

        # 3. Text Widget (FIX WARNA BORDER)
        self.text_area = tk.Text(
            text_container,
            height=height,
            font=StyleConfig.FONT_NORMAL,
            
            # --- VISUAL FIX: Border Abu-abu ---
            relief="flat",                 # Hilangkan border 3D/Solid hitam
            borderwidth=0,                 # Nol-kan border bawaan
            
            highlightthickness=1,          # Gunakan highlight sebagai border (1px)
            highlightbackground="#B0B0B0", # WARNA ABU-ABU (Normal)
            # ----------------------------------
            
            wrap="word", 
            undo=True
        )
        self.text_area.pack(fill="both", expand=True)

    def _bind_events(self):
        self.text_area.bind("<KeyPress>", self._handle_keypress)
        self.text_area.bind("<KeyRelease-space>", self._handle_auto_list)
        self.text_area.bind("<Return>", self._handle_enter)
        self.text_area.bind("<BackSpace>", self._handle_backspace)
        self.text_area.bind("<Control-b>", lambda e: self._handle_ctrl_tag(e, "bold"))
        self.text_area.bind("<Control-i>", lambda e: self._handle_ctrl_tag(e, "italic"))
        self.text_area.bind("<Control-u>", lambda e: self._handle_ctrl_tag(e, "underline"))
        self.text_area.bind("<Control-z>", lambda e: self.text_area.edit_undo())
        self.text_area.bind("<Control-y>", lambda e: self.text_area.edit_redo())

    def _configure_text_tags(self):
        base_font = Font(font=self.text_area.cget("font"))
        self.text_area.tag_configure("bold", font=Font(font=base_font, weight="bold"))
        self.text_area.tag_configure("italic", font=Font(font=base_font, slant="italic"))
        self.text_area.tag_configure("underline", font=Font(font=base_font, underline=True))

    def _toggle_tag(self, tag_name):
        try:
            if self.text_area.tag_ranges("sel"):
                current_tags = self.text_area.tag_names("sel.first")
                if tag_name in current_tags:
                    self.text_area.tag_remove(tag_name, "sel.first", "sel.last")
                else:
                    self.text_area.tag_add(tag_name, "sel.first", "sel.last")
            else:
                self._active_formats.symmetric_difference_update({tag_name})
            self.text_area.focus_set()
        except tk.TclError: pass

    def _handle_keypress(self, event):
        if len(event.char) == 1 and event.char.isprintable() and self._active_formats:
            self.text_area.after_idle(lambda: self._apply_format_to_char(self.text_area.index("insert")))

    def _apply_format_to_char(self, start_pos):
        try:
            for fmt in self._active_formats:
                self.text_area.tag_add(fmt, f"{start_pos}-1c", start_pos)
        except tk.TclError: pass

    def _handle_auto_list(self, event):
        try:
            line_start = "insert linestart"
            line_text = self.text_area.get(line_start, "insert")
            if line_text.strip() == "-":
                self.text_area.delete(line_start, "insert")
                self.text_area.insert(line_start, f"{self._INDENT}{self._BULLET_CHAR}{self._SPACING_AFTER_PREFIX}")
                return "break"
            match = self._RE_AUTO_NUMBER_LIST.match(line_text)
            if match:
                self.text_area.delete(line_start, "insert")
                self.text_area.insert(line_start, f"{self._INDENT}{match.group(1)}.{self._SPACING_AFTER_PREFIX}")
                return "break"
        except tk.TclError: pass

    def _handle_enter(self, event):
        try:
            line = self.text_area.get("insert linestart", "insert lineend")
            match_bullet = self._RE_EXISTING_BULLET_LIST.match(line)
            if match_bullet:
                if line.strip() == self._BULLET_CHAR:
                    self.text_area.delete("insert linestart", "insert lineend")
                else:
                    self.text_area.insert("insert", f"\n{match_bullet.group(1)}{self._BULLET_CHAR}{self._SPACING_AFTER_PREFIX}")
                return "break"
            match_num = self._RE_EXISTING_NUMBER_LIST.match(line)
            if match_num:
                if not match_num.group(3).strip():
                    self.text_area.delete("insert linestart", "insert lineend")
                else:
                    self.text_area.insert("insert", f"\n{match_num.group(1)}{int(match_num.group(2))+1}.{self._SPACING_AFTER_PREFIX}")
                return "break"
        except tk.TclError: pass

    def _handle_backspace(self, event):
        try:
            ls = self.text_area.index("insert linestart")
            line = self.text_area.get(ls, "insert")
            if self._RE_BULLET_PREFIX_ONLY.fullmatch(line) or self._RE_NUMBER_PREFIX_ONLY.fullmatch(line):
                self.text_area.delete(ls, "insert")
                return "break"
            if line == self._INDENT:
                self.text_area.delete(f"insert-{len(self._INDENT)}c", "insert")
                return "break"
        except tk.TclError: pass

    def _handle_ctrl_tag(self, event, tag):
        self._toggle_tag(tag)
        return "break"

    def _toggle_bold(self): self._toggle_tag("bold")
    def _toggle_italic(self): self._toggle_tag("italic")
    def _toggle_underline(self): self._toggle_tag("underline")

    def get_content(self):
        return self.text_area.get("1.0", "end-1c")

    def set_content(self, text):
        self.text_area.delete("1.0", "end")
        self.text_area.insert("1.0", text)

    def get_content_with_tags(self):
        try:
            result = []
            change_points = {self.text_area.index("1.0"), self.text_area.index("end-1c")}
            for tag in self.SUPPORTED_TAGS:
                for start, end in self._get_tag_ranges(tag):
                    change_points.add(str(start))
                    change_points.add(str(end))
            
            sorted_points = sorted(list(change_points), key=cmp_to_key(self._compare_indices))
            if not sorted_points: return []

            start_idx = sorted_points[0]
            for i in range(1, len(sorted_points)):
                end_idx = sorted_points[i]
                if self.text_area.compare(start_idx, "==", end_idx): continue
                
                text = self.text_area.get(start_idx, end_idx)
                tags = [t for t in self.text_area.tag_names(f"{start_idx}+1c") if t in self.SUPPORTED_TAGS]
                if text: result.append((text, tags))
                start_idx = end_idx
            return result
        except (tk.TclError, AttributeError): return [("", [])]

    def set_content_with_tags(self, data):
        try:
            self.text_area.delete("1.0", "end")
            if isinstance(data, list):
                for text, tags in data:
                    self.text_area.insert("end", text, tuple(t for t in tags if t in self.SUPPORTED_TAGS))
            elif isinstance(data, str):
                self.text_area.insert("1.0", data)
        except (tk.TclError, AttributeError): pass

    def _get_tag_ranges(self, tag):
        ranges = self.text_area.tag_ranges(tag)
        for i in range(0, len(ranges), 2): yield (str(ranges[i]), str(ranges[i+1]))

    def _compare_indices(self, a, b):
        if self.text_area.compare(a, "<", b): return -1
        if self.text_area.compare(a, "==", b): return 0
        return 1
    
    def focus(self):
        self.text_area.focus_set()