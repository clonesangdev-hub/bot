from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
def antiPhotoMessage(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if threadId not in settings.get("antiPhoto", []):
        return
    mt = getattr(data, "msgType", "") or getattr(message, "msgType", "") or ""
    if "photo" not in mt and "image" not in mt:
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
    threshold = get_kick_threshold(self.uid, module="photo")
    count     = add_violation(self.uid, threadId, userId, module="photo")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "photo"):
            try:
                self.sendMessageStyle(
                    warn_text("hien nhom nay khong cho phep gui anh", count, threshold),
                    threadId, type,
                    color="yl", title="WARRING", userId=userId,
                )
            except Exception:
                pass
        return
    try:
        self.sendMessageStyle(
            f"Gửi ảnh quá {threshold} lần, đã bị chặn khỏi nhóm!",
            threadId, type,
            color="r", title="WARRING", userId=userId,
        )
    except Exception:
        pass
    try:
        self.blockUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="photo")
def antiPhotoCommand(self, message, data, userId, threadId, type):
    p          = self.prefix
    c          = self.rawCommand
    parts      = message.text.strip().split()
    settings   = read_settings(self.uid)
    antiphoto  = settings.setdefault("antiPhoto", [])
    enabled    = threadId in antiphoto
    if len(parts) < 2:
        enabled = not enabled
    else:
        action = parts[1].lower()
        if action == "on":
            enabled = True
        elif action == "off":
            enabled = False
        else:
            self.sendMessageStyle(
                f"📍Use: {p}{c} on | off",
                threadId, type,
                color="yl", title="WARRING", userId=userId,
            )
            return
    if enabled and threadId not in antiphoto:
        antiphoto.append(threadId)
    if not enabled and threadId in antiphoto:
        antiphoto.remove(threadId)
    write_settings(self.uid, settings)
    self.sendMessageStyle(
        f"AntiPhoto đã được {'bật' if enabled else 'tắt'}.",
        threadId, type,
        color="gr", title="SUCCESS", userId=userId,
    )
dependencies = {
    "name":        "antiphoto",
    "permission":  2,
    "description": "Tự động xoá & cảnh báo khi có người gửi ảnh trong nhóm",
    "cooldown":    5,
    "main":        antiPhotoCommand,
}