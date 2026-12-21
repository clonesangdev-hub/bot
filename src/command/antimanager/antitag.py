from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
import json
_HELP = """📍{p}{c} on | off   — Bật/tắt cảnh báo + kick người tag toàn bộ nhóm (@all)"""
SETTING_KEY  = "antiTag"
TAG_ALL_UID  = "-1"
def _mentions(data):
    m = getattr(data, "mentions", None)
    if isinstance(m, str):
        try:
            m = json.loads(m)
        except Exception:
            m = []
    return m or []
def _is_tag_all(data) -> bool:
    for m in _mentions(data):
        uid = m.get("uid") if isinstance(m, dict) else getattr(m, "uid", None)
        if str(uid) == TAG_ALL_UID:
            return True
    return False
def antiTagMessage(self, message, data, userId, threadId, type):
    if threadId not in read_settings(self.uid).get(SETTING_KEY, []):
        return
    if not _is_tag_all(data):
        return
    try:
        g = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId, {})
    except Exception:
        g = {}
    if userId in g.get("adminIds", []) or userId == g.get("creatorId"):
        return
    if admin_of_bot(self, threadId, userId):
        return
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
    except Exception:
        pass
    threshold = get_kick_threshold(self.uid, module="tag")
    count     = add_violation(self.uid, threadId, userId, module="tag")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "tag"):
            try:
                self.sendMessageStyle(
                    warn_text("Ban khong co y thuc a?", count, threshold, phrase="lan nhac nho thu"),
                    threadId, type,
                    color="yl", title="WARRING", userId=userId,
                )
            except Exception:
                pass
        return
    try:
        name = self.userName(str(userId)) or str(userId)
    except Exception:
        name = str(userId)
    try:
        self.kickUsers(userId, threadId)
    except Exception:
        pass
    try:
        self.sendMessageStyle(
            f"{name} bị kick vì lợi dụng bug zalo",
            threadId, type,
            color="r", title="COMPLETE", userId=userId,
        )
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="tag")
def antiTagCommand(self, message, data, userId, threadId, type):
    p        = self.prefix
    c        = self.rawCommand
    parts    = message.text.strip().split()
    settings = read_settings(self.uid)
    lst      = settings.setdefault(SETTING_KEY, [])
    enabled  = threadId in lst
    if len(parts) < 2:
        enabled = not enabled
    elif parts[1].lower() == "on":
        enabled = True
    elif parts[1].lower() == "off":
        enabled = False
    else:
        return self.sendMessageStyle(
            _HELP.format(p=p, c=c),
            threadId, type,
            color="yl", title="WARRING", userId=userId,
        )
    if enabled and threadId not in lst:
        lst.append(threadId)
    if not enabled and threadId in lst:
        lst.remove(threadId)
    write_settings(self.uid, settings)
    self.sendMessageStyle(
        f"AntiTag đã được {'bật' if enabled else 'tắt'}.",
        threadId, type,
        color="gr", title="SUCCESS", userId=userId,
    )
dependencies = {
    "name":        "antitag",
    "permission":  2,
    "description": "Cảnh báo + kick người tag toàn bộ nhóm (@all)",
    "cooldown":    5,
    "main":        antiTagCommand,
}