import os
import json
import time
import threading
from app.core.index import *
STATE_PATH   = os.path.join("data", "stping_state.json")
_lock        = threading.Lock()
_TICK_SEC    = 5
_loop_started = False
_loop_lock    = threading.Lock()
_STATE_CACHE   = None
def _load_state():
    global _STATE_CACHE
    with _lock:
        if _STATE_CACHE is not None:
            return _STATE_CACHE
        if not os.path.exists(STATE_PATH):
            _STATE_CACHE = {}
            return _STATE_CACHE
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                _STATE_CACHE = data if isinstance(data, dict) else {}
        except Exception as e:
            logger.error(f"[stping] Failed to read {STATE_PATH}: {e}")
            _STATE_CACHE = {}
        return _STATE_CACHE
def _save_state(state):
    global _STATE_CACHE
    with _lock:
        _STATE_CACHE = dict(state) if isinstance(state, dict) else {}
        try:
            os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
            with open(STATE_PATH, "w", encoding="utf-8") as f:
                json.dump(_STATE_CACHE, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"[stping] Failed to write {STATE_PATH}: {e}")
def _state_key(uid, threadId):
    u = str(uid or "").strip()
    t = str(threadId)
    return f"{u}:{t}" if u else t
def _is_enabled(threadId, uid=""):
    st = _load_state()
    if uid:
        sk = _state_key(uid, threadId)
        if sk in st:
            return bool(st.get(sk, False))
    return bool(st.get(str(threadId), False))
def _set_enabled(threadId, value, uid=""):
    state = _load_state()
    state[_state_key(uid, threadId)] = bool(value)
    _save_state(state)
def _set_enabled_all(this, value):
    try:
        group_ids = [str(g) for g in this.fetchAllGroups().gridVerMap.keys()]
    except Exception as e:
        logger.error(f"[stping] fetchAllGroups lỗi: {e}")
        return 0
    uid = getattr(this, "uid", "")
    state = _load_state()
    for gid in group_ids:
        state[_state_key(uid, gid)] = bool(value)
    _save_state(state)
    return len(group_ids)
def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2
def _tag_send(self, data, userId, threadId, type, title, body, title_color="2ecc71"):
    _map = {"FAILED": ("r", "ERROR"), "SUCCESS": ("gr", "SUCCESS"), "WARRING": ("yl", "WARNING"), "WARNING": ("yl", "WARNING")}
    color, title_key = _map.get(title, ("yl", title or "WARNING"))
    try:
        self.replyMessageStyle(body, data, threadId, type, color=color, title=title_key, userId=userId)
    except Exception as e:
        logger.error(f"[stping] gửi tin lỗi: {e}")
        try:
            self.send(Message(text=f"{title_key}\n{body}"), threadId, type)
        except Exception:
            pass
def _typing_loop(self):
    my_uid = str(getattr(self, "uid", "") or "")
    prefix = f"{my_uid}:" if my_uid else ""
    while True:
        try:
            state = _load_state()
            enabled_ids = []
            for key, v in state.items():
                if not v:
                    continue
                ks = str(key)
                if ":" in ks:
                    if prefix and ks.startswith(prefix):
                        enabled_ids.append(ks[len(prefix):])
                else:
                    enabled_ids.append(ks)
            for gid in enabled_ids:
                try:
                    self.setTyping(gid, ThreadType.GROUP)
                except Exception as e:
                    logger.error(f"[stping] setTyping lỗi (thread {gid}): {e}")
        except Exception as e:
            logger.error(f"[stping] vòng lặp nền lỗi: {e}")
        time.sleep(_TICK_SEC)
def _ensure_loop_started(self):
    global _loop_started
    with _loop_lock:
        if _loop_started:
            return
        _loop_started = True
        t = threading.Thread(target=_typing_loop, args=(self,), daemon=True)
        t.start()
def stpingCommand(self, message, data, userId, threadId, type):
    _ensure_loop_started(self)
    text = getattr(message, "text", None) or ""
    args = text.split()[1:]
    sub  = args[0].lower() if args else ""
    if sub == "":
        _tag_send(
            self, data, userId, threadId, type,
            "WARRING",
            f"Use {self.prefix}stping on/off/all to fake typing",
            title_color="f1c40f",
        )
        return
    if self.permissionLevel(userId, threadId) < PermissionLevel.GROUP_ADMIN.value:
        _tag_send(
            self, data, userId, threadId, type,
            "FAILED",
            "Cần quyền Group Admin trở lên để bật/tắt.",
            title_color="e74c3c",
        )
        return
    if sub == "on":
        _set_enabled(threadId, True, uid=getattr(self, "uid", ""))
        _tag_send(
            self, data, userId, threadId, type,
            "SUCCESS",
            "Đã bật faketyping ở nhóm này.",
            title_color="2ecc71",
        )
    elif sub == "off":
        _set_enabled(threadId, False, uid=getattr(self, "uid", ""))
        _tag_send(
            self, data, userId, threadId, type,
            "SUCCESS",
            "Đã tắt faketyping ở nhóm này.",
            title_color="2ecc71",
        )
    elif sub == "all":
        count = _set_enabled_all(self, True)
        _tag_send(
            self, data, userId, threadId, type,
            "SUCCESS",
            f"Đã bật faketyping ở all nhóm ({count} nhóm).",
            title_color="2ecc71",
        )
    else:
        _tag_send(
            self, data, userId, threadId, type,
            "WARRING",
            f"Use {self.prefix}stping on/off/all to fake typing",
            title_color="f1c40f",
        )
def stpingIntercept(self, message, data, userId, threadId, type):
    if any(_load_state().values()):
        _ensure_loop_started(self)
    return False
dependencies = {
    "name":        "stping",
    "permission":  0,
    "cooldown":    2,
    "description": "Fake typing indicator (chạy nền liên tục). Use stping on/off/all to fake typing (Group Admin+ for on/off/all).",
    "intercept":   stpingIntercept,
    "main":        stpingCommand,
}