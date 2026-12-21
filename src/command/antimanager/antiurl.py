from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
import re
def hasUrl(text):
    if not text:
        return False
    if not isinstance(text, str):
        try:
            text = str(text)
        except Exception:
            return False
    pattern = r"""(?xi)
        (?:https?://\S+)
        |
        (?:www\.\S+)
        |
        (?:[a-z0-9](?:[a-z0-9\-]*[a-z0-9])?
           \.
           (?:com|vn|net|org|io|me|co|xyz|site|online|info|biz|gg|tv|app|dev|link|cc|id|jp|kr|us|uk|asia)
           (?:[/?#]\S*)?)
    """
    return re.search(pattern, text.lower()) is not None
def antiUrlMessage(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if threadId not in settings.get("antiUrl", []):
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
    is_link = False
    if data.msgType == "chat.recommended":
        is_link = True
    elif isinstance(data.content, str) and hasUrl(data.content):
        is_link = True
    if not is_link:
        return
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
    except Exception:
        pass
    threshold = get_kick_threshold(self.uid, module="url")
    count     = add_violation(self.uid, threadId, userId, module="url")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "url"):
            try:
                self.sendMessageStyle(
                    warn_text("hien nhom nay khong cho phep gui tin nhan chua (qr/link)", count, threshold),
                    threadId, type,
                    color="yl", title="WARRING", userId=userId
                )
            except Exception:
                pass
        return
    try:
        self.sendMessageStyle(
            f"Gửi link quá {threshold} lần, đã bị kick khỏi nhóm!",
            threadId, type,
            color="r", title="WARRING", userId=userId
        )
    except Exception:
        pass
    try:
        self.kickUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="url")
def antiUrlCommand(self, message, data, userId, threadId, type):
    p = self.prefix
    c = self.rawCommand
    parts    = message.text.strip().split()
    settings = read_settings(self.uid)
    antiurl  = settings.setdefault("antiUrl", [])
    enabled  = threadId in antiurl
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
                color="yl", title="WARRING", userId=userId
            )
    if enabled and threadId not in antiurl:
        antiurl.append(threadId)
    if not enabled and threadId in antiurl:
        antiurl.remove(threadId)
    write_settings(self.uid, settings)
    self.sendMessageStyle(
        f"AntiUrl đã được {'bật' if enabled else 'tắt'}.",
        threadId, type,
        color="gr", title="SUCCESS", userId=userId
    )
dependencies = {
    "name":        "antiurl",
    "permission":  2,
    "description": "Anti url chat",
    "cooldown":    5,
    "main":        antiUrlCommand,
}