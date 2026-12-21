from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
def _is_card(data) -> bool:
    return getattr(data, "msgType", "") == "chat.recommended"
def antiCard(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if threadId not in settings.get("antiCard", []):
        return
    if not _is_card(data):
        return
    try:
        grInfo    = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId, {})
        adminIds  = grInfo.get("adminIds", [])
        creatorId = grInfo.get("creatorId")
    except Exception:
        adminIds  = []
        creatorId = None
    if userId == creatorId or userId in adminIds:
        return
    if admin_of_bot(self, threadId, userId):
        return
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
    except Exception:
        pass
    threshold = get_kick_threshold(self.uid, module="card")
    count     = add_violation(self.uid, threadId, userId, module="card")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "card"):
            try:
                self.sendMessageStyle(
                    warn_text("hien nhom nay khong cho phep gui danh thiep", count, threshold),
                    threadId, type,
                    color="yl", title="WARRING", userId=userId,
                )
            except Exception:
                pass
        return
    try:
        self.sendMessageStyle(
            f"Gửi danh thiếp quá {threshold} lần, đã bị kick khỏi nhóm!",
            threadId, type,
            color="r", title="WARRING", userId=userId,
        )
    except Exception:
        pass
    try:
        self.kickUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="card")
def antiCardCommand(self, message, data, userId, threadId, type):
    p     = self.prefix
    c     = self.rawCommand
    parts = message.text.strip().split()
    settings = read_settings(self.uid)
    anticards = settings.setdefault("antiCard", [])
    enabled   = threadId in anticards
    if len(parts) < 2:
        enabled = not enabled
    else:
        action = parts[1].lower()
        if action == "on":
            enabled = True
        elif action == "off":
            enabled = False
        else:
            return self.sendMessageStyle(
                f"📍Use: {p}{c} on | off",
                threadId, type,
                color="yl", title="WARRING", userId=userId,
            )
    if enabled and threadId not in anticards:
        anticards.append(threadId)
    if not enabled and threadId in anticards:
        anticards.remove(threadId)
    write_settings(self.uid, settings)
    self.sendMessageStyle(
        f"AntiCard đã được {'bật' if enabled else 'tắt'}.",
        threadId, type,
        color="gr", title="COMPLETE", userId=userId,
    )
dependencies = {
    "name":        "anticard",
    "permission":  2,
    "cooldown":    5,
    "description": "Chặn gửi danh thiếp trong nhóm",
    "main":        antiCardCommand,
}