import time
import threading
from app.core.index import *
from app.module.commandLoader import _reply_rich, _import_style_safe
_FALLBACK_TAG = {"WARNING": "c_f7b503+b", "SUCCESS": "c_15a85f+b", "IGNORE": "c_db342e+b"}
_FALLBACK_TEXT = {"WARNING": "WARNING", "SUCCESS": "SUCCESS", "IGNORE": "IGNORE"}
def _titled_send(self, data, userId, threadId, type, title_key, body):
    title_text = _FALLBACK_TEXT.get(title_key, title_key)
    tag = _FALLBACK_TAG.get(title_key, "c_f7b503+b")
    body_tag = "f_12"
    try:
        style_mod = _import_style_safe()
        if style_mod is None:
            raise RuntimeError("style.py không load được")
        ts = style_mod.get_title_style(self.uid, title_key)
        title_text = ts["text"]
        tag = style_mod.build_title_tag(self.uid, title_key)
        ts_all = style_mod._ts_load(self.uid) or {}
        body_parts = []
        if ts_all.get("bold_all", False):
            body_parts.append("b")
        if ts_all.get("gc_all", False) or ts_all.get("gcv_all", False):
            body_parts.append("u")
        if ts_all.get("gcv_all", False):
            body_parts.append("s")
        if ts_all.get("italic_all", False):
            body_parts.append("i")
        body_parts.append("f_12")
        body_tag = ",".join(body_parts)
    except Exception as e:
        logger.errorw(f"[whitelist] đọc titleStyle '{title_key}' lỗi, dùng mặc định: {e}")
    _reply_rich(
        self, data, threadId, type,
        [(title_text + "\n", tag), (body, body_tag)],
        quote=False, userId=userId,
    )
_PENDING = {}
_PLOCK = threading.Lock()
_PENDING_TTL = 60
def _key(bot_uid, threadId, userId):
    return f"{bot_uid}:{threadId}:{userId}"
def _gc_pending():
    now = time.time()
    with _PLOCK:
        dead = [k for k, v in _PENDING.items() if now - v["ts"] > _PENDING_TTL]
        for k in dead:
            _PENDING.pop(k, None)
def _fetch_group_names(self, group_ids):
    names = {gid: str(gid) for gid in group_ids}
    if not group_ids:
        return names
    try:
        gi = self.fetchGroupInfo({gid: 0 for gid in group_ids})
        grid_map = getattr(gi, "gridInfoMap", None) or {}
        for gid in group_ids:
            info = grid_map.get(str(gid)) or grid_map.get(gid)
            if info:
                name = info.get("name") if isinstance(info, dict) else getattr(info, "name", None)
                if name:
                    names[gid] = name
    except Exception as e:
        logger.errorw(f"[whitelist] fetchGroupInfo lỗi: {e}")
    return names
def whitelistCommand(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    bot_on_map = settings.get("botOn", {})
    group_ids = [gid for gid, on in bot_on_map.items() if on]
    if not group_ids:
        _titled_send(
            self, data, userId, threadId, type, "WARNING",
            "Chưa có nhóm nào đang bật bot cả thằng em ơi.",
        )
        return
    names = _fetch_group_names(self, group_ids)
    lines = ["Danh sách whitelist đây thằng em:"]
    for i, gid in enumerate(group_ids, 1):
        lines.append(f"{i}. {names.get(gid, gid)}")
    body = "\n".join(lines)
    _gc_pending()
    with _PLOCK:
        _PENDING[_key(self.uid, threadId, userId)] = {
            "ts": time.time(),
            "group_ids": list(group_ids),
        }
    _titled_send(self, data, userId, threadId, type, "WARNING", body)
def _get_play_text(self, message, data):
    text = (getattr(message, "text", None) or "").strip()
    if text:
        return text
    try:
        text2 = data.get("content") if isinstance(data, dict) else getattr(data, "content", None)
        return (text2 or "").strip()
    except Exception:
        return ""
def _whitelist_intercept_impl(self, message, data, userId, threadId, type):
    key = _key(self.uid, threadId, userId)
    with _PLOCK:
        record = _PENDING.get(key)
    if not record:
        return False
    if time.time() - record["ts"] > _PENDING_TTL:
        with _PLOCK:
            _PENDING.pop(key, None)
        return False
    raw = _get_play_text(self, message, data)
    if not raw or not raw.isdigit():
        return False
    idx = int(raw)
    group_ids = record["group_ids"]
    if idx < 1 or idx > len(group_ids):
        return False
    target_gid = group_ids[idx - 1]
    settings = read_settings(self.uid)
    bot_on_map = settings.setdefault("botOn", {})
    bot_on_map[str(target_gid)] = False
    write_settings(self.uid, settings)
    with _PLOCK:
        _PENDING.pop(key, None)
    names = _fetch_group_names(self, [target_gid])
    _titled_send(
        self, data, userId, threadId, type, "SUCCESS",
        f"Đã tắt bot ở nhóm: {names.get(target_gid, target_gid)}",
    )
    return True
def WhitelistIntercept(self, message, data, userId, threadId, type):
    try:
        return _whitelist_intercept_impl(self, message, data, userId, threadId, type)
    except Exception as e:
        logger.errorw(f"[whitelist] intercept lỗi: {e}")
        return False
dependencies = {
    "name":        "whitelist",
    "permission":  0,
    "cooldown":    3,
    "description": "[High Admin+] Xem & tắt nhanh các nhóm đang bật bot",
    "alias":       ["wl"],
    "main":        whitelistCommand,
    "intercept":   WhitelistIntercept,
}