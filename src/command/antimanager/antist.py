from app.core.index import *
import time
import threading
from datetime import datetime, timedelta, timezone
_RATE_WINDOW    = 1.0
_RATE_LIMIT     = 4
_LOCK_DURATION  = 10.0
_burst_state_lock = threading.Lock()
def _ensure_burst_state(self):
    if not hasattr(self, "_antiBurstLog"):
        self._antiBurstLog = {}
    if not hasattr(self, "_antiBurstLocked"):
        self._antiBurstLocked = {}
    if not hasattr(self, "_antiBurstTimer"):
        self._antiBurstTimer = {}
    if not hasattr(self, "_antiBurstDeleteCount"):
        self._antiBurstDeleteCount = {}
def is_burst_spam(self, threadId, userId, module: str) -> bool:
    _ensure_burst_state(self)
    key = (str(threadId), str(userId), module)
    now = time.time()
    with _burst_state_lock:
        log = [t for t in self._antiBurstLog.get(key, []) if now - t < _RATE_WINDOW]
        log.append(now)
        self._antiBurstLog[key] = log
        locked = self._antiBurstLocked.get(key, False)
        if not locked and len(log) >= _RATE_LIMIT:
            locked = True
            self._antiBurstLocked[key] = True
            self._antiBurstDeleteCount[key] = 0
            def _unlock():
                with _burst_state_lock:
                    self._antiBurstLocked.pop(key, None)
                    self._antiBurstLog.pop(key, None)
                    self._antiBurstDeleteCount.pop(key, None)
                    self._antiBurstTimer.pop(key, None)
            t = threading.Timer(_LOCK_DURATION, _unlock)
            t.daemon = True
            t.start()
            self._antiBurstTimer[key] = t
        if locked:
            self._antiBurstDeleteCount[key] = self._antiBurstDeleteCount.get(key, 0) + 1
        return locked
def get_burst_delete_count(self, threadId, userId, module: str) -> int:
    _ensure_burst_state(self)
    key = (str(threadId), str(userId), module)
    return self._antiBurstDeleteCount.get(key, 0)
def warn_text(reason: str, count: int, threshold: int, phrase: str = "lan thu") -> str:
    return f"WARRING {reason},day la {phrase} {count}/{threshold}"
SETTING_KEY          = "antiSettings"
VIOLATION_KEY        = "antiViolations"
DAILY_VIOLATION_KEY  = "dailyViolations"
DEFAULT_THRESHOLD    = 7
MUTE_DAILY_THRESHOLD = 5
BAN_DAILY_THRESHOLD  = 7
VN_TZ                = timezone(timedelta(hours=7))
MODULES = ["url", "nude", "badword", "card", "file", "forward", "photo", "voice", "qr", "tag", "spam"]
_HELP = """📍{p}{c} set <số>               — Đặt ngưỡng kick mặc định (hiện tại: {cur})
📍{p}{c} set all <số>           — Đặt ngưỡng kick cho tất cả module
📍{p}{c} <module> set <số>      — Đặt ngưỡng kick riêng: {mods}
📍{p}{c} clear @tag              — Xoá vi phạm của người được tag (mọi module)
📍{p}{c} <module> clear @tag    — Xoá vi phạm riêng theo module
📍{p}{c} clear all               — Xoá vi phạm của tất cả user, tất cả module
📍{p}{c} status                  — Xem cấu hình hiện tại"""
def _norm_module(name: str):
    if not name:
        return None
    n = name.lower()
    if n.startswith("anti"):
        n = n[4:]
    return n if n in MODULES else None
def get_kick_threshold(uid: str, module: str = None) -> int:
    settings = read_settings(uid)
    cfg = settings.get(SETTING_KEY, {})
    if module:
        per = cfg.get("moduleThresholds", {})
        if module in per:
            try:
                return int(per[module])
            except Exception:
                pass
    try:
        return int(cfg.get("kickThreshold", DEFAULT_THRESHOLD))
    except Exception:
        return DEFAULT_THRESHOLD
