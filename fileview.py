import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, Menu
from pathlib import Path
import datetime
import os
import subprocess
import platform
from favorite import FavoriteManager


class FileTreeView(ttk.Frame):
    def __init__(self, root, sidebar_reference, navbar):
        super().__init__(root)
        self.on_navigate = None
        self.current_path = None
        self.app_choices = {}  # Dictionnaire pour mémoriser les choix d'application
        self.favorite_manager = FavoriteManager()
        self.create_widgets()
        self.favorite_manager.add_observer(self.refresh_favorites_display)
        self.sidebar = sidebar_reference
        self.search_results = []
        self.showing_search = False
        self.navbar = navbar

    def create_widgets(self):
        columns = ('name', 'size', 'type', 'modified')
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")

        # Configuration des en-têtes avec fonction de tri
        for col in columns:
            self.tree.heading(col, text=col.capitalize(), command=lambda c=col: self.sort_by_column(c))

        # Initialisation de la direction de tri
        self.sort_direction = {col: False for col in columns} # pour ordre croissant ou ordre decroissant

        self.tree.column("name", width=200, anchor=tk.W)
        self.tree.column("size", width=100, anchor=tk.E)
        self.tree.column("type", width=100, anchor=tk.W)
        self.tree.column("modified", width=150, anchor=tk.W)

        # scroolbar
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Event
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Return>", self.on_double_click)
        self.tree.bind("<Button-3>", self.on_right_click)
        self.tree.bind("<F2>", self.on_f2_pressed)

    def sort_by_column(self, column):
        """Trie les éléments par la colonne sélectionnée"""
        self.sort_direction[column] = not self.sort_direction[column]

        # Récupérer tous les éléments
        items = [(self.tree.set(item, column), item) for item in self.tree.get_children('')]

        # Déterminer le type de tri
        if column == 'name':
            # Tri alphabétique pour le nom
            items.sort(reverse=self.sort_direction[column], key=lambda x: x[0].lower())
        elif column == 'size':
            # Tri numérique pour la taille
            items.sort(reverse=self.sort_direction[column],
                       key=lambda x: float(x[0].split()[0]) if x[0] else 0)
        elif column == 'modified':
            # Tri chronologique pour la date
            items.sort(reverse=self.sort_direction[column],
                       key=lambda x: datetime.datetime.strptime(x[0], "%d-%m-%Y %H:%M:%S") if x[
                           0] else datetime.datetime.min)
        else:
            # Tri alphabétique par défaut
            items.sort(reverse=self.sort_direction[column])

        # Réorganiser les éléments dans l'arborescence
        for index, (val, item) in enumerate(items):
            self.tree.move(item, '', index)

        # Mettre à jour l'indicateur de tri dans l'en-tête
        self.update_sort_indicator(column)

    def update_sort_indicator(self, column):
        """Met à jour l'indicateur de tri dans l'en-tête de colonne"""
        # Réinitialiser tous les en-têtes
        for col in self.tree['columns']:
            self.tree.heading(col, text=col.capitalize())

        # Ajouter l'indicateur de tri à la colonne active
        direction = '↓' if self.sort_direction[column] else '↑'
        self.tree.heading(column, text=f"{column.capitalize()} {direction})")

    def scan_current_directory(self):
        """Scanne le dossier courant (utilisé pour d'autres fonctionnalités)"""
        self.all_entries = []
        try:
            current_path = Path(self.navbar.path_entry.get())
            for entry in current_path.iterdir():
                entry_path = current_path / entry.name
                if entry_path.is_dir():
                    self.all_entries.append(f"{entry.name}/")
                else:
                    self.all_entries.append(entry.name)
        except Exception as e:
            messagebox.showerror("Erreur", f"Scan impossible : {e}")
        return self.all_entries

    def search_files(self, search_term):
        """Recherche des fichiers correspondant au terme"""
        search_term = search_term.strip().lower()

        # Réinitialiser l'affichage si la recherche est vide
        if not search_term:
            self.load_directory(self.current_path)
            self.showing_search = False
            return

        self.search_results = []
        self.showing_search = True

        try:
            # Recherche récursive dans tout l'arborescence
            for root, dirs, files in os.walk(self.current_path):
                for name in files + dirs:
                    if search_term in name.lower():
                        full_path = Path(root) / name
                        self.search_results.append(full_path)

                # Limiter la profondeur de recherche si nécessaire (optionnel)
                # if root.count(os.sep) - self.current_path.as_posix().count(os.sep) > 3:
                #     del dirs[:]

            self.display_search_results()

        except Exception as e:
            messagebox.showerror("Erreur", f"Échec de la recherche : {str(e)}")
            self.load_directory(self.current_path)

    def display_search_results(self):
        """Affiche les résultats de la recherche"""
        self.tree.delete(*self.tree.get_children())

        if not self.search_results:
            self.load_directory(self.current_path)
            return

        for path in self.search_results:
            try:
                is_dir = path.is_dir()
                size = path.stat().st_size if not is_dir else ""
                file_type = "Dossier" if is_dir else "Fichier"
                modified = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%d-%m-%Y %H:%M:%S")

                self.tree.insert("", "end",
                                 values=(path.name,
                                         self._format_size(size) if not is_dir else "",
                                         file_type,
                                         modified),
                                 tags=(str(path),))
            except PermissionError:
                continue

    def refresh_favorites_display(self):
        """Actualise l'affichage si on est en mode favoris"""
        if hasattr(self, 'showing_favorites') and self.showing_favorites:
            self.show_favorites()

    def on_right_click(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.show_context_menu(event)

    def on_f2_pressed(self, event):
        """Gère l'appui sur la touche F2 pour renommer un fichier ou un dossier"""
        selected_items = self.tree.selection()
        if not selected_items:
            return  # Aucun élément sélectionné

        item = selected_items[0]  # Récupère le premier élément sélectionné
        entry_path = Path(self.tree.item(item, 'tags')[0])  # Récupère le chemin
        self.rename_file(entry_path)  # Appelle la fonction de renommage

    @staticmethod
    def validate_name(name):
        """Valide le nouveau nom de fichier ou de dossier"""
        if not name:
            return False, "Le nom ne peut pas être vide."

        # Caractères interdits selon le système d'exploitation
        if platform.system() == "Windows":
            invalid_chars = '\\/:*?"<>|'
        else:  # Linux/macOS
            invalid_chars = '/'

        for char in invalid_chars:
            if char in name:
                return False, f"Le nom ne peut pas contenir le caractère : {char}"

        return True, None

    def load_directory(self, path):
        self.showing_favorites = False
        self.current_path = path
        self.tree.delete(*self.tree.get_children())
        if not path.exists() or not path.is_dir():
            return

        try:
            entries = []
            for entry in path.iterdir():
                try:
                    entry_path = path / entry.name
                    is_dir = entry_path.is_dir()
                    size = entry_path.stat().st_size if not is_dir else ""
                    file_type = "Dossier" if is_dir else "fichier"
                    time_modified = datetime.datetime.fromtimestamp(entry_path.stat().st_mtime)
                    modified = time_modified.strftime("%d-%m-%Y %H:%M:%S")

                    entries.append({
                        'name': entry.name,
                        'size': size,
                        'type': file_type,
                        'modified': modified,
                        'path': entry_path,
                        'is_dir': is_dir
                    })
                except PermissionError:
                    continue

            # Trier les entrées par nom par défaut
            entries.sort(key=lambda x: x['name'].lower())

            # Ajouter les entrées triées à l'arborescence
            for entry in entries:
                self.tree.insert("", "end",
                                 values=(entry['name'],
                                         self._format_size(entry['size']) if not entry['is_dir'] else "",
                                         entry['type'],
                                         entry['modified']),
                                 tags=(str(entry['path']),))

        except PermissionError:
            self.tree.insert("", "end",
                             values=("Pas de permission pour ouvrir",
                                     "",
                                     "",
                                     ""))
            self.tree.insert("", "end",
                             values=(f"{path}",
                                     "",
                                     "",
                                     ""))

    def on_double_click(self, event):
        item = self.tree.selection()[0]  # Récupère l'élément sélectionné
        entry_path = Path(self.tree.item(item, 'tags')[0])  # Récupère le chemin

        if entry_path.is_dir():
            # Si c'est un dossier, naviguer dedans
            if self.on_navigate:
                self.on_navigate(entry_path)
        else:
            # Si c'est un fichier, ouvrir avec l'application par défaut ou choisie
            self.open_file(entry_path)

    def open_file(self, path):
        if path.suffix in self.app_choices:  # verifie a presence d'un choix memoriser
            app_path = self.app_choices[path.suffix]
            self.launch_app(app_path, path)
        else:
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", str(path)])
            else:  # Linux
                subprocess.Popen(["xdg-open", str(path)])

    def open_file_with_app(self, file_path):
        """Ouvre une boîte de dialogue pour choisir l'application"""
        # Demander à l'utilisateur de choisir une application
        app_path = filedialog.askopenfilename(
            title="Choisir une application pour ouvrir le fichier",
            filetypes=[("Exécutables", "*.exe"), ("Tous les fichiers", "*.*")]
        )

        if not app_path:
            return  # L'utilisateur a annulé

        # Mémoriser le choix de l'application pour ce type de fichier
        self.app_choices[file_path.suffix] = app_path

        # Ouvrir le fichier avec l'application sélectionnée
        self.launch_app(app_path, file_path)

    @staticmethod
    def launch_app(app_path, file_path):
        try:
            if platform.system() == "Windows":
                subprocess.Popen([app_path, str(file_path)], shell=True)
            else:
                subprocess.Popen([app_path, str(file_path)])
        except Exception as e:
            tk.messagebox.showerror(
                "Erreur",
                f"Impossible d'ouvrir le fichier:\n{str(e)}"
            )

    def show_context_menu(self, event):
        item = self.tree.selection()
        if not item:
            return
        item = item[0]
        entry_path = Path(self.tree.item(item, 'tags')[0])
        menu = Menu(self, tearoff=0)

        favorites = self.favorite_manager.get_favorites()
        is_favorite = str(entry_path) in favorites.values()

        if entry_path.is_file():
            menu.add_command(label="Ouvrir", command=lambda: self.open_file(entry_path))
            menu.add_command(label="Ouvrir avec...", command=lambda: self.open_file_with_app(entry_path))
            menu.add_separator()
        if is_favorite:
            menu.add_command(label="Retirer des favoris", command=lambda: self.remove_from_favorite(entry_path))
        else:
            menu.add_command(label="Ajouter au favoris", command=lambda: self.add_to_favorite(entry_path))
        menu.add_command(label="Afficher les favoris", command=lambda: self.show_favorites())
        menu.add_separator()
        menu.add_command(label="Renommer", command=lambda: self.rename_file(entry_path))
        menu.add_command(label="Supprimer", command=lambda: self.delete_file(entry_path))
        menu.add_command(label="Propriétés", command=lambda: self.show_properties(entry_path))
        menu.add_command(label="Compresser", command=lambda: self.compress_file(entry_path))
        menu.add_command(label="Envoyer vers...", command=lambda: self.send_to(entry_path))
        menu.add_separator()

        menu.add_command(label="Copier le chemin", command=lambda: self.copy_path(entry_path))
        menu.add_command(label="Nouveau dossier", command=self.create_new_folder)
        menu.add_command(label="Nouveau fichier", command=self.create_new_file)
        menu.add_command(label="Ouvrir dans le terminal", command=lambda: self.open_in_terminal(entry_path))

        menu.tk_popup(event.x_root, event.y_root)

    # fonction du menu

    def add_to_favorite(self, path: Path):
        """Ajoute un élément aux favoris"""
        name = simpledialog.askstring("Ajouter aux favoris", "Nom du favori:", initialvalue=path.name)
        if name:
            self.favorite_manager.add_favorite(name, str(path))
            if self.sidebar:
                self.sidebar.recharge_favorite()

    def remove_from_favorite(self, path: Path):
        """Retire un élément des favoris"""
        favorites = self.favorite_manager.get_favorites()
        for name, fav_path in favorites.items():
            if fav_path == str(path):
                self.favorite_manager.remove_favorite(name)
                break
            self.sidebar.recharge_favorite()

    def show_favorites(self):
        """Affiche tous les favoris dans la vue principale"""
        self.showing_favorites = True
        favorites = self.favorite_manager.get_favorites()
        self.tree.delete(*self.tree.get_children())

        if not favorites:
            self.tree.insert("", "end", values=("Aucun favori", "", "", ""))
            return

        for name, path_str in favorites.items():
            path = Path(path_str)
            if path.exists():
                try:
                    is_dir = path.is_dir()
                    size = path.stat().st_size if not is_dir else ""
                    file_type = "Dossier" if is_dir else "Fichier"
                    modified = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%d-%m-%Y %H:%M:%S")

                    self.tree.insert("", "end",
                                     values=(name,
                                             self._format_size(size) if not is_dir else "",
                                             file_type,
                                             modified),
                                     tags=(str(path),))
                except PermissionError:
                    continue

    def rename_file(self, file_path):
        """Renomme un fichier ou un dossier"""
        new_name = simpledialog.askstring("Renommer", "Entrez le nouveau nom :", initialvalue=file_path.name)
        if new_name:
            # Valider le nouveau nom
            is_valid, error_message = self.validate_name(new_name)
            if not is_valid:
                messagebox.showerror("Erreur de validation", error_message)
                return

            try:
                new_path = file_path.parent / new_name
                file_path.rename(new_path)
                self.load_directory(self.current_path)  # Rafraîchir l'affichage
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de renommer :\n{str(e)}")

    def delete_file(self, file_path):
        """Supprime un fichier ou un dossier"""
        if tk.messagebox.askyesno("Supprimer", f"Voulez-vous vraiment supprimer {file_path.name} ?"):
            try:
                if file_path.is_dir():
                    file_path.rmdir()  # Supprime un dossier vide
                else:
                    file_path.unlink()  # Supprime un fichier
                self.load_directory(self.current_path)  # Rafraîchir l'affichage
            except Exception as e:
                tk.messagebox.showerror("Erreur", f"Impossible de supprimer :\n{str(e)}")

    def show_properties(self, file_path):
        """Affiche les propriétés d'un fichier ou d'un dossier"""
        stat = file_path.stat()
        properties = f"Nom : {file_path.name}\n"
        properties += f"Taille : {self._format_size(stat.st_size)}\n"
        properties += f"Créé le : {datetime.datetime.fromtimestamp(stat.st_ctime)}\n"
        properties += f"Modifié le : {datetime.datetime.fromtimestamp(stat.st_mtime)}\n"
        tk.messagebox.showinfo("Propriétés", properties)

    def compress_file(self, file_path):
        """Compresse un fichier ou un dossier en ZIP"""
        from zipfile import ZipFile

        # Demander à l'utilisateur où enregistrer l'archive ZIP
        zip_path = filedialog.asksaveasfilename(
            defaultextension=".zip",
            filetypes=[("Fichiers ZIP", "*.zip")],
            title="Enregistrer l'archive ZIP sous"
        )
        if not zip_path:
            return  # L'utilisateur a annulé

        # Vérifier si le fichier ZIP existe déjà
        if os.path.exists(zip_path):
            if not messagebox.askyesno("Confirmer", "Le fichier existe déjà. Voulez-vous l'écraser ?"):
                return  # L'utilisateur ne veut pas écraser le fichier

        try:
            with ZipFile(zip_path, 'w') as zipf:
                if file_path.is_dir():
                    # Compresser un dossier
                    for root, dirs, files in os.walk(file_path):
                        for file in files:
                            full_path = os.path.join(root, file)
                            arcname = os.path.relpath(full_path, file_path.parent)  # Chemin relatif dans l'archive
                            zipf.write(full_path, arcname)
                else:
                    # Compresser un fichier individuel
                    arcname = file_path.name  # Utiliser uniquement le nom du fichier dans l'archive
                    zipf.write(file_path, arcname)

            messagebox.showinfo("Succès", f"{file_path.name} a été compressé avec succès dans {zip_path}.")
        except Exception as e:
            messagebox.showerror("Erreur", f"Impossible de compresser :\n{str(e)}")

    def send_to(self, file_path):
        """Envoie un fichier ou un dossier vers un autre emplacement"""
        dest_path = filedialog.askdirectory(title="Choisir la destination")
        if dest_path:
            try:
                import shutil
                shutil.move(str(file_path), dest_path)
                self.load_directory(self.current_path)  # Rafraîchir l'affichage
            except Exception as e:
                tk.messagebox.showerror("Erreur", f"Impossible de déplacer :\n{str(e)}")

    def create_new_folder(self):
        """Crée un nouveau dossier dans le répertoire actuel"""
        folder_name = simpledialog.askstring("Nouveau dossier", "Entrez le nom du dossier :")
        if folder_name:
            try:
                new_folder = self.current_path / folder_name
                new_folder.mkdir()
                self.load_directory(self.current_path)  # Rafraîchir l'affichage
            except Exception as e:
                tk.messagebox.showerror("Erreur", f"Impossible de créer le dossier :\n{str(e)}")

    def create_new_file(self):
        """Crée un nouveau fichier dans le répertoire actuel"""
        file_name = simpledialog.askstring("Nouveau fichier", "Entrez le nom du fichier :")
        if file_name:
            try:
                new_file = self.current_path / file_name
                new_file.touch()
                self.load_directory(self.current_path)  # Rafraîchir l'affichage
            except Exception as e:
                tk.messagebox.showerror("Erreur", f"Impossible de créer le fichier :\n{str(e)}")

    def open_in_terminal(self, file_path):
        """Ouvre un terminal dans le répertoire du dossier sélectionné"""
        if file_path.is_dir():
            if platform.system() == "Windows":
                subprocess.Popen(["cmd.exe"], cwd=str(file_path))
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", "-a", "Terminal", str(file_path)])
            else:  # Linux
                subprocess.Popen(["gnome-terminal", "--working-directory", str(file_path)])

    def copy_path(self, path):
        """Copie le chemin du fichier ou du dossier dans le presse-papiers"""
        self.clipboard_clear()
        self.clipboard_append(str(path))
        self.update()  # Nécessaire pour que la copie soit effective

    def _format_size(self, size):
        for unity in ['o', 'ko', 'Mo', 'Go']:
            if size < 1024.0:
                return f"{size:.1f} {unity}"
            size /= 1024.0
        return f"{size:.1f} To"
