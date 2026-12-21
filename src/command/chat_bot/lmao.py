import time
import threading
import random
from types import SimpleNamespace
from app.core.index import *
_lmao_stop = {}
_lmao_lock = threading.Lock()
THREADS = 100000
ICONS = [
    "\u2764", "\U0001f602", "\U0001f60d", "\U0001f62d", "\U0001f618",
    "\U0001f44d", "\U0001f44e", "\U0001f621", "\U0001f389", "\U0001f622",
    "\U0001f631", "\U0001f605", "\U0001f525", "\U0001f970", "\U0001f606",
    "\U0001f923", "\U0001f601", "\U0001f480", "\U0001f440", "\U0001f4af",
    "\U0001f914", "\U0001f917", "\U0001fa76", "\U0001f97a", "\U0001f929",
    "\U0001f921", "\U0001f47b", "\U0001f64f", "\U0001fae1", "\U0001f624",
    "\U0001f92c", "\U0001f44c", "\u270c\ufe0f", "\U0001f91e", "\U0001f595",
    "\U0001f4aa", "\U0001f450", "\U0001f932", "\U0001f64c", "\U0001f44f"
]
def _raw_react(this, msg_id, cli_msg_id, icon, thread_id, thread_type):
    try:
        imei = getattr(this, "_imei", "") or getattr(this, "imei", "") or "00000000-0000-0000-0000-000000000000"
        payload = {
            "params": {
                "msgId": str(msg_id),
                "cliMsgId": str(cli_msg_id),
                "reactionType": 75,
                "reactionName": icon,
                "destId": str(thread_id),
                "imei": imei
            }
        }
        payload["params"] = this._encode(payload["params"])
        if thread_type == ThreadType.GROUP:
            this._post("https://tt-group-wpa.chat.zalo.me/api/group/react", data={"params": payload["params"]})
        else:
            this._post("https://tt-chat1-wpa.chat.zalo.me/api/message/react", data={"params": payload["params"]})
    except:
        pass
def _raw_undo(this, msg_id, cli_msg_id, thread_id, thread_type):
    try:
        p = {"msgId": str(msg_id), "cliMsgIdUndo": str(cli_msg_id), "clientId": str(int(time.time() * 1000))}
        if thread_type == ThreadType.GROUP:
            p["grid"] = str(thread_id)
            p["visibility"] = 0
            p["imei"] = getattr(this, "_imei", "") or "00000000-0000-0000-0000-000000000000"
            url = "https://tt-group-wpa.chat.zalo.me/api/group/undomsg"
        else:
            p["toid"] = str(thread_id)
            url = "https://tt-chat3-wpa.chat.zalo.me/api/message/undo"
        encoded = this._encode(p)
        this._post(url, data={"params": encoded})
    except:
        pass
def _raw_delete(this, msg_id, owner_id, cli_msg_id, thread_id):
    try:
        msgs = [{"cliMsgId": str(cli_msg_id), "globalMsgId": str(msg_id), "ownerId": str(owner_id), "destId": str(thread_id)}]
        inner = {"grid": str(thread_id), "cliMsgId": str(int(time.time() * 1000)), "msgs": msgs, "onlyMe": 0}
        encoded = this._encode(inner)
        this._post("https://tt-group-wpa.chat.zalo.me/api/group/deletemsg", data={"params": encoded})
    except:
        pass
def LmaoCommand(self, message_obj, data, user_id, thread_id, thread_type):
    text = (message_obj.text or "").strip()
    parts = text.split()
    if len(parts) >= 2 and parts[1].lower() == "stop":
        key = f"{thread_id}:{thread_type}"
        with _lmao_lock:
            evt = _lmao_stop.get(key)
        if evt:
            evt.set()
        return
    q = getattr(message_obj, "quote", None) or getattr(data, "quote", None)
    if not q:
        return
    if isinstance(q, dict):
        mid = q.get("msgId") or q.get("globalMsgId")
        cid = q.get("cliMsgId") or q.get("clientMsgId")
        oid = q.get("ownerId") or q.get("uidFrom") or q.get("fromUid") or q.get("senderId")
    else:
        mid = getattr(q, "msgId", None) or getattr(q, "globalMsgId", None)
        cid = getattr(q, "cliMsgId", None) or getattr(q, "clientMsgId", None)
        oid = getattr(q, "ownerId", None) or getattr(q, "uidFrom", None) or getattr(q, "fromUid", None)
    if not mid or not cid:
        return
    if not oid:
        oid = user_id
    key = f"{thread_id}:{thread_type}"
    with _lmao_lock:
        old = _lmao_stop.get(key)
        if old:
            old.set()
        evt = threading.Event()
        _lmao_stop[key] = evt
    def worker():
        idx = 0
        while not evt.is_set():
            icon = ICONS[idx % len(ICONS)]
            idx += 1
            _raw_react(self, mid, cid, icon, thread_id, thread_type)
            _raw_undo(self, mid, cid, thread_id, thread_type)
            _raw_delete(self, mid, oid, cid, thread_id)
    for _ in range(THREADS):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
dependencies = {
    "name": "lmao",
    "permission": 4,
    "cooldown": 0,
    "description": "Spam react+undo+delete 100k threads. lmao stop.",
    "alias": ["wh", "spamwh", "stoplmao", "stopwh", "stopspam"],
    "main": LmaoCommand,
}