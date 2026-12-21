import os
import re
import json
import time
import threading
from app.core.index import *
from api.util.Enum import ThreadType
from api.util.msg import Message, MessageStyle, MultiMsgStyle, Mention
STATE_PATH = "modules/cache/checksan_state.json"
LASTSEEN_PATH = "modules/cache/checksan_lastseen.json"
DEFAULT_THRESHOLD = 100
LOOP_INTERVAL = 20
COLOR_RED = "c_db342e"
COLOR_GREEN = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
_MONITOR_STARTED = False
_last_mid_seen = {}
def _load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default
def _save_json(path, data):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception as e:
        logger.error(f"[checksan] lỗi lưu {path}: {e}")
def _load_state():
    return _load_json(STATE_PATH, {"threshold": DEFAULT_THRESHOLD, "groups": {}})
def _save_state(state):
    _save_json(STATE_PATH, state)
def _load_lastseen():
    return _load_json(LASTSEEN_PATH, {})
def _save_lastseen(ls):
    _save_json(LASTSEEN_PATH, ls)
def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2
def _titled_message(title, body, color_hex=COLOR_YELLOW):
    full_text = title + "\n" + (body or "")
    styles = [
        MessageStyle(offset=0, length=_utf16_len(title), style="bold", auto_format=False),
        MessageStyle(offset=0, length=_utf16_len(title), style="color", color=color_hex, auto_format=False),
    ]
    try:
        return Message(text=full_text, style=MultiMsgStyle(styles))
    except Exception:
        return Message(text=full_text)
def _send_titled(self, threadId, type, title, body, color_hex=COLOR_YELLOW, userId=None, data=None):
    _color_map = {COLOR_GREEN: "gr", COLOR_RED: "r", COLOR_YELLOW: "yl"}
    _title_map = {"SUCCESS": "SUCCESS", "WARNING": "WARNING", "FAILED": "ERROR"}
    short = _color_map.get(color_hex, "yl")
    std_title = _title_map.get(title, title)
    if userId is not None and hasattr(self, "replyMessageStyle") and data is not None:
        try:
            return self.replyMessageStyle(body or "", data, threadId, type, color=short, title=std_title, userId=userId)
        except Exception as e:
            logger.error(f"[checksan] replyMessageStyle lỗi: {e}")
    if userId is not None and hasattr(self, "sendMessageStyle"):
        try:
            return self.sendMessageStyle(body or "", threadId, type, color=short, title=std_title, userId=userId)
        except Exception as e:
            logger.error(f"[checksan] sendMessageStyle lỗi: {e}")
    try:
        return self.sendMessage(_titled_message(title, body, color_hex), threadId, type)
    except Exception as e:
        logger.error(f"[checksan] _send_titled lỗi: {e}")
        try:
            return self.sendMessage(Message(text=f"{title}\n{body or ''}"), threadId, type)
        except Exception:
            return None
def _fmt_duration(seconds):
    seconds = int(seconds)
    if seconds >= 3600 and seconds % 3600 == 0:
        return f"{seconds // 3600}h"
    if seconds >= 60 and seconds % 60 == 0:
        return f"{seconds // 60}p"
    return f"{seconds}s"
def _parse_duration(text):
    m = re.fullmatch(r"(\d+)\s*(s|p|h)", (text or "").strip().lower())
    if not m:
        return None
    n, unit = int(m.group(1)), m.group(2)
    if n <= 0:
        return None
    return n * {"s": 1, "p": 60, "h": 3600}[unit]
def _extract_mentions(data):
    mentions = getattr(data, "mentions", None)
    uids = []
    if mentions:
        try:
            if isinstance(mentions, str):
                mentions = json.loads(mentions)
            uids = [str(m["uid"]) for m in mentions if m.get("uid") and str(m.get("uid")) != "-1"]
        except Exception:
            uids = []
    return uids
