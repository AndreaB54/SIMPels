# File: ui/widgets/autocomplete_entry.py

import tkinter as tk
from tkinter import ttk
from config.styles import StyleConfig

class AutocompleteEntry(ttk.Entry):
    def __init__(self, master, master_data, display_key, on_select_callback=None, **kwargs):
        super().__init__(master, **kwargs)

        self.master_data = master_data 
        self.display_key = display_key 
        self.on_select_callback = on_select_callback 
        
        self.options = [str(d.get(self.display_key, '')) for d in self.master_data]

        self.popup = None
        self.listbox = None
        self.current_selection = -1 

        self.bind('<KeyRelease>', self.on_keyrelease)
        self.bind('<FocusOut>', self.on_focus_out)
        self.bind('<Button-1>', self.on_click)

    def new_popup(self):
        if self.popup: return
            
        self.popup = tk.Toplevel(self)
        self.popup.wm_overrideredirect(True)
        self.popup.wm_attributes("-topmost", True)
        
        frame = ttk.Frame(self.popup, borderwidth=1, relief="solid")
        frame.pack(fill="both", expand=True)
        
        # Menggunakan warna dari StyleConfig
        self.listbox = tk.Listbox(
            frame, 
            font=StyleConfig.FONT_NORMAL,
            exportselection=False,
            selectmode=tk.SINGLE,
            height=6,
            activestyle="none", 
            bg="white",
            selectbackground=StyleConfig.PRIMARY_COLOR,
            selectforeground="white"
        )
        self.listbox.pack(fill="both", expand=True)
        
        self.listbox.bind('<Button-1>', self.on_listbox_click)
        self.listbox.bind('<Double-Button-1>', self.on_listbox_double_click)

    def posisi_popup(self):
        if not self.popup: return
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        width = self.winfo_width()
        item_count = self.listbox.size()
        max_height = min(item_count * 22 + 5, 150)
        self.popup.wm_geometry(f"{width}x{max_height}+{x}+{y}")

    def tunjukkan_popup(self, opsi_filter):
        if not opsi_filter:
            self.sembunyikan_popup()
            return
            
        self.new_popup()
        self.listbox.delete(0, tk.END)
        for option in opsi_filter:
            self.listbox.insert(tk.END, option)
        
        self.posisi_popup()
        self.popup.deiconify()
        self.current_selection = -1

    def sembunyikan_popup(self):
        if self.popup: self.popup.withdraw()
        self.current_selection = -1

    def hapus_popup(self):
        if self.popup:
            self.popup.destroy()
            self.popup = None
            self.listbox = None

    def _select_item(self):
        if (self.listbox and 0 <= self.current_selection < self.listbox.size()):
            selected_text = self.listbox.get(self.current_selection)
            self.delete(0, tk.END)
            self.insert(0, selected_text)
            self.sembunyikan_popup()

            # Cari data lengkap
            full_data = None
            for item in self.master_data:
                if str(item.get(self.display_key, '')) == selected_text:
                    full_data = item
                    break
            
            if full_data and self.on_select_callback:
                self.on_select_callback(full_data)
            return True
        return False
    
    def on_keyrelease(self, event):
        key = event.keysym
        if key in ('Down', 'Up', 'Return', 'Escape', 'Tab'):
            if key == 'Down' and self.popup:
                max_items = self.listbox.size()
                if max_items > 0:
                    self.current_selection = min(self.current_selection + 1, max_items - 1)
                    self.listbox.selection_clear(0, tk.END)
                    self.listbox.selection_set(self.current_selection)
                    self.listbox.see(self.current_selection)
                return "break"
            elif key == 'Up' and self.popup:
                if self.current_selection > 0:
                    self.current_selection -= 1
                    self.listbox.selection_clear(0, tk.END)
                    self.listbox.selection_set(self.current_selection)
                    self.listbox.see(self.current_selection)
                return "break"
            elif key == 'Return':
                if self.popup and self.popup.winfo_viewable():
                    if self._select_item(): return "break"
            elif key == 'Escape':
                self.sembunyikan_popup()
                return "break"
            return 
        
        typed_text = self.get().lower().strip()
        if not typed_text:
            self.sembunyikan_popup()
            return
        
        filtered_options = [opt for opt in self.options if typed_text in opt.lower()]
        self.tunjukkan_popup(filtered_options)

    def on_listbox_click(self, event):
        selection = self.listbox.curselection()
        if selection: self.current_selection = selection[0]

    def on_listbox_double_click(self, event):
        self._select_item()
        self.focus_set()

    def on_focus_out(self, event):
        self.after(200, self.sembunyikan_popup)

    def on_click(self, event):
        typed_text = self.get().lower().strip()
        if typed_text:
            filtered_options = [opt for opt in self.options if typed_text in opt.lower()]
            self.tunjukkan_popup(filtered_options)

    def destroy(self):
        self.hapus_popup()
        super().destroy()

    def set_options(self, master_data):
        """API: Update data master secara dinamis."""
        self.master_data = master_data
        self.options = [str(d.get(self.display_key, '')) for d in self.master_data]
        self.current_selection = -1
        self.sembunyikan_popup()

    def set_value(self, text):
        """API: Set text value."""
        self.sembunyikan_popup()
        self.delete(0, tk.END)
        self.insert(0, str(text))