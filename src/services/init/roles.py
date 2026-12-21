import os
import re
import time
import json
import threading
from src.services.utils.jsonio import *
from api.util.Enum import ThreadType, PermissionLevel
from api.util.msg import Message, MessageStyle, MultiMsgStyle, Mention
from src.services.pillow.drawAdminList import draw_key_list, draw_role_humans, draw_role_humans_game_bg
_STYLE_MODULE_CACHE_ROLES = {"module": None}
_STYLE_CANDIDATE_PATHS_ROLES = [
    "src/command/chat_bot/style.py",
    "src/commands/chat_bot/style.py",
    "src/command/style.py",
    "src/commands/style.py",
    "command/style.py",
    "commands/style.py",
]
def _find_style_by_scan_roles():
    for base in ("src", "."):
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", "node_modules", ".git")]
            if "style.py" in files:
                return os.path.abspath(os.path.join(root, "style.py"))
    return None
def _import_style_safe_roles():
    if _STYLE_MODULE_CACHE_ROLES["module"] is not None:
        return _STYLE_MODULE_CACHE_ROLES["module"]
    import importlib.util
    found_path = None
    for rel in _STYLE_CANDIDATE_PATHS_ROLES:
        if os.path.isfile(rel):
            found_path = os.path.abspath(rel)
            break
    if not found_path:
        found_path = _find_style_by_scan_roles()
    if not found_path:
        return None
    try:
        spec = importlib.util.spec_from_file_location("style", found_path)
        if not spec or not spec.loader:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _STYLE_MODULE_CACHE_ROLES["module"] = module
        try:
            import sys as _sys
            _sys.modules.setdefault("style", module)
        except Exception:
            pass
        return module
    except Exception:
        return None
_TEMP_STORAGE = "data/config/tempStorage.json"
def _load_temp() -> dict:
    try:
        with open(_TEMP_STORAGE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _save_temp(data: dict) -> None:
    try:
        os.makedirs(os.path.dirname(_TEMP_STORAGE), exist_ok=True)
        with open(_TEMP_STORAGE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logger.error(f"Lỗi ghi tempStorage: {e}")
def save_restart_thread(threadId) -> None:
    data = _load_temp()
    data["restartThread"] = str(threadId)
    _save_temp(data)
def doneRestart(self) -> None:
    data = _load_temp()
    threadId = data.pop("restartThread", None)
    if threadId:
        _save_temp(data)
        try:
            self.sendMessage(
                Message(text=f"✅ Bot {self.bot} đã khởi động lại thành công!"),
                threadId,
                ThreadType.GROUP,
            )
        except Exception as e:
            logger.warning(f"doneRestart: không gửi được thông báo: {e}")
def initAdmin(self):
    settings = read_settings(self.uid)
    if getattr(self, "is_main_bot", False):
        dirty = False
        root_list = settings.setdefault("ownerAdmin", [])
        if self.uid not in root_list:
            root_list.insert(0, self.uid)
            dirty = True
        dev_list = settings.setdefault("developerAdmin", [])
        if self.uid not in dev_list:
            dev_list.insert(0, self.uid)
            dirty = True
        if dirty:
            write_settings(self.uid, settings)
    else:
        high_list = settings.setdefault("highAdmin", [])
        if self.uid not in high_list:
            high_list.append(self.uid)
        admin_list = settings.setdefault("adminBot", [])
        if self.uid not in admin_list:
            admin_list.append(self.uid)
        write_settings(self.uid, settings)
def isAdminGroup(self, userId, threadId) -> bool:
    setting = read_settings(self.uid)
    gradmin = setting.get("groupAdmin", {})
    if isinstance(gradmin, dict):
        return userId in gradmin.get(str(threadId), [])
    return userId in gradmin
def isAdminHigh(self, userId) -> bool:
    setting = read_settings(self.uid)
    return userId in setting.get("highAdmin", [])
def isAdminBot(self, userId) -> bool:
    setting = read_settings(self.uid)
    return userId in setting.get("adminBot", [])
def admin_of_bot(self, threadId, userId):
    try:
        settings = _settings(self)
        if userId in settings.get("ownerAdmin", []):
            return True
        if userId in settings.get("ownerPhuAdmin", []):
            return True
    except Exception:
        pass
    return (
        isAdminHigh(self, userId)
        or isAdminBot(self, userId)
        or isAdminGroup(self, userId, threadId)
    )
CACHE_DIR = "data/cache/roles"
os.makedirs(CACHE_DIR, exist_ok=True)
LEVEL_LABELS = {
    "grad":  "Quản trị nhóm",
    "admin": "Admin Bot",
    "high":  "Quản Trị Cấp Cao",
    "dev":   "Developer",
    "ownerphu": "Owner Phụ",
    "owner": "Owner Gốc",
}
LEVEL_ORDER = ["grad", "admin", "high", "dev", "ownerphu", "owner"]
LEVEL_ALIAS = {
    "grad": "grad", "admin": "admin", "high": "high", "dev": "dev",
    "owner": "owner", "goc": "owner", "root": "owner", "og": "owner",
    "ownerphu": "ownerphu", "phu": "ownerphu", "op": "ownerphu",
}
REACT_ICON_GRAD  = "/-heart"
REACT_ICON_ADMIN = "/-strong"
REACT_ICON_HIGH  = "/-h"
REACT_ICON_REVOKE = ":-(("
REACT_LEVEL_MAP = {
    REACT_ICON_GRAD: "grad",
    REACT_ICON_ADMIN: "admin",
    REACT_ICON_HIGH: "high",
    "❤": "grad", "❤️": "grad", "♥": "grad", "♥️": "grad",
    "👍": "admin", "/-like": "admin",
    "😠": "high", ":-h": "high", "/-angry": "high",
}
REACT_REVOKE_ICONS = {REACT_ICON_REVOKE, ":((", "☹", "☹️", "😢"}
_last_show_human_cache = {}
_pending_ec_prompts = {}
_lock = threading.Lock()
def _settings(self):
    return read_settings(self.uid)
def _save(self, settings):
    write_settings(self.uid, settings)
def _level_list(settings, level, threadId=None):
    if level == "grad":
        gradmin = settings.get("groupAdmin")
        if not isinstance(gradmin, dict):
            old_list = list(gradmin) if isinstance(gradmin, list) else []
            gradmin = {str(threadId): old_list} if old_list else {}
            settings["groupAdmin"] = gradmin
        return gradmin.setdefault(str(threadId), [])
    key = {"admin": "adminBot", "high": "highAdmin", "dev": "developerAdmin", "ownerphu": "ownerPhuAdmin", "owner": "ownerAdmin"}[level]
    return settings.setdefault(key, [])
def _caller_level(self, userId, threadId):
    settings = _settings(self)
    if userId in settings.get("ownerAdmin", []):
        return "owner"
    if userId in settings.get("ownerPhuAdmin", []):
        return "ownerphu"
    if userId in settings.get("developerAdmin", []):
        return "dev"
    if userId in settings.get("highAdmin", []):
        return "high"
    if userId in settings.get("adminBot", []):
        return "admin"
    if isAdminGroup(self, userId, threadId):
        return "grad"
    return None
def _level_rank(level):
    return LEVEL_ORDER.index(level) if level in LEVEL_ORDER else -1
def _is_main_owner(self, userId):
    return getattr(self, "is_main_bot", False) and str(userId) == str(self.uid)
def _can_grant(self, userId, threadId, target_level):
    caller = _caller_level(self, userId, threadId)
    if target_level == "owner":
        return caller == "owner" and _is_main_owner(self, userId)
    if caller == "owner":
        return True
    if target_level == "ownerphu":
        return False
    if target_level == "dev":
        return caller in ("dev", "ownerphu")
    if caller is None:
        return False
    return _level_rank(caller) > _level_rank(target_level)
def _fetch_name(self, uid):
    try:
        info = self.fetchUserInfo(str(uid))
        profiles = getattr(info, "changed_profiles", {}) or {}
        profile = profiles.get(str(uid)) or {}
        return profile.get("displayName") or profile.get("zaloName") or str(uid)
    except Exception:
        return str(uid)
def _fetch_avatar_url(self, uid):
    try:
        info = self.fetchUserInfo(str(uid))
        profiles = getattr(info, "changed_profiles", {}) or {}
        profile = profiles.get(str(uid)) or {}
        return profile.get("avatar") or ""
    except Exception:
        return ""
def _extract_target_uid(self, message, data, args_after_level):
    quote = getattr(data, "quote", None)
    if quote:
        owner_id = getattr(quote, "ownerId", None)
        if owner_id:
            return str(owner_id)
    mentions = getattr(data, "mentions", None)
    if mentions:
        try:
            import json as _json
            if isinstance(mentions, str):
                mentions = _json.loads(mentions)
            uids = [str(m["uid"]) for m in mentions if m.get("uid") and str(m.get("uid")) != "-1"]
            if uids:
                return uids[0]
        except Exception:
            pass
    if args_after_level and args_after_level[0].isdigit() and len(args_after_level[0]) > 6:
        return args_after_level[0]
    return None
def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2
COLOR_RED    = "c_db342e"
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_ORANGE = "c_f27806"
def _norm_color(c):
    c = str(c or "").strip().lstrip("#")
    if not c.startswith("c_"):
        c = f"c_{c}"
    return c
def _build_titled_message(title, body, mention_uid=None, mention_name=None, color_hex=None, uid=None):
    import json as _json
    color_hex = _norm_color(color_hex or COLOR_YELLOW)
    mention_obj = None
    parts = []
    style_mod = _import_style_safe_roles() if uid is not None else None
    ts_all = {}
    if style_mod is not None:
        try:
            ts_all = style_mod._ts_load(uid) or {}
        except Exception:
            ts_all = {}
    _bold_all   = ts_all.get("bold_all", False)
    _gc_all     = ts_all.get("gc_all", False)
    _gcv_all    = ts_all.get("gcv_all", False)
    _italic_all = ts_all.get("italic_all", False)
    title_tag = None
    title_mix = None
    display_title = title
    _title_keys = ("SUCCESS", "WARNING", "FAILED", "ERROR", "INFO", "IGNORE")
    if style_mod is not None and title in _title_keys:
        try:
            info = style_mod.get_title_style(uid, title)
            display_title = info.get("text") or title
            if info.get("mix"):
                title_mix = info
            else:
                t_parts = [info["color"] if info.get("color") else color_hex]
                if info.get("bold"):
                    t_parts.append("b")
                t_parts.append("f_16")
                if info.get("underline"):
                    t_parts.append("u")
                if info.get("strike"):
                    t_parts.append("s")
                if info.get("italic"):
                    t_parts.append("i")
                title_tag = ",".join(t_parts)
        except Exception:
            title_tag = None
    if title_tag is None and title_mix is None:
        d_parts = [color_hex]
        if _bold_all:
            d_parts.append("b")
        d_parts.append("f_16")
        if _gc_all or _gcv_all:
            d_parts.append("u")
        if _gcv_all:
            d_parts.append("s")
        if _italic_all:
            d_parts.append("i")
        title_tag = ",".join(d_parts)
    if title_mix is not None:
        parts.append((display_title + "\n", "__MIX__"))
    else:
        parts.append((display_title + "\n", title_tag))
    body_tag = None
    b_parts = []
    if _bold_all:
        b_parts.append("b")
    if _gc_all or _gcv_all:
        b_parts.append("u")
    if _gcv_all:
        b_parts.append("s")
    if _italic_all:
        b_parts.append("i")
    if b_parts:
        body_tag = ",".join(b_parts)
    body = body or ""
    if mention_uid and mention_name:
        tag = f"@{mention_name}"
        if body:
            sep = "" if body.endswith((" ", "\n")) else " "
            parts.append((body + sep, body_tag))
        tag_offset = sum(_utf16_len(t) for t, _ in parts)
        parts.append((tag, "b"))
        try:
            mention_obj = Mention(str(mention_uid), _utf16_len(tag), tag_offset, False)
        except TypeError:
            try:
                mention_obj = Mention(str(mention_uid), length=_utf16_len(tag), offset=tag_offset, auto_format=False)
            except Exception:
                mention_obj = None
    elif body:
        parts.append((body, body_tag))
    cursor = 0
    style_list = []
    out = []
    for t, st in parts:
        if st == "__MIX__" and title_mix is not None and style_mod is not None:
            try:
                style_list.extend(style_mod.build_mix_styles(
                    uid, t.rstrip("\n"), start_cursor=cursor, size=16,
                    bold=title_mix.get("bold", False), underline=title_mix.get("underline", False),
                    strike=title_mix.get("strike", False), italic=title_mix.get("italic", False),
                ))
            except Exception:
                if title_tag:
                    style_list.append({"start": cursor, "len": _utf16_len(t), "st": title_tag})
        elif st:
            style_list.append({"start": cursor, "len": _utf16_len(t), "st": st})
        out.append(t)
        cursor += _utf16_len(t)
    full_text = "".join(out)
    style_json = _json.dumps({"styles": style_list, "ver": 0}) if style_list else None
    msg = Message(text=full_text, mention=mention_obj)
    if style_json:
        msg.style = style_json
    return msg
def _send_titled(self, threadId, type, title, body, mention_uid=None, mention_name=None, color_hex=None):
    color_hex_n = _norm_color(color_hex or COLOR_YELLOW)
    try:
        msg = _build_titled_message(title, body, mention_uid, mention_name, color_hex_n, uid=self.uid)
        return self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[roles] _send_titled style-json lỗi: {e}")
        try:
            body = body or ""
            mention_obj = None
            tag = f"@{mention_name}" if (mention_uid and mention_name) else ""
            sep = ""
            if tag and body:
                sep = "" if body.endswith((" ", "\n")) else " "
            full_text = title + "\n" + body + sep + tag
            title_len = _utf16_len(title)
            styles = [
                MessageStyle(offset=0, length=title_len, style="bold", auto_format=False),
                MessageStyle(offset=0, length=title_len, style="color", color=color_hex_n, auto_format=False),
            ]
            if tag:
                tag_offset = _utf16_len(title + "\n" + body + sep)
                styles.append(MessageStyle(offset=tag_offset, length=_utf16_len(tag), style="bold", auto_format=False))
                try:
                    mention_obj = Mention(str(mention_uid), _utf16_len(tag), tag_offset, False)
                except TypeError:
                    try:
                        mention_obj = Mention(str(mention_uid), length=_utf16_len(tag), offset=tag_offset, auto_format=False)
                    except Exception:
                        mention_obj = None
            return self.sendMessage(
                Message(text=full_text, mention=mention_obj, style=MultiMsgStyle(styles)),
                threadId, type,
            )
        except Exception as e2:
            logger.error(f"[roles] _send_titled fallback lỗi: {e2}")
            try:
                return self.sendMessage(Message(text=title), threadId, type)
            except Exception:
                return None
def _send_warning(self, threadId, type, body, **kw):
    return _send_titled(self, threadId, type, "WARNING", body, color_hex=COLOR_YELLOW, **kw)
def _send_success(self, threadId, type, body, **kw):
    return _send_titled(self, threadId, type, "SUCCESS", body, color_hex=COLOR_GREEN, **kw)
def _send_failed(self, threadId, type, body, **kw):
    return _send_titled(self, threadId, type, "FAILED", body, color_hex=COLOR_RED, **kw)
def _cmd_help(self, threadId, type, mention_uid=None, mention_name=None):
    p = getattr(self, "prefix", "&") or "&"
    body = (
        "Sử dụng lệnh " + p + "roles kèm phân cấp quyền và chuỗi hành động "
        "để nâng hay hạ quyền người dùng.\n\n"
        "Tham số\n"
        "• " + p + "roles ec grad\n"
        "• " + p + "roles ec admin\n"
        "• " + p + "roles ec high\n"
        "• " + p + "roles ec dev\n"
        "• " + p + "roles ec ownerphu (chỉ Owner Gốc)\n"
        "• " + p + "roles ec owner (chỉ acc bot chính)\n"
        "• " + p + "roles ec: cấp quyền nhanh bằng reaction (thả :-(( để gỡ)\n"
        "• " + p + "roles ec tên/index: gỡ quyền người dùng\n"
        "• " + p + "roles key silver: chuyển nhượng key\n"
        "• " + p + "roles key leader: chuyển chủ nhóm\n"
        "• " + p + "roles key clear: lọc key\n"
        "• " + p + "roles disbox: giải tán nhóm (cần key vàng)\n"
        "• " + p + "roles whoami: kiểm tra bản thân\n"
        "• " + p + "roles show human: danh sách người dùng\n"
        "• " + p + "roles show key: danh sách người giữ key\n\n"
        "Yêu cầu bởi"
    )
    _send_titled(
        self, threadId, type, "SUCCESS", body,
        mention_uid=mention_uid, mention_name=mention_name,
        color_hex=COLOR_GREEN,
    )
def _grant(self, threadId, type, userId, target_uid, level):
    if not _can_grant(self, userId, threadId, level):
        if level == "owner":
            _send_failed(self, threadId, type, "Chỉ acc bot chính mới được thêm Owner Gốc.")
        else:
            _send_failed(self, threadId, type, f"Bạn không đủ quyền để cấp {LEVEL_LABELS.get(level, level)}.")
        return
    settings = _settings(self)
    lst = _level_list(settings, level, threadId)
    if target_uid in lst:
        _send_warning(self, threadId, type, f"{LEVEL_LABELS[level]} đã có sẵn quyền này rồi.",
                      mention_uid=target_uid, mention_name=_fetch_name(self, target_uid))
        return
    lst.append(target_uid)
    if level == "grad":
        gk = settings.setdefault("groupKeys", {}).setdefault(str(threadId), {})
        gk.setdefault(target_uid, "silver")
    _save(self, settings)
    _send_success(self, threadId, type, f"Đã thêm {LEVEL_LABELS[level]} cho",
                  mention_uid=target_uid, mention_name=_fetch_name(self, target_uid))
def _revoke_by_uid(self, threadId, type, userId, target_uid):
    settings = _settings(self)
    target_level = None
    for lvl in reversed(LEVEL_ORDER):
        lst = _level_list(settings, lvl, threadId)
        if target_uid in lst:
            target_level = lvl
            break
    if not target_level:
        _send_failed(self, threadId, type, "Người này hiện không có quyền quản trị nào.")
        return
    if target_level == "owner" and not _is_main_owner(self, userId):
        _send_failed(self, threadId, type, "Chỉ acc bot chính mới được gỡ Owner Gốc.")
        return
    if not _can_grant(self, userId, threadId, target_level):
        _send_failed(self, threadId, type, f"Bạn không đủ quyền để gỡ {LEVEL_LABELS[target_level]}.")
        return
    _level_list(settings, target_level, threadId).remove(target_uid)
    if target_level == "grad":
        gk = settings.get("groupKeys", {}).get(str(threadId), {})
        gk.pop(target_uid, None)
    _save(self, settings)
    _send_success(self, threadId, type, f"Đã gỡ {LEVEL_LABELS[target_level]} của",
                  mention_uid=target_uid, mention_name=_fetch_name(self, target_uid))
def _revoke_by_name_or_index(self, threadId, type, userId, query):
    query = query.strip()
    if query.isdigit():
        cached = _last_show_human_cache.get(str(threadId))
        if not cached:
            _pfx0 = getattr(self, "prefix", "&") or "&"
            _send_failed(self, threadId, type, f"Chưa có danh sách nào để tra theo số thứ tự — gõ '{_pfx0}roles show human' trước.")
            return
        idx = int(query) - 1
        if not (0 <= idx < len(cached)):
            _send_failed(self, threadId, type, f"Số thứ tự không hợp lệ (1-{len(cached)}).")
            return
        target_uid = cached[idx]
        _revoke_by_uid(self, threadId, type, userId, target_uid)
        return
    settings = _settings(self)
    query_lower = query.lower()
    all_uids = set()
    for lvl in LEVEL_ORDER:
        all_uids.update(_level_list(settings, lvl, threadId))
    matches = [uid for uid in all_uids if query_lower in _fetch_name(self, uid).lower()]
    if not matches:
        _send_failed(self, threadId, type, f"Không tìm thấy admin nào tên gần giống \"{query}\".")
        return
    if len(matches) > 1:
        names = ", ".join(_fetch_name(self, u) for u in matches[:5])
        _pfx1 = getattr(self, "prefix", "&") or "&"
        _send_failed(self, threadId, type, f"Có {len(matches)} người tên gần giống \"{query}\" ({names}...) — dùng '{_pfx1}roles show human' rồi gỡ theo số thứ tự cho chắc chắn.")
        return
    _revoke_by_uid(self, threadId, type, userId, matches[0])
def _cmd_key_silver(self, threadId, type, userId, target_uid):
    if not target_uid:
            pfx = getattr(self, "prefix", "&") or "&"
            _send_failed(self, threadId, type, f"Cú pháp: {pfx}roles key silver [@ai / reply tin nhắn của họ].")
            return
    settings = _settings(self)
    gk = settings.setdefault("groupKeys", {}).setdefault(str(threadId), {})
    if gk.get(userId) != "silver" and not isAdminHigh(self, userId) and not isAdminBot(self, userId):
        _send_failed(self, threadId, type, "Bạn không giữ Key Bạc để chuyển nhượng.")
        return
    gk.pop(userId, None)
    gk[target_uid] = "silver"
    gradmin = settings.setdefault("groupAdmin", {}).setdefault(str(threadId), [])
    if userId in gradmin:
        gradmin.remove(userId)
    if target_uid not in gradmin:
        gradmin.append(target_uid)
    _save(self, settings)
    _send_success(self, threadId, type, "Đã chuyển nhượng Key Bạc cho",
                  mention_uid=target_uid, mention_name=_fetch_name(self, target_uid))
def _cmd_key_leader(self, threadId, type, userId, target_uid):
    if not target_uid:
        _pfx2 = getattr(self, "prefix", "&") or "&"
        _send_failed(self, threadId, type, f"Cú pháp: {_pfx2}roles key leader [@ai / reply tin nhắn của họ].")
        return
    settings = _settings(self)
    gk = settings.setdefault("groupKeys", {}).setdefault(str(threadId), {})
    if gk.get(userId) != "gold":
        _send_failed(self, threadId, type, "Chỉ Chủ Nhóm (Key Vàng) mới được chuyển chủ.")
        return
    gk[userId] = "silver"
    gk[target_uid] = "gold"
    _save(self, settings)
    _send_success(self, threadId, type, "Đã chuyển Key Vàng (chủ nhóm) cho",
                  mention_uid=target_uid, mention_name=_fetch_name(self, target_uid))
def _cmd_key_clear(self, threadId, type, userId):
    settings = _settings(self)
    gk = settings.get("groupKeys", {}).get(str(threadId), {})
    if not gk:
        _send_warning(self, threadId, type, "Nhóm này chưa có key nào.")
        return
    removed = []
    for uid in list(gk.keys()):
        try:
            still_in_group = self.isMemberOfGroup(threadId, uid) if hasattr(self, "isMemberOfGroup") else True
        except Exception:
            still_in_group = True
        if not still_in_group:
            gk.pop(uid, None)
            removed.append(uid)
    _save(self, settings)
    if removed:
        _send_success(self, threadId, type, f"Đã lọc {len(removed)} key của người đã rời nhóm.")
    else:
        _send_warning(self, threadId, type, "Không có key nào cần lọc — mọi người vẫn còn trong nhóm.")
def _cmd_disbox(self, threadId, type, userId):
    settings = _settings(self)
    gk = settings.get("groupKeys", {}).get(str(threadId), {})
    if gk.get(userId) != "gold":
        _send_failed(self, threadId, type, "Cần Key Vàng (Chủ Nhóm) mới được giải tán nhóm.")
        return
    _send_warning(self, threadId, type, "Đang giải tán nhóm...")
    try:
        self.disperseGroup(threadId)
    except Exception as e:
        logger.error(f"[roles] disbox lỗi: {e}")
        _send_failed(self, threadId, type, f"Giải tán nhóm thất bại: {e}")
def _cmd_whoami(self, threadId, type, userId):
    settings = _settings(self)
    level = _caller_level(self, userId, threadId)
    gk = settings.get("groupKeys", {}).get(str(threadId), {})
    key = gk.get(userId)
    key_label = {"gold": "Key Vàng (Chủ nhóm)", "silver": "Key Bạc"}.get(key, "Không có")
    level_label = LEVEL_LABELS.get(level, "Thành viên thường")
    _send_titled(
        self, threadId, type, "WHOAMI",
        f"Quyền: {level_label}\nKey trong nhóm này: {key_label}\nTài khoản:",
        mention_uid=userId, mention_name=_fetch_name(self, userId), color_hex=COLOR_GREEN,
    )
def _cmd_show_human(self, threadId, type, userId=None, style=1):
    settings = _settings(self)
    entries = []
    uid_order = []
    for lvl in reversed(LEVEL_ORDER):
        for uid in _level_list(settings, lvl, threadId):
            if uid in uid_order:
                continue
            uid_order.append(uid)
            entries.append({
                "name": _fetch_name(self, uid),
                "avatar": _fetch_avatar_url(self, uid),
                "role_label": LEVEL_LABELS[lvl],
            })
    if not entries:
        _send_warning(self, threadId, type, "Chưa có admin nào cả.")
        return
    _last_show_human_cache[str(threadId)] = uid_order
    out_path = os.path.join(CACHE_DIR, f"human_{threadId}_{int(time.time()*1000)}.png")
    if style == 2:
        draw_role_humans_game_bg(entries, out_path, title="DANH SÁCH QUẢN TRỊ BOT")
    else:
        draw_role_humans(entries, out_path, title="Role Humans")
    caption_msg = None
    try:
        caption_msg = _build_titled_message(
            "DANH SÁCH QUẢN TRỊ BOT", "",
            color_hex=COLOR_GREEN,
        )
    except Exception as e:
        logger.error(f"[roles] build caption show human lỗi: {e}")
        caption_msg = None
    try:
        with __import__("PIL.Image", fromlist=["Image"]).open(out_path) as im:
            w, h = im.size
        self.sendLocalImage(out_path, threadId, type, width=w, height=h, message=caption_msg)
    except Exception as e:
        logger.error(f"[roles] gửi ảnh show human lỗi: {e}")
        _send_failed(self, threadId, type, f"Lỗi gửi ảnh: {e}")
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass
def _fetch_group_admins(self, threadId):
    result = {}
    group_name = ""
    try:
        ginfo = self.fetchGroupInfo(threadId)
        raw = getattr(ginfo, "gridInfoMap", None) or getattr(ginfo, "groupInfoMap", None) or {}
        if isinstance(raw, dict) and raw:
            entry = list(raw.values())[0]
        else:
            entry = ginfo if isinstance(ginfo, dict) else {}
        if not isinstance(entry, dict):
            entry = {}
            for attr in ("name", "creatorId", "ownerId", "adminIds", "admins", "memVerList"):
                if hasattr(ginfo, attr):
                    entry[attr] = getattr(ginfo, attr)
        group_name = entry.get("name") or entry.get("groupName") or ""
        creator = entry.get("creatorId") or entry.get("ownerId") or entry.get("creator")
        if creator:
            result[str(creator)] = "gold"
        admins = entry.get("adminIds") or entry.get("admins") or entry.get("adminIdList") or []
        if isinstance(admins, dict):
            admins = list(admins.keys())
        for a in admins:
            uid = str(a)
            if uid not in result:
                result[uid] = "silver"
    except Exception as e:
        logger.error(f"[roles] fetch group admins lỗi: {e}")
    return result, group_name
def _cmd_show_key(self, threadId, type, userId=None):
    settings = _settings(self)
    tid = str(threadId)
    gk = dict(settings.get("groupKeys", {}).get(tid, {}) or {})
    group_name = ""
    if not gk:
        auto, group_name = _fetch_group_admins(self, threadId)
        gk = auto
        if not gk:
            _pfx3 = getattr(self, "prefix", "&") or "&"
            _send_warning(self, threadId, type, f"Nhóm này chưa có key nào.\nDùng {_pfx3}roles key silver @ai để cấp Key Bạc.")
            return
    else:
        try:
            _, group_name = _fetch_group_admins(self, threadId)
        except Exception:
            pass
    def _sort_key(item):
        uid, tier = item
        return (0 if tier == "gold" else 1, _fetch_name(self, uid))
    items = sorted(gk.items(), key=_sort_key)
    entries = []
    for uid, tier in items:
        tier_label = "Key Vàng" if tier == "gold" else "Key Bạc"
        role_label = "Chủ nhóm" if tier == "gold" else "Quản trị nhóm"
        entries.append({
            "name": _fetch_name(self, uid),
            "avatar": _fetch_avatar_url(self, uid),
            "role_label": f"{tier_label} · {role_label}",
        })
    caption_msg = None
    if userId:
        try:
            caption_msg = _build_titled_message(
                "DANH SÁCH KEY", "",
                mention_uid=userId, mention_name=_fetch_name(self, userId),
                color_hex=COLOR_GREEN,
            )
        except Exception as e:
            logger.error(f"[roles] build caption show key lỗi: {e}")
            caption_msg = None
    out_path = os.path.join(CACHE_DIR, f"key_{threadId}_{int(time.time()*1000)}.png")
    draw_key_list(entries, out_path, group_name=group_name)
    try:
        with __import__("PIL.Image", fromlist=["Image"]).open(out_path) as im:
            w, h = im.size
        self.sendLocalImage(out_path, threadId, type, width=w, height=h, message=caption_msg)
    except Exception as e:
        logger.error(f"[roles] gửi ảnh show key lỗi: {e}")
        _send_failed(self, threadId, type, f"Lỗi gửi ảnh: {e}")
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass
def rolesCommand(self, message, data, userId, threadId, type):
    try:
        text = getattr(message, "text", None)
        if text is None:
            text = str(message)
        args = text.split()[1:]
        userId = str(userId)
        if not args or args[0].lower() in ("help", "menu", "huongdan"):
            _cmd_help(
                self, threadId, type,
                mention_uid=userId,
                mention_name=_fetch_name(self, userId),
            )
            return
        sub = args[0].lower()
        if sub == "ec":
            rest = args[1:]
            level = LEVEL_ALIAS.get(rest[0].lower()) if rest else None
            after = rest[1:] if level else rest
            target_uid = _extract_target_uid(self, message, data, after)
            if level:
                if not target_uid:
                    _send_failed(self, threadId, type, f"Cần tag/reply người muốn cấp {LEVEL_LABELS[level]}.")
                    return
                _grant(self, threadId, type, userId, target_uid, level)
                return
            if target_uid:
                if _caller_level(self, userId, threadId) is None:
                    _send_failed(self, threadId, type, "Bạn không có quyền cấp quyền cho người khác.")
                    return
                target_name = _fetch_name(self, target_uid)
                sent = _send_warning(
                    self, threadId, type,
                    f"Vui lòng nhập thêm quyền ở sau, hoặc\n\n"
                    f"Thả reaction /-heart tin nhắn này để thêm Quản trị nhóm\n"
                    f"/-strong tin nhắn này để thêm Admin Bot\n"
                    f":-h tin nhắn này để thêm Quản Trị Cấp Cao\n"
                    f":-(( tin nhắn này để gỡ toàn bộ quyền hiện có\n\n"
                    f"Đối tượng:",
                    mention_uid=target_uid, mention_name=target_name,
                )
                msg_id = None
                try:
                    if sent is not None:
                        msg_id = (
                            getattr(sent, "msgId", None)
                            or getattr(sent, "messageId", None)
                            or (sent.get("msgId") if isinstance(sent, dict) else None)
                        )
                        if msg_id is None and hasattr(sent, "message"):
                            m = sent.message
                            msg_id = getattr(m, "msgId", None) or getattr(m, "messageId", None)
                except Exception:
                    msg_id = None
                with _lock:
                    _pending_ec_prompts[str(threadId)] = {
                        "target": target_uid,
                        "target_name": target_name,
                        "requester": userId,
                        "created": time.time(),
                        "msg_id": str(msg_id) if msg_id else None,
                    }
                return
            if not rest:
                pfx = getattr(self, "prefix", "&") or "&"
                _send_failed(self, threadId, type, f"Cú pháp: {pfx}roles ec <grad|admin|high|dev|ownerphu|owner> [@ai]  hoặc  {pfx}roles ec <tên|STT> để gỡ quyền.")
                return
            _revoke_by_name_or_index(self, threadId, type, userId, " ".join(rest))
            return
        if sub == "key":
            rest = args[1:]
            action = rest[0].lower() if rest else ""
            target_uid = _extract_target_uid(self, message, data, rest[1:] if rest else [])
            if action == "silver":
                _cmd_key_silver(self, threadId, type, userId, target_uid)
            elif action == "leader":
                _cmd_key_leader(self, threadId, type, userId, target_uid)
            elif action == "clear":
                _cmd_key_clear(self, threadId, type, userId)
            else:
                _pfx4 = getattr(self, "prefix", "&") or "&"
                _send_failed(self, threadId, type, f"Cú pháp: {_pfx4}roles key silver|leader|clear.")
            return
        if sub == "disbox":
            _cmd_disbox(self, threadId, type, userId)
            return
        if sub == "whoami":
            _cmd_whoami(self, threadId, type, userId)
            return
        if sub in ("show", "ahow", "shwo", "sho", "shows"):
            what = args[1].lower() if len(args) > 1 else ""
            if what in ("human", "humans", "admin", "humn", "humam"):
                style = 1
                if len(args) > 2 and args[2].isdigit():
                    n = int(args[2])
                    style = n if n in (1, 2) else 1
                _cmd_show_human(self, threadId, type, userId, style=style)
            elif what in ("key", "keys", "kye"):
                _cmd_show_key(self, threadId, type, userId)
            else:
                _pfx5 = getattr(self, "prefix", "&") or "&"
                _send_failed(self, threadId, type, f"Cú pháp: {_pfx5}roles show human [<1|2>] | {_pfx5}roles show key.")
            return
        _pfx6 = getattr(self, "prefix", "&") or "&"
        _send_failed(self, threadId, type, f"Lệnh con không hợp lệ. Gõ {_pfx6}roles để xem menu đầy đủ.")
    except Exception as e:
        logger.error(f"[roles] Lỗi: {e}")
        try:
            _send_failed(self, threadId, type, f"Lỗi: {e}")
        except Exception:
            pass
def _is_react_event(data, message):
    msg_type = str(getattr(data, "msgType", "") or getattr(data, "type", "") or "").lower().strip()
    if msg_type in ("chat.reaction", "reaction", "react", "612"):
        return True
    ric = getattr(message, "rIcon", None) if message is not None else None
    if ric is None and isinstance(message, dict):
        ric = message.get("rIcon")
    if ric is not None and str(ric).strip() and str(ric).strip().lower() not in ("none", "null", ""):
        return True
    return False
def _extract_react_icon(data, message):
    icon = None
    if message is not None:
        icon = getattr(message, "rIcon", None)
        if icon is None and isinstance(message, dict):
            icon = message.get("rIcon") or message.get("icon")
    if icon is None and data is not None:
        icon = getattr(data, "rIcon", None)
        if icon is None and isinstance(data, dict):
            icon = data.get("rIcon") or data.get("icon")
    if isinstance(icon, str) and icon.strip().startswith("{"):
        try:
            parsed = json.loads(icon)
            icon = parsed.get("rIcon") or parsed.get("icon") or icon
        except Exception:
            pass
    return icon
def _reaction_target_matches(message, data, pending_msg_id):
    if not pending_msg_id:
        return True
    try:
        candidates = []
        rmsg = getattr(message, "rMsg", None) if message is not None else None
        if rmsg is None and isinstance(message, dict):
            rmsg = message.get("rMsg")
        if rmsg is None and data is not None:
            rmsg = getattr(data, "rMsg", None) or (data.get("rMsg") if isinstance(data, dict) else None)
        if isinstance(rmsg, list) and rmsg:
            first = rmsg[0]
            if isinstance(first, dict):
                candidates.append(first.get("gMsgID") or first.get("msgId") or first.get("cMsgID"))
            else:
                candidates.append(getattr(first, "gMsgID", None) or getattr(first, "msgId", None))
        for attr in ("gMsgID", "msgId", "msgID", "cliMsgId", "cMsgID"):
            if message is not None:
                candidates.append(getattr(message, attr, None))
            if data is not None:
                candidates.append(getattr(data, attr, None))
        for c in candidates:
            if c is not None and str(c) == str(pending_msg_id):
                return True
        if any(c is not None for c in candidates):
            return False
        return True
    except Exception:
        return True
def _roles_reaction_hook(self, mid, userId, message, data, threadId, type):
    try:
        if not _is_react_event(data, message):
            return
        pending = _pending_ec_prompts.get(str(threadId))
        if not pending:
            return
        if time.time() - pending["created"] > 120:
            _pending_ec_prompts.pop(str(threadId), None)
            return
        if str(userId) != str(pending["requester"]):
            return
        if not _reaction_target_matches(message, data, pending.get("msg_id")):
            return
        icon = _extract_react_icon(data, message)
        if icon is None:
            return
        s = str(icon).strip()
        if s in REACT_REVOKE_ICONS:
            with _lock:
                _pending_ec_prompts.pop(str(threadId), None)
            _revoke_by_uid(self, threadId, type, str(userId), pending["target"])
            return
        level = REACT_LEVEL_MAP.get(s)
        if not level:
            for k, v in REACT_LEVEL_MAP.items():
                if s == str(k) or s.startswith(str(k)):
                    level = v
                    break
        if not level:
            return
        with _lock:
            _pending_ec_prompts.pop(str(threadId), None)
        _grant(self, threadId, type, str(userId), pending["target"], level)
    except Exception as e:
        logger.error(f"[roles] reaction hook lỗi: {e}")
def _install_roles_hook(self):
    try:
        current = getattr(self, "onMessage", None)
        if current is not None and not getattr(current, "_is_roles_hook", False):
            original_on = getattr(current, "_roles_true_original", current)
            def wrapped_on(mid=None, userId=None, message=None, data=None, threadId=None, type=ThreadType.USER):
                try:
                    _roles_reaction_hook(self, mid, userId, message, data, threadId, type)
                except Exception as e:
                    logger.error(f"[roles] wrapped onMessage lỗi: {e}")
                return original_on(mid=mid, userId=userId, message=message, data=data, threadId=threadId, type=type)
            wrapped_on._is_roles_hook = True
            wrapped_on._roles_true_original = original_on
            self.onMessage = wrapped_on
            logger.info("[roles] Đã gắn hook reaction qua onMessage.")
            return
        if current is not None and getattr(current, "_is_roles_hook", False):
            original_on = getattr(current, "_roles_true_original", current)
            def wrapped_on2(mid=None, userId=None, message=None, data=None, threadId=None, type=ThreadType.USER):
                try:
                    _roles_reaction_hook(self, mid, userId, message, data, threadId, type)
                except Exception as e:
                    logger.error(f"[roles] wrapped onMessage lỗi: {e}")
                return original_on(mid=mid, userId=userId, message=message, data=data, threadId=threadId, type=type)
            wrapped_on2._is_roles_hook = True
            wrapped_on2._roles_true_original = original_on
            self.onMessage = wrapped_on2
            logger.info("[roles] Đã (re)gắn hook reaction qua onMessage.")
            return
    except Exception as e:
        logger.warning(f"[roles] Hook onMessage thất bại: {e}")
    ml = getattr(self, "messageListener", None)
    if ml is None:
        logger.warning("[roles] Không tìm thấy onMessage lẫn messageListener — reaction EC sẽ không hoạt động.")
        return
    original = getattr(ml, "_roles_true_original", ml)
    def wrapped(mid=None, userId=None, message=None, data=None, threadId=None, type=ThreadType.USER):
        try:
            _roles_reaction_hook(self, mid, userId, message, data, threadId, type)
        except Exception as e:
            logger.error(f"[roles] wrapped listener lỗi: {e}")
        return original(mid=mid, userId=userId, message=message, data=data, threadId=threadId, type=type)
    wrapped._is_roles_hook = True
    wrapped._roles_true_original = original
    self.messageListener = wrapped
    logger.info("[roles] Đã gắn hook reaction qua messageListener (fallback).")
dependencies = {
    "name": "roles",
    "permission": 4,
    "cooldown": 2,
    "description": "Quản lý quyền admin (roles / help / ec / key / show / disbox / whoami)",
    "onLoad": _install_roles_hook,
    "main": rolesCommand,
}