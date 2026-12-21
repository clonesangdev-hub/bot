from app.core.index import *
_HELP = """📍{p}{c} on | off   — Bật/tắt TẤT CẢ tính năng anti trong nhóm này cùng lúc
                     (antispam, anticard, antiurl, antiforward, antiphoto,
                      antivoice, antibadword, antibot, antifile, antinude,
                      antisetup)"""
_RAW_LIST_KEYS = [
    "antiSpam", "antiCard", "antiUrl", "antiForward",
    "antiPhoto", "antiBot", "antiFile", "antiNude", "antiSetup",
]
def _set_badword_enabled(settings, threadId, enabled) -> None:
    cfg = settings.setdefault("antiBadWord", {}).setdefault(
        str(threadId), {"enabled": False, "words": []}
    )
    cfg["enabled"] = enabled
def antiAllCommand(self, message, data, userId, threadId, type):
    p     = self.prefix
    c     = self.rawCommand
    parts = message.text.strip().split()
    if len(parts) < 2 or parts[1].lower() not in ("on", "off"):
        return self.replyMessageStyle(
            _HELP.format(p=p, c=c),
            None, threadId, type,
            color="yl", title="WARRING",
        )
    enabled  = parts[1].lower() == "on"
    settings = read_settings(self.uid)
    tid      = str(threadId)
    for key in _RAW_LIST_KEYS:
        lst = settings.setdefault(key, [])
        if enabled:
            if threadId not in lst:
                lst.append(threadId)
        else:
            settings[key] = [x for x in lst if x != threadId]
    voice_list = settings.setdefault("antiVoice", [])
    if enabled:
        if tid not in voice_list:
            voice_list.append(tid)
    else:
        settings["antiVoice"] = [x for x in voice_list if x != tid]
    _set_badword_enabled(settings, threadId, enabled)
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        f"Đã {'bật' if enabled else 'tắt'} TẤT CẢ tính năng anti trong nhóm này.",
        None, threadId, type,
        color="gr", title="SUCCESS",
    )
dependencies = {
    "name":        "antiall",
    "permission":  3,
    "description": "Bật/tắt toàn bộ các tính năng anti trong nhóm cùng lúc",
    "cooldown":    1,
    "main":        antiAllCommand,
}