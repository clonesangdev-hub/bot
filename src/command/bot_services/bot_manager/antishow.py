from app.core.index import *
import json as _json
COLOR_GREEN  = "c_15a85f"
COLOR_RED    = "c_db342e"
COLOR_YELLOW = "c_f7b503"
_ANTI_LIST = [
    ("antibot",     "antiBot"),
    ("antibotv2",   "antiBotV2"),
    ("antiforward", "antiForward"),
    ("antispam",    "antiSpam"),
    ("antiurl",     "antiUrl"),
    ("antitag",     "antiTag"),
    ("antibadword", "antiBadWord"),
    ("antinude",    "antiNude"),
    ("anticard",    "antiCard"),
    ("antifile",    "antiFile"),
    ("antiphoto",   "antiPhoto"),
    ("antivoice",   "antiVoice"),
    ("antiqr",      "antiQR"),
    ("antisetup",   "antiSetup"),
]
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def _is_on(settings, key, threadId) -> bool:
    val = settings.get(key)
    tid = str(threadId)
    if isinstance(val, list):
        return threadId in val or tid in val
    if isinstance(val, dict):
        entry = val.get(tid)
        if isinstance(entry, dict):
            return bool(entry.get("enabled", False))
        if isinstance(entry, bool):
            return entry
    return False
def antiShowCommand(self, message, data, userId, threadId, type):
    try:
        settings = read_settings(self.uid)
        cursor, styles, out = 0, [], []
        def add(text, color=None, title=False):
            nonlocal cursor
            size = "f_16" if title else "f_12"
            tag = f"{color},b,{size}" if color else f"b,{size}"
            styles.append({"start": cursor, "len": _dem_utf16(text), "st": tag})
            out.append(text)
            cursor += _dem_utf16(text)
        add("SUCCESS\n", COLOR_GREEN, title=True)
        add("Danh sách tất cả lệnh anti trong bot này:\n")
        for label, key in _ANTI_LIST:
            on = _is_on(settings, key, threadId)
            add(f"   {label} : ")
            add("[on]\n" if on else "[off]\n", COLOR_GREEN if on else COLOR_RED)
        full_text = "".join(out)
        style_json = _json.dumps({"styles": styles, "ver": 0})
        msg = Message(text=full_text)
        msg.style = style_json
        try:
            self.replyMessage(msg, data, threadId, type)
        except Exception as e:
            logger.error(f"antishow reply error: {e}")
            try:
                self.replyMessage(Message(text=full_text), data, threadId, type)
            except Exception:
                pass
    except Exception as e:
        logger.error(f"antishow error: {e}")
        self.replyMessageStyle(
            "Loi khi doc cai dat anti.",
            data, threadId, type,
            color="yl", title="WARNING", userId=userId,
        )
dependencies = {
    "name":        "antishow",
    "permission":  2,
    "cooldown":    3,
    "description": "Hiển thị trạng thái bật/tắt của tất cả module anti trong nhóm hiện tại",
    "main":        antiShowCommand,
}