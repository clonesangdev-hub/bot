from __future__ import annotations
import re
import time
import random
import logging
import json as _json
from api.util.Enum import ThreadType
from api.util.msg import Message, MessageStyle, MultiMsgStyle, Mention
logger = logging.getLogger("rdmem")
COLOR_GREEN  = "c_15a85f"
COLOR_RED    = "c_db342e"
COLOR_YELLOW = "c_f7b503"
COOLDOWN_SEC = 2
_last_use: dict = {}
def _utf16_len(s: str) -> int:
    return len(str(s).encode("utf-16-le")) // 2
def _norm_color(c: str) -> str:
    c = str(c or "").strip().lstrip("#")
    if not c.startswith("c_"):
        c = f"c_{c}"
    return c
def _send_titled(self, threadId, type, title, body, color_hex=None, data=None, mention_uid=None, mention_name=None):
    color_hex = _norm_color(color_hex or COLOR_GREEN)
    data = data or getattr(self, "_rdmem_last_data", None)
    parts = []
    mention_obj = None
    if mention_uid and mention_name:
        tag = f"@{mention_name}"
        parts.append((tag + "\n", None))
        try:
            mention_obj = Mention(str(mention_uid), length=_utf16_len(tag), offset=0, auto_format=False)
        except TypeError:
            try:
                mention_obj = Mention(str(mention_uid), _utf16_len(tag), 0, False)
            except Exception:
                mention_obj = None
    parts.append((f"{title}\n", f"{color_hex},b,f_12"))
    parts.append((str(body), None))
    cursor = 0
    style_list = []
    out = []
    for t, st in parts:
        if st:
            style_list.append({"start": cursor, "len": _utf16_len(t), "st": st})
        out.append(t)
        cursor += _utf16_len(t)
    full_text = "".join(out)
    style_json = _json.dumps({"styles": style_list, "ver": 0}) if style_list else None
    if data is not None and hasattr(self, "replyMessage"):
        try:
            msg = Message(text=full_text, mention=mention_obj)
            if style_json:
                msg.style = style_json
            return self.replyMessage(msg, data, threadId, type)
        except Exception as e:
            logger.error(f"[rdmem] replyMessage style: {e}")
    try:
        msg = Message(text=full_text, mention=mention_obj)
        if style_json:
            msg.style = style_json
        return self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[rdmem] sendMessage style: {e}")
    try:
        title_offset = 0
        if mention_uid and mention_name:
            title_offset = _utf16_len(f"@{mention_name}\n")
        title_len = _utf16_len(title)
        styles = [
            MessageStyle(offset=title_offset, length=title_len, style="bold", auto_format=False),
            MessageStyle(offset=title_offset, length=title_len, style="color", color=color_hex, auto_format=False),
        ]
        return self.sendMessage(
            Message(text=full_text, mention=mention_obj, style=MultiMsgStyle(styles)),
            threadId, type,
        )
    except Exception as e:
        logger.error(f"[rdmem] MessageStyle: {e}")
    short_map = {COLOR_GREEN: "gr", COLOR_RED: "r", COLOR_YELLOW: "yl",
                 "c_15a85f": "gr", "c_db342e": "r", "c_f7b503": "yl"}
    short = short_map.get(color_hex, "gr")
    if data is not None and hasattr(self, "replyMessageStyle"):
        try:
            return self.replyMessageStyle(
                f"{title}\n{body}", data, threadId, type,
                color=short, title="", userId=str(mention_uid) if mention_uid else None,
            )
        except Exception as e:
            logger.error(f"[rdmem] replyMessageStyle: {e}")
    try:
        return self.sendMessage(Message(text=full_text), threadId, type)
    except Exception:
        return None
