import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk, Menu, simpledialog
import os
from favorite import FavoriteManager


class Sidebar(ttk.Frame):
    def __init__(self, window: tk.PanedWindow, height) -> None:
        super().__init__(window)
        self.on_select = None
        self.favorite_manager = FavoriteManager()
        self.treeview = ttk.Treeview(self, show="tree", height=height)
        self.treeview.pack(fill=tk.BOTH, expand=True)
        self.treeview.bind("<Double-1>", self.on_double_click)
        self.treeview.tag_bind("element", "<ButtonRelease-1>", self.item_opened)  # ajoute un tag_bind aux elements
        self.treeview.bind("<Button-3>", self.show_context_menu)
        for w in (self, window):
            w.rowconfigure(0, weight=1)
            w.columnconfigure(0, weight=1)
        self.scrollbar = ttk.Scrollbar(window, orient="vertical", command=self.treeview.yview)
        self.treeview.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side=tk.RIGHT, fill='y')
        self.style = ttk.Style()
        self.objects: dict[str, Path] = {}  # Il s;agit d'un dico aui renferme tous les elemesnts d'un dossier e
        # leurs chemin
        self.file_image = tk.PhotoImage(file="icons/file.png")
        self.folder_image = tk.PhotoImage(file="icons/folder.png")
        self.load_favorites()

        # Load the "Accès rapide" directory with special folders
        self.load_quick_access()

        # Load other drives
        self.load_drives()

        self.favorite_manager.add_observer(self.reload_favorites)

    def reload_favorites(self):
        """Recharge complètement la section Favoris"""
        # Trouver l'item Favoris
        for item in self.treeview.get_children():
            if self.treeview.item(item, "text") == "⭐ Favoris":
                # Supprimer tous les enfants existants
                for child in self.treeview.get_children(item):
                    self.treeview.delete(child)

                # Recharger les favoris
                favorites = sorted(self.favorite_manager.get_favorites().items(),
                                   key=lambda x: x[0].lower())

                for name, path in favorites:
                    path_obj = Path(path)
                    if path_obj.exists():
                        child_id = self.insert_item(name, path_obj, item)
                        # Mettre à jour l'icône
                        icon = self.folder_image if path_obj.is_dir() else self.file_image
                        self.treeview.item(child_id, image=icon)
                break

    def load_favorites(self):
        """Charge le dossier Favoris avec les éléments favoris"""
        favorites_id = self.insert_item("Favoris", Path("Favoris"))

        # Ajouter les favoris existants
        favorites = self.favorite_manager.get_favorites()
        for name, path in favorites.items():
            path_obj = Path(path)
            if path_obj.exists():
                self.insert_item(name, path_obj, favorites_id)

    def show_context_menu(self, event):
        """Affiche le menu contextuel pour ajouter/supprimer des favoris"""
        item = self.treeview.identify_row(event.y)
        if item:
            entry_path = Path(self.objects[item])
            menu = Menu(self, tearoff=0)

            favorites = self.favorite_manager.get_favorites()
            is_favorite = str(entry_path) in favorites.values()

            if is_favorite:
                menu.add_command(
                    label="Retirer des favoris",
                    command=lambda: self.remove_from_favorite(entry_path)
                )
            else:
                menu.add_command(
                    label="Ajouter aux favoris",
                    command=lambda: self.add_to_favorite(entry_path)
                )
            menu.add_command(label="Ouvrir", command=lambda: self.item_opened(event))
            menu.tk_popup(event.x_root, event.y_root)

    def add_to_favorite(self, path: Path):
        """Ajoute un élément aux favoris"""
        name = simpledialog.askstring("Ajouter aux favoris", "Nom du favori:", initialvalue=path.name)
        if name:
            self.favorite_manager.add_favorite(name, str(path))
            # Recharger les favoris pour afficher le nouveau
            self.recharge_favorite()

    def remove_from_favorite(self, path: Path):
        """Retire un élément des favoris"""
        # Trouver le nom du favori correspondant au chemin
        favorites = self.favorite_manager.get_favorites()
        for name, fav_path in favorites.items():
            if fav_path == str(path):
                self.favorite_manager.remove_favorite(name)
                break
        # Recharger les favoris
        self.recharge_favorite()

    def recharge_favorite(self):
        """Recharge la section Favoris dans la sidebar"""
        # Trouver l'item Favoris
        for item in self.treeview.get_children():
            if self.treeview.item(item, "text") == "Favoris":
                # Supprimer tous les enfants
                for child in self.treeview.get_children(item):
                    self.treeview.delete(child)
                # Recharger les favoris
                favorites = self.favorite_manager.get_favorites()
                for name, path in favorites.items():
                    path_obj = Path(path)
                    if path_obj.exists():
                        self.insert_item(name, path_obj, item)
                break

    def on_double_click(self, event):
        region = self.treeview.identify_region(event.x, event.y)
        if region == "treeitem":
            return "break"

    def configure_style(self):
        self.style.theme_use('vista')
        self.style.configure(
            "TreeView",
            font=("Segoe UI", 9),
            rowheight=25,
            borderwidth=0
        )
        self.style.map(
            "TreeView",
            background=[('selected', "#0078d4")],
            foreground=[('selected', 'white')]
        )

    @staticmethod
    def list_dir(path: Path) -> tuple[Path, ...] | tuple[()]:
        try:
            return tuple(path.iterdir())  # renvoie un tuple contenant tous les enfants du dossier referencant le path
        except PermissionError:
            print("You don't have permission to read", path)
            return ()

    def get_icon(self, path: Path) -> tk.PhotoImage:
        return self.folder_image if path.is_dir() else self.file_image

    def insert_item(self, name: str, path: Path, parent: str = "") -> str:
        id = self.treeview.insert(
            parent, tk.END, text=name, tags=("element",),
            image=self.get_icon(path))
        self.objects[id] = path
        return id

    def load_quick_access(self) -> None:
        # Ici on ajoute les elements de l'acces rapide au sidebar
        quick_access_id = self.insert_item("Accès rapide", Path("Accès rapide"))

        # Ajoue des dossiesrs documents, music, desktop et autres a "Accès rapide"
        quick_folders = {
            "Documents": Path(os.path.expanduser("~/OneDrive/Documents")),
            "Musique": Path(os.path.expanduser("~/Music")),
            "Bureau": Path(os.path.expanduser("~/OneDrive/Desktop")),
            "Vidéos": Path(os.path.expanduser("~/Videos")),
            "Téléchargements": Path(os.path.expanduser("~/Downloads"))
        }

        for name, path in quick_folders.items():
            if path.exists():
                folder_id = self.insert_item(name, path, quick_access_id)
                self.treeview.insert(folder_id, tk.END, text="Chargement...")

    def load_drives(self) -> None:
        # Ajout des autres disques du systeme a la racine
        if sys.platform == "win32":  # Verifie que le systeme es un systeme window
            from ctypes import windll
            verif = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            drives = []
            bitmask = windll.kernel32.GetLogicalDrives()  # renvoie
            for letter in verif:
                if bitmask & 1:
                    drive_path = Path(f"{letter}:/")
                    if drive_path.exists():  # Vérifie si le lecteur existe
                        drives.append(drive_path)
                bitmask >>= 1
        else:
            drives = [Path("/")]  # Pour Linux/macOS, on utilise la racine "/"

        # Ajouter chaque disque en tant qu'élément racine dans le Treeview
        for drive in drives:
            drive_id = self.insert_item(f"{drive}", drive)
            # Ajouter un dossier vide pour permettre l'expansion avant l'appel de la fonction load_tree
            self.treeview.insert(drive_id, tk.END, text="Chargement...")

    def load_tree(self, path: Path, parent: str = "") -> None:
        # Supprimer le contenu "Loading..." s'il existe
        children = self.treeview.get_children(parent)
        if children and self.treeview.item(children[0])["text"] == "Chargement...":
            self.treeview.delete(children[0])

        # Charger le contenu du dossier
        for object in self.list_dir(path):
            fullpath = path / object
            child = self.insert_item(object.name, fullpath, parent)
            if fullpath.is_dir():
                # Ajouter un dossier vide pour permettre l'expansion
                self.treeview.insert(child, tk.END, text="Chargement...")

    def load_subitems(self, id: str) -> None:
        path = self.objects[id]
        if path.is_dir():
            self.load_tree(path, parent=id)

    def item_opened(self, _event: tk.Event) -> None:
        id = self.treeview.selection()[0]  # recupere l'id de l'element selectionner
        path = self.objects[id]
        self.load_subitems(id)
        print(path)

        if path.is_dir() and self.on_select:
            self.on_select(path)
            print(path)


if __name__ == '__main__':
    root = tk.Tk()
    frame = ttk.PanedWindow(root)
    app = Sidebar(frame, 400, )
    app.pack()
    frame.pack()
    root.mainloop()
