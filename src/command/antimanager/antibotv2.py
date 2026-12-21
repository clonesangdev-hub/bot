from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antibot import botLogic
_HELP = """📍{p}{c} on | off   — Bật/tắt xoá tin nhắn nghi bot (im lặng, KHÔNG kick/cảnh báo)"""
SETTING_KEY     = "antiBotV2"
SCORE_THRESHOLD = 10
def antiBotV2Message(self, message, data, userId, threadId, type):
    if threadId not in read_settings(self.uid).get(SETTING_KEY, []):
        return
    try:
        g = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId, {})
    except Exception:
        g = {}
    if userId in g.get("adminIds", []) or userId == g.get("creatorId"):
        return
    if admin_of_bot(self, threadId, userId):
        return
    score = botLogic(self, data)
    if score is None or score < SCORE_THRESHOLD:
        return
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
    except Exception:
        pass
def antiBotV2Command(self, message, data, userId, threadId, type):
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
        f"AntiBotV2 đã được {'bật' if enabled else 'tắt'}.",
        threadId, type,
        color="gr", title="SUCCESS", userId=userId,
    )
dependencies = {
    "name":        "antibotv2",
    "permission":  2,
    "description": "Xoá tin nhắn nghi bot trong im lặng — không kick, không cảnh báo",
    "cooldown":    5,
    "main":        antiBotV2Command,
}