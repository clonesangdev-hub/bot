from app.core.index import *
import json
def _utf16_len(text):
    return len(text.encode("utf-16-le")) // 2
def _resolve_target(self, message, data, userId):
    mentions = getattr(data, "mentions", None) or []
    for m in mentions:
        uid = str(m.get("uid", "")).strip()
        if uid and uid != str(self.uid):
            return uid
    return str(userId)
def getId(self, message, data, userId, threadId, type):
    target_uid = _resolve_target(self, message, data, userId)
    body = (
        f"Của cậu chủ đây /-heart\n"
        f"UidUser:{target_uid}\n"
        f"ThreadId:{threadId}"
    )
    return self.sendMessageStyle(body, threadId, type,
                                 color="gr", title="SUCCESS", userId=target_uid)
dependencies = {
    "name":        "uid",
    "permission":  0,
    "description": "Lấy UID người dùng",
    "cooldown":    3,
    "alias": ["id"],
    "main": getId,
}