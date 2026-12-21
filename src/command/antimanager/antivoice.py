from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
_HELP = """📍{p}{c} on | off   — Bật/tắt chặn gửi tin nhắn thoại (voice)"""
def _is_enabled(settings, threadId) -> bool:
    return str(threadId) in settings.get("antiVoice", [])
def _is_voice(message, data) -> bool:
    mt = getattr(data, "msgType", "") or getattr(message, "msgType", "") or ""
    return mt == "chat.voice" or mt.startswith("chat.voice")
def antiVoice(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if not _is_enabled(settings, threadId):
        return
    if not _is_voice(message, data):
        return
    try:
        grInfo    = self.fetchGroupInfo(threadId).gridInfoMap.get(str(threadId), {})
        adminIds  = grInfo.get("adminIds", [])
        creatorId = grInfo.get("creatorId")
    except Exception:
        return
    if userId == creatorId or userId in adminIds:
        return
    if admin_of_bot(self, threadId, userId):
        return
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
    except Exception:
        pass
    threshold = get_kick_threshold(self.uid, module="voice")
    count     = add_violation(self.uid, threadId, userId, module="voice")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "voice"):
            try:
                self.replyMessageStyle(
                    warn_text("hien nhom nay khong cho phep gui tin nhan thoai", count, threshold),
                    None, threadId, type,
                    color="yl", title="WARRING",
                )
            except Exception:
                pass
        return
    try:
        self.replyMessageStyle(
            f"Gửi voice quá {threshold} lần, đã bị kick khỏi nhóm!",
            None, threadId, type,
            color="r", title="WARRING",
        )
    except Exception:
        pass
    try:
        self.kickUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="voice")
def antiVoiceCommand(self, message, data, userId, threadId, type):
    p        = self.prefix
    c        = self.rawCommand
    parts    = message.text.strip().split()
    settings = read_settings(self.uid)
    lst      = settings.setdefault("antiVoice", [])
    tid      = str(threadId)
    enabled  = tid in lst
    if len(parts) < 2:
        enabled = not enabled
    else:
        action = parts[1].lower()
        if action == "on":
            enabled = True
        elif action == "off":
            enabled = False
        else:
            self.replyMessageStyle(
                _HELP.format(p=p, c=c),
                None, threadId, type,
                color="or", title="CAUTION",
            )
            return
    if enabled and tid not in lst:
        lst.append(tid)
    if not enabled and tid in lst:
        lst.remove(tid)
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        f"AntiVoice đã được {'bật' if enabled else 'tắt'}.",
        None, threadId, type,
        color="gr", title="COMPLETE",
    )
dependencies = {
    "name":        "antivoice",
    "permission":  2,
    "cooldown":    1,
    "description": "Chặn gửi tin nhắn thoại (voice) trong nhóm",
    "main":        antiVoiceCommand,
}