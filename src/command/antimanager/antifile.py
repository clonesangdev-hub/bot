from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
_HELP = """📍{p}{c} on | off   — Bật/tắt chặn gửi file/tài liệu đính kèm"""
def _is_file(message, data) -> bool:
    mt = getattr(data, "msgType", "") or getattr(message, "msgType", "") or ""
    return (
        mt.startswith("chat.attachment")
        or mt == "chat.file"
        or "attachment" in mt
    )
def antiFileMessage(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if threadId not in settings.get("antiFile", []):
        return
    if not _is_file(message, data):
        return
    try:
        grInfo    = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId, {})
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
    threshold = get_kick_threshold(self.uid, module="file")
    count     = add_violation(self.uid, threadId, userId, module="file")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "file"):
            try:
                self.replyMessageStyle(
                    warn_text("hien nhom nay khong cho phep gui file", count, threshold),
                    None, threadId, type,
                    color="yl", title="WARRING",
                )
            except Exception:
                pass
        return
    try:
        self.replyMessageStyle(
            f"Gửi file quá {threshold} lần, đã bị kick khỏi nhóm!",
            None, threadId, type,
            color="r", title="WARRING",
        )
    except Exception:
        pass
    try:
        self.kickUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="file")
def antiFileCommand(self, message, data, userId, threadId, type):
    p        = self.prefix
    c        = self.rawCommand
    parts    = message.text.strip().split()
    settings = read_settings(self.uid)
    antifile = settings.setdefault("antiFile", [])
    enabled  = threadId in antifile
    if len(parts) < 2:
        enabled = not enabled
    else:
        action = parts[1].lower()
        if action == "on":
            enabled = True
        elif action == "off":
            enabled = False
        else:
            return self.replyMessageStyle(
                _HELP.format(p=p, c=c),
                None, threadId, type,
                color="yl", title="WARRING",
            )
    if enabled and threadId not in antifile:
        antifile.append(threadId)
    if not enabled and threadId in antifile:
        antifile.remove(threadId)
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        f"AntiFile đã được {'bật' if enabled else 'tắt'}.",
        None, threadId, type,
        color="gr", title="SUCCESS",
    )
dependencies = {
    "name":        "antifile",
    "permission":  2,
    "description": "Chặn gửi file/tài liệu đính kèm trong nhóm",
    "cooldown":    1,
    "main":        antiFileCommand,
}