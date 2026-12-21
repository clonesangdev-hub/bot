from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
import json
def isForwardMessage(data):
    try:
        ref = getattr(data, "reference", None)
        if not ref:
            return False
        raw = ref.get("data")
        if not raw:
            return False
        refData = json.loads(raw)
        return bool(refData.get("fwLvl"))
    except:
        return False
def antiForwardCommand(self, message, data, userId, threadId, type):
    p     = self.prefix
    c     = self.rawCommand
    parts = message.text.strip().split()
    settings = read_settings(self.uid)
    antifw   = settings.setdefault("antiForward", [])
    enabled  = threadId in antifw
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
    if enabled and threadId not in antifw:
        antifw.append(threadId)
    if not enabled and threadId in antifw:
        antifw.remove(threadId)
    write_settings(self.uid, settings)
    self.sendMessageStyle(
        f"AntiForward đã được {'bật' if enabled else 'tắt'}.",
        threadId, type,
        color="gr", title="SUCCESS", userId=userId,
    )
def antiForward(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    antifw   = settings.get("antiForward", [])
    if threadId not in antifw:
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
    if not isForwardMessage(data):
        return
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
    except:
        pass
    threshold = get_kick_threshold(self.uid, module="forward")
    count     = add_violation(self.uid, threadId, userId, module="forward")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "forward"):
            try:
                self.sendMessageStyle(
                    warn_text("hien nhom nay khong cho phep forward tin nhan", count, threshold),
                    threadId, type,
                    color="yl", title="WARRING", userId=userId,
                )
            except Exception:
                pass
        return
    try:
        self.sendMessageStyle(
            f"Forward tin nhắn quá {threshold} lần, đã bị kick khỏi {self.getGroupTypesE(threadId)}!",
            threadId, type,
            color="r", title="WARRING", userId=userId,
        )
    except Exception:
        pass
    try:
        self.kickUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="forward")
dependencies = {
    "name":        "antiforward",
    "permission":  2,
    "description": "Anti Forward Message",
    "cooldown":    5,
    "main":        antiForwardCommand,
}