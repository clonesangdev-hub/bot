import atexit
import json
import os
import threading
import time
from collections import deque
from typing import Any, Dict, List, Optional


def _clamp_int(val: Any, default: int, lo: int, hi: int) -> int:
    try:
        n = int(val)
    except Exception:
        return default
    return max(lo, min(hi, n))


def _clamp_float(val: Any, default: float, lo: float, hi: float) -> float:
    try:
        n = float(val)
    except Exception:
        return default
    return max(lo, min(hi, n))


_SENSITIVE_KEYS = {"zpw_sek", "zpsid", "cookie", "cookies", "session_cookies", "zlogin_session", "token", "secret", "secret_key", "password"}


def _sanitize_extra(extra: Optional[dict], max_text: int) -> Optional[dict]:
    if not isinstance(extra, dict) or not extra:
        return None
    out: Dict[str, Any] = {}
    for k, v in extra.items():
        ks = str(k)
        if ks.lower() in _SENSITIVE_KEYS:
            continue
        if v is None or v == "":
            continue
        if isinstance(v, (bool, int, float)):
            out[ks[:24]] = v
        elif isinstance(v, str):
            # Drop large/base64-like blobs to keep JSON store ultra-light.
            if v.startswith("data:image/") or len(v) > max_text * 2:
                continue
            out[ks[:24]] = v[:max_text]
        elif isinstance(v, (list, tuple)) and len(v) <= 8:
            small = [x[:64] if isinstance(x, str) else x for x in v if isinstance(x, (bool, int, float, str))]
            if small:
                out[ks[:24]] = small
        if len(out) >= 8:
            break
    return out or None


class LiteJsonStore:
    """Bounded, minified, debounced atomic JSON ring-buffer for WebSocket traffic."""

    def __init__(
        self,
        path: Optional[str] = None,
        max_items: Optional[int] = None,
        max_text: Optional[int] = None,
        flush_sec: Optional[float] = None,
    ):
        data_dir = os.environ.get("DATA_DIR", "data/config")
        self.path = path or os.path.join(data_dir, "ws_store.json")
        self.max_items = _clamp_int(
            max_items if max_items is not None else os.environ.get("WS_STORE_MAX_ITEMS", "200"),
            200, 20, 2000,
        )
        self.max_text = _clamp_int(
            max_text if max_text is not None else os.environ.get("WS_STORE_MAX_TEXT", "240"),
            240, 40, 1000,
        )
        self.flush_sec = _clamp_float(
            flush_sec if flush_sec is not None else os.environ.get("WS_STORE_FLUSH_SEC", "3.0"),
            3.0, 0.2, 60.0,
        )
        self._lock = threading.Lock()
        self._items: deque = deque(maxlen=self.max_items)
        self._stats: Dict[str, int] = {"in": 0, "out": 0, "ev": 0, "ws": 0}
        self._dirty = False
        self._last_flush = 0.0
        self._timer: Optional[threading.Timer] = None
        self._load()

    def _load(self) -> None:
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if not isinstance(raw, dict):
                return
            st = raw.get("st")
            if isinstance(st, dict):
                for k in ("in", "out", "ev", "ws"):
                    self._stats[k] = int(st.get(k, 0) or 0)
            items = raw.get("items")
            if isinstance(items, list):
                for it in items[-self.max_items:]:
                    if isinstance(it, dict):
                        self._items.append(it)
        except Exception:
            pass

    def _schedule_flush_locked(self) -> None:
        if self._timer is not None:
            return
        t = threading.Timer(self.flush_sec, self.flush, kwargs={"force": False})
        t.daemon = True
        self._timer = t
        t.start()

    def record(
        self,
        direction: str,
        kind: str,
        bot_uid: str = "",
        user_id: str = "",
        thread_id: str = "",
        is_group: Optional[bool] = None,
        text: str = "",
        extra: Optional[dict] = None,
    ) -> Dict[str, Any]:
        d = str(direction or "ev")[:8]
        k = str(kind or "msg")[:24]
        item: Dict[str, Any] = {
            "t": int(time.time()),
            "d": d,
            "k": k,
        }
        if bot_uid:
            item["b"] = str(bot_uid)[:32]
        if user_id:
            item["u"] = str(user_id)[:32]
        if thread_id:
            item["tid"] = str(thread_id)[:32]
        if is_group is not None:
            item["gt"] = 1 if is_group else 0
        if text:
            t_str = str(text)
            if not t_str.startswith("data:image/"):
                item["m"] = t_str[:self.max_text]
        sanitized = _sanitize_extra(extra, self.max_text)
        if sanitized:
            item["x"] = sanitized

        with self._lock:
            stat_key = d if d in self._stats else "ev"
            self._stats[stat_key] = self._stats.get(stat_key, 0) + 1
            self._items.append(item)
            self._dirty = True
            self._schedule_flush_locked()
        return item

    def list_items(
        self,
        limit: int = 50,
        direction: Optional[str] = None,
        kind: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        lim = _clamp_int(limit, 50, 1, self.max_items)
        with self._lock:
            src = list(reversed(self._items))
        out: List[Dict[str, Any]] = []
        for it in src:
            if direction and it.get("d") != direction:
                continue
            if kind and it.get("k") != kind:
                continue
            out.append(it)
            if len(out) >= lim:
                break
        return out

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            st = dict(self._stats)
            count = len(self._items)
        try:
            size_bytes = os.path.getsize(self.path) if os.path.isfile(self.path) else 0
        except Exception:
            size_bytes = 0
        return {
            "st": st,
            "count": count,
            "max_items": self.max_items,
            "bytes": size_bytes,
            "path": self.path,
        }

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
            self._stats = {"in": 0, "out": 0, "ev": 0, "ws": 0}
            self._dirty = True
            if self._timer is not None:
                try:
                    self._timer.cancel()
                except Exception:
                    pass
                self._timer = None
        self.flush(force=True)

    def flush(self, force: bool = False) -> bool:
        with self._lock:
            self._timer = None
            if not self._dirty and not force:
                return False
            if not force and (time.time() - self._last_flush) < (self.flush_sec * 0.5):
                self._schedule_flush_locked()
                return False
            payload = {
                "v": 1,
                "st": dict(self._stats),
                "items": list(self._items),
            }
            self._dirty = False
            self._last_flush = time.time()
            raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=str)

            tmp_path = f"{self.path}.tmp.{threading.get_ident()}"
            try:
                parent = os.path.dirname(self.path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                with open(tmp_path, "w", encoding="utf-8") as f:
                    f.write(raw)
                os.replace(tmp_path, self.path)
                return True
            except Exception:
                self._dirty = True
                try:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                except Exception:
                    pass
                return False


ws_store = LiteJsonStore()
atexit.register(ws_store.flush, True)