def _fetch_name(self, uid):
    try:
        info = self.fetchUserInfo([str(uid)])
        profiles = dict(getattr(info, "changed_profiles", {}) or {})
        p = profiles.get(str(uid))
        if isinstance(p, dict):
            return p.get("zName") or p.get("displayName") or str(uid)
        if p is not None:
            return str(getattr(p, "zName", None) or getattr(p, "displayName", None) or uid)
    except Exception:
        pass
    return str(uid)
def _fetch_all_groups(self):
    out = []
    try:
        all_ids = list(self.fetchAllGroups().gridVerMap.keys())
    except Exception as e:
        logger.error(f"[checksan] fetchAllGroups lỗi: {e}")
        return out
    for gid in all_ids:
        gid = str(gid)
        name = gid
        try:
            info = self.fetchGroupInfo(gid).gridInfoMap.get(gid, {})
            name = info.get("name") or gid
        except Exception:
            pass
        out.append((gid, name))
    return out
def _fetch_group_name(self, threadId):
    try:
        info = self.fetchGroupInfo(str(threadId)).gridInfoMap.get(str(threadId), {})
        return info.get("name") or str(threadId)
    except Exception:
        return str(threadId)
def _fetch_group_members(self, threadId):
    try:
        info = self.fetchGroupInfo(str(threadId)).gridInfoMap.get(str(threadId), {})
    except Exception as e:
        logger.error(f"[checksan] fetchGroupInfo lỗi: {e}")
        return []
    uids = []
    for x in (info.get("memVerList") or []):
        try:
            uid = str(x).split("_")[0]
            if uid and uid not in uids:
                uids.append(uid)
        except Exception:
            pass
    return uids
HELP_BODY = (
    "📍 checksan list - bảng toàn bộ nhóm bot đang ở\n"
    "📍 checksan add - thêm nhóm hiện tại vào giám sát (tag @ai để chỉ giám sát riêng người đó)\n"
    "📍 checksan del - xoá nhóm hiện tại khỏi giám sát (del all = xoá hết)\n"
    "📍 checksan time <1s/1p/1h> - chỉnh time check"
)
def checksanCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (getattr(message, "text", "") or "").strip()
        args = msg_text.split()
        sub = args[1].lower() if len(args) > 1 else ""
        if sub == "list":
            _cmd_list(self, threadId, type, userId, data)
        elif sub == "add":
            _cmd_add(self, message, data, threadId, type, userId)
        elif sub == "del":
            _cmd_del(self, args[2].lower() if len(args) > 2 else "", threadId, type, userId, data)
        elif sub == "time":
            _cmd_time(self, args[2] if len(args) > 2 else "", threadId, type, userId, data)
        else:
            _send_titled(
                self, threadId, type, "CHECK SÀN",
                "Dùng các lệnh dưới đây để sử dụng lệnh check sàn:\n" + HELP_BODY,
                COLOR_YELLOW, userId, data,
            )
    except Exception as e:
        logger.error(f"[checksan] checksanCommand lỗi: {e}")
def _cmd_list(self, threadId, type, userId=None, data=None):
    groups = _fetch_all_groups(self)
    if not groups:
        _send_titled(self, threadId, type, "FAILED", "Không lấy được danh sách nhóm.", COLOR_RED, userId, data)
        return
    state = _load_state()
    monitored = state.get("groups", {})
    lines = ["📋 DANH SÁCH NHÓM BOT ĐANG THAM GIA:"]
    for i, (gid, name) in enumerate(groups, start=1):
        mark = " ✅ (đang check)" if gid in monitored else ""
        lines.append(f"{i}. {name}{mark}")
    text = "\n".join(lines)
    max_len = 3000
    if len(text) <= max_len:
        self.sendMessage(Message(text=text), threadId, type)
    else:
        for i in range(0, len(text), max_len):
            self.sendMessage(Message(text=text[i:i + max_len]), threadId, type)
