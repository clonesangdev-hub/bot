import os
import json
import time
import random
import threading
from app.core.index import *
STATE_PATH = os.path.join("data", "fping_state.json")
_lock = threading.Lock()
_STATE_CACHE = None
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
            logger.error(f"[fping] Failed to read {STATE_PATH}: {e}")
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
            logger.error(f"[fping] Failed to write {STATE_PATH}: {e}")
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
def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2
def _fetch_name(self, uid):
    try:
        info = self.fetchUserInfo(str(uid))
        profiles = getattr(info, "changed_profiles", {}) or {}
        profile = profiles.get(str(uid)) or {}
        return profile.get("displayName") or profile.get("zaloName") or str(uid)
    except Exception:
        return str(uid)
def _fake_typing(self, threadId, type, min_s=0.5, max_s=1.1, debug=False):
    try:
        result = self.setTyping(threadId, type)
        if debug:
            print(f"[fping][DEBUG] setTyping(threadId={threadId!r}, type={type!r}) -> {result!r}")
    except Exception as e:
        if debug:
            import traceback
            print(f"[fping][DEBUG] setTyping LỖI: {e}")
            traceback.print_exc()
        else:
            logger.error(f"[fping] setTyping lỗi: {e}")
    time.sleep(random.uniform(min_s, max_s))
def _send_faketype_card(self, data, userId, threadId, type, success, body_text):
    name = _fetch_name(self, userId)
    mention_tag = f"@{name}"
    title_line = "FAKETYPE"
    status_line = "SUCCESS" if success else "FAILED"
    full_text = f"{mention_tag}\n{title_line}\n{status_line}\n{body_text}"
    cursor = 0
    mention_len = _utf16_len(mention_tag)
    mention_obj = Mention(str(userId), length=mention_len, offset=cursor, auto_format=False)
    cursor += mention_len + 1
    title_offset = cursor
    title_len = _utf16_len(title_line)
    cursor += title_len + 1
    status_offset = cursor
    status_len = _utf16_len(status_line)
    title_color = "1abc9c"
    status_color = "2ecc71" if success else "e74c3c"
    styles = [
        MessageStyle(offset=title_offset, length=title_len, style="bold", auto_format=False),
        MessageStyle(offset=title_offset, length=title_len, style="color", color=title_color, auto_format=False),
        MessageStyle(offset=status_offset, length=status_len, style="bold", auto_format=False),
        MessageStyle(offset=status_offset, length=status_len, style="color", color=status_color, auto_format=False),
    ]
    msg_obj = Message(text=full_text, mention=mention_obj, style=MultiMsgStyle(styles))
    try:
        self.replyMessage(msg_obj, data, threadId, type, ttl=0)
    except Exception as e:
        logger.error(f"[fping] Gửi thẻ lỗi, fallback text thường: {e}")
        try:
            self.replyMessageStyle(f"{title_line} — {status_line}\n{body_text}", data, threadId, type, ttl=0, color="r", title="ERROR", userId=userId)
        except Exception as e2:
            logger.error(f"[fping] fallback cũng lỗi: {e2}")
def _cmd_ping(self, message, data, userId, threadId, type):
    t0 = time.time()
    _fake_typing(self, threadId, type, debug=True)
    ms = int((time.time() - t0) * 1000)
    self.replyMessageStyle(f"Pong! {ms} ms", data, threadId, type, ttl=0, color="gr", title="SUCCESS", userId=userId)
def _cmd_toggle(self, message, data, userId, threadId, type, value):
    if self.permissionLevel(userId, threadId) < PermissionLevel.GROUP_ADMIN.value:
        _send_faketype_card(self, data, userId, threadId, type, False,
                             "Cần quyền Group Admin trở lên để bật/tắt.")
        return
    _set_enabled(threadId, value, uid=getattr(self, "uid", ""))
    if value:
        try:
            result = self.setTyping(threadId, type)
            print(f"[fping][DEBUG] setTyping (bật) -> {result!r}")
        except Exception as e:
            import traceback
            print(f"[fping][DEBUG] setTyping (bật) LỖI: {e}")
            traceback.print_exc()
        _send_faketype_card(self, data, userId, threadId, type, True,
                             "Fake typing đã được BẬT ✅.")
    else:
        _send_faketype_card(self, data, userId, threadId, type, True,
                             "Fake typing đã được tắt ❌.")
def fpingCommand(self, message, data, userId, threadId, type):
    try:
        text = getattr(message, "text", None)
        if text is None:
            text = str(message)
        args = text.split()[1:]
        sub = args[0].lower() if args else ""
        if sub == "on":
            _cmd_toggle(self, message, data, userId, threadId, type, True)
        elif sub == "off":
            _cmd_toggle(self, message, data, userId, threadId, type, False)
        else:
            _cmd_ping(self, message, data, userId, threadId, type)
    except Exception as e:
        logger.error(f"[fping] Lỗi: {e}")
        try:
            self.replyMessageStyle(f"Lỗi: {e}", data, threadId, type, ttl=0, color="r", title="ERROR", userId=userId)
        except Exception:
            pass
def fpingIntercept(self, message, data, userId, threadId, type):
    try:
        enabled = _is_enabled(threadId, uid=getattr(self, "uid", ""))
        if enabled:
            try:
                result = self.setTyping(threadId, type)
                print(f"[fping][DEBUG][intercept] setTyping -> {result!r}")
            except Exception as e:
                import traceback
                print(f"[fping][DEBUG][intercept] setTyping LỖI: {e}")
                traceback.print_exc()
    except Exception as e:
        logger.error(f"[fping] intercept lỗi: {e}")
    return False
dependencies = {
    "name": "faketype",
    "alias": ["fping", "ft"],
    "permission": 0,
    "cooldown": 2,
    "description": "Fake-typing indicator. Usage: faketype / faketype on / faketype off (Group Admin+ for on/off).",
    "intercept": fpingIntercept,
    "main": fpingCommand,
}