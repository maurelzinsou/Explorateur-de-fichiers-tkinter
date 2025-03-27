import tkinter as tk
from tkinter import ttk
from navigationbar import NavigationBar
from sidebar import Sidebar
from fileview import FileTreeView
from preeview import Preeview
from pathlib import Path
from favorite import FavoriteManager


class Application(tk.Tk):
    def __init__(self):
        tk.Tk.__init__(self)
        self.title("Explorateur de fichiers")
        self.geometry('1000x400')
        # instance unique de favaorite
        self.favorite_manager = FavoriteManager()
        self.create_widgets()
        self.current_path = Path.cwd()
        self.load_initial_directory()  # Nouvelle méthode
    def load_initial_directory(self):
        """Charge le dossier courant au lancement"""
        if self.current_path.exists() and self.current_path.is_dir():
            self.nav_bar.set_path(self.current_path)
            self.fileview.load_directory(self.current_path)

    def create_widgets(self):
            """navigation barre"""
            self.nav_bar = NavigationBar(self)
            self.nav_bar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=2)
            self.nav_bar.on_navigate = self.handle_navigate

            # panneau principale
            main_panel = ttk.Panedwindow(self, orient="horizontal")
            main_panel.pack(fill=tk.BOTH, expand=True)

            # sidebar
            self.sidebar = Sidebar(main_panel, 25)
            main_panel.add(self.sidebar)
            self.sidebar.on_select = self.handle_sidebar_select
            self.sidebar.favorite_manager = self.favorite_manager


            # Fileview
            self.fileview = FileTreeView(main_panel, self.sidebar, self.nav_bar)
            main_panel.add(self.fileview)
            self.fileview.on_navigate = self.handle_navigate
            self.fileview.favorite_manager = self.favorite_manager

            #Preeview
            self.preview = Preeview(main_panel)
            main_panel.add(self.preview)

            self.fileview.tree.bind("<<TreeviewSelect>>", self.handle_selection)
            self.nav_bar.on_search = self.fileview.search_files

    def handle_selection(self, event):
        selected = self.fileview.tree.selection()
        if selected:
            item = selected[0]
            path = Path(self.fileview.tree.item(item, 'tags')[0])
            self.preview.update_preview(path)

    def handle_sidebar_select(self, path):
        self.nav_bar.set_path(path)
        self.fileview.load_directory(path)
        self.current_path = path

    def handle_navigate(self, path):
        if path.exists() and path.is_dir():
            self.nav_bar.set_path(path)
            self.fileview.load_directory(path)
            self.current_path = path


if __name__ == '__main__':
    app = Application()
    app.mainloop()