def _fetch_name(self, uid: str) -> str:
    uid = str(uid)
    try:
        if hasattr(self, "userName"):
            n = self.userName(uid)
            if n:
                return str(n)
    except Exception:
        pass
    try:
        info = self.fetchUserInfo(uid)
        if isinstance(info, dict):
            cp = info.get("changed_profiles") or {}
            if uid in cp and isinstance(cp[uid], dict):
                n = cp[uid].get("displayName") or cp[uid].get("zaloName")
                if n:
                    return str(n)
            return str(info.get("name") or info.get("zaloName") or info.get("displayName") or uid)
        for attr in ("name", "zaloName", "displayName"):
            if hasattr(info, attr) and getattr(info, attr):
                return str(getattr(info, attr))
    except Exception:
        pass
    return uid
def _get_group_member_ids(self, threadId) -> list:
    uids = []
    try:
        ginfo = self.fetchGroupInfo(threadId)
    except Exception as e:
        logger.error(f"[rdmem] fetchGroupInfo: {e}")
        return []
    entry = {}
    try:
        if isinstance(ginfo, dict):
            raw = ginfo.get("gridInfoMap") or ginfo.get("groupInfoMap") or ginfo.get("data") or {}
            if isinstance(raw, dict) and raw:
                first = next(iter(raw.values()), None)
                entry = first if isinstance(first, dict) else ginfo
            else:
                entry = ginfo
        else:
            raw = getattr(ginfo, "gridInfoMap", None) or getattr(ginfo, "groupInfoMap", None) or {}
            if isinstance(raw, dict) and raw:
                first = next(iter(raw.values()), None)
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
        logger.error(f"[rdmem] parse ginfo: {e}")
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
    bot_uid = str(getattr(self, "uid", "") or getattr(self, "userId", "") or "")
    for u in uids:
        u = str(u).strip()
        if not u or u == "-1" or u in seen:
            continue
        if bot_uid and u == bot_uid:
            continue
        seen.add(u)
        out.append(u)
    return out
def rdmemCommand(self, message, data, userId, threadId, type):
    self._rdmem_last_data = data
    uid = str(userId)
    now = time.time()
    if now - _last_use.get(uid, 0) < COOLDOWN_SEC:
        remain = int(COOLDOWN_SEC - (now - _last_use.get(uid, 0))) + 1
        _send_titled(self, threadId, type, "WARNING", f"Chờ {remain}s rồi random tiếp.", color_hex=COLOR_YELLOW, data=data)
        return
    _last_use[uid] = now
    try:
        is_group = (type == ThreadType.GROUP) or (str(type).upper() in ("GROUP", "2"))
    except Exception:
        is_group = True
    if not is_group:
        _send_titled(self, threadId, type, "FAILED", "Chỉ dùng được trong nhóm.", color_hex=COLOR_RED, data=data)
        return
    text = getattr(message, "text", None) or str(message)
    parts = str(text).split()
    count = 2
    if len(parts) >= 2:
        m = re.search(r"\d+", parts[1])
        if m:
            count = int(m.group())
    if count < 1:
        count = 1
    if count > 50:
        count = 50
    members = _get_group_member_ids(self, threadId)
    if not members:
        _send_titled(
            self, threadId, type, "FAILED",
            "Không lấy được danh sách thành viên nhóm.\nThử lại sau hoặc kiểm tra quyền bot.",
            color_hex=COLOR_RED, data=data,
        )
        return
    if count > len(members):
        count = len(members)
    picked = random.sample(members, count)
    names = []
    for i, mid in enumerate(picked, 1):
        name = _fetch_name(self, mid)
        names.append(f"{i}. {name}")
    body = "\n".join(names)
    _send_titled(
        self, threadId, type, "SUCCESS",
        body,
        color_hex=COLOR_GREEN, data=data,
        mention_uid=uid, mention_name=_fetch_name(self, uid),
    )
dependencies = {
    "name":        "rdmem",
    "permission":  0,
    "cooldown":    0,
    "description": "Random thành viên trong nhóm (_rdmem / _rdmem 5)",
    "alias":       ["rdmem", "randommem", "rdthanhvien"],
    "main":        rdmemCommand,
}