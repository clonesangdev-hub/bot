import threading
import time
from src.services.utils.jsonio import read_settings
GHOST_DELAY = 60
UNDO_TEXT_TRIGGERS = {
    "undo", "-heart", "/-heart",
    "thu hồi", "thu hoi", "thuhoi",
    "xóa", "xoá", "xoa",
}
def push_bot_message(self, sent, threadId):
    if not sent or not threadId:
        return
    msgId  = getattr(sent, "msgId",    None)
    cliId  = getattr(sent, "clientId", None) or getattr(sent, "cliMsgId", None)
    if not msgId or not cliId:
        return
    if not hasattr(self, "_botMessages") or not isinstance(self._botMessages, dict):
        self._botMessages = {}
    k = f"{msgId}:{cliId}:{threadId}"
    self._botMessages[k] = {
        "msgId":    msgId,
        "cliId":    cliId,
        "threadId": threadId,
        "ts":       time.time(),
    }
    while len(self._botMessages) > 1000:
        try:
            oldest_k = next(iter(self._botMessages))
            self._botMessages.pop(oldest_k, None)
        except StopIteration:
            break
    _init_ghost_loop(self)
def _try_undo(self, gMsgId, cMsgId, threadId, type):
    if not gMsgId or not cMsgId or not threadId:
        return False
    s = read_settings(self.uid) or {}
    if not s.get("undoMode", False):
        return False
    k = f"{gMsgId}:{cMsgId}:{threadId}"
    store = getattr(self, "_botMessages", {})
    if k not in store:
        return False
    try:
        self.undoMessage(gMsgId, cMsgId, threadId, type)
        return True
    except Exception:
        return False
    finally:
        store.pop(k, None)
def handle_reaction_undo(self, message, data, userId, threadId, type):
    if getattr(data, "msgType", None) != "chat.reaction":
        return
    content = getattr(data, "content", None) or {}
    if not isinstance(content, dict):
        return
    rIcon = content.get("rIcon") or getattr(message, "rIcon", None)
    if rIcon != "/-heart":
        return
    rMsg = content.get("rMsg") or getattr(message, "rMsg", None) or []
    if not rMsg:
        return
    msg    = rMsg[0] if isinstance(rMsg, list) else rMsg
    gMsgId = None
    cMsgId = None
    if isinstance(msg, dict):
        gMsgId = msg.get("gMsgID") or msg.get("msgId")
        cMsgId = msg.get("cMsgID") or msg.get("cliMsgId")
    else:
        gMsgId = getattr(msg, "gMsgID", None) or getattr(msg, "msgId",    None)
        cMsgId = getattr(msg, "cMsgID", None) or getattr(msg, "cliMsgId", None)
    if not threadId:
        threadId = getattr(data, "idTo", None) or getattr(data, "threadId", None)
    _try_undo(self, gMsgId, cMsgId, threadId, type)
def handle_text_undo(self, message, data, userId, threadId, type) -> bool:
    quote = getattr(data, "quote", None)
    if not quote:
        return False
    text = getattr(message, "text", None)
    if not isinstance(text, str):
        return False
    text = text.strip().lower()
    if text not in UNDO_TEXT_TRIGGERS:
        return False
    gMsgId = (
        getattr(quote, "globalMsgId", None)
        or getattr(quote, "msgId",     None)
        or getattr(quote, "gMsgId",    None)
    )
    cMsgId = (
        getattr(quote, "cliMsgId",    None)
        or getattr(quote, "clientMsgId", None)
        or getattr(quote, "cMsgId",   None)
    )
    if not threadId:
        threadId = getattr(data, "idTo", None) or getattr(data, "threadId", None)
    return _try_undo(self, gMsgId, cMsgId, threadId, type)
def _init_ghost_loop(self):
    if getattr(self, "_ghostLoop", False):
        return
    self._ghostLoop = True
    if not hasattr(self, "_botMessages") or not isinstance(self._botMessages, dict):
        self._botMessages = {}
    def loop():
        while True:
            time.sleep(GHOST_DELAY)
            now = time.time()
            s = read_settings(self.uid) or {}
            if not s.get("ghostStatus", False):
                for k, v in list(self._botMessages.items()):
                    try:
                        ts = float(v.get("ts") or 0) if isinstance(v, dict) else 0
                    except Exception:
                        ts = 0
                    if ts <= 0 or (now - ts) > 6 * 3600:
                        self._botMessages.pop(k, None)
                continue
            for k, v in list(self._botMessages.items()):
                if not isinstance(v, dict):
                    self._botMessages.pop(k, None)
                    continue
                try:
                    ts = float(v.get("ts") or 0)
                except Exception:
                    ts = 0
                if ts <= 0 or (now - ts) < GHOST_DELAY:
                    continue
                msgId    = v.get("msgId")
                cliId    = v.get("cliId")
                threadId = v.get("threadId")
                try:
                    if msgId and cliId and threadId:
                        self.deleteMessage(msgId, self.uid, cliId, threadId)
                except Exception:
                    pass
                finally:
                    self._botMessages.pop(k, None)
    threading.Thread(target=loop, daemon=True).start()