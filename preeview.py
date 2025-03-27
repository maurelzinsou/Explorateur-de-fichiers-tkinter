import tkinter as tk
from tkinter import ttk
from pathlib import Path
import datetime
from PIL import Image, ImageTk


class Preeview(ttk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.selected_path = None
        self.icon_cache = {}  # Cache pour les icônes
        self.icon_size = (32, 32)  # Taille par défaut des petites icônes
        self.large_icon_size = (128, 128)  # Taille des grandes icônes de prévisualisation
        self.create_widgets()
        self.configure(relief=tk.GROOVE, borderwidth=2)
        self.load_default_icons()

    def create_widgets(self):
        # Frame pour l'icône et le nom du fichier
        self.icon_frame = ttk.Frame(self)
        self.icon_frame.pack(pady=10, fill=tk.X)

        self.icon_label = ttk.Label(self.icon_frame)
        self.icon_label.pack(side=tk.LEFT, padx=5)

        self.name_label = ttk.Label(self.icon_frame, font=('Arial', 12, 'bold'))
        self.name_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Frame pour les détails du fichier
        details_frame = ttk.LabelFrame(self, text="Détails", padding=10)
        details_frame.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        self.details = {
            'type': self.add_detail_row(details_frame, "Type:"),
            'size': self.add_detail_row(details_frame, "Taille:"),
            'modified': self.add_detail_row(details_frame, "Modifié le:"),
            'created': self.add_detail_row(details_frame, "Créé le:"),
            'path': self.add_detail_row(details_frame, "Emplacement:")
        }

        # Zone de prévisualisation (pour images ou icônes)
        self.preview_frame = ttk.Frame(self, style='Preview.TFrame')
        self.preview_frame.pack(pady=10, fill=tk.BOTH, expand=True, padx=10)

        style = ttk.Style()
        style.configure('Preview.TFrame', background='white')

    @staticmethod
    def add_detail_row(parent, text):
        """Crée une ligne de détail avec un label et une valeur"""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=2)

        label = ttk.Label(frame, text=text, width=15, anchor=tk.W)
        label.pack(side=tk.LEFT, padx=2)

        value = ttk.Label(frame, anchor=tk.W)
        value.pack(side=tk.LEFT, fill=tk.X, expand=True)

        return value

    def load_default_icons(self):
        """Charge les icônes par défaut"""
        icon_types = {
            'folder': 'icons/folder_2.png',
            'file': 'icons/file_2.png',
            'image': 'icons/image.png',  # Icône générique pour les images
            'document': 'icons/doc.png',
            'archive': 'icons/archive.png',
            'code': 'icons/code.png',
            'audio': 'icons/audio.png',
            'video': 'icons/video.png',
            'pdf': 'icons/pdf.png',
            'spreadsheet': 'icons/excel-file.png',
            'executable': 'icons/gear.png'
        }

        for key, path in icon_types.items():
            try:
                # Charger et redimensionner l'icône
                img = Image.open(path)
                img_small = img.resize(self.icon_size, Image.LANCZOS)
                img_large = img.resize(self.large_icon_size, Image.LANCZOS)

                self.icon_cache[key] = {
                    'small': ImageTk.PhotoImage(img_small),
                    'large': ImageTk.PhotoImage(img_large)
                }
            except Exception as e:
                print(f"Erreur de chargement de l'icône {key}: {e}")
                # Créer une icône vide en cas d'erreur
                empty_img = Image.new('RGBA', self.icon_size, (0, 0, 0, 0))
                self.icon_cache[key] = {
                    'small': ImageTk.PhotoImage(empty_img),
                    'large': ImageTk.PhotoImage(empty_img)
                }

    def get_file_icon(self, path, size="small"):
        icon_key = self.get_icon_key(path)
        return self.icon_cache.get(icon_key, {}).get(size, self.icon_cache['file'][size])

    def get_icon_key(self, path):
        try:
            if path.is_dir():
                return 'folder'

            ext = path.suffix.lower()

            # Images
            if ext in {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tif', '.webp'}:
                return 'image'

            # Documents
            elif ext in {'.doc', '.docx', '.odt', '.rtf'}:
                return 'document'

            # Archives
            elif ext in {'.zip', '.rar', '.7z', '.tar', '.gz'}:
                return 'archive'

            # Code
            elif ext in {'.py', '.js', '.html', '.css', '.java', '.c', '.cpp', '.h'}:
                return 'code'

            # Audio
            elif ext in {'.mp3', '.wav', '.ogg', '.flac', '.aac'}:
                return 'audio'

            # Vidéo (icône seulement, pas de prévisualisation)
            elif ext in {'.mp4', '.avi', '.mkv', '.mov', '.wmv'}:
                return 'video'

            # PDF
            elif ext == '.pdf':
                return 'pdf'

            # Tableurs
            elif ext in {'.xls', '.xlsx', '.ods', '.csv'}:
                return 'spreadsheet'

            # Exécutables
            elif ext in {'.exe', '.msi', '.bat', '.sh', '.app'}:
                return 'executable'

            # Par défaut
            else:
                return 'file'

        except Exception as e:
            print(f"Erreur de chargement de l'icône: {e}")
            return 'file'

    def update_preview(self, path):
        """Met à jour l'ensemble de la prévisualisation"""
        self.selected_path = Path(path)

        for widget in self.preview_frame.winfo_children():
            widget.destroy()

        # Mise à jour de l'icône et du nom
        self.update_icon_and_name()

        # Mise à jour des détails
        self.update_details()

        # Gestion de la prévisualisation
        if self.selected_path.is_file() and self.is_image_file():
            self.show_image_preview()
        else:
            self.show_icon_preview()

    def update_icon_and_name(self):
        """Met à jour l'icône et le nom du fichier"""
        icon_image = self.get_file_icon(self.selected_path, "small")
        self.icon_label.configure(image=icon_image)
        self.icon_label.image = icon_image
        self.name_label.configure(text=self.selected_path.name)

    def update_details(self):
        """Met à jour les détails du fichier"""
        stat = self.selected_path.stat()
        self.details['type'].configure(
            text="Dossier" if self.selected_path.is_dir() else "Fichier")

        self.details['size'].configure(
            text=self.format_size(stat.st_size) if self.selected_path.is_file() else "-")

        self.details['modified'].configure(
            text=datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%d-%m-%Y %H:%M:%S"))

        self.details['created'].configure(
            text=datetime.datetime.fromtimestamp(stat.st_ctime).strftime("%d-%m-%Y %H:%M:%S"))

        self.details['path'].configure(text=str(self.selected_path.parent))

    def is_image_file(self):
        """Vérifie si le fichier est une image"""
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tif', '.webp'}
        return self.selected_path.suffix.lower() in image_extensions

    def show_image_preview(self):
        """Affiche la prévisualisation de l'image"""
        try:
            img = Image.open(self.selected_path)
            img.thumbnail((300, 300), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)

            label = ttk.Label(self.preview_frame, image=photo, background='white')
            label.image = photo
            label.pack(fill=tk.BOTH, expand=True)
        except Exception as e:
            print(f"Erreur de chargement de l'image: {e}")
            self.show_icon_preview()

    def show_icon_preview(self):
        icon = self.get_file_icon(self.selected_path, 'large')
        label = ttk.Label(self.preview_frame, image=icon, background='white')
        label.image = icon
        label.pack(fill=tk.BOTH, expand=True)

    @staticmethod
    def format_size(size):
        """Formate la taille du fichier en unités lisible"""
        for unit in ['o', 'Ko', 'Mo', 'Go']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} To"