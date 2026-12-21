from __future__ import annotations
import time
import logging
import threading
from app.core.index import *
from api.util.msg import Message
logger = logging.getLogger("add")
ALL_DELAY_SEC = 0.8
ALL_MAX = 80
_lock = threading.Lock()
COLOR_GREEN = "c_15a85f"
COLOR_RED = "c_db342e"
def _dem_utf16(s):
    n = 0
    for ch in str(s or ""):
        n += 2 if ord(ch) > 0xFFFF else 1
    return n
def _uid_variants(userId):
    s = str(userId).strip()
    out = {s, userId}
    try:
        out.add(int(s))
    except Exception:
        pass
    return out
def _in_list(userId, lst):
    if not lst:
        return False
    variants = _uid_variants(userId)
    for x in lst:
        if x in variants or str(x) in variants:
            return True
    return False
def _read_bot_settings(self):
    for fn_name in ("read_settings", "get_settings", "load_settings"):
        for obj in (self, None):
            try:
                if obj is None:
                    mod = __import__("src.services.utils.jsonio", fromlist=[fn_name])
                    fn = getattr(mod, fn_name, None)
                else:
                    fn = getattr(obj, fn_name, None)
                if not callable(fn):
                    continue
                bot_uid = getattr(self, "uid", None) or getattr(self, "userId", None)
                try:
                    data = fn(bot_uid) if bot_uid is not None else fn()
                except TypeError:
                    data = fn()
                if isinstance(data, dict):
                    return data
            except Exception:
                continue
    for attr in ("settings", "config", "bot_settings"):
        try:
            data = getattr(self, attr, None)
            if callable(data):
                data = data()
            if isinstance(data, dict):
                return data
        except Exception:
            continue
    import json as _json
    from pathlib import Path as _P
    bot_uid = getattr(self, "uid", None) or getattr(self, "userId", None)
    candidates = [
        _P("data/config/settings.json"),
        _P(f"data/config/{bot_uid}.json") if bot_uid else None,
        _P("data/settings.json"),
    ]
    for c in candidates:
        if c and c.is_file():
            try:
                return _json.loads(c.read_text(encoding="utf-8"))
            except Exception:
                pass
    return {}
def _is_high_admin(self, userId):
    for name in ("isAdminRoot", "isAdminHigh", "isDeveloper", "isAdminDev", "isAdmin"):
        try:
            fn = getattr(self, name, None)
            if callable(fn) and fn(userId):
                return True
        except Exception:
            pass
    try:
        settings = _read_bot_settings(self)
        if _in_list(userId, settings.get("developerAdmin") or []):
            return True
        if _in_list(userId, settings.get("highAdmin") or []):
            return True
        if _in_list(userId, settings.get("ownerAdmin") or []):
            return True
        if _in_list(userId, settings.get("ownerPhuAdmin") or []):
            return True
        if _in_list(userId, settings.get("rootAdmin") or []):
            return True
    except Exception as e:
        logger.warning(f"[add] settings check: {e}")
    return False
def _send_plain(self, text, data, threadId, type):
    try:
        return self.replyMessage(Message(text=str(text)), data, threadId, type)
    except Exception:
        try:
            return self.sendMessage(Message(text=str(text)), threadId, type)
        except Exception as e:
            logger.error(f"[add] send: {e}")
def _send_colored(self, title, body, data, threadId, type, ok=True, userId=None):
    text = f"{title}\n{body}" if body else title
    try:
        if hasattr(self, "replyMessageStyle"):
            return self.replyMessageStyle(
                text, data, threadId, type,
                color="gr" if ok else "r", title="SUCCESS" if ok else "ERROR", userId=userId,
            )
    except Exception:
        pass
    try:
        msg = Message(text=text)
        return self.replyMessage(msg, data, threadId, type)
    except Exception:
        return _send_plain(self, text, data, threadId, type)
def _mentions(data, message):
    out = []
    try:
        m = getattr(message, "mentions", None) or getattr(data, "mentions", None)
        if isinstance(m, dict):
            out = [str(k) for k in m.keys()]
        elif isinstance(m, list):
            for x in m:
                if isinstance(x, dict):
                    uid = x.get("uid") or x.get("id") or x.get("userId")
                else:
                    uid = getattr(x, "uid", None) or getattr(x, "id", None)
                if uid:
                    out.append(str(uid))
    except Exception as e:
        logger.warning(f"[add] mentions: {e}")
    seen = set()
    uniq = []
    for u in out:
        if u and u not in seen:
            seen.add(u)
            uniq.append(u)
    return uniq