def _cmd_add(self, message, data, threadId, type, userId=None):
    gid = str(threadId)
    gname = _fetch_group_name(self, gid)
    uids = _extract_mentions(data)
    mode = "choose" if uids else "all"
    state = _load_state()
    state.setdefault("groups", {})[gid] = {
        "name": gname,
        "mode": mode,
        "members": uids,
        "notify_thread": gid,
        "notify_type": getattr(type, "value", type),
        "added_at": time.time(),
    }
    _save_state(state)
    threshold = state.get("threshold", DEFAULT_THRESHOLD)
    mode_label = "TẤT CẢ thành viên" if mode == "all" else f"{len(uids)} thành viên đã tag"
    body = (
        f"Sàn    : {gname}\n"
        f"Chế độ : {mode_label}\n"
        f"Ngưỡng : {_fmt_duration(threshold)} không gửi tin -> báo rớt\n"
        f"Thông báo rớt sẽ gửi vào BOX NÀY (nơi đã set lệnh)."
    )
    _send_titled(self, threadId, type, "ĐÃ THÊM SÀN – BẮT ĐẦU GIÁM SÁT!", body, COLOR_GREEN, userId, data)
    ls = _load_lastseen()
    now = time.time()
    target_uids = uids if mode == "choose" else _fetch_group_members(self, gid)
    for uid in target_uids:
        key = f"{gid}|{uid}"
        if key not in ls:
            ls[key] = {"ts": now, "sent": 0, "notified": False}
    _save_lastseen(ls)
def _cmd_del(self, arg, threadId, type, userId=None, data=None):
    state = _load_state()
    groups = state.get("groups", {})
    if arg == "all":
        state["groups"] = {}
        _save_state(state)
        _send_titled(self, threadId, type, "SUCCESS", "Đã xoá toàn bộ sàn đang giám sát.", COLOR_GREEN, userId, data)
        return
    gid = str(threadId)
    if gid not in groups:
        _send_titled(self, threadId, type, "WARNING", "Nhóm này chưa được thêm vào giám sát.", COLOR_YELLOW, userId, data)
        return
    gname = groups[gid].get("name", gid)
    groups.pop(gid, None)
    _save_state(state)
    _send_titled(self, threadId, type, "SUCCESS", f"Đã xoá sàn: {gname}", COLOR_GREEN, userId, data)
def _cmd_time(self, raw, threadId, type, userId=None, data=None):
    seconds = _parse_duration(raw)
    if seconds is None:
        _send_titled(
            self, threadId, type, "FAILED",
            f"Cú pháp: {self.prefix}checksan time <1s/1p/1h>",
            COLOR_RED, userId, data,
        )
        return
    state = _load_state()
    state["threshold"] = seconds
    _save_state(state)
    _send_titled(
        self, threadId, type, "SUCCESS",
        f"Đã đổi ngưỡng check sàn: {_fmt_duration(seconds)} không gửi tin -> báo rớt.",
        COLOR_GREEN, userId, data,
    )
def _touch_last_seen(threadId, userId, mid=None):
    try:
        tid = str(threadId)
        if mid is not None:
            if _last_mid_seen.get(tid) == str(mid):
                return
            _last_mid_seen[tid] = str(mid)
        state = _load_state()
        ginfo = state.get("groups", {}).get(tid)
        if not ginfo:
            return
        uid = str(userId)
        if ginfo.get("mode") == "choose" and uid not in (ginfo.get("members") or []):
            return
        ls = _load_lastseen()
        key = f"{tid}|{uid}"
        prev = ls.get(key, {"ts": 0, "sent": 0, "notified": False})
        ls[key] = {"ts": time.time(), "sent": prev.get("sent", 0) + 1, "notified": False}
        _save_lastseen(ls)
    except Exception as e:
        logger.error(f"[checksan] lỗi cập nhật last-seen: {e}")
