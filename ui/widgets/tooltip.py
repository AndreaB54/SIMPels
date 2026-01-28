# File: ui/widgets/tooltip.py

import tkinter as tk
from tkinter import ttk

class ToolTip:
    """Widget tooltip sederhana."""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.widget.bind("<ButtonPress>", self.leave)

    def enter(self, event=None):
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 20
        
        self.tooltip = tk.Toplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        # Style tooltip bisa dikonfigurasi di app.py jika perlu
        label = ttk.Label(
            self.tooltip,
            text=self.text,
            background="#ffffe0", 
            foreground="black",
            relief="solid",
            borderwidth=1,
            padding=3
        )
        label.pack()

    def leave(self, event=None):
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None