def _uname(self, uid):
    try:
        if hasattr(self, "userText"):
            n = self.userText(uid)
            if n:
                return str(n)[:32]
    except Exception:
        pass
    try:
        if hasattr(self, "fetchUserInfo"):
            info = self.fetchUserInfo(uid)
            if isinstance(info, dict):
                return str(info.get("name") or info.get("zaloName") or uid)[:32]
    except Exception:
        pass
    return str(uid)[-10:]
def _bot_uid(self):
    for attr in ("uid", "userId", "ownId", "botUid"):
        try:
            v = getattr(self, attr, None)
            if v:
                return str(v)
        except Exception:
            pass
    return None
def _send_friend_request(self, to_uid):
    to_uid = str(to_uid)
    methods = [
        ("sendFriendRequest", (to_uid,)),
        ("sendFriendRequest", (to_uid, "")),
        ("addFriend", (to_uid,)),
        ("addFriend", (to_uid, "")),
        ("requestFriend", (to_uid,)),
        ("friendRequest", (to_uid,)),
    ]
    targets = [self]
    for attr in ("api", "zalo", "client", "bot"):
        try:
            obj = getattr(self, attr, None)
            if obj:
                targets.append(obj)
        except Exception:
            pass
    last_err = "no friend-request API found"
    for obj in targets:
        for name, args in methods:
            fn = getattr(obj, name, None)
            if not callable(fn):
                continue
            try:
                res = fn(*args)
                if res is False:
                    return False, f"{name} returned False"
                if isinstance(res, dict):
                    if res.get("error") or res.get("error_code") not in (None, 0, "0"):
                        return False, str(res.get("message") or res.get("error") or res)[:120]
                    if res.get("success") is False:
                        return False, str(res.get("message") or "success=false")[:120]
                return True, name
            except TypeError:
                continue
            except Exception as e:
                last_err = f"{name}: {e}"
                logger.warning(f"[add] {last_err}")
                continue
    return False, last_err
def _group_member_uids(self, threadId):
    uids = []
    try:
        ginfo = self.fetchGroupInfo(threadId)
    except Exception as e:
        logger.error(f"[add] fetchGroupInfo: {e}")
        ginfo = None
    if ginfo is None:
        for alt in ("getGroupInfo", "getGroupMembers"):
            try:
                fn = getattr(self, alt, None)
                if callable(fn):
                    ginfo = fn(threadId)
                    if ginfo:
                        break
            except Exception as e:
                logger.warning(f"[add] {alt}: {e}")
    if not ginfo:
        return uids
    entry = {}
    try:
        if isinstance(ginfo, dict):
            raw = ginfo.get("gridInfoMap") or ginfo.get("groupInfoMap") or ginfo.get("data") or {}
            if isinstance(raw, dict) and raw:
                tid = str(threadId)
                first = raw.get(tid) or raw.get(int(tid) if tid.isdigit() else tid) or next(iter(raw.values()), None)
                entry = first if isinstance(first, dict) else ginfo
            else:
                entry = ginfo
        else:
            raw = getattr(ginfo, "gridInfoMap", None) or getattr(ginfo, "groupInfoMap", None) or {}
            if isinstance(raw, dict) and raw:
                tid = str(threadId)
                first = raw.get(tid) or next(iter(raw.values()), None)
                entry = first if isinstance(first, dict) else {}
            else:
                entry = {}
                for attr in (
                    "memVerList", "memberIds", "members", "topMemberIds",
                    "currentMems", "memList", "participantIds",
                ):
                    if hasattr(ginfo, attr):
                        entry[attr] = getattr(ginfo, attr)
    except Exception as e:
        logger.error(f"[add] parse ginfo: {e}")
    candidates = []
    for key in (
        "memVerList", "memberIds", "members", "topMemberIds",
        "currentMems", "memList", "participantIds", "userIds",
    ):
        val = entry.get(key) if isinstance(entry, dict) else None
        if val:
            candidates.append(val)
    for val in candidates:
        if isinstance(val, dict):
            for k, v in val.items():
                if str(k).isdigit() or len(str(k)) > 8:
                    uids.append(str(k))
                elif isinstance(v, dict):
                    uid = v.get("id") or v.get("uid") or v.get("userId")
                    if uid:
                        uids.append(str(uid))
                elif v is not None and (str(v).isdigit() or len(str(v)) > 8):
                    uids.append(str(v))
        elif isinstance(val, (list, tuple, set)):
            for item in val:
                if isinstance(item, dict):
                    uid = item.get("id") or item.get("uid") or item.get("userId")
                    if uid:
                        uids.append(str(uid))
                else:
                    s = str(item)
                    if "_" in s:
                        s = s.split("_")[0]
                    if s and s != "-1":
                        uids.append(s)
    seen = set()
    out = []
    for u in uids:
        u = str(u).strip()
        if u and u not in seen:
            seen.add(u)
            out.append(u)
    return out
def addCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    if not _is_high_admin(self, userId):
        _send_colored(
            self,
            "Permission denied",
            "Only Developer or High Admin can use this command.",
            data, threadId, type, ok=False, userId=userId,
        )
        return
    text = (getattr(message, "text", None) or str(message) or "").strip()
    args = text.split()
    sub = args[1].lower() if len(args) > 1 else "help"
    if sub in ("help", "menu", "?", "h"):
        self.replyMessageStyle(
            f"Cú pháp: {self.prefix}add @user | {self.prefix}add all",
            data, threadId, type, color="yl", title="WARNING", userId=userId,
        )
        return
    bot_uid = _bot_uid(self)
    if sub == "all":
        is_group = False
        try:
            is_group = (type == ThreadType.GROUP) or (str(type).upper() in ("GROUP", "1"))
        except Exception:
            is_group = True
        members = _group_member_uids(self, threadId)
        if not members:
            _send_colored(
                self,
                "No members found",
                f"Could not load group member list.\nCú pháp: {self.prefix}add @user",
                data, threadId, type, ok=False, userId=userId,
            )
            return
        targets = [m for m in members if m != uid and m != bot_uid]
        if not targets:
            _send_colored(
                self,
                "No targets",
                "No other members to add.",
                data, threadId, type, ok=False, userId=userId,
            )
            return
        if len(targets) > ALL_MAX:
            targets = targets[:ALL_MAX]
        ok_n = 0
        for i, tuid in enumerate(targets):
            success, detail = _send_friend_request(self, tuid)
            if success:
                ok_n += 1
            if i < len(targets) - 1:
                time.sleep(ALL_DELAY_SEC)
        if ok_n > 0:
            _send_colored(
                self,
                "Successfully sent",
                f"Friend requests sent: {ok_n}",
                data, threadId, type, ok=True, userId=userId,
            )
        else:
            _send_colored(
                self,
                "No requests sent",
                "All targets failed (already friends / blocked / API error).",
                data, threadId, type, ok=False, userId=userId,
            )
        return
    tags = _mentions(data, message)
    for a in args[1:]:
        if a.isdigit() and a not in tags:
            tags.append(a)
    tags = [t for t in tags if t != uid and t != bot_uid]
    if not tags:
        _send_colored(
            self,
            "Missing tag",
            f"Tag at least one user.\nCú pháp: {self.prefix}add @user",
            data, threadId, type, ok=False, userId=userId,
        )
        return
    ok_list, fail_list = [], []
    for tuid in tags:
        success, detail = _send_friend_request(self, tuid)
        name = _uname(self, tuid)
        if success:
            ok_list.append(name)
        else:
            fail_list.append(f"{name} ({detail})")
        if len(tags) > 1:
            time.sleep(0.4)
    if ok_list:
        _send_colored(
            self,
            "Successfully sent",
            f"Friend requests sent: {len(ok_list)}",
            data, threadId, type, ok=True, userId=userId,
        )
    else:
        _send_colored(
            self,
            "Failed",
            "Could not send friend request.",
            data, threadId, type, ok=False, userId=userId,
        )
dependencies = {
    "name":        "add",
    "permission":  0,
    "cooldown":    2,
    "description": "Send friend requests (tag / all) — Developer / High Admin+",
    "alias":       ["add", "addfriend", "ketban"],
    "main":        addCommand,
}