def ChecksanReply(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    mid = getattr(MessageObj, "msgId", None) or getattr(Data, "msgId", None)
    _touch_last_seen(ThreadId, UserId, mid)
def _install_onmessage_hook(self):
    try:
        current = getattr(self, "onMessage", None)
        if current is None:
            return
        if getattr(current, "_is_checksan_hook", False):
            original_on = getattr(current, "_checksan_true_original", current)
        else:
            original_on = current
        def wrapped_on(mid=None, userId=None, message=None, data=None, threadId=None, type=ThreadType.USER):
            try:
                _touch_last_seen(threadId, userId, mid)
            except Exception as e:
                logger.error(f"[checksan] wrapped onMessage lỗi: {e}")
            return original_on(mid=mid, userId=userId, message=message, data=data, threadId=threadId, type=type)
        wrapped_on._is_checksan_hook = True
        wrapped_on._checksan_true_original = original_on
        self.onMessage = wrapped_on
        logger.info("[checksan] Đã gắn hook qua onMessage.")
    except Exception as e:
        logger.warning(f"[checksan] Hook onMessage thất bại (bỏ qua, vẫn còn ChecksanReply): {e}")
def _checksan_on_load(self):
    _install_onmessage_hook(self)
    _start_monitor_loop(self)
def _start_monitor_loop(self):
    global _MONITOR_STARTED
    if _MONITOR_STARTED:
        return
    _MONITOR_STARTED = True
    def _loop():
        while True:
            try:
                _scan_once(self)
            except Exception as e:
                logger.error(f"[checksan] lỗi vòng lặp giám sát: {e}")
            time.sleep(LOOP_INTERVAL)
    threading.Thread(target=_loop, daemon=True).start()
    logger.info("[checksan] Đã khởi động vòng lặp giám sát.")
def _scan_once(self):
    state = _load_state()
    groups = state.get("groups", {})
    if not groups:
        return
    threshold = state.get("threshold", DEFAULT_THRESHOLD)
    ls = _load_lastseen()
    now = time.time()
    changed = False
    for gid, ginfo in groups.items():
        target_uids = ginfo.get("members") or [] if ginfo.get("mode") == "choose" else _fetch_group_members(self, gid)
        notify_thread = ginfo.get("notify_thread", gid)
        notify_type_val = ginfo.get("notify_type", ThreadType.GROUP)
        try:
            notify_type = notify_type_val if not isinstance(notify_type_val, int) else ThreadType(notify_type_val)
        except Exception:
            notify_type = ThreadType.GROUP
        for uid in target_uids:
            key = f"{gid}|{uid}"
            rec = ls.get(key)
            if rec is None:
                rec = {"ts": ginfo.get("added_at", now), "sent": 0, "notified": False}
                ls[key] = rec
                changed = True
            idle = now - rec["ts"]
            if idle >= threshold and not rec.get("notified"):
                name = _fetch_name(self, uid)
                rot_time = time.strftime("%H:%M:%S %d/%m/%Y", time.localtime(rec["ts"] + threshold))
                body = (
                    f"Sàn        : {ginfo.get('name', gid)}\n"
                    f"Tên        : {name}\n"
                    f"UID        : {uid}\n"
                    f"Rớt lúc    : {rot_time}\n"
                    f"Không gửi  : {int(idle)}s\n"
                    f"Đã gửi     : {rec.get('sent', 0)} tin"
                )
                _send_titled(self, notify_thread, notify_type, "CÓ THÀNH VIÊN RỚT", body, COLOR_YELLOW)
                rec["notified"] = True
                changed = True
    if changed:
        _save_lastseen(ls)
dependencies = {
    "name":        "checksan",
    "permission":  2,
    "cooldown":    3,
    "description": "Check sàn — giám sát thành viên nhóm không gửi tin (list/add/del/time)",
    "alias":       [],
    "onLoad":      _checksan_on_load,
    "main":        checksanCommand,
}