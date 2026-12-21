import os
import threading
ASSETS_ROOT = os.path.join("data", "assets", "th")
CATEGORY_DIRS = {
    "heroes": "heroes",
    "pets": "pets",
    "items": "items",
    "effects": "effects",
    "backgrounds": "backgrounds",
    "icons": "icons",
    "fonts": "fonts",
    "ui": "ui",
}
EXT_PRIORITY = (".gif", ".png", ".webp", ".jpg", ".jpeg")
_lock = threading.Lock()
class AssetManager:
    def __init__(self):
        self._path_cache = {}
        for d in CATEGORY_DIRS.values():
            os.makedirs(os.path.join(ASSETS_ROOT, d), exist_ok=True)
    def _folder(self, category):
        return os.path.join(ASSETS_ROOT, CATEGORY_DIRS.get(category, category))
    def get_asset(self, category, key):
        if not key:
            return None
        cache_key = (category, key)
        with _lock:
            if cache_key in self._path_cache:
                return self._path_cache[cache_key]
        folder = self._folder(category)
        found = None
        for ext in EXT_PRIORITY:
            p = os.path.join(folder, f"{key}{ext}")
            if os.path.exists(p):
                found = p
                break
        with _lock:
            self._path_cache[cache_key] = found
        return found
    def list_status(self):
        out = {}
        for cat, d in CATEGORY_DIRS.items():
            folder = os.path.join(ASSETS_ROOT, d)
            try:
                files = sorted(f for f in os.listdir(folder)
                                if os.path.isfile(os.path.join(folder, f)))
            except OSError:
                files = []
            out[cat] = files
        return out
    def clear_cache(self, category=None):
        with _lock:
            if category is None:
                self._path_cache.clear()
            else:
                for k in list(self._path_cache):
                    if k[0] == category:
                        del self._path_cache[k]
_manager = None
_manager_lock = threading.Lock()
def get_manager():
    global _manager
    if _manager is None:
        with _manager_lock:
            if _manager is None:
                _manager = AssetManager()
    return _manager