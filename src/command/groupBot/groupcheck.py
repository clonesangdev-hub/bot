import os
import json
import time
import threading
from app.core.index import *
from app.module.commandLoader import _reply_rich, removeMention
_TT = ThreadType
DATA_DIR  = "data/groupcheck"
TMP_DIR   = "data/groupcheck/tmp"
DATA_FILE = os.path.join(DATA_DIR, "settings.json")
COLOR_GREEN  = "c_15a85f"
COLOR_ORANGE = "c_f27806"
ANTI_KEYS = {
    "antispam":   ("blockSpam",     "Chống spam tin nhắn"),
    "antilink":   ("blockLink",     "Kiểm soát liên kết"),
    "antibot":    ("blockBot",      "Phát hiện bot"),
    "antimage":   ("dirtyMedia",    "Kiểm soát hình ảnh"),
    "antivoice":  ("blockVoice",    "Kiểm soát voice"),
    "antistk":    ("blockSticker",  "Kiểm soát sticker"),
    "security":   (None,            "Phê duyệt thành viên"),
    "verify":     ("signAdminMsg",  "Đánh dấu tin admin"),
    "autoduyet":  ("joinAppr",      "Tự động duyệt vào nhóm"),
    "antilag":    ("lockSendMsg",   "Giảm spam kết nối"),
}
ZALO_ANTI_MAP = {
    "antispam":  "blockSpam",
    "antilink":  "blockLink",
    "antibot":   "blockBot",
    "antimage":  "dirtyMedia",
    "antivoice": "blockVoice",
    "antistk":   "blockSticker",
    "verify":    "signAdminMsg",
    "autoduyet": "joinAppr",
    "antilag":   "lockSendMsg",
}
def _extract_text(obj) -> str:
    if obj is None:
        return ""
    txt = getattr(obj, "text", None)
    if txt:
        return str(txt)
    if isinstance(obj, dict):
        c = obj.get("text") or obj.get("content")
        if isinstance(c, dict):
            c = c.get("title") or c.get("text")
        if c:
            return str(c)
    content = getattr(obj, "content", None)
    if isinstance(content, dict):
        content = content.get("title") or content.get("text")
    if content:
        return str(content)
    return ""
def _get_raw_text(*objs) -> str:
    for o in objs:
        t = _extract_text(o)
        if t and t.strip():
            return t.strip()
    return ""
def _get_play_text(self, MessageObj, Data) -> str:
    try:
        t = removeMention(self, Data)
        if t and t.strip():
            return t.strip()
    except Exception:
        pass
    return _get_raw_text(MessageObj, Data)
def _styled_reply(ctx, data, tid, tt, uid, title, title_color, msg):
    parts = []
    try:
        name = ctx.userName(uid)
    except Exception:
        name = None
    if name:
        parts.append((f"@{name}\n", "b"))
    parts.append((f"{title}\n", f"{title_color}+b"))
    parts.append((msg, "b"))
    return _reply_rich(ctx, data, tid, tt, parts)
def _ok(ctx, msg, data, tid, tt, uid):
    return _styled_reply(ctx, data, tid, tt, uid, "SUCCESS", COLOR_GREEN, msg)
def _warn(ctx, msg, data, tid, tt, uid):
    return _styled_reply(ctx, data, tid, tt, uid, "WARNING", COLOR_GREEN, msg)
def _err(ctx, msg, data, tid, tt, uid):
    return _styled_reply(ctx, data, tid, tt, uid, "WARNING", COLOR_ORANGE, msg)
def _bold(ctx, data, tid, tt, msg):
    result = None
    if data is not None:
        try:
            result = _reply_rich(ctx, data, tid, tt, [(msg, "b")])
        except Exception as e:
            logger.errorw(f"[groupcheck] _bold reply lỗi: {e}")
    if result is None:
        try:
            result = ctx.sendMessage(msg, tid, tt)
        except Exception:
            result = None
    return result
