import atexit
import json
import os
import threading
from pathlib import Path
from typing import Dict, Set

_DATA_BASE = Path(os.environ.get("DATA_DIR", "data/config")) / "chat_count"
_lock = threading.Lock()
_MEM: Dict[Path, dict] = {}
_DIRTY: Set[Path] = set()
_FLUSH_TIMER: threading.Timer = None
_FLUSH_SEC = float(os.environ.get("CHAT_COUNT_FLUSH_SEC", "5.0"))
_MAX_MEM_FILES = 64


def _bot_dir(bot_uid: str) -> Path:
    p = _DATA_BASE / str(bot_uid)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _path_group(bot_uid: str, threadId: str) -> Path:
    return _bot_dir(bot_uid) / f"group_{threadId}.json"


def _path_global(bot_uid: str) -> Path:
    return _bot_dir(bot_uid) / "global.json"


def _load(path: Path) -> dict:
    cached = _MEM.get(path)
    if cached is not None:
        return cached
    if not path.exists():
        data = {}
    else:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
    if len(_MEM) >= _MAX_MEM_FILES:
        # Evict a clean entry if possible.
        for k in list(_MEM.keys()):
            if k not in _DIRTY:
                _MEM.pop(k, None)
                break
    _MEM[path] = data
    return data


def _write_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp.{threading.get_ident()}")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except Exception:
            pass


def _schedule_flush_locked() -> None:
    global _FLUSH_TIMER
    if _FLUSH_TIMER is not None:
        return
    t = threading.Timer(_FLUSH_SEC, flush_all)
    t.daemon = True
    _FLUSH_TIMER = t
    t.start()


def flush_all() -> None:
    global _FLUSH_TIMER
    with _lock:
        _FLUSH_TIMER = None
        if not _DIRTY:
            return
        pending = [(p, _MEM.get(p)) for p in list(_DIRTY)]
        _DIRTY.clear()
    for p, data in pending:
        if isinstance(data, dict):
            _write_atomic(p, data)


atexit.register(flush_all)


def record_message(bot_uid: str, userId: str, threadId: str, **_ignored):
    tid = str(threadId)
    uid = str(userId)
    with _lock:
        gp_path = _path_group(bot_uid, tid)
        gp = _load(gp_path)
        entry = gp.setdefault(uid, {"count": 0})
        entry["count"] += 1
        _DIRTY.add(gp_path)

        gl_path = _path_global(bot_uid)
        gl = _load(gl_path)
        gentry = gl.setdefault(tid, {"count": 0})
        gentry["count"] += 1
        _DIRTY.add(gl_path)

        _schedule_flush_locked()


def get_top_group(bot_uid: str, threadId: str, n: int = 15) -> list:
    with _lock:
        data = dict(_load(_path_group(str(bot_uid), str(threadId))))
    rows = [{"userId": uid, "count": info.get("count", 0)} for uid, info in data.items() if isinstance(info, dict)]
    rows.sort(key=lambda x: x["count"], reverse=True)
    for i, r in enumerate(rows[:n]):
        r["rank"] = i + 1
    return rows[:n]


def get_top_global(bot_uid: str, n: int = 15) -> list:
    with _lock:
        data = dict(_load(_path_global(str(bot_uid))))
    rows = [{"groupId": gid, "count": info.get("count", 0)} for gid, info in data.items() if isinstance(info, dict)]
    rows.sort(key=lambda x: x["count"], reverse=True)
    for i, r in enumerate(rows[:n]):
        r["rank"] = i + 1
    return rows[:n]


def reset_data(bot_uid: str = None):
    import shutil
    with _lock:
        if bot_uid is None:
            target = _DATA_BASE
            _MEM.clear()
            _DIRTY.clear()
        else:
            target = _bot_dir(str(bot_uid))
            for k in [p for p in _MEM if target in p.parents or p == target]:
                _MEM.pop(k, None)
                _DIRTY.discard(k)
        if not target.exists():
            return 0
        count = sum(1 for _ in target.rglob("*.json"))
        shutil.rmtree(target, ignore_errors=True)
        return count