def set_kick_threshold(uid: str, n: int, module: str = None) -> None:
    settings = read_settings(uid)
    cfg = settings.setdefault(SETTING_KEY, {})
    if module:
        cfg.setdefault("moduleThresholds", {})[module] = int(n)
    else:
        cfg["kickThreshold"] = int(n)
    write_settings(uid, settings)
def set_kick_threshold_all(uid: str, n: int) -> None:
    settings = read_settings(uid)
    cfg = settings.setdefault(SETTING_KEY, {})
    cfg["kickThreshold"] = int(n)
    per = cfg.setdefault("moduleThresholds", {})
    for m in MODULES:
        per[m] = int(n)
    write_settings(uid, settings)
_GLOBAL = "_global"
def _vn_now():
    return datetime.now(VN_TZ)
def _vn_today_str() -> str:
    return _vn_now().strftime("%Y-%m-%d")
def _next_vn_midnight_ts() -> float:
    now_vn = _vn_now()
    nxt = (now_vn + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return nxt.timestamp()
def _get_daily_entry(settings: dict, threadId: str, userId: str, create: bool = False):
    today = _vn_today_str()
    root = settings.get(DAILY_VIOLATION_KEY)
    if not isinstance(root, dict):
        if not create:
            return None
        root = {}
        settings[DAILY_VIOLATION_KEY] = root
    tid = str(threadId)
    uid_key = str(userId)
    group = root.get(tid)
    if not isinstance(group, dict):
        if not create:
            return None
        group = {}
        root[tid] = group
    entry = group.get(uid_key)
    if not isinstance(entry, dict):
        if not create:
            return None
        entry = {
            "date": today,
            "count": 0,
            "total": 0,
            "modules": {},
            "muted": False,
            "banned": False,
            "last_at": None,
        }
        group[uid_key] = entry
        return entry
    if entry.get("date") != today:
        entry["date"] = today
        entry["count"] = 0
        entry["modules"] = {}
        entry["muted"] = False
        entry["banned"] = False
    if not isinstance(entry.get("modules"), dict):
        entry["modules"] = {}
    return entry
def _violation_store(settings: dict, threadId: str, module: str) -> dict:
    root = settings.setdefault(VIOLATION_KEY, {}).setdefault(str(threadId), {})
    return root.setdefault(module or _GLOBAL, {})
def add_violation(uid: str, threadId: str, userId: str, module: str = None) -> int:
    settings = read_settings(uid)
    store = _violation_store(settings, threadId, module)
    store[str(userId)] = int(store.get(str(userId), 0)) + 1
    entry = _get_daily_entry(settings, threadId, userId, create=True)
    mod_key = str(module or _GLOBAL)
    entry["count"] = int(entry.get("count", 0)) + 1
    entry["total"] = int(entry.get("total", 0)) + 1
    entry["modules"][mod_key] = int(entry["modules"].get(mod_key, 0)) + 1
    entry["last_at"] = _vn_now().strftime("%H:%M:%S %d/%m/%Y")
    write_settings(uid, settings)
    return int(entry["count"])
def get_daily_violation_count(uid: str, threadId: str, userId: str) -> int:
    settings = read_settings(uid)
    entry = _get_daily_entry(settings, threadId, userId, create=False)
    if not entry:
        return 0
    return int(entry.get("count", 0))
def get_user_violation_summary(uid: str, threadId: str, userId: str) -> dict:
    settings = read_settings(uid)
    today = _vn_today_str()
    now_ts = time.time()
    tid = str(threadId)
    u_key = str(userId)

    daily_root = settings.get(DAILY_VIOLATION_KEY) or {}
    silent_groups = (settings.get("silent") or {}).get("group") or {}

    def _is_active_muted(g_id: str) -> bool:
        g_map = silent_groups.get(g_id)
        if not isinstance(g_map, dict):
            return False
        meta = g_map.get(u_key)
        if not isinstance(meta, dict):
            return False
        until_ts = meta.get("until", 0) or 0
        return until_ts == 0 or until_ts > now_ts

    today_count = 0
    total_count = 0
    is_muted = False
    is_banned = False
    modules_today: dict[str, int] = {}

    if tid in daily_root and isinstance(daily_root.get(tid), dict):
        entry = _get_daily_entry(settings, tid, u_key, create=False)
        if entry:
            today_count = int(entry.get("count", 0))
            total_count = int(entry.get("total", 0))
            modules_today = dict(entry.get("modules") or {})
            is_banned = bool(entry.get("banned")) or today_count >= BAN_DAILY_THRESHOLD
            is_muted = (bool(entry.get("muted")) or _is_active_muted(tid)) and not is_banned
        else:
            is_muted = _is_active_muted(tid)
    else:
        for g_id, g_users in daily_root.items():
            if not isinstance(g_users, dict):
                continue
            entry = _get_daily_entry(settings, g_id, u_key, create=False)
            if not entry:
                continue
            total_count += int(entry.get("total", 0))
            c = int(entry.get("count", 0))
            if c > today_count:
                today_count = c
            for mk, mv in (entry.get("modules") or {}).items():
                modules_today[mk] = int(modules_today.get(mk, 0)) + int(mv)
            if entry.get("banned") or c >= BAN_DAILY_THRESHOLD:
                is_banned = True
            elif entry.get("muted") or _is_active_muted(g_id):
                is_muted = True

    if is_banned:
        status_label = f"Bị chặn ({today_count}/{BAN_DAILY_THRESHOLD})"
    elif is_muted:
        status_label = f"Đang Mute ({today_count}/{BAN_DAILY_THRESHOLD})"
    elif today_count > 0:
        status_label = "Cảnh báo"
    else:
        status_label = "An toàn"

    return {
        "today_count": today_count,
        "total_count": total_count,
        "mute_limit": MUTE_DAILY_THRESHOLD,
        "ban_limit": BAN_DAILY_THRESHOLD,
        "is_muted": is_muted,
        "is_banned": is_banned,
        "modules_today": modules_today,
        "status_label": status_label,
    }
def enforce_daily_violation(self, threadId, userId, type, before_count: int, after_count: int):
    if after_count <= before_count:
        return None
    tid = str(threadId)
    u_key = str(userId)
    if before_count < MUTE_DAILY_THRESHOLD <= after_count < BAN_DAILY_THRESHOLD:
        settings = read_settings(self.uid)
        silent_map = settings.setdefault("silent", {}).setdefault("group", {}).setdefault(tid, {})
        silent_map[u_key] = {
            "until": _next_vn_midnight_ts(),
            "by": str(self.uid),
            "at": time.time(),
            "reason": "auto_violation_5",
        }
        entry = _get_daily_entry(settings, tid, u_key, create=True)
        entry["muted"] = True
        write_settings(self.uid, settings)
        try:
            self.sendMessageStyle(
                (
                    f"Bạn đã vi phạm {after_count}/{BAN_DAILY_THRESHOLD} lần hôm nay! "
                    f"Toàn bộ tin nhắn của bạn trong nhóm đã bị MUTE đến 00:00. "
                    f"Đạt {BAN_DAILY_THRESHOLD}/{BAN_DAILY_THRESHOLD} sẽ bị chặn và xóa khỏi nhóm/cộng đồng!"
                ),
                threadId, type,
                color="yl", title="MUTE 5/7", userId=userId,
            )
        except Exception:
            pass
        return "muted"
    if after_count >= BAN_DAILY_THRESHOLD:
        settings = read_settings(self.uid)
        entry = _get_daily_entry(settings, tid, u_key, create=True)
        entry["banned"] = True
        silent_map = (settings.get("silent") or {}).get("group", {}).get(tid)
        if isinstance(silent_map, dict):
            silent_map.pop(u_key, None)
        write_settings(self.uid, settings)
        try:
            self.sendMessageStyle(
                (
                    f"Đã vi phạm đủ {after_count}/{BAN_DAILY_THRESHOLD} lần trong ngày! "
                    f"Đã chặn và xóa khỏi nhóm/cộng đồng."
                ),
                threadId, type,
                color="r", title="BLOCK 7/7", userId=userId,
            )
        except Exception:
            pass
        try:
            self.blockUsers([u_key], threadId)
        except Exception:
            pass
        try:
            self.kickUsers([u_key], threadId)
        except Exception:
            pass
        return "banned"
    return None
def get_violation_count(uid: str, threadId: str, userId: str, module: str = None) -> int:
    settings = read_settings(uid)
    return int(_violation_store(settings, threadId, module).get(str(userId), 0))
def clear_violation(uid: str, threadId: str, userId: str, module: str = None) -> None:
    settings = read_settings(uid)
    store = _violation_store(settings, threadId, module)
    store.pop(str(userId), None)
    write_settings(uid, settings)
def clear_all_violations_for_user(uid: str, userId: str, module: str = None) -> int:
    settings = read_settings(uid)
    u_key = str(userId)
    root = settings.setdefault(VIOLATION_KEY, {})
    affected = 0
    for byModule in root.values():
        targets = [byModule[module]] if module and module in byModule else list(byModule.values())
        for users in targets:
            if u_key in users:
                users.pop(u_key, None)
                affected += 1
    if module is None:
        daily_root = settings.get(DAILY_VIOLATION_KEY)
        if isinstance(daily_root, dict):
            for g_users in daily_root.values():
                if isinstance(g_users, dict) and u_key in g_users:
                    g_users.pop(u_key, None)
                    affected += 1
        silent_groups = (settings.get("silent") or {}).get("group")
        if isinstance(silent_groups, dict):
            for g_map in silent_groups.values():
                if isinstance(g_map, dict):
                    meta = g_map.get(u_key)
                    if isinstance(meta, dict) and meta.get("reason") == "auto_violation_5":
                        g_map.pop(u_key, None)
    write_settings(uid, settings)
    return affected
def clear_all_violations(uid: str) -> None:
    settings = read_settings(uid)
    settings[VIOLATION_KEY] = {}
    settings[DAILY_VIOLATION_KEY] = {}
    silent_groups = (settings.get("silent") or {}).get("group")
    if isinstance(silent_groups, dict):
        for g_map in silent_groups.values():
            if not isinstance(g_map, dict):
                continue
            for k in list(g_map.keys()):
                meta = g_map.get(k)
                if isinstance(meta, dict) and meta.get("reason") == "auto_violation_5":
                    g_map.pop(k, None)
    write_settings(uid, settings)
def _targets(self, data) -> list[str]:
    uids = list(extractUids(data) or [])
    if not uids:
        q = getattr(data, "quote", None)
        if q:
            oid = getattr(q, "ownerId", None)
            if oid:
                uids = [str(oid)]
    seen, out = set(), []
    for u in uids:
        s = str(u)
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out
def _name(self, uid: str) -> str:
    try:
        return self.userName(str(uid)) or str(uid)
    except Exception:
        return str(uid)
def antistCommand(self, message, data, userId, threadId, type) -> None:
    p     = self.prefix
    c     = self.rawCommand
    parts = (getattr(message, "text", "") or "").strip().split()
    def reply(text, color="or", title="ANTI SETTINGS"):
        self.replyMessageStyle(text, None, threadId, type, color=color, title=title)
    def help_text():
        cur = get_kick_threshold(self.uid)
        return _HELP.format(p=p, c=c, cur=cur, mods=", ".join(MODULES))
    if len(parts) < 2:
        return reply(help_text())
    arg1 = parts[1].lower()
    if arg1 == "status":
        cur = get_kick_threshold(self.uid)
        settings = read_settings(self.uid)
        per = settings.get(SETTING_KEY, {}).get("moduleThresholds", {})
        lines = [
            f"Ngưỡng mặc định: {cur}",
            f"Mute all: {MUTE_DAILY_THRESHOLD} lần/ngày | Chặn & xóa: {BAN_DAILY_THRESHOLD} lần/ngày",
        ]
        for m in MODULES:
            if m in per:
                lines.append(f"  • {m}: {per[m]}")
        return reply("\n".join(lines), color="gr", title="ANTI SETTINGS")
    if arg1 == "set":
        if len(parts) >= 3 and parts[2].lower() == "all":
            if len(parts) < 4 or not parts[3].isdigit() or int(parts[3]) < 1:
                return reply(f"📍Use: {p}{c} set all <số>", color="yl", title="WARRING")
            n = int(parts[3])
            set_kick_threshold_all(self.uid, n)
            return reply(f"Đã đặt ngưỡng kick = {n} cho tất cả module.", color="gr", title="COMPLETE")
        if len(parts) < 3 or not parts[2].isdigit() or int(parts[2]) < 1:
            return reply(f"📍Use: {p}{c} set <số>\n📍Ví dụ: {p}{c} set 5", color="yl", title="WARRING")
        n = int(parts[2])
        set_kick_threshold(self.uid, n)
        return reply(f"Đã đặt ngưỡng kick mặc định: {n}", color="gr", title="COMPLETE")
    if arg1 == "clear":
        if len(parts) >= 3 and parts[2].lower() == "all":
            clear_all_violations(self.uid)
            return reply("Đã xoá toàn bộ vi phạm của tất cả user, tất cả module.", color="gr", title="COMPLETE")
        targets = _targets(self, data)
        if not targets:
            return reply(f"Tag người cần xoá số lần vi phạm.\n📍Use: {p}{c} clear @tag", color="yl", title="WARRING")
        cleared = [_name(self, uid) for uid in targets]
        for uid in targets:
            clear_all_violations_for_user(self.uid, uid)
        return reply("Đã xoá số lần vi phạm của: " + ", ".join(cleared), color="gr", title="COMPLETE")
    module = _norm_module(arg1)
    if module:
        if len(parts) < 3:
            return reply(f"📍Use: {p}{c} {module} set <số>\n📍Use: {p}{c} {module} clear @tag", color="yl", title="WARRING")
        sub2 = parts[2].lower()
        if sub2 == "set":
            if len(parts) < 4 or not parts[3].isdigit() or int(parts[3]) < 1:
                return reply(f"📍Use: {p}{c} {module} set <số>", color="yl", title="WARRING")
            n = int(parts[3])
            set_kick_threshold(self.uid, n, module=module)
            return reply(f"Đã đặt ngưỡng kick cho {module}: {n}", color="gr", title="COMPLETE")
        if sub2 == "clear":
            targets = _targets(self, data)
            if not targets:
                return reply(f"Tag người cần xoá.\n📍Use: {p}{c} {module} clear @tag", color="yl", title="WARRING")
            cleared = [_name(self, uid) for uid in targets]
            for uid in targets:
                clear_all_violations_for_user(self.uid, uid, module=module)
            return reply(f"Đã xoá vi phạm ({module}) của: " + ", ".join(cleared), color="gr", title="COMPLETE")
        return reply(f"📍Use: {p}{c} {module} set <số> | {p}{c} {module} clear @tag", color="yl", title="WARRING")
    reply(help_text(), color="yl", title="WARRING")
dependencies = {
    "name":        "antist",
    "permission":  2,
    "cooldown":    1,
    "description": "Cấu hình chung hệ thống Anti: ngưỡng vi phạm trước khi kick (chung hoặc theo từng module), xoá vi phạm.",
    "main":        antistCommand,
}