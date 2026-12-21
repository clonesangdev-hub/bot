import json
import threading
import time
from src.services.utils.jsonio import read_settings, write_settings
def viewFriend(self):
    try:
        raw = self.listFriendRequests()
        if isinstance(raw, str):
            try:
                decoded = self._decode({"data": raw})
                data = decoded if isinstance(decoded, dict) else {}
            except Exception:
                try:
                    data = json.loads(raw)
                except Exception:
                    data = {}
        elif isinstance(raw, dict):
            data = raw
        else:
            data = {}
        items = data.get("recommItems") or []
        return [
            str(info.get("userId") or "")
            for i in items
            if isinstance(i, dict)
            for info in [i.get("dataInfo") or {}]
            if info.get("userId")
        ]
    except Exception:
        return []
def initCheckFriendRequests(self):
    if getattr(self, "friendLoop", False):
        return
    self.friendLoop = True
    self.friendSeen = set()
    def loop():
        while True:
            time.sleep(30)
            s = read_settings(self.uid)
            if not bool(s.get("autoAcceptFriend", False)):
                continue
            ids = viewFriend(self)
            for uid in ids:
                if not uid or uid in self.friendSeen:
                    continue
                self.friendSeen.add(uid)
                try:
                    self.acceptFriendRequest(uid)
                except Exception:
                    pass
    threading.Thread(target=loop, daemon=True).start()
def DontcareMessage(self, message, data, userId, threadId, type):
    try:
        uid = str(userId or "").strip()
        if not uid:
            return
        s  = read_settings(self.uid) or {}
        dc = s.get("dontCare") or []
        if uid not in {str(x) for x in dc if x}:
            return
        msgId    = getattr(data, "msgId",    None)
        cliMsgId = getattr(data, "cliMsgId", None)
        if not msgId or not cliMsgId:
            return
        self.deleteMessage(msgId, uid, cliMsgId, threadId)
    except Exception:
        return