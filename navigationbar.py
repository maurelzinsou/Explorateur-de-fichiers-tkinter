import os.path
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
from pathlib import Path


class NavigationBar(ttk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.on_navigate = None
        self.root = root
        self.history = []
        self.history_index = -1
        self.configure_style()
        self.create_widgets()
        try:
            self.fa_font = tkfont.Font(family="Font Awesome 6 Free Solid", size=11)
        except:
            self.fa_font = tkfont.Font(family="Font Awesome", size=11)

    def configure_style(self):
        style = ttk.Style(self)
        style.theme_use('vista')  # Thème Windows moderne

        # Configuration des boutons
        style.configure('TButton', padding=2, relief='flat')
        style.map('TButton',
                  foreground=[('disabled', 'gray')],
                  background=[('disabled', '#f0f0f0')],
                  relief=[('pressed', 'sunken'), ('!pressed', 'flat')]
                  )

        # Style de la zone de chemin
        style.configure('TEntry', padding=4, bordercolor='#c6c6c6', relief='solid', font=('Segoe UI', 10))
        style.configure("icon.TEntry", foreground="gray")

    def create_widgets(self):
        self.back_btn = ttk.Button(self, text="←", width=3, command=self.go_back)
        self.back_btn.pack(side=tk.LEFT, padx=2)

        self.forward_btn = ttk.Button(self, text="→", width=3, command=self.go_forward)
        self.forward_btn.pack(side=tk.LEFT, padx=2)

        self.up_btn = ttk.Button(self, text="↑", width=3, command=self.go_up)
        self.up_btn.pack(side=tk.LEFT, padx=2)

        self.path_entry = ttk.Entry(self, width=50)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.path_entry.bind("<Return>", self.on_path_entered)
        self.root.bind("<BackSpace>", self.go_back)

        self.refresh_btn = ttk.Button(self, text="↻", width=3, command=self.refresh)
        self.refresh_btn.pack(side=tk.LEFT, padx=2)

        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(self, width=20, font=("Segoe UI", 10),
                                      textvariable=self.search_var, style="icon.TEntry")
        self.search_entry.pack(side=tk.LEFT, padx=2)
        self.search_entry.insert(0, '🔍  ')
        self.search_entry.bind("<FocusIn>", self.clear_icon)
        self.search_entry.bind("<FocusOut>", self.restore_icon)
        self.search_var.trace_add("write", self.on_search_changed)

    def on_search_changed(self, *args):
        search_term = self.search_var.get().strip()
        if hasattr(self, 'on_search'):
            self.on_search(search_term)

    def clear_icon(self, event):
        if self.search_entry.get():
            self.search_entry.delete(0, tk.END)

    def restore_icon(self, event):
        if not self.search_entry.get():
            self.search_entry.insert(0, '🔍  ')  # Ajout de l'espace manquant

    def set_path(self, path):
        if self.history and self.history[self.history_index] == path:
            return
        self.history = self.history[:self.history_index + 1]
        self.history.append(path)
        self.history_index += 1

        self.path_entry.delete(0, tk.END)
        self.path_entry.insert(0, str(path))

        if self.on_navigate:
            self.on_navigate(path)

    def go_back(self, event=None):
        if self.history_index > 0:
            self.history_index -= 1
            print(self.history[self.history_index])
            self._trigger_navigation(self.history[self.history_index])
        return "break"

    def go_forward(self):
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            print(self.history[self.history_index])
            self._trigger_navigation(self.history[self.history_index])

    def go_up(self):
        current_path = Path.cwd()
        self._trigger_navigation(current_path)

    def refresh(self):
        current_path = Path(self.path_entry.get())
        self._trigger_navigation(current_path)

    def on_path_entered(self, event):
        path = Path(self.path_entry.get())
        self._trigger_navigation(path)

    def _trigger_navigation(self, path=None):
        if path is None:
            path = Path(self.path_entry.get())
        if path.exists() and path.is_dir() and self.on_navigate:
            self.path_entry.delete(0, tk.END)  # supprimmer tous ce qu'il y avait dans le path
            self.path_entry.insert(tk.END, path)  # inserer le nouveauy repertoire
            self.on_navigate(path)
        else:
            print("Path inexistant")
            messagebox.showerror("Chemin inexistant", "Le chemin spécifié n'existe pas")