def ensure_dirs():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(TMP_DIR,  exist_ok=True)
def load_settings():
    ensure_dirs()
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}
def save_settings(data):
    ensure_dirs()
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
REAL_MODULE_MAP = {
    "antispam":  ("antiSpam",  "list"),
    "antibot":   ("antiBot",   "list"),
    "antivoice": ("antiVoice", "list"),
    "antilink":  ("antiUrl",   "list"),
    "antimage":  ("antiPhoto", "list"),
}
DUYETMEM_AUTO_PATH = "data/config/duyetmem_auto.json"
def get_duyetmem_auto_state(ThreadId):
    tid = str(ThreadId)
    try:
        if not os.path.exists(DUYETMEM_AUTO_PATH):
            return False
        with open(DUYETMEM_AUTO_PATH, encoding="utf-8") as f:
            data = json.load(f)
        groups = data.get("groups", [])
        return tid in [str(x) for x in groups]
    except Exception:
        return False
def get_real_module_states(self, ThreadId):
    tid = str(ThreadId)
    out = {}
    try:
        raw = read_settings(self.uid)
    except Exception:
        return out
    for card_key, (settings_key, kind) in REAL_MODULE_MAP.items():
        try:
            if kind == "list":
                raw_list = raw.get(settings_key, [])
                out[card_key] = tid in [str(x) for x in raw_list]
            elif kind == "dict":
                raw_dict = raw.get(settings_key, {})
                match = next((v for k, v in raw_dict.items() if str(k) == tid), None)
                if match is None:
                    out[card_key] = False
                elif isinstance(match, dict):
                    out[card_key] = bool(match.get("enabled", False))
                else:
                    out[card_key] = bool(match)
        except Exception:
            pass
    out["autoduyet"] = get_duyetmem_auto_state(ThreadId)
    return out
def get_group_settings(self, ThreadId):
    tid = str(ThreadId)
    stored = load_settings().get(tid, {})
    settings = stored.copy()
    try:
        info = self.fetchGroupInfo(ThreadId)
        gmap = getattr(info, "gridInfoMap", None) or {}
        raw  = gmap.get(tid, {}).get("setting", {}) if gmap else {}
        for key, zfield in ZALO_ANTI_MAP.items():
            if zfield in raw:
                settings[key] = bool(raw[zfield])
    except Exception:
        pass
    settings.update(get_real_module_states(self, ThreadId))
    return settings
def get_group_name(self, ThreadId):
    try:
        info = self.fetchGroupInfo(ThreadId)
        gmap = getattr(info, "gridInfoMap", None) or {}
        raw = gmap.get(str(ThreadId), {})
        for field in ("name", "groupName", "group_name", "topic", "displayName", "title"):
            name = raw.get(field)
            if name and str(name).strip():
                return str(name).strip()
    except Exception:
        pass
    return None
def get_member_count(self, ThreadId):
    try:
        info = self.fetchGroupInfo(ThreadId)
        gmap = getattr(info, "gridInfoMap", None) or {}
        raw  = gmap.get(str(ThreadId), {})
        mem  = raw.get("memVerList") or raw.get("memberIds") or []
        if isinstance(mem, list):
            return len(mem)
        cnt = raw.get("totalMember") or raw.get("memberCount")
        if cnt:
            return int(cnt)
    except Exception:
        pass
    return 0
def render_dashboard(self, ThreadId, settings, member_count, out_path, group_name=None):
    from groupcheck_render import render_group_dashboard
    active = sum(1 for v in settings.values() if v)
    total  = len(ANTI_KEYS)
    modules_left = [
        ("ANTISPAM",  settings.get("antispam",  False), "Chống spam tin nhắn"),
        ("ANTIBOT",   settings.get("antibot",   False), "Phát hiện bot"),
        ("ANTIVOICE", settings.get("antivoice", False), "Kiểm soát voice"),
        ("VERIFY",    settings.get("verify",    False), "Xác minh thành viên"),
        ("AUTODUYET", settings.get("autoduyet", False), "Tự động duyệt"),
    ]
    modules_right = [
        ("ANTILINK",  settings.get("antilink",  False), "Kiểm soát liên kết"),
        ("ANTIMAGE",  settings.get("antimage",  False), "Kiểm soát hình ảnh"),
        ("ANTISTK",   settings.get("antistk",   False), "Kiểm soát sticker"),
        ("SECURITY",  settings.get("security",  True),  "Bảo vệ nâng cao"),
        ("ANTILAG",   settings.get("antilag",   False), "Giảm spam kết nối"),
    ]
    return render_group_dashboard(
        out_path=out_path,
        modules_left=modules_left,
        modules_right=modules_right,
        active=active,
        total=total,
        member_count=member_count,
        group_name=group_name,
    )
def _groupcheck_command_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    uid = str(UserId)
    if ThreadType != _TT.GROUP:
        _warn(self, "Lệnh này chỉ dùng trong nhóm.", Data, ThreadId, ThreadType, uid)
        return
    ensure_dirs()
    ts  = int(time.time() * 1000)
    out = os.path.join(TMP_DIR, f"gcheck_{ts}.jpg")
    def _do():
        try:
            settings     = get_group_settings(self, ThreadId)
            member_count = get_member_count(self, ThreadId)
            group_name   = get_group_name(self, ThreadId)
            _out, w, h = render_dashboard(self, ThreadId, settings, member_count, out, group_name=group_name)
            self.sendLocalImage(
                imagePath=out,
                message=Message(text=""),
                threadId=ThreadId,
                type=ThreadType,
                width=w,
                height=h,
            )
            try:
                os.remove(out)
            except Exception:
                pass
        except Exception as e:
            logger.errorw(f"[groupcheck] render dashboard lỗi: {e}")
            _err(self, f"Lỗi render dashboard: {e}", Data, ThreadId, ThreadType, uid)
    threading.Thread(target=_do, daemon=True).start()
def GroupCheckCommand(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    try:
        return _groupcheck_command_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType)
    except Exception as e:
        logger.errorw(f"[groupcheck] GroupCheckCommand lỗi: {e}")
        try:
            _err(self, f"Lỗi dashboard: {e}", Data, ThreadId, ThreadType, str(UserId))
        except Exception:
            pass
def _do_toggle(self, Data, UserId, ThreadId, ThreadType, cmd):
    settings = load_settings()
    tid = str(ThreadId)
    if tid not in settings:
        settings[tid] = {}
    cur = settings[tid].get(cmd, False)
    new = not cur
    settings[tid][cmd] = new
    save_settings(settings)
    label = "BẬT ✅" if new else "TẮT ❌"
    _, desc = ANTI_KEYS[cmd]
    uid = str(UserId)
    msg = f"{cmd.upper()} → {label}\n{desc}"
    if new:
        _ok(self, msg, Data, ThreadId, ThreadType, uid)
    else:
        _warn(self, msg, Data, ThreadId, ThreadType, uid)
    if ThreadType == _TT.GROUP:
        zfield = ZALO_ANTI_MAP.get(cmd)
        if zfield:
            try:
                self.changeGroupSetting(ThreadId, **{zfield: 1 if new else 0})
            except Exception as e:
                logger.errorw(f"[groupcheck] changeGroupSetting({cmd}) lỗi: {e}")
def _make_toggle(cmd_name):
    def _fn(self, MessageObj, Data, UserId, ThreadId, ThreadType):
        try:
            return _do_toggle(self, Data, UserId, ThreadId, ThreadType, cmd_name)
        except Exception as e:
            logger.errorw(f"[groupcheck] toggle '{cmd_name}' lỗi: {e}")
            try:
                _err(self, f"Lỗi bật/tắt {cmd_name.upper()}: {e}",
                     Data, ThreadId, ThreadType, str(UserId))
            except Exception:
                pass
    _fn.__name__ = f"Toggle{cmd_name.capitalize()}Command"
    return _fn
dependencies = {
    "name":        "gcheck",
    "permission":  2,
    "cooldown":    5,
    "description": "Dashboard kiểm tra trạng thái các tính năng bảo vệ nhóm (admin nhóm trở lên)",
    "alias":       ["groupcheck"],
    "main":        GroupCheckCommand,
}
_SKIP_DUPLICATE_TOGGLE = {"antispam", "antibot", "antivoice"}
for _cmd in ANTI_KEYS:
    if _cmd in _SKIP_DUPLICATE_TOGGLE:
        continue
    globals()[f"dep_{_cmd}"] = {
        "name":        _cmd,
        "permission":  1,
        "cooldown":    3,
        "description": ANTI_KEYS[_cmd][1],
        "main":        _make_toggle(_cmd),
    }