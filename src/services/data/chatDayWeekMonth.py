import datetime
import threading
import json
import os
_VN = datetime.timezone(datetime.timedelta(hours=7))
DATA_DIR = "data/topchat"
_buffer = {}
_bufferLock = threading.Lock()
_flusherStarted = False
def _now():
    return datetime.datetime.now(_VN)
def _today():
    return _now().strftime("%Y-%m-%d")
def _week_key():
    return _now().strftime("%Y-W%W")
def _month_key():
    return _now().strftime("%Y-%m")
def _file_path(bot_uid: str, thread_id: str) -> str:
    return os.path.join(DATA_DIR, str(bot_uid), f"{thread_id}.json")
def _load(bot_uid: str, thread_id: str) -> dict:
    path = _file_path(bot_uid, thread_id)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}
def _save(bot_uid: str, thread_id: str, gd: dict):
    path = _file_path(bot_uid, thread_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(gd, f, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        pass
def _bump(gd: dict, uid: str):
    day = gd.setdefault("daily", {"_key": ""})
    if day.get("_key") != _today():
        day.clear()
        day["_key"] = _today()
    day[uid] = day.get(uid, 0) + 1
    wk = gd.setdefault("weekly", {"_key": ""})
    if wk.get("_key") != _week_key():
        wk.clear()
        wk["_key"] = _week_key()
    wk[uid] = wk.get(uid, 0) + 1
    mo = gd.setdefault("monthly", {"_key": ""})
    if mo.get("_key") != _month_key():
        mo.clear()
        mo["_key"] = _month_key()
    mo[uid] = mo.get(uid, 0) + 1
def _merge_counters(base: dict, inc: dict):
    for period in ("daily", "weekly", "monthly"):
        ib = inc.get(period)
        if not isinstance(ib, dict):
            continue
        bb = base.setdefault(period, {})
        if bb.get("_key") != ib.get("_key"):
            bb.clear()
        for k, v in ib.items():
            if k == "_key":
                bb["_key"] = v
            else:
                bb[k] = bb.get(k, 0) + int(v or 0)
def _flush_now():
    with _bufferLock:
        batch = list(_buffer.items())
        _buffer.clear()
    if not batch:
        return
    for (bot_uid, tid), inc in batch:
        try:
            base = _load(bot_uid, tid)
            _merge_counters(base, inc)
            _save(bot_uid, tid, base)
        except Exception:
            pass
def _start_flusher():
    global _flusherStarted
    with _bufferLock:
        if _flusherStarted:
            return
        _flusherStarted = True
    import time
    def loop():
        while True:
            time.sleep(10)
            _flush_now()
    threading.Thread(target=loop, daemon=True).start()
def topChatListener(self, message, data, userId, threadId, type):
    tid = str(threadId)
    uid = str(userId)
    _start_flusher()
    key = (str(self.uid), tid)
    with _bufferLock:
        gd = _buffer.get(key)
        if gd is None:
            gd = {}
            _buffer[key] = gd
        _bump(gd, uid)
def get_dwm_top(bot_uid: str, thread_id: str, period: str, n: int = 15) -> list:
    base = _load(bot_uid, str(thread_id))
    key = (str(bot_uid), str(thread_id))
    with _bufferLock:
        pending = _buffer.get(key)
        if pending:
            import copy
            base = copy.deepcopy(base)
            _merge_counters(base, pending)
    bucket = base.get(period, {})
    items = [(k, v) for k, v in bucket.items() if k != "_key"]
    if not items:
        return []
    items.sort(key=lambda x: x[1], reverse=True)
    items = items[:n]
    return [
        {"rank": i + 1, "userId": uid, "count": int(count)}
        for i, (uid, count) in enumerate(items)
    ]