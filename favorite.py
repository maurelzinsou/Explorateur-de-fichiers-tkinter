import json
from pathlib import Path
from typing import Dict, List, Callable
import os


class FavoriteManager:
    def __init__(self):
        self.favorites_file = Path.home() / "file_explorer_favorites.json"
        self.favorites: Dict[str, str] = self._load_favorites()
        self.observers: List[Callable] = []

    def add_observer(self, callback: Callable):
        """Ajoute une fonction à appeler quand les favoris changent"""
        self.observers.append(callback)

    def _notify_observers(self):
        """Notifie tous les observateurs d'un changement"""
        for callback in self.observers:
            callback()

    def _load_favorites(self) -> Dict[str, str]:
        try:
            if self.favorites_file.exists():
                with open(self.favorites_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def _save_favorites(self):
        with open(self.favorites_file, 'w', encoding='utf-8') as f:
            json.dump(self.favorites, f, ensure_ascii=False, indent=4)

    def add_favorite(self, name: str, path: str):
        self.favorites[name] = path
        self._save_favorites()
        self._notify_observers()

    def remove_favorite(self, name: str):
        if name in self.favorites:
            del self.favorites[name]
            self._save_favorites()
            self._notify_observers()

    def get_favorites(self) -> Dict[str, str]:
        return self.favorites

    def get_favorite_paths(self) -> List[str]:
        return list(self.favorites.values())
