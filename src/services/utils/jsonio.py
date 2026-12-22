from app.library.packages import *
import threading
from threading import RLock
from collections import OrderedDict

sf = 'Data'
file_lock = RLock()
_PRETTY_JSON = os.environ.get("PRETTY_JSON") == "1"
_MAX_SETTINGS_CACHE = 32
_SETTINGS_CACHE: "OrderedDict[str, dict]" = OrderedDict()


def _dump_json(obj, file):
    if _PRETTY_JSON:
        json.dump(obj, file, ensure_ascii=False, indent=4)
    else:
        json.dump(obj, file, ensure_ascii=False, separators=(",", ":"))


def invalidate_settings_cache(uid=None):
    with file_lock:
        if uid is None:
            _SETTINGS_CACHE.clear()
        else:
            _SETTINGS_CACHE.pop(str(uid), None)


def _cache_put(key, path, data):
    try:
        st = os.stat(path)
        _SETTINGS_CACHE[key] = (st.st_mtime_ns, st.st_size, data)
        _SETTINGS_CACHE.move_to_end(key)
        while len(_SETTINGS_CACHE) > _MAX_SETTINGS_CACHE:
            _SETTINGS_CACHE.popitem(last=False)
    except OSError:
        _SETTINGS_CACHE.pop(key, None)


def read_settings(uid):
    key = str(uid)
    data_file_path = f"data/config/bot/{sf}-{key}.json"
    with file_lock:
        try:
            st = os.stat(data_file_path)
        except FileNotFoundError:
            _SETTINGS_CACHE.pop(key, None)
            return {}
        cached = _SETTINGS_CACHE.get(key)
        if cached is not None and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
            _SETTINGS_CACHE.move_to_end(key)
            return cached[2]
        try:
            with open(data_file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
                if not isinstance(data, dict):
                    data = {}
        except (FileNotFoundError, json.JSONDecodeError):
            _SETTINGS_CACHE.pop(key, None)
            return {}
        _SETTINGS_CACHE[key] = (st.st_mtime_ns, st.st_size, data)
        _SETTINGS_CACHE.move_to_end(key)
        while len(_SETTINGS_CACHE) > _MAX_SETTINGS_CACHE:
            _SETTINGS_CACHE.popitem(last=False)
        return data


_TURSO_CFG_FILES = frozenset({
    "adv_status.json",
    "adv_config.json",
    "adv_allow.json",
    "adv_disable.json",
    "adv_card.json",
    "rep_react.json",
    "reactor_burst.json",
    "web_checkin_config.json",
    "web_checkin_users.json",
})


def _turso_sync_debounced(key: str, data, delay: float = 3.0):
    try:
        from app.ws.turso_store import turso_store
        if not turso_store.is_restoring():
            turso_store.set_debounced(key, data, delay=delay)
    except Exception:
        pass


def write_settings(uid, settings):
    key = str(uid)
    data_file_path = f"data/config/bot/{sf}-{key}.json"
    with file_lock:
        ensure_dir(os.path.dirname(data_file_path))
        tmp_path = f"{data_file_path}.tmp.{threading.get_ident()}"
        try:
            with open(tmp_path, 'w', encoding='utf-8') as file:
                _dump_json(settings, file)
            os.replace(tmp_path, data_file_path)
        except Exception:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
            raise
        if isinstance(settings, dict):
            _cache_put(key, data_file_path, settings)
            _turso_sync_debounced(f"bot_settings:{key}", settings, delay=3.0)
        else:
            _SETTINGS_CACHE.pop(key, None)


def update_settings(uid, mutator_fn):
    key = str(uid)
    data_file_path = f"data/config/bot/{sf}-{key}.json"
    with file_lock:
        try:
            with open(data_file_path, 'r', encoding='utf-8') as file:
                settings = json.load(file)
                if not isinstance(settings, dict):
                    settings = {}
        except (FileNotFoundError, json.JSONDecodeError):
            settings = {}
        settings = mutator_fn(settings) or settings
        ensure_dir(os.path.dirname(data_file_path))
        tmp_path = f"{data_file_path}.tmp.{threading.get_ident()}"
        try:
            with open(tmp_path, 'w', encoding='utf-8') as file:
                _dump_json(settings, file)
            os.replace(tmp_path, data_file_path)
        except Exception:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
            raise
        if isinstance(settings, dict):
            _cache_put(key, data_file_path, settings)
            _turso_sync_debounced(f"bot_settings:{key}", settings, delay=3.0)
        else:
            _SETTINGS_CACHE.pop(key, None)
        return settings


def load_json(path, default=None):
    if not os.path.exists(path):
        return default if default is not None else {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default if default is not None else {}


def save_json(path, data):
    with file_lock:
        parent = os.path.dirname(path)
        if parent:
            ensure_dir(parent)
        tmp_path = f"{path}.tmp.{threading.get_ident()}"
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                _dump_json(data, f)
            os.replace(tmp_path, path)
        except Exception:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
            raise
        base = os.path.basename(path)
        prefix = f"{sf}-"
        if base.startswith(prefix) and base.endswith(".json"):
            uid = base[len(prefix):-5]
            if uid:
                _SETTINGS_CACHE.pop(uid, None)
                if isinstance(data, dict):
                    _turso_sync_debounced(f"bot_settings:{uid}", data, delay=3.0)
        elif base in _TURSO_CFG_FILES:
            _turso_sync_debounced(f"cfg:{base}", data, delay=2.0)


def ensure_dir(path: str):
    if path:
        os.makedirs(path, exist_ok=True)
