from app.core.index import *
from app.module.commandLoader import _reply_rich, _import_style_safe
_FALLBACK_TAG = {
    "SUCCESS": "c_15a85f+b",
    "WARNING": "c_f7b503+b",
    "IGNORE":  "c_db342e+b",
}
_FALLBACK_TEXT = {
    "SUCCESS": "SUCCESS",
    "WARNING": "WARNING",
    "IGNORE":  "IGNORE",
}
def _titled_send(self, data, userId, threadId, type, title_key, body):
    title_text = _FALLBACK_TEXT[title_key]
    tag = _FALLBACK_TAG[title_key]
    body_tag = "f_12"
    try:
        style_mod = _import_style_safe()
        if style_mod is None:
            raise RuntimeError("style.py không load được")
        get_title_style = style_mod.get_title_style
        build_title_tag = style_mod.build_title_tag
        ts = get_title_style(self.uid, title_key)
        title_text = ts["text"]
        tag = build_title_tag(self.uid, title_key)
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
        logger.errorw(f"[botswitch] đọc titleStyle '{title_key}' lỗi, dùng mặc định: {e}")
    _reply_rich(
        self, data, threadId, type,
        [(title_text + "\n", tag), (body, body_tag)],
        quote=False, userId=userId,
    )
def botSwitchCommand(self, message, data, userId, threadId, type):
    parts = (getattr(message, "text", None) or "").strip().split()
    sub = parts[1].lower() if len(parts) >= 2 else ""
    used_cmd = (getattr(self, "rawCommand", "") or "bot").lower()
    if used_cmd == "boton":
        sub = "on"
    elif used_cmd == "botoff":
        sub = "off"
    tid = str(threadId)
    settings = read_settings(self.uid)
    is_on = bool(settings.get("botOn", {}).get(tid))
    if sub == "":
        _titled_send(
            self, data, userId, threadId, type,
            "SUCCESS" if is_on else "WARNING",
            "Bot đang lắng nghe cho nhóm này." if is_on else "Bot đang tắt lắng nghe cho nhóm này.",
        )
        return
    if self.permissionLevel(userId, threadId) < PermissionLevel.HIGH_ADMIN.value:
        _titled_send(
            self, data, userId, threadId, type,
            "IGNORE",
            "Chỉ High Admin trở lên mới được bật/tắt bot cho nhóm.",
        )
        return
    if sub in ("on", "bat", "bật"):
        def _mut(s):
            s.setdefault("botOn", {})[tid] = True
            return s
        update_settings(self.uid, _mut)
        _titled_send(
            self, data, userId, threadId, type,
            "SUCCESS",
            "Đã bật lắng nghe cho nhóm này",
        )
    elif sub in ("off", "tat", "tắt"):
        def _mut(s):
            s.setdefault("botOn", {})[tid] = False
            return s
        update_settings(self.uid, _mut)
        _titled_send(
            self, data, userId, threadId, type,
            "WARNING",
            "Đã tắt lắng nghe cho nhóm này",
        )
    else:
        self.sendError("Chỉ nhận on/off. VD: " + self.prefix + "bot off", threadId, type, data)
dependencies = {
    "name":        "bot",
    "permission":  0,
    "cooldown":    0,
    "description": "[High Admin+] Bật/tắt bot nhận lệnh cho nhóm hiện tại (mặc định TẮT cho mọi nhóm)",
    "alias":       ["boton", "botoff"],
    "main":        botSwitchCommand,
}