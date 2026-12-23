import base64
import contextvars
import io
import json
import os
import re
import threading
import time
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

import requests
from PIL import Image

from src.services.utils.jsonio import load_json, read_settings, save_json, update_settings
from src.services.pillow.globalBg import (
    GLOBAL_BG_PATH,
    bot_bg_file_path,
    clear_global_bg_cache,
    get_global_bg_path,
)
from src.services.data import chatCounter

EVENT_KEYS = (
    "welcomeOn", "leaveOn", "kickOn", "blockOn",
    "adminOn", "settingOn", "updateOn", "newLinkOn", "joinRequestOn",
)

ANTI_LIST_KEYS = (
    "antiUrl", "antiSpam", "antiBot", "antiBotV2", "antiCard", "antiQR",
    "antiForward", "antiTag", "antiPhoto", "antiVoice",
    "antiFile", "antiNude", "antiSetup",
)

ANTI_THRESHOLD_MODULES = (
    "url", "nude", "badword", "card", "file",
    "forward", "photo", "voice", "qr", "tag", "spam",
)

_GLOBAL_BOOL_FEATURES = ("privateChatOff", "ghostStatus", "undoMode", "autoAcceptFriend")

_MAX_BG_BYTES = 5 * 1024 * 1024
_MAX_BG_DIM = 1920
_ADV_LOCK = threading.Lock()
_DEFAULT_ADV_STATUS = {"on": False, "text_enabled": True, "interval_min": 60, "last_adv_time": 0}
_DEFAULT_ADV_CARD = {"enabled": False, "user_id": "", "phone": "", "message": ""}


def _data_dir() -> str:
    return os.environ.get("DATA_DIR", "data/config")


def _adv_paths() -> Tuple[str, str, str, str]:
    base = _data_dir()
    return (
        os.path.join(base, "adv_config.json"),
        os.path.join(base, "adv_status.json"),
        os.path.join(base, "adv_disable.json"),
        os.path.join(base, "adv_card.json"),
    )


def _adv_allow_path() -> str:
    return os.path.join(_data_dir(), "adv_allow.json")


def _groups_cache_path(uid: str) -> str:
    return os.path.join(_data_dir(), f"groups_cache_{uid}.json")


def _members_cache_path(uid: str) -> str:
    return os.path.join(_data_dir(), f"members_cache_{uid}.json")


def _list_contains(arr: Any, val: str) -> bool:
    return isinstance(arr, list) and any(str(x) == str(val) for x in arr)


def _set_list_item(arr: Any, val: str, enabled: bool) -> List[str]:
    s = str(val)
    out = [str(x) for x in arr if str(x) != s] if isinstance(arr, list) else []
    if enabled:
        out.append(s)
    return out


def _strip_vn_accents(text: str) -> str:
    s = str(text or "").lower().replace("đ", "d")
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def _parse_uid_list(raw: Any, max_items: int = 50) -> List[str]:
    if isinstance(raw, list):
        tokens = [str(x).strip() for x in raw]
    elif isinstance(raw, str):
        tokens = [t.strip() for t in re.split(r"[\r\n,;\s]+", raw)]
    else:
        return []
    seen = set()
    out: List[str] = []
    for t in tokens:
        if t and t not in seen:
            seen.add(t)
            out.append(t)
            if len(out) >= max_items:
                break
    return out


def _parse_badwords(raw: Any, max_items: int = 100) -> List[str]:
    if isinstance(raw, list):
        tokens = [str(x).strip() for x in raw]
    elif isinstance(raw, str):
        tokens = [t.strip() for t in re.split(r"[\r\n,]+", raw)]
    else:
        return []
    seen = set()
    out: List[str] = []
    for t in tokens:
        low = t.lower()
        if t and low not in seen:
            seen.add(low)
            out.append(t)
            if len(out) >= max_items:
                break
    return out


def _build_global_settings_dict(settings: dict) -> Dict[str, Any]:
    default_react = os.environ.get("CMD_AUTO_REACT", "1") == "1"
    return {
        "privateChatOff": bool(settings.get("privateChatOff", False)),
        "ghostStatus": bool(settings.get("ghostStatus", False)),
        "undoMode": bool(settings.get("undoMode", False)),
        "autoAcceptFriend": bool(settings.get("autoAcceptFriend", False)),
        "cmdAutoReact": settings["cmdAutoReact"] if isinstance(settings.get("cmdAutoReact"), bool) else default_react,
        "cmdReactIcon": str(settings.get("cmdReactIcon") or "/-thanks"),
        "adminBot": sorted({str(x) for x in settings.get("adminBot", []) if x}),
        "highAdmin": sorted({str(x) for x in settings.get("highAdmin", []) if x}),
        "developerAdmin": sorted({str(x) for x in settings.get("developerAdmin", []) if x}),
        "botBlocked": sorted({str(x) for x in settings.get("botBlocked", []) if x}),
        "dontCare": sorted({str(x) for x in settings.get("dontCare", []) if x}),
    }


def _extract_group_anti_events(settings: dict, gid: str) -> Tuple[bool, Dict[str, bool], Dict[str, Any]]:
    bot_on_map = settings.get("botOn") if isinstance(settings.get("botOn"), dict) else {}
    event_cfg = settings.get("eventConfig") if isinstance(settings.get("eventConfig"), dict) else {}
    test_mode_map = settings.get("testMode") if isinstance(settings.get("testMode"), dict) else {}
    bw_map = settings.get("antiBadWord") if isinstance(settings.get("antiBadWord"), dict) else {}
    ec = event_cfg.get(gid) if isinstance(event_cfg.get(gid), dict) else {}
    events = {ek: bool(ec.get(ek, False)) for ek in EVENT_KEYS}
    anti: Dict[str, Any] = {ak: _list_contains(settings.get(ak), gid) for ak in ANTI_LIST_KEYS}
    bw = bw_map.get(gid) if isinstance(bw_map.get(gid), dict) else {}
    anti["antiBadWord"] = bool(bw.get("enabled", False))
    anti["badWords"] = [str(w) for w in bw.get("words", []) if w]
    anti["testMode"] = bool(test_mode_map.get(gid, False))
    return bool(bot_on_map.get(gid, False)), events, anti


def _build_group_members_list(
    gid: str,
    meta: dict,
    members_map: dict,
    gp_chat: dict,
    admin_set: set,
    high_set: set,
    dev_set: set,
    block_set: set,
    dontcare_set: set,
) -> Tuple[List[Dict[str, Any]], int]:
    deputy_set = set(meta.get("adminIds") or [])
    creator_id = str(meta.get("creatorId") or "")
    box_uids = set(str(x) for x in (meta.get("memberUids") or []) if x)
    if creator_id:
        box_uids.add(creator_id)
    box_uids.update(str(x) for x in deputy_set if x)
    box_uids.update(str(u) for u in gp_chat.keys() if u)

    members: List[Dict[str, Any]] = []
    resolved_count = 0
    for muid in box_uids:
        prof = members_map.get(muid, {})
        group_role = "owner" if (creator_id and muid == creator_id) else (
            "deputy" if muid in deputy_set else "member"
        )
        role_label = "Trưởng nhóm" if group_role == "owner" else ("Phó nhóm" if group_role == "deputy" else "Thành viên")
        is_admin = muid in admin_set
        is_high = muid in high_set
        is_dev = muid in dev_set
        is_blocked = muid in block_set
        is_dc = muid in dontcare_set
        if is_dev:
            bot_role_label = "Developer"
        elif is_high:
            bot_role_label = "High Admin"
        elif is_admin:
            bot_role_label = "Admin Bot"
        elif is_blocked:
            bot_role_label = "Bị chặn"
        else:
            bot_role_label = "Bình thường"
        raw_name = str(prof.get("name") or "").strip()
        if raw_name:
            resolved_count += 1
        mc = gp_chat.get(muid)
        members.append({
            "uid": muid,
            "name": raw_name or f"User {muid[-6:]}",
            "avatar": str(prof.get("avatar") or ""),
            "groupRole": group_role,
            "roleLabel": role_label,
            "botRoleLabel": bot_role_label,
            "msgCount": int(mc.get("count", 0)) if isinstance(mc, dict) else 0,
            "isAdmin": is_admin,
            "isHighAdmin": is_high,
            "isDev": is_dev,
            "isBlocked": is_blocked,
            "isDontCare": is_dc,
        })
    members.sort(key=lambda m: (
        -(30 if m["groupRole"] == "owner" else (20 if m["groupRole"] == "deputy" else 0))
        - (5 if m["isHighAdmin"] else 0)
        - (3 if m["isAdmin"] else 0),
        -m["msgCount"],
        m["name"].lower(),
    ))
    return members, resolved_count


_OWNER_CTX: contextvars.ContextVar[Dict[str, str]] = contextvars.ContextVar(
    "ws_owner_ctx", default={"role": "admin", "owner_id": ""}
)


def set_owner_context(role: str = "admin", owner_id: str = ""):
    clean_role = "user" if str(role or "").strip().lower() == "user" else "admin"
    clean_oid = str(owner_id or "").strip() if clean_role == "user" else str(owner_id or "").strip()
    return _OWNER_CTX.set({"role": clean_role, "owner_id": clean_oid})


def reset_owner_context(token) -> None:
    try:
        _OWNER_CTX.reset(token)
    except Exception:
        pass


def get_effective_owner_id(d: Optional[dict] = None) -> Tuple[str, str]:
    """Return (role, effective_owner_id). User role always enforces its own owner_id."""
    ctx = _OWNER_CTX.get()
    role = str(ctx.get("role") or "admin").strip().lower()
    ctx_oid = str(ctx.get("owner_id") or "").strip()
    if role == "user":
        if not ctx_oid:
            raise PermissionError("forbidden_owner")
        return "user", ctx_oid
    req_oid = str((d or {}).get("owner_user_id") or (d or {}).get("scope_user_id") or ctx_oid or "").strip()
    return "admin", req_oid


def _entry_matches_id(b: Any, req_id: str) -> bool:
    if not isinstance(b, dict) or not req_id:
        return False
    if str(b.get("author_id") or "") == req_id or str(b.get("imei") or "") == req_id:
        return True
    aliases = b.get("alias_uids")
    return isinstance(aliases, list) and req_id in [str(x).strip() for x in aliases if x]


def _resolve_bot_entry_and_uid(hub, d: dict) -> Tuple[Optional[dict], str]:
    """Resolve target bot entry from login.json and strictly enforce owner_user_id isolation."""
    role, owner_id = get_effective_owner_id(d)
    req_id = str(d.get("author_id") or d.get("bot_id") or d.get("uid") or d.get("imei") or "").strip()
    cfg = hub._load_login()
    items = [b for b in cfg.get("data", []) if isinstance(b, dict)]

    if owner_id:
        if not req_id:
            raise PermissionError("forbidden_missing_author_id: Thiếu author_id của tài khoản Zalo thuộc quyền sở hữu của bạn.")
        entry = next((b for b in items if _entry_matches_id(b, req_id)), None)
        if not entry:
            raise PermissionError("forbidden_bot_not_found: Tài khoản Zalo này không tồn tại trên API Server.")
        entry_owner = str(entry.get("owner_user_id") or "").strip()
        if entry_owner != owner_id:
            raise PermissionError("forbidden_bot_owner: Bạn không có quyền xem hoặc điều khiển tài khoản Zalo không do tài khoản web của bạn đăng nhập.")
        return entry, (str(entry["author_id"]) if entry.get("author_id") else req_id)

    entry = None
    if req_id:
        entry = next((b for b in items if _entry_matches_id(b, req_id)), None)
        return entry, (str(entry["author_id"]) if (entry and entry.get("author_id")) else req_id)

    entry = next((b for b in items if b.get("is_main_bot")), None) or (items[0] if items else None)
    uid = str(entry["author_id"]) if (entry and entry.get("author_id")) else ""
    if not uid:
        client = hub._resolve_client(None)
        if client is not None and getattr(client, "uid", None):
            uid = str(client.uid)
    return entry, uid


_GROUP_AUTO_SYNC_TS: Dict[str, float] = {}
_GROUP_AUTO_SYNC_LOCK = threading.Lock()


def _resolve_client_for_uid(hub, uid: str, strict: bool = False):
    u = str(uid or "").strip()
    if u:
        c = hub._resolve_client(u)
        if c is not None and str(getattr(c, "uid", "") or "") == u:
            return c
        return None
    if strict:
        return None
    return hub._resolve_client(None)


def _maybe_auto_sync_groups(hub, uid: str, force: bool = False) -> None:
    safe = _safe_id(uid)
    if not safe:
        return
    now = time.time()
    with _GROUP_AUTO_SYNC_LOCK:
        last_ts = _GROUP_AUTO_SYNC_TS.get(safe, 0.0)
        if not force and (now - last_ts) < 30.0:
            return
        _GROUP_AUTO_SYNC_TS[safe] = now
    client = _resolve_client_for_uid(hub, safe, strict=True)
    if client is None:
        return
    try:
        _sync_groups_impl(hub, safe, client)
    except Exception:
        pass


def _safe_id(val: Any) -> str:
    s = str(val or "").strip()
    return "".join(ch for ch in s if ch.isalnum() or ch in ("_", "-"))[:64]


def _adv_bundle_path(uid: str = "") -> str:
    safe = _safe_id(uid)
    base = _data_dir()
    if not safe:
        return os.path.join(base, "adv", "adv_default.json")
    return os.path.join(base, "adv", f"adv_{safe}.json")


def _normalize_adv_bundle(raw: Any) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "on": False,
        "text_enabled": True,
        "interval_min": 60,
        "last_adv_time": 0,
        "content": "",
        "mode": "blacklist",
        "allowGroups": [],
        "disableGroups": [],
        "card": {"enabled": False, "user_id": "", "phone": "", "message": ""},
    }
    if not isinstance(raw, dict):
        return out
    out["on"] = bool(raw.get("on", False))
    out["text_enabled"] = bool(raw.get("text_enabled", True))
    try:
        out["interval_min"] = max(5, min(1440, int(raw.get("interval_min", 60) or 60)))
    except Exception:
        out["interval_min"] = 60
    try:
        out["last_adv_time"] = int(raw.get("last_adv_time", 0) or 0)
    except Exception:
        out["last_adv_time"] = 0
    out["content"] = str(raw.get("content") or "")[:4000]
    out["mode"] = "allow" if raw.get("mode") == "allow" else "blacklist"
    allow_raw = raw.get("allowGroups") if isinstance(raw.get("allowGroups"), list) else []
    dis_raw = raw.get("disableGroups") if isinstance(raw.get("disableGroups"), list) else []
    out["allowGroups"] = list(dict.fromkeys(str(x).strip() for x in allow_raw if str(x).strip()))
    out["disableGroups"] = list(dict.fromkeys(str(x).strip() for x in dis_raw if str(x).strip()))
    c = raw.get("card") if isinstance(raw.get("card"), dict) else {}
    out["card"] = {
        "enabled": bool(c.get("enabled", False)),
        "user_id": str(c.get("user_id") or "").strip(),
        "phone": str(c.get("phone") or "").strip(),
        "message": str(c.get("message") or "")[:1000],
    }
    return out


def _read_adv_data(uid: str = "") -> Dict[str, Any]:
    safe = _safe_id(uid)
    bundle_p = _adv_bundle_path(safe)
    with _ADV_LOCK:
        if os.path.isfile(bundle_p):
            raw = load_json(bundle_p, {})
            out = _normalize_adv_bundle(raw)
            out["author_id"] = safe
            return out
        # Legacy fallback (read-only) when per-account ADV file has not been saved yet.
        cfg_p, st_p, dis_p, card_p = _adv_paths()
        allow_p = _adv_allow_path()
        cfg = load_json(cfg_p, {})
        st = load_json(st_p, dict(_DEFAULT_ADV_STATUS))
        dis = load_json(dis_p, [])
        card = load_json(card_p, dict(_DEFAULT_ADV_CARD))
        allow_cfg = load_json(allow_p, {})
    out = _normalize_adv_bundle({
        "on": bool(st.get("on", False)) if isinstance(st, dict) else False,
        "text_enabled": bool(st.get("text_enabled", True)) if isinstance(st, dict) else True,
        "interval_min": st.get("interval_min", 60) if isinstance(st, dict) else 60,
        "last_adv_time": st.get("last_adv_time", 0) if isinstance(st, dict) else 0,
        "content": cfg.get("content", "") if isinstance(cfg, dict) else "",
        "mode": allow_cfg.get("mode", "blacklist") if isinstance(allow_cfg, dict) else "blacklist",
        "allowGroups": allow_cfg.get("groups", []) if isinstance(allow_cfg, dict) else [],
        "disableGroups": dis if isinstance(dis, list) else [],
        "card": card if isinstance(card, dict) else {},
    })
    out["author_id"] = safe
    return out


def _write_adv_data(uid: str, bundle: dict) -> Dict[str, Any]:
    safe = _safe_id(uid)
    clean = _normalize_adv_bundle(bundle)
    bundle_p = _adv_bundle_path(safe)
    with _ADV_LOCK:
        save_json(bundle_p, clean)
    if safe:
        try:
            from .turso_store import turso_store
            if not turso_store.is_restoring():
                turso_store.set_debounced(f"adv:{safe}", clean, delay=2.0)
        except Exception:
            pass
    out = dict(clean)
    out["author_id"] = safe
    return out


def _bg_info(uid: str = "", scope: str = "auto", include_preview: bool = False) -> Dict[str, Any]:
    safe = _safe_id(uid)
    acc_path = bot_bg_file_path(safe) if safe else ""
    has_acc = bool(safe and acc_path and os.path.isfile(acc_path))
    has_global = bool(os.path.isfile(GLOBAL_BG_PATH))
    if scope == "global":
        bg_path = GLOBAL_BG_PATH if has_global else ""
        used_scope = "global" if has_global else "default"
        preview_url = "/bg/preview" if has_global else ""
    elif scope == "account":
        bg_path = acc_path if has_acc else ""
        used_scope = "account" if has_acc else "default"
        preview_url = f"/bg/preview?uid={safe}" if has_acc else ""
    else:
        if has_acc:
            bg_path = acc_path
            used_scope = "account"
            preview_url = f"/bg/preview?uid={safe}"
        elif has_global:
            bg_path = GLOBAL_BG_PATH
            used_scope = "global"
            preview_url = "/bg/preview"
        else:
            bg_path = ""
            used_scope = "default"
            preview_url = ""
    info: Dict[str, Any] = {
        "author_id": safe,
        "scope": used_scope,
        "has_custom_bg": bool(bg_path),
        "has_account_bg": has_acc,
        "has_global_bg": has_global,
        "bg_mode": used_scope,
        "preview_url": preview_url,
        "width": 0,
        "height": 0,
        "bytes": 0,
    }
    if bg_path and os.path.isfile(bg_path):
        try:
            info["bytes"] = os.path.getsize(bg_path)
            with Image.open(bg_path) as im:
                info["width"], info["height"] = im.size
            if include_preview and info["bytes"] <= _MAX_BG_BYTES:
                with open(bg_path, "rb") as f:
                    info["preview_b64"] = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode("ascii")
        except Exception:
            pass
    return info


def _turso_sync_groups_cache(uid: str, groups_out: List[Dict[str, Any]]) -> None:
    safe = _safe_id(uid)
    if not safe or not isinstance(groups_out, list):
        return
    compact = [
        {
            "id": str(g.get("id") or ""),
            "name": str(g.get("name") or ""),
            "totalMember": int(g.get("totalMember") or 0),
            "creatorId": str(g.get("creatorId") or ""),
            "adminIds": [str(x) for x in (g.get("adminIds") or []) if x],
        }
        for g in groups_out
        if isinstance(g, dict) and g.get("id")
    ]
    try:
        from .turso_store import turso_store
        if not turso_store.is_restoring():
            turso_store.set_debounced(f"groups_cache:{safe}", compact, delay=2.5)
    except Exception:
        pass


def _turso_sync_members_cache(uid: str, members_map: Dict[str, Dict[str, str]]) -> None:
    safe = _safe_id(uid)
    if not safe or not isinstance(members_map, dict):
        return
    compact: Dict[str, Dict[str, str]] = {}
    for muid, prof in members_map.items():
        if not isinstance(prof, dict):
            continue
        name = str(prof.get("name") or "").strip()
        if not name:
            continue
        compact[str(muid)] = {
            "uid": str(muid),
            "name": name[:80],
            "avatar": str(prof.get("avatar") or "")[:300],
        }
        if len(compact) >= 600:
            break
    if not compact:
        return
    try:
        from .turso_store import turso_store
        if not turso_store.is_restoring():
            turso_store.set_debounced(f"members_cache:{safe}", compact, delay=3.0)
    except Exception:
        pass


def _load_members_map(uid: str) -> Dict[str, Dict[str, str]]:
    if not uid:
        return {}
    raw = load_json(_members_cache_path(uid), {})
    out: Dict[str, Dict[str, str]] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, dict):
                out[str(k)] = {
                    "uid": str(k),
                    "name": str(v.get("name") or ""),
                    "avatar": str(v.get("avatar") or ""),
                }
    elif isinstance(raw, list):
        for v in raw:
            if isinstance(v, dict) and v.get("uid"):
                su = str(v["uid"])
                out[su] = {"uid": su, "name": str(v.get("name") or ""), "avatar": str(v.get("avatar") or "")}
    return out


def _read_chat_json(path: str) -> dict:
    data = load_json(path, {})
    return data if isinstance(data, dict) else {}


def handle_bot_dashboard(hub, d: dict) -> Dict[str, Any]:
    from app.login import data as login_data
    lite = bool(d.get("lite", False))
    entry, uid = _resolve_bot_entry_and_uid(hub, d)
    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}

    admin_set = {str(x) for x in settings.get("adminBot", []) if x}
    high_set = {str(x) for x in settings.get("highAdmin", []) if x}
    dev_set = {str(x) for x in settings.get("developerAdmin", []) if x}
    block_set = {str(x) for x in settings.get("botBlocked", []) if x}
    dontcare_set = {str(x) for x in settings.get("dontCare", []) if x}

    cached_groups = load_json(_groups_cache_path(uid), []) if uid else []
    members_map = _load_members_map(uid)
    chat_base = os.path.join(_data_dir(), "chat_count", uid) if uid else ""
    chat_global = _read_chat_json(os.path.join(chat_base, "global.json")) if chat_base else {}

    group_map: Dict[str, Dict[str, Any]] = {}
    if isinstance(cached_groups, list):
        for g in cached_groups:
            if not isinstance(g, dict):
                continue
            gid = str(g.get("id") or "").strip()
            if not gid:
                continue
            group_map[gid] = {
                "id": gid,
                "name": str(g.get("name") or f"Nhóm {gid[-6:]}"),
                "totalMember": int(g.get("totalMember") or 0),
                "avatar": str(g.get("avatar") or ""),
                "creatorId": str(g.get("creatorId") or ""),
                "adminIds": [str(x) for x in g.get("adminIds", []) if x],
                "memberUids": [str(x) for x in g.get("memberUids", []) if x],
            }

    def _add_gid(gid_val: Any):
        s = str(gid_val or "").strip()
        if not s or s in group_map:
            return
        group_map[s] = {
            "id": s,
            "name": f"Nhóm {s[-6:]}",
            "totalMember": 0,
            "avatar": "",
            "creatorId": "",
            "adminIds": [],
            "memberUids": [],
        }

    for k in ("eventConfig", "botOn", "testMode", "antiBadWord"):
        m = settings.get(k)
        if isinstance(m, dict):
            for gid_k in m.keys():
                _add_gid(gid_k)
    for gid_k in chat_global.keys():
        _add_gid(gid_k)
    for ak in ANTI_LIST_KEYS:
        arr = settings.get(ak)
        if isinstance(arr, list):
            for gid_k in arr:
                _add_gid(gid_k)

    total_messages = 0
    active_events_count = 0
    active_anti_count = 0
    active_groups_count = 0
    unique_member_uids = set()
    groups: List[Dict[str, Any]] = []

    for gid, meta in group_map.items():
        is_bot_on, events, anti = _extract_group_anti_events(settings, gid)
        active_events_count += sum(1 for v in events.values() if v)
        active_anti_count += sum(1 for ak in ANTI_LIST_KEYS if anti.get(ak)) + (1 if anti.get("antiBadWord") else 0)
        if is_bot_on:
            active_groups_count += 1

        g_stat = chat_global.get(gid)
        msg_count = int(g_stat.get("count", 0)) if isinstance(g_stat, dict) else 0
        total_messages += msg_count

        gp_chat = _read_chat_json(os.path.join(chat_base, f"group_{gid}.json")) if chat_base else {}
        members, _ = _build_group_members_list(
            gid, meta, members_map, gp_chat,
            admin_set, high_set, dev_set, block_set, dontcare_set,
        )
        for m in members:
            unique_member_uids.add(m["uid"])

        g_entry: Dict[str, Any] = {
            "id": gid,
            "name": meta["name"],
            "totalMember": meta["totalMember"] or len(members),
            "cachedMembers": len(members),
            "avatar": meta["avatar"],
            "botOn": is_bot_on,
            "events": events,
            "anti": anti,
            "msgCount": msg_count,
        }
        if not lite:
            g_entry["members"] = members
        groups.append(g_entry)

    groups.sort(key=lambda g: (-g["msgCount"], -g["totalMember"]))

    data_file = os.path.join(_data_dir(), "bot", f"Data-{uid}.json") if uid else ""
    data_size_kb = 0.0
    if data_file and os.path.isfile(data_file):
        try:
            data_size_kb = round(os.path.getsize(data_file) / 1024.0, 1)
        except Exception:
            pass

    bg = _bg_info(uid=uid, include_preview=False)
    is_main = bool(entry.get("is_main_bot")) if entry else False
    live_client = login_data.get_client_by_id("main" if is_main else uid) if uid else None
    if live_client is None and uid:
        live_client = login_data.get_client_by_id(uid)
    is_live = bool(live_client is not None and getattr(live_client, "listening", False))

    _, eff_owner = get_effective_owner_id(d)
    with hub._lock:
        if eff_owner:
            logs = [x for x in hub._logs if str(x.get("uid") or "") == uid][-60:]
        else:
            logs = list(hub._logs)[-60:]

    return {
        "bot": {
            "author_id": uid,
            "zalo_uid": uid,
            "alias_uids": [str(x) for x in (entry.get("alias_uids") or []) if x] if entry else [],
            "owner_user_id": str(entry.get("owner_user_id") or "") if entry else "",
            "zalo_name": (entry.get("username") if entry else None) or (getattr(live_client, "bot", None) if live_client else None) or "Zalo Bot",
            "prefix": (entry.get("prefix") if entry else None) or (getattr(live_client, "prefix", None) if live_client else None) or ",",
            "is_main_bot": is_main,
            "status": "running" if is_live else ("waiting" if (entry and entry.get("status")) else "stopped"),
            "is_running": is_live,
            "active_groups_count": active_groups_count,
            "has_custom_bg": bg["has_custom_bg"],
            "bg_mode": bg["bg_mode"],
            "bg_preview_url": bg["preview_url"],
            "bg": bg,
        },
        "groups": groups,
        "adv": _read_adv_data(uid),
        "globalSettings": _build_global_settings_dict(settings),
        "stats": {
            "totalGroups": len(groups),
            "activeGroupsCount": active_groups_count,
            "totalUsers": len(unique_member_uids),
            "totalMessages": total_messages,
            "dataFileSizeKb": data_size_kb,
            "activeEventsCount": active_events_count,
            "activeAntiCount": active_anti_count,
            "topGroups": [
                {"id": g["id"], "name": g["name"], "msgCount": g["msgCount"], "totalMember": g["totalMember"]}
                for g in groups[:10]
            ],
        },
        "logs": logs,
    }


def handle_group_list(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if uid:
        cached = load_json(_groups_cache_path(uid), [])
        if d.get("sync") is True:
            _maybe_auto_sync_groups(hub, uid, force=True)
        elif not isinstance(cached, list) or len(cached) <= 2:
            _maybe_auto_sync_groups(hub, uid, force=False)
    dash = handle_bot_dashboard(hub, {"author_id": uid, "lite": True})
    groups = dash.get("groups", [])
    q_norm = _strip_vn_accents(d.get("q") or "").strip()
    if q_norm:
        groups = [
            g for g in groups
            if q_norm in _strip_vn_accents(g.get("name", "")) or q_norm in str(g.get("id", "")).lower()
        ]
    total = len(groups)
    offset = max(0, int(d.get("offset", 0) or 0))
    limit = max(1, min(500, int(d.get("limit", 200) or 200)))
    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "groups": groups[offset:offset + limit],
    }


def handle_group_members_list(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    admin_set = {str(x) for x in settings.get("adminBot", []) if x}
    high_set = {str(x) for x in settings.get("highAdmin", []) if x}
    dev_set = {str(x) for x in settings.get("developerAdmin", []) if x}
    block_set = {str(x) for x in settings.get("botBlocked", []) if x}
    dontcare_set = {str(x) for x in settings.get("dontCare", []) if x}

    cached_groups = load_json(_groups_cache_path(uid), []) if uid else []
    meta = next(
        (g for g in cached_groups if isinstance(g, dict) and str(g.get("id") or "") == gid),
        {"id": gid, "name": f"Nhóm {gid[-6:]}", "totalMember": 0, "creatorId": "", "adminIds": [], "memberUids": []},
    )
    members_map = _load_members_map(uid)
    chat_base = os.path.join(_data_dir(), "chat_count", uid) if uid else ""
    gp_chat = _read_chat_json(os.path.join(chat_base, f"group_{gid}.json")) if chat_base else {}

    all_members, resolved_names = _build_group_members_list(
        gid, meta, members_map, gp_chat,
        admin_set, high_set, dev_set, block_set, dontcare_set,
    )
    counts = {
        "all": len(all_members),
        "leaders": sum(1 for m in all_members if m["groupRole"] in ("owner", "deputy")),
        "admins": sum(1 for m in all_members if m["isAdmin"] or m["isHighAdmin"] or m["isDev"]),
        "blocked": sum(1 for m in all_members if m["isBlocked"]),
        "top_chat": sum(1 for m in all_members if m["msgCount"] > 0),
    }

    flt = str(d.get("filter") or "all").strip().lower()
    if flt == "leaders":
        filtered = [m for m in all_members if m["groupRole"] in ("owner", "deputy")]
    elif flt == "admins":
        filtered = [m for m in all_members if m["isAdmin"] or m["isHighAdmin"] or m["isDev"]]
    elif flt == "blocked":
        filtered = [m for m in all_members if m["isBlocked"]]
    elif flt == "top_chat":
        filtered = sorted([m for m in all_members if m["msgCount"] > 0], key=lambda m: -m["msgCount"])
    else:
        filtered = all_members

    q_norm = _strip_vn_accents(d.get("q") or "").strip()
    if q_norm:
        filtered = [
            m for m in filtered
            if q_norm in _strip_vn_accents(m.get("name", "")) or q_norm in str(m.get("uid", "")).lower()
        ]

    total = len(filtered)
    offset = max(0, int(d.get("offset", 0) or 0))
    limit = max(1, min(500, int(d.get("limit", 100) or 100)))
    return {
        "group": {
            "id": gid,
            "name": str(meta.get("name") or f"Nhóm {gid[-6:]}"),
            "totalMember": int(meta.get("totalMember") or len(all_members)),
            "cachedMembers": len(all_members),
            "resolvedNames": resolved_names,
        },
        "counts": counts,
        "filter": flt,
        "total": total,
        "offset": offset,
        "limit": limit,
        "members": filtered[offset:offset + limit],
    }


def handle_group_anti_toggle_all(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    enabled = bool(d.get("enabled", False))
    include_bw = bool(d.get("includeBadWord", True))
    include_tm = bool(d.get("includeTestMode", True))
    anti_patch: Dict[str, Any] = {ak: enabled for ak in ANTI_LIST_KEYS}
    if include_bw:
        anti_patch["antiBadWord"] = enabled
    if include_tm:
        anti_patch["testMode"] = enabled
    return handle_group_settings_update(hub, {
        "author_id": uid,
        "groupId": d.get("groupId"),
        "scopeAll": bool(d.get("scopeAll", False)),
        "anti": anti_patch,
        "compact": bool(d.get("compact", True)),
    })


def handle_group_events_toggle_all(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    enabled = bool(d.get("enabled", False))
    return handle_group_settings_update(hub, {
        "author_id": uid,
        "groupId": d.get("groupId"),
        "scopeAll": bool(d.get("scopeAll", False)),
        "events": {ek: enabled for ek in EVENT_KEYS},
        "compact": bool(d.get("compact", True)),
    })


def handle_group_badwords_update(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    words = _parse_badwords(d.get("words") if "words" in d else d.get("badWords", []))
    anti_patch: Dict[str, Any] = {"badWords": words}
    if isinstance(d.get("enabled"), bool):
        anti_patch["antiBadWord"] = d["enabled"]
    return handle_group_settings_update(hub, {
        "author_id": uid,
        "groupId": gid,
        "anti": anti_patch,
        "compact": bool(d.get("compact", True)),
    })


def handle_group_settings_update(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID (hãy đăng nhập QR hoặc truyền author_id)")

    scope_all = bool(d.get("scopeAll", False))
    group_id = str(d.get("groupId") or "").strip()
    bot_on = d.get("botOn")
    events = d.get("events")
    anti = d.get("anti")
    max_groups = int(d.get("max_groups", 0) or 0)
    compact = bool(d.get("compact", False))

    target_ids: List[str] = []
    if scope_all:
        dash = handle_bot_dashboard(hub, {"author_id": uid, "lite": True})
        target_ids = [str(g["id"]) for g in dash.get("groups", []) if g.get("id")]
        if not target_ids:
            raise ValueError("Chưa có nhóm nào để áp dụng")
    else:
        if not group_id:
            raise ValueError("Thiếu groupId")
        target_ids = [group_id]

    turned_on_feature = bool(
        (isinstance(events, dict) and any(v is True for v in events.values()))
        or (isinstance(anti, dict) and any(k != "badWords" and v is True for k, v in anti.items()))
    )

    def _mut(settings: dict) -> dict:
        settings["eventConfig"] = settings["eventConfig"] if isinstance(settings.get("eventConfig"), dict) else {}
        settings["botOn"] = settings["botOn"] if isinstance(settings.get("botOn"), dict) else {}
        settings["testMode"] = settings["testMode"] if isinstance(settings.get("testMode"), dict) else {}
        settings["antiBadWord"] = settings["antiBadWord"] if isinstance(settings.get("antiBadWord"), dict) else {}

        if bot_on is True and max_groups > 0:
            projected = {str(k) for k, v in settings["botOn"].items() if v}
            projected.update(target_ids)
            if len(projected) > max_groups:
                raise ValueError(f"Vượt quá giới hạn {max_groups} nhóm đang bật")

        for gid in target_ids:
            if isinstance(bot_on, bool):
                settings["botOn"][gid] = bot_on
            elif turned_on_feature and gid not in settings["botOn"]:
                active_cnt = sum(1 for v in settings["botOn"].values() if v)
                if max_groups == 0 or active_cnt < max_groups:
                    settings["botOn"][gid] = True

            if isinstance(events, dict):
                ec = settings["eventConfig"].get(gid) if isinstance(settings["eventConfig"].get(gid), dict) else {}
                for ek in EVENT_KEYS:
                    if isinstance(events.get(ek), bool):
                        ec[ek] = events[ek]
                settings["eventConfig"][gid] = ec

            if isinstance(anti, dict):
                for ak in ANTI_LIST_KEYS:
                    if isinstance(anti.get(ak), bool):
                        settings[ak] = _set_list_item(settings.get(ak), gid, anti[ak])
                if isinstance(anti.get("testMode"), bool):
                    settings["testMode"][gid] = anti["testMode"]
                if isinstance(anti.get("antiBadWord"), bool) or "badWords" in anti:
                    bw = settings["antiBadWord"].get(gid) if isinstance(settings["antiBadWord"].get(gid), dict) else {"enabled": False, "words": []}
                    if isinstance(anti.get("antiBadWord"), bool):
                        bw["enabled"] = anti["antiBadWord"]
                    if "badWords" in anti:
                        bw["words"] = _parse_badwords(anti.get("badWords"))
                    settings["antiBadWord"][gid] = bw
        return settings

    new_settings = update_settings(uid, _mut)
    if compact:
        gid0 = target_ids[0]
        b_on, ev_out, anti_out = _extract_group_anti_events(new_settings, gid0)
        return {"groupIds": target_ids, "groupId": gid0, "botOn": b_on, "events": ev_out, "anti": anti_out}
    return handle_bot_dashboard(hub, {"author_id": uid})


def handle_global_settings_update(hub, d: dict) -> Dict[str, Any]:
    entry, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID (hãy đăng nhập QR hoặc truyền author_id)")

    def _mut(settings: dict) -> dict:
        for k in ("privateChatOff", "ghostStatus", "undoMode", "autoAcceptFriend"):
            if isinstance(d.get(k), bool):
                settings[k] = d[k]
        if "adminBot" in d:
            settings["adminBot"] = _parse_uid_list(d.get("adminBot"), max_items=50)
        if "highAdmin" in d:
            settings["highAdmin"] = _parse_uid_list(d.get("highAdmin"), max_items=50)
        return settings

    new_settings = update_settings(uid, _mut)

    if d.get("autoAcceptFriend") is True:
        try:
            af_client = _resolve_client_for_uid(hub, uid, strict=True)
            if af_client is not None:
                from src.services.utils.im_core import initCheckFriendRequests
                initCheckFriendRequests(af_client)
        except Exception:
            pass

    new_prefix = None
    if isinstance(d.get("prefix"), str) and d["prefix"].strip():
        new_prefix = d["prefix"].strip()[:5]
        if entry is not None:
            cfg = hub._load_login()
            for b in cfg.get("data", []):
                if isinstance(b, dict) and str(b.get("author_id") or "") == uid:
                    b["prefix"] = new_prefix
                    b["group_prefix"] = new_prefix
                    b["private_prefix"] = new_prefix
            hub._save_login(cfg)
        client = _resolve_client_for_uid(hub, uid)
        if client is not None and hasattr(client, "set_prefix_live"):
            client.set_prefix_live(new_prefix)

    if d.get("compact"):
        return {
            "prefix": new_prefix or ((entry.get("prefix") if entry else None) or ","),
            "globalSettings": _build_global_settings_dict(new_settings),
        }
    return handle_bot_dashboard(hub, {"author_id": uid})


def handle_user_role_action(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID (hãy đăng nhập QR hoặc truyền author_id)")
    raw_targets = d.get("uids") if "uids" in d else (d.get("uid") or d.get("targetUid") or "")
    targets = _parse_uid_list(raw_targets, max_items=50)
    action = str(d.get("action") or "").strip()
    if not targets:
        raise ValueError("Thiếu UID người dùng")

    def _mut(settings: dict) -> dict:
        for target in targets:
            if action == "add_admin":
                settings["adminBot"] = _set_list_item(settings.get("adminBot"), target, True)
            elif action == "remove_admin":
                settings["adminBot"] = _set_list_item(settings.get("adminBot"), target, False)
            elif action == "add_high_admin":
                settings["highAdmin"] = _set_list_item(settings.get("highAdmin"), target, True)
            elif action == "remove_high_admin":
                settings["highAdmin"] = _set_list_item(settings.get("highAdmin"), target, False)
            elif action == "add_dev":
                settings["developerAdmin"] = _set_list_item(settings.get("developerAdmin"), target, True)
            elif action == "remove_dev":
                settings["developerAdmin"] = _set_list_item(settings.get("developerAdmin"), target, False)
            elif action == "block_bot":
                if (
                    _list_contains(settings.get("adminBot"), target)
                    or _list_contains(settings.get("highAdmin"), target)
                    or _list_contains(settings.get("developerAdmin"), target)
                ):
                    raise ValueError(f"Không thể chặn {target} vì đang là Admin bot. Hãy gỡ quyền Admin trước.")
                settings["botBlocked"] = _set_list_item(settings.get("botBlocked"), target, True)
            elif action == "unblock_bot":
                settings["botBlocked"] = _set_list_item(settings.get("botBlocked"), target, False)
            elif action == "add_dontcare":
                settings["dontCare"] = _set_list_item(settings.get("dontCare"), target, True)
            elif action == "remove_dontcare":
                settings["dontCare"] = _set_list_item(settings.get("dontCare"), target, False)
            else:
                raise ValueError(f"Hành động không hợp lệ: {action}")
        return settings

    new_settings = update_settings(uid, _mut)
    if d.get("compact"):
        return {
            "uids": targets,
            "action": action,
            "globalSettings": _build_global_settings_dict(new_settings),
        }
    return handle_bot_dashboard(hub, {"author_id": uid})


def handle_adv_get(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    return _read_adv_data(uid)


def _ensure_adv_scheduler(client) -> None:
    if client is None or getattr(client, "_adv_scheduler_started", False):
        return
    try:
        from src.command.chat_bot.adv import adv_scheduler
        client._adv_scheduler_started = True
        threading.Thread(target=adv_scheduler, args=(client,), name="adv-scheduler", daemon=True).start()
    except Exception:
        pass


def handle_adv_groups_list(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if uid:
        cached = load_json(_groups_cache_path(uid), [])
        if d.get("sync") is True:
            _maybe_auto_sync_groups(hub, uid, force=True)
        elif not isinstance(cached, list) or len(cached) <= 2:
            _maybe_auto_sync_groups(hub, uid, force=False)
    adv = _read_adv_data(uid)
    mode = adv["mode"]
    allow_set = set(adv["allowGroups"])
    disable_set = set(adv["disableGroups"])

    dash = handle_bot_dashboard(hub, {"author_id": uid, "lite": True})
    all_groups = dash.get("groups", [])
    q_norm = _strip_vn_accents(d.get("q") or "").strip()

    rows: List[Dict[str, Any]] = []
    allowed_count = 0
    for g in all_groups:
        gid = str(g.get("id") or "")
        is_disabled = gid in disable_set
        is_allowed = (gid in allow_set and not is_disabled) if mode == "allow" else (not is_disabled)
        if is_allowed:
            allowed_count += 1
        if q_norm and q_norm not in _strip_vn_accents(g.get("name", "")) and q_norm not in gid.lower():
            continue
        rows.append({
            "id": gid,
            "name": g.get("name") or f"Nhóm {gid[-6:]}",
            "totalMember": int(g.get("totalMember") or 0),
            "botOn": bool(g.get("botOn")),
            "allowed": is_allowed,
            "disabled": is_disabled,
        })

    return {
        "author_id": uid,
        "mode": mode,
        "allowGroups": adv["allowGroups"],
        "disableGroups": adv["disableGroups"],
        "allowedCount": allowed_count,
        "total": len(all_groups),
        "groups": rows,
    }


def handle_adv_groups_update(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    bundle = _read_adv_data(uid)
    mode = bundle["mode"]
    allow_list = list(bundle["allowGroups"])
    dis_list = list(bundle["disableGroups"])

    if d.get("selectAll") is True:
        mode = "blacklist"
        dis_list = []
        allow_list = []
    elif d.get("clearAll") is True:
        mode = "allow"
        allow_list = []
    else:
        if d.get("mode") in ("allow", "blacklist"):
            mode = str(d["mode"])
        if "allowGroups" in d and isinstance(d.get("allowGroups"), list):
            allow_list = list(dict.fromkeys(str(x).strip() for x in d["allowGroups"] if str(x).strip()))
            if d.get("mode") not in ("allow", "blacklist"):
                mode = "allow"
        if "disableGroups" in d and isinstance(d.get("disableGroups"), list):
            dis_list = list(dict.fromkeys(str(x).strip() for x in d["disableGroups"] if str(x).strip()))
        if d.get("groupId") is not None and isinstance(d.get("allowed"), bool):
            gid = str(d.get("groupId") or "").strip()
            want = bool(d["allowed"])
            if gid:
                if mode == "allow":
                    allow_list = _set_list_item(allow_list, gid, want)
                    if want:
                        dis_list = _set_list_item(dis_list, gid, False)
                else:
                    dis_list = _set_list_item(dis_list, gid, not want)

    bundle["mode"] = mode
    bundle["allowGroups"] = allow_list
    bundle["disableGroups"] = dis_list
    _write_adv_data(uid, bundle)
    return handle_adv_groups_list(hub, {"author_id": uid})


def handle_adv_update(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    bundle = _read_adv_data(uid)

    if isinstance(d.get("on"), bool):
        bundle["on"] = d["on"]
    if isinstance(d.get("text_enabled"), bool):
        bundle["text_enabled"] = d["text_enabled"]
    if d.get("interval_min") is not None:
        bundle["interval_min"] = max(5, min(1440, int(d["interval_min"] or 60)))
    if isinstance(d.get("content"), str):
        bundle["content"] = d["content"][:4000]
    if isinstance(d.get("disableGroups"), list):
        bundle["disableGroups"] = list(dict.fromkeys(str(x).strip() for x in d["disableGroups"] if str(x).strip()))
    if d.get("mode") in ("allow", "blacklist"):
        bundle["mode"] = str(d["mode"])
    if isinstance(d.get("allowGroups"), list):
        bundle["allowGroups"] = list(dict.fromkeys(str(x).strip() for x in d["allowGroups"] if str(x).strip()))
        if d.get("mode") not in ("allow", "blacklist"):
            bundle["mode"] = "allow"
    if isinstance(d.get("card"), dict):
        c_in = d["card"]
        card = dict(bundle.get("card") or _DEFAULT_ADV_CARD)
        if isinstance(c_in.get("enabled"), bool):
            card["enabled"] = c_in["enabled"]
        if isinstance(c_in.get("user_id"), str):
            card["user_id"] = c_in["user_id"].strip()
        if isinstance(c_in.get("phone"), str):
            card["phone"] = c_in["phone"].strip()
        if isinstance(c_in.get("message"), str):
            card["message"] = c_in["message"][:1000]
        bundle["card"] = card

    saved = _write_adv_data(uid, bundle)

    if saved.get("on"):
        _ensure_adv_scheduler(_resolve_client_for_uid(hub, uid))

    if d.get("compact"):
        return {"author_id": uid, "adv": saved}
    return handle_bot_dashboard(hub, {"author_id": uid})


def handle_adv_broadcast(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    client = _resolve_client_for_uid(hub, uid)
    if client is None:
        raise ValueError("Chưa có bot nào đang hoạt động để gửi ADV")
    from src.command.chat_bot.adv import adv_broadcast
    threading.Thread(target=adv_broadcast, args=(client,), name=f"adv-now-{uid[:8]}", daemon=True).start()
    return {"triggered": True, "author_id": uid}


def _resolve_bg_target(hub, d: dict) -> Tuple[str, str]:
    _, owner_id = get_effective_owner_id(d)
    req_scope = str(d.get("scope") or "").strip().lower()
    explicit_uid = str(d.get("author_id") or d.get("bot_id") or d.get("uid") or "").strip()
    if owner_id:
        if req_scope == "global" or bool(d.get("global")):
            raise PermissionError("forbidden_global_bg")
        _, uid = _resolve_bot_entry_and_uid(hub, d)
        return _safe_id(uid), "account"
    if req_scope == "global":
        return "", "global"
    if req_scope == "account":
        _, uid = _resolve_bot_entry_and_uid(hub, d)
        return _safe_id(uid), "account"
    if explicit_uid:
        _, uid = _resolve_bot_entry_and_uid(hub, d)
        return _safe_id(uid), "account"
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    return _safe_id(uid), "auto"


def handle_bg_get(hub, d: dict) -> Dict[str, Any]:
    uid, scope = _resolve_bg_target(hub, d)
    return _bg_info(uid=uid, scope=scope, include_preview=bool(d.get("include_preview", False)))


def handle_bg_set(hub, d: dict) -> Dict[str, Any]:
    _, owner_id = get_effective_owner_id(d)
    req_scope = str(d.get("scope") or "").strip().lower()
    explicit_uid = str(d.get("author_id") or d.get("bot_id") or d.get("uid") or "").strip()
    if owner_id and (req_scope == "global" or bool(d.get("global"))):
        raise PermissionError("forbidden_global_bg")
    use_account = bool(owner_id) or (req_scope == "account") or (req_scope != "global" and bool(explicit_uid))
    uid = ""
    if use_account:
        _, uid = _resolve_bot_entry_and_uid(hub, d)
        uid = _safe_id(uid)
    target_path = bot_bg_file_path(uid) if (use_account and uid) else GLOBAL_BG_PATH

    img_b64 = d.get("image_b64")
    img_url = str(d.get("image_url") or "").strip()
    raw_bytes = None

    if isinstance(img_b64, str) and img_b64.strip():
        s = img_b64.strip()
        if "," in s and s.startswith("data:image/"):
            s = s.split(",", 1)[1]
        if len(s) > int(_MAX_BG_BYTES * 1.4):
            raise ValueError("Ảnh quá lớn (tối đa 5 MB)")
        try:
            raw_bytes = base64.b64decode(s)
        except Exception:
            raise ValueError("Dữ liệu base64 ảnh không hợp lệ")
        if len(raw_bytes) > _MAX_BG_BYTES:
            raise ValueError("Ảnh quá lớn (tối đa 5 MB)")
    elif img_url.startswith(("http://", "https://")):
        r = requests.get(img_url, timeout=15, stream=True, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        buf = bytearray()
        for chunk in r.iter_content(chunk_size=65536):
            buf.extend(chunk)
            if len(buf) > _MAX_BG_BYTES:
                raise ValueError("Ảnh tải về vượt quá 5 MB")
        raw_bytes = bytes(buf)
    else:
        raise ValueError("Thiếu image_b64 hoặc image_url hợp lệ")

    if not raw_bytes:
        raise ValueError("Dữ liệu ảnh trống")

    try:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            rgb = im.convert("RGB")
            if max(rgb.size) > _MAX_BG_DIM:
                rgb.thumbnail((_MAX_BG_DIM, _MAX_BG_DIM), Image.Resampling.LANCZOS)
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            tmp_path = f"{target_path}.tmp.{threading.get_ident()}"
            rgb.save(tmp_path, format="JPEG", quality=92, optimize=True)
            os.replace(tmp_path, target_path)
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"Không xử lý được ảnh nền: {e}")

    clear_global_bg_cache()
    scope_out = "account" if (use_account and uid) else "global"
    return _bg_info(uid=uid, scope=scope_out, include_preview=bool(d.get("include_preview", False)))


def handle_bg_reset(hub, d: dict) -> Dict[str, Any]:
    _, owner_id = get_effective_owner_id(d)
    req_scope = str(d.get("scope") or "").strip().lower()
    explicit_uid = str(d.get("author_id") or d.get("bot_id") or d.get("uid") or "").strip()
    if owner_id and (req_scope == "global" or bool(d.get("global"))):
        raise PermissionError("forbidden_global_bg")
    use_account = bool(owner_id) or (req_scope == "account") or (req_scope != "global" and bool(explicit_uid))
    uid = ""
    if use_account:
        _, uid = _resolve_bot_entry_and_uid(hub, d)
        uid = _safe_id(uid)
    target_path = bot_bg_file_path(uid) if (use_account and uid) else GLOBAL_BG_PATH
    if os.path.isfile(target_path):
        try:
            os.remove(target_path)
        except Exception as e:
            raise ValueError(f"Không xoá được ảnh nền: {e}")
    clear_global_bg_cache()
    return _bg_info(uid=uid, scope="account" if (use_account and uid) else "global", include_preview=False)


def _extract_member_ids(ginfo: Any) -> List[str]:
    if not isinstance(ginfo, dict):
        ginfo = getattr(ginfo, "__dict__", {}) or {}
    raw = ginfo.get("memVerList") or ginfo.get("memberIds") or ginfo.get("mems") or []
    out = []
    for item in raw:
        if isinstance(item, dict):
            val = item.get("id") or item.get("uid") or item.get("userId")
        else:
            val = str(item).split("_", 1)[0]
        if val:
            out.append(str(val))
    return list(dict.fromkeys(out))


def _parse_group_info_item(gid: str, g: Any, members_map: dict) -> Tuple[Dict[str, Any], int]:
    if not isinstance(g, dict):
        g = getattr(g, "__dict__", {}) or {}
    mem_ids = _extract_member_ids(g)
    new_m = 0
    for cm in (g.get("currentMems") or []):
        if not isinstance(cm, dict):
            cm = getattr(cm, "__dict__", {}) or {}
        cuid = str(cm.get("id") or cm.get("uid") or "").strip()
        if not cuid:
            continue
        if cuid not in mem_ids:
            mem_ids.append(cuid)
        cname = str(cm.get("dName") or cm.get("zaloName") or cm.get("displayName") or "").strip()
        cavatar = str(cm.get("avatar") or "").strip()
        if cname or cavatar:
            existing = members_map.get(cuid) or {}
            if cuid not in members_map:
                new_m += 1
            members_map[cuid] = {
                "uid": cuid,
                "name": cname or existing.get("name") or "",
                "avatar": cavatar or existing.get("avatar") or "",
            }
    for muid in mem_ids:
        if muid not in members_map:
            members_map[muid] = {"uid": muid, "name": "", "avatar": ""}
            new_m += 1
    meta = {
        "id": str(gid),
        "name": str(g.get("name") or f"Nhóm {str(gid)[-6:]}"),
        "totalMember": int(g.get("totalMember") or g.get("memberCount") or len(mem_ids)),
        "avatar": str(g.get("avt") or g.get("avatar") or g.get("fullAvt") or ""),
        "creatorId": str(g.get("creatorId") or ""),
        "adminIds": [str(x) for x in g.get("adminIds", []) if x],
        "memberUids": mem_ids,
    }
    return meta, new_m


def _sync_groups_impl(hub, uid: str, client) -> Tuple[int, int]:
    all_res = client.fetchAllGroups()
    grid_map = getattr(all_res, "gridVerMap", None) or {}
    if not isinstance(grid_map, dict):
        grid_map = {}
    gids = [str(g) for g in grid_map.keys() if g]

    groups_out: List[Dict[str, Any]] = []
    members_map = _load_members_map(uid)
    new_members = 0
    seen_gids = set()

    chunk_size = 25
    for i in range(0, len(gids), chunk_size):
        chunk = gids[i:i + chunk_size]
        batch_ok = False
        try:
            info_obj = client.fetchGroupInfo({gid: 0 for gid in chunk})
            gmap = getattr(info_obj, "gridInfoMap", None) or {}
            if isinstance(gmap, dict) and gmap:
                for gid in chunk:
                    g = gmap.get(gid) or gmap.get(str(gid))
                    if g is not None:
                        meta, nm = _parse_group_info_item(gid, g, members_map)
                        groups_out.append(meta)
                        seen_gids.add(gid)
                        new_members += nm
                batch_ok = True
        except Exception:
            batch_ok = False

        if not batch_ok:
            for gid in chunk:
                try:
                    info_obj = client.fetchGroupInfo(gid)
                    gmap = getattr(info_obj, "gridInfoMap", None) or {}
                    g = gmap.get(gid) or {}
                    meta, nm = _parse_group_info_item(gid, g, members_map)
                    groups_out.append(meta)
                    seen_gids.add(gid)
                    new_members += nm
                except Exception:
                    continue

    # Ensure any gid missing from batch response is still represented cleanly
    for gid in gids:
        if gid not in seen_gids:
            try:
                info_obj = client.fetchGroupInfo(gid)
                gmap = getattr(info_obj, "gridInfoMap", None) or {}
                g = gmap.get(gid) or {}
                if g:
                    meta, nm = _parse_group_info_item(gid, g, members_map)
                    groups_out.append(meta)
                    new_members += nm
            except Exception:
                continue

    save_json(_groups_cache_path(uid), groups_out)
    _turso_sync_groups_cache(uid, groups_out)
    if new_members:
        save_json(_members_cache_path(uid), members_map)
        _turso_sync_members_cache(uid, members_map)
    return len(groups_out), new_members


def handle_group_sync(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    client = _resolve_client_for_uid(hub, uid, strict=bool(uid))
    if client is None:
        raise ValueError("Chưa có bot nào đang hoạt động để đồng bộ nhóm")
    if not uid:
        uid = str(getattr(client, "uid", "") or "")
    synced_count, new_members = _sync_groups_impl(hub, uid, client)
    with _GROUP_AUTO_SYNC_LOCK:
        _GROUP_AUTO_SYNC_TS[_safe_id(uid)] = time.time()
    return {
        "synced_count": synced_count,
        "synced_members": new_members,
        "dashboard": handle_bot_dashboard(hub, {"author_id": uid}),
    }


def handle_group_members_sync(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    client = _resolve_client_for_uid(hub, uid)
    if client is None:
        raise ValueError("Chưa có bot nào đang hoạt động")
    if not uid:
        uid = str(getattr(client, "uid", "") or "")
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    max_fetch = max(0, min(500, int(d.get("max_fetch", 120) or 120)))
    compact = bool(d.get("compact", True))

    info_obj = client.fetchGroupInfo(gid)
    gmap = getattr(info_obj, "gridInfoMap", None) or {}
    g = gmap.get(gid) or {}
    if not isinstance(g, dict):
        g = getattr(g, "__dict__", {}) or {}
    mem_ids = _extract_member_ids(g)
    members_map = _load_members_map(uid)

    # Harvest names/avatars already present in currentMems (0 extra HTTP calls!).
    harvested = 0
    for cm in (g.get("currentMems") or []):
        if not isinstance(cm, dict):
            cm = getattr(cm, "__dict__", {}) or {}
        cuid = str(cm.get("id") or cm.get("uid") or "").strip()
        if not cuid:
            continue
        if cuid not in mem_ids:
            mem_ids.append(cuid)
        cname = str(cm.get("dName") or cm.get("zaloName") or cm.get("displayName") or "").strip()
        cavatar = str(cm.get("avatar") or "").strip()
        if cname or cavatar:
            existing = members_map.get(cuid) or {}
            if not existing.get("name") and cname:
                harvested += 1
            members_map[cuid] = {
                "uid": cuid,
                "name": cname or existing.get("name") or "",
                "avatar": cavatar or existing.get("avatar") or "",
            }

    # Update groups_cache_{uid}.json entry for this group.
    cached_groups = load_json(_groups_cache_path(uid), [])
    if not isinstance(cached_groups, list):
        cached_groups = []
    updated_meta = {
        "id": gid,
        "name": str(g.get("name") or f"Nhóm {gid[-6:]}"),
        "totalMember": int(g.get("totalMember") or g.get("memberCount") or len(mem_ids)),
        "avatar": str(g.get("avt") or g.get("avatar") or g.get("fullAvt") or ""),
        "creatorId": str(g.get("creatorId") or ""),
        "adminIds": [str(x) for x in g.get("adminIds", []) if x],
        "memberUids": mem_ids,
    }
    idx = next((i for i, it in enumerate(cached_groups) if isinstance(it, dict) and str(it.get("id") or "") == gid), None)
    if idx is not None:
        cached_groups[idx] = updated_meta
    else:
        cached_groups.append(updated_meta)
    save_json(_groups_cache_path(uid), cached_groups)
    _turso_sync_groups_cache(uid, cached_groups)

    # Only fetch profiles missing a real cached name, capped at max_fetch per click.
    missing = [muid for muid in mem_ids if not (members_map.get(muid) or {}).get("name")]
    to_fetch = missing[:max_fetch]
    resolved = harvested
    for i in range(0, len(to_fetch), 30):
        batch = list(to_fetch[i:i + 30])
        try:
            res = client.fetchUserInfo(batch)
            for attr_name in ("changed_profiles", "unchanged_profiles"):
                profiles = getattr(res, attr_name, None) or {}
                if isinstance(profiles, dict):
                    for puid, prof in profiles.items():
                        if not isinstance(prof, dict):
                            prof = getattr(prof, "__dict__", {}) or {}
                        name = str(prof.get("zaloName") or prof.get("displayName") or "").strip()
                        avatar = str(prof.get("avatar") or "").strip()
                        if name or avatar:
                            members_map[str(puid)] = {"uid": str(puid), "name": name, "avatar": avatar}
                            resolved += 1
        except Exception:
            continue

    save_json(_members_cache_path(uid), members_map)
    _turso_sync_members_cache(uid, members_map)
    remaining_missing = max(0, len(missing) - len(to_fetch))
    result: Dict[str, Any] = {
        "group_id": gid,
        "total_members": updated_meta["totalMember"],
        "cached_members": len(mem_ids),
        "synced_members": resolved,
        "remaining_missing": remaining_missing,
    }
    if not compact or d.get("include_members"):
        result["members"] = handle_group_members_list(hub, {"author_id": uid, "groupId": gid, "limit": 200})
    if d.get("include_dashboard"):
        result["dashboard"] = handle_bot_dashboard(hub, {"author_id": uid})
    return result


def handle_stats_reset(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if uid:
        chatCounter.reset_data(uid)
    return handle_bot_dashboard(hub, {"author_id": uid})


def handle_bot_manual_login(hub, d: dict) -> Dict[str, Any]:
    from app.login.utils import parse_cookie_input
    from app.login import data as login_data

    _, owner_id = get_effective_owner_id(d)
    imei = str(d.get("imei") or "").strip()
    cookie_raw = d.get("cookie") or d.get("session_cookies") or ""
    if not imei or len(imei) < 10:
        raise ValueError("IMEI không hợp lệ")
    if isinstance(cookie_raw, dict):
        session_cookies = cookie_raw
    else:
        session_cookies = parse_cookie_input(str(cookie_raw))
    if not isinstance(session_cookies, dict) or not session_cookies.get("zpw_sek"):
        raise ValueError("Không đọc được cookie zpw_sek hợp lệ")

    prefix = str(d.get("prefix") or ",").strip()[:5] or ","
    aid_in = str(d["author_id"]).strip() if d.get("author_id") else None
    cfg = hub._load_login()
    items = cfg.setdefault("data", [])

    idx = next(
        (
            i for i, it in enumerate(items)
            if isinstance(it, dict)
            and ((aid_in and str(it.get("author_id") or "") == aid_in) or it.get("imei") == imei)
        ),
        None,
    )
    if idx is not None and owner_id:
        prev_owner = str(items[idx].get("owner_user_id") or "").strip()
        prev_active = bool(items[idx].get("status") is True)
        if prev_owner and prev_owner != owner_id and prev_active:
            raise PermissionError("forbidden_bot_owner: Tài khoản Zalo này đang thuộc về người dùng khác!")
        if not prev_owner and prev_active:
            raise PermissionError("forbidden_bot_owner: Tài khoản Zalo này đang hoạt động dưới quyền Admin trên Server!")
    has_active_main = any(
        isinstance(it, dict) and it.get("is_main_bot") and it.get("status") is True
        for i, it in enumerate(items)
        if i != idx
    )
    if "is_main_bot" in d:
        is_main = bool(d.get("is_main_bot"))
    elif idx is not None:
        is_main = bool(items[idx].get("is_main_bot")) or (not has_active_main)
    else:
        is_main = not has_active_main

    final_owner = owner_id or (str(items[idx].get("owner_user_id") or "").strip() if idx is not None else "")
    entry = {
        "username": d.get("username") or (items[idx].get("username") if idx is not None else None),
        "author_id": aid_in or (items[idx].get("author_id") if idx is not None else None),
        "owner_user_id": final_owner,
        "imei": imei,
        "prefix": prefix,
        "session_cookies": session_cookies,
        "is_main_bot": is_main,
        "status": True,
        "het_han": None,
        "private_prefix": prefix,
        "group_prefix": prefix,
    }
    if idx is not None:
        items[idx] = entry
    else:
        items.append(entry)
    hub._save_login(cfg)

    started = False
    msg = "Đã lưu session"
    if d.get("start", True):
        started, msg = login_data.start_bot_item(entry)
    bots_out = hub._list_bots_data(owner_id=owner_id) if owner_id else hub._list_bots_data()
    return {"saved": True, "started": started, "msg": msg, "bots": bots_out}


def handle_zalo_react(hub, d: dict) -> Dict[str, Any]:
    import types as _types
    from api.util.Enum import ThreadType
    req_bot = str(d.get("bot_id") or d.get("author_id") or "").strip()
    client = _resolve_client_for_uid(hub, req_bot) if req_bot else hub._resolve_client(None)
    if client is None:
        raise ValueError("Tài khoản bot này chưa hoạt động")
    tid = str(d.get("threadId") or "").strip()
    msg_id = str(d.get("msgId") or "").strip()
    cli_id = str(d.get("cliMsgId") or "").strip()
    if not tid or not msg_id or not cli_id:
        raise ValueError("Thiếu threadId, msgId hoặc cliMsgId")
    icon = str(d.get("icon") or "/-heart").strip() or "/-heart"
    r_type = int(d.get("rType", 100000000) or 100000000)
    count = max(1, min(10, int(d.get("count", 1) or 1)))
    msg_type = str(d.get("msgType") or "webchat")
    tt = ThreadType.USER if str(d.get("threadType") or "GROUP").upper() == "USER" else ThreadType.GROUP
    msg_obj = _types.SimpleNamespace(msgId=msg_id, cliMsgId=cli_id, msgType=msg_type)
    if count > 1 and hasattr(client, "sendMultiReaction"):
        res = client.sendMultiReaction(msg_obj, icon, tid, tt, r_type, numreact=count)
    else:
        res = client.sendReaction(msg_obj, icon, tid, tt, r_type)
    return {"reacted": True, "icon": icon, "count": count, "result": str(res)[:200]}


def handle_zalo_sticker(hub, d: dict) -> Dict[str, Any]:
    from api.util.Enum import ThreadType
    req_bot = str(d.get("bot_id") or d.get("author_id") or "").strip()
    client = _resolve_client_for_uid(hub, req_bot) if req_bot else hub._resolve_client(None)
    if client is None:
        raise ValueError("Tài khoản bot này chưa hoạt động")
    tid = str(d.get("threadId") or "").strip()
    sticker_id = d.get("stickerId")
    cate_id = d.get("cateId")
    if not tid or sticker_id is None or cate_id is None:
        raise ValueError("Thiếu threadId, stickerId hoặc cateId")
    st_type = int(d.get("stickerType", 1) or 1)
    tt = ThreadType.USER if str(d.get("threadType") or "GROUP").upper() == "USER" else ThreadType.GROUP
    res = client.sendSticker(st_type, int(sticker_id), int(cate_id), tid, tt)
    return {"sent": True, "stickerId": int(sticker_id), "cateId": int(cate_id), "result": str(res)[:200]}


def handle_icon_settings_get(hub, d: dict) -> Dict[str, Any]:
    from src.services.utils import rep_react
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    settings = read_settings(uid) if uid else {}
    gs = _build_global_settings_dict(settings if isinstance(settings, dict) else {})
    rr = dict(rep_react.get_config(uid=uid) or {})
    return {
        "author_id": uid,
        "cmdAutoReact": gs["cmdAutoReact"],
        "cmdReactIcon": gs["cmdReactIcon"],
        "repReact": rr,
    }


def handle_icon_settings_update(hub, d: dict) -> Dict[str, Any]:
    from src.services.utils import rep_react
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if uid and ("cmdAutoReact" in d or "cmdReactIcon" in d):
        def _mut(settings: dict) -> dict:
            if isinstance(d.get("cmdAutoReact"), bool):
                settings["cmdAutoReact"] = d["cmdAutoReact"]
            if isinstance(d.get("cmdReactIcon"), str) and d["cmdReactIcon"].strip():
                settings["cmdReactIcon"] = d["cmdReactIcon"].strip()[:32]
            return settings
        update_settings(uid, _mut)

    rr_in = d.get("repReact") if isinstance(d.get("repReact"), dict) else d
    if isinstance(rr_in.get("enabled"), bool):
        rep_react.set_enabled(rr_in["enabled"], uid=uid)
    if rr_in.get("chance") is not None:
        try:
            rep_react.set_chance(int(rr_in["chance"]), uid=uid)
        except Exception:
            pass
    if isinstance(rr_in.get("add_icon"), str) and rr_in["add_icon"].strip():
        rep_react.add_icon(rr_in["add_icon"].strip()[:32], uid=uid)
    if isinstance(rr_in.get("del_icon"), str) and rr_in["del_icon"].strip():
        rep_react.del_icon(rr_in["del_icon"].strip()[:32], uid=uid)
    if isinstance(rr_in.get("custom_icons"), list):
        cfg = rep_react.get_config(uid=uid)
        cfg["custom_icons"] = list(dict.fromkeys(str(x).strip()[:32] for x in rr_in["custom_icons"] if str(x).strip()))[:50]
        rep_react._save_config(cfg, uid=uid)

    return handle_icon_settings_get(hub, {"author_id": uid})


# --- Extended Management, Feature-Toggle & System APIs ---

def _extract_style_dict(settings: dict) -> Dict[str, Any]:
    ts = settings.get("titleStyle") if isinstance(settings.get("titleStyle"), dict) else {}
    return {
        "titleFontSize": max(8, min(24, int(settings.get("titleFontSize", 12) or 12))),
        "bodyFontSize": max(8, min(24, int(settings.get("bodyFontSize", 12) or 12))),
        "bold_all": bool(ts.get("bold_all", False)),
        "gc_all": bool(ts.get("gc_all", False)),
        "gcv_all": bool(ts.get("gcv_all", False)),
        "italic_all": bool(ts.get("italic_all", False)),
        "mix_all": bool(ts.get("mix_all", False)),
    }


def _extract_thresholds_dict(settings: dict) -> Dict[str, Any]:
    anti_cfg = settings.get("antiSettings") if isinstance(settings.get("antiSettings"), dict) else {}
    default_th = max(1, min(50, int(anti_cfg.get("kickThreshold", 7) or 7)))
    raw_per = anti_cfg.get("moduleThresholds") if isinstance(anti_cfg.get("moduleThresholds"), dict) else {}
    per_mod = {m: max(1, min(50, int(raw_per.get(m, default_th) or default_th))) for m in ANTI_THRESHOLD_MODULES}
    return {"kickThreshold": default_th, "moduleThresholds": per_mod}


def handle_features_get(hub, d: dict) -> Dict[str, Any]:
    from src.services.utils import rep_react
    from .turso_store import turso_store
    entry, uid = _resolve_bot_entry_and_uid(hub, d)
    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    raw_cmds = settings.get("command", [])
    if isinstance(raw_cmds, list):
        total_cmds = len(raw_cmds)
        disabled_cmds = sum(1 for c in raw_cmds if isinstance(c, dict) and not c.get("status", True))
    elif isinstance(raw_cmds, dict):
        total_cmds = len(raw_cmds)
        disabled_cmds = sum(1 for c in raw_cmds.values() if isinstance(c, dict) and not c.get("status", True))
    else:
        total_cmds = 0
        disabled_cmds = 0
    bot_on_map = settings.get("botOn") if isinstance(settings.get("botOn"), dict) else {}
    dl_auto = [str(x) for x in settings.get("dlAuto", []) if x] if isinstance(settings.get("dlAuto"), list) else []
    maint = [str(x) for x in settings.get("maintenance", []) if x] if isinstance(settings.get("maintenance"), list) else []
    client = _resolve_client_for_uid(hub, uid)
    prefix = (entry.get("prefix") if entry else None) or (getattr(client, "prefix", None) if client else None) or ","
    aa_raw = settings.get("antiAdd")
    aa_dict = aa_raw if isinstance(aa_raw, dict) else {"enabled": False, "until": None}
    return {
        "author_id": uid,
        "prefix": prefix,
        "globalSettings": _build_global_settings_dict(settings),
        "antiAdd": {"enabled": bool(aa_dict.get("enabled", False)), "until": aa_dict.get("until")},
        "repReact": dict(rep_react.get_config(uid=uid) or {}),
        "dlAuto": dl_auto,
        "maintenance": maint,
        "antiThresholds": _extract_thresholds_dict(settings),
        "style": _extract_style_dict(settings),
        "activeGroupsCount": sum(1 for v in bot_on_map.values() if v),
        "totalCommands": total_cmds,
        "disabledCommandsCount": disabled_cmds,
        "turso": turso_store.status(),
        "keepalive": dict(getattr(hub, "_ka_state", {}) or {}),
    }


def handle_features_toggle(hub, d: dict) -> Dict[str, Any]:
    feature = str(d.get("feature") or "").strip()
    if not feature:
        raise ValueError("Thiếu tên feature")
    enabled = d.get("enabled")
    value = d.get("value")
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID (hãy đăng nhập QR hoặc truyền author_id)")

    if feature in _GLOBAL_BOOL_FEATURES:
        if not isinstance(enabled, bool):
            raise ValueError(f"feature {feature} yêu cầu enabled (bool)")
        handle_global_settings_update(hub, {"author_id": uid, feature: enabled, "compact": True})
        return {"feature": feature, "enabled": enabled, "scope": "global"}

    if feature == "cmdAutoReact":
        if not isinstance(enabled, bool):
            raise ValueError("feature cmdAutoReact yêu cầu enabled (bool)")
        res = handle_icon_settings_update(hub, {"author_id": uid, "cmdAutoReact": enabled})
        return {"feature": feature, "enabled": bool(res.get("cmdAutoReact")), "scope": "global"}

    if feature == "repReact":
        if not isinstance(enabled, bool):
            raise ValueError("feature repReact yêu cầu enabled (bool)")
        res = handle_icon_settings_update(hub, {"author_id": uid, "enabled": enabled})
        return {"feature": feature, "enabled": bool((res.get("repReact") or {}).get("enabled")), "scope": "global"}

    if feature == "cmdReactIcon":
        icon_val = str(value if value is not None else (d.get("cmdReactIcon") or "")).strip()[:32]
        if not icon_val:
            raise ValueError("Thiếu value cho cmdReactIcon")
        res = handle_icon_settings_update(hub, {"author_id": uid, "cmdReactIcon": icon_val})
        return {"feature": feature, "value": res.get("cmdReactIcon"), "scope": "global"}

    if feature == "prefix":
        pfx = str(value if value is not None else (d.get("prefix") or "")).strip()[:5]
        if not pfx:
            raise ValueError("Thiếu value cho prefix")
        res = handle_global_settings_update(hub, {"author_id": uid, "prefix": pfx, "compact": True})
        return {"feature": feature, "value": res.get("prefix"), "scope": "global"}

    if feature == "antiAdd":
        if not isinstance(enabled, bool):
            raise ValueError("feature antiAdd yêu cầu enabled (bool)")
        until_ts = None
        if enabled and d.get("duration_sec"):
            try:
                dur = max(60, int(d["duration_sec"]))
                until_ts = time.time() + dur
            except Exception:
                until_ts = None
        def _mut_aa(settings: dict) -> dict:
            settings["antiAdd"] = {"enabled": bool(enabled), "until": until_ts}
            return settings
        update_settings(uid, _mut_aa)
        return {"feature": "antiAdd", "enabled": bool(enabled), "until": until_ts, "scope": "account"}

    if not isinstance(enabled, bool):
        raise ValueError(f"feature {feature} yêu cầu enabled (bool)")

    gid = str(d.get("groupId") or "").strip()
    scope_all = bool(d.get("scopeAll", False))

    if feature == "botOn":
        return handle_group_bot_toggle(hub, {"author_id": uid, "groupId": gid, "scopeAll": scope_all, "enabled": enabled})
    if feature == "dlAuto":
        return handle_group_dlauto_toggle(hub, {"author_id": uid, "groupId": gid, "scopeAll": scope_all, "enabled": enabled})
    if feature == "isSlientAll":
        if not gid:
            raise ValueError("Thiếu groupId cho isSlientAll")
        return handle_group_mute_set(hub, {"author_id": uid, "groupId": gid, "action": "mute_all" if enabled else "unmute_all"})
    if feature in ANTI_LIST_KEYS or feature in ("antiBadWord", "testMode"):
        return handle_group_settings_update(hub, {
            "author_id": uid,
            "groupId": gid,
            "scopeAll": scope_all,
            "anti": {feature: enabled},
            "compact": True,
        })
    if feature in EVENT_KEYS:
        return handle_group_settings_update(hub, {
            "author_id": uid,
            "groupId": gid,
            "scopeAll": scope_all,
            "events": {feature: enabled},
            "compact": True,
        })

    raise ValueError(f"Feature không được hỗ trợ: {feature}")


def handle_bot_style_get(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    settings = read_settings(uid) if uid else {}
    return {"author_id": uid, "style": _extract_style_dict(settings if isinstance(settings, dict) else {})}


def handle_bot_style_update(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")

    def _mut(settings: dict) -> dict:
        if d.get("titleFontSize") is not None:
            settings["titleFontSize"] = max(8, min(24, int(d["titleFontSize"])))
        if d.get("bodyFontSize") is not None:
            settings["bodyFontSize"] = max(8, min(24, int(d["bodyFontSize"])))
        ts = settings.get("titleStyle") if isinstance(settings.get("titleStyle"), dict) else {}
        for fk in ("bold_all", "gc_all", "gcv_all", "italic_all", "mix_all"):
            if isinstance(d.get(fk), bool):
                ts[fk] = d[fk]
        settings["titleStyle"] = ts
        return settings

    new_settings = update_settings(uid, _mut)
    return {"author_id": uid, "style": _extract_style_dict(new_settings)}


def handle_bot_commands_bulk(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    status = bool(d.get("status", True))
    apply_all = bool(d.get("all", False))
    raw_names = d.get("names") or []
    target_set = {str(x).strip() for x in raw_names if str(x).strip()}
    if not apply_all and not target_set:
        raise ValueError("Thiếu names hoặc all=true")
    changed = {"count": 0}

    def _mut(settings: dict) -> dict:
        cmds = settings.get("command")
        if isinstance(cmds, list):
            for cm in cmds:
                if isinstance(cm, dict) and (apply_all or str(cm.get("name") or "") in target_set):
                    cm["status"] = status
                    changed["count"] += 1
        elif isinstance(cmds, dict):
            for name, cm in cmds.items():
                if isinstance(cm, dict) and (apply_all or str(name) in target_set):
                    cm["status"] = status
                    changed["count"] += 1
        return settings

    update_settings(uid, _mut)
    return {"updated": changed["count"], "status": status, "all": apply_all}


def handle_bot_command_maintenance(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    enabled = bool(d.get("enabled", True))
    names = []
    if d.get("name"):
        names.append(str(d["name"]).strip())
    if isinstance(d.get("names"), list):
        names.extend(str(x).strip() for x in d["names"] if str(x).strip())
    names = list(dict.fromkeys(x for x in names if x))
    if not names:
        raise ValueError("Thiếu name hoặc names")

    def _mut(settings: dict) -> dict:
        cur = [str(x) for x in settings.get("maintenance", []) if x] if isinstance(settings.get("maintenance"), list) else []
        s = set(cur)
        for n in names:
            if enabled:
                s.add(n)
            else:
                s.discard(n)
        settings["maintenance"] = sorted(s)
        return settings

    new_settings = update_settings(uid, _mut)
    return {"maintenance": list(new_settings.get("maintenance", [])), "updated": names, "enabled": enabled}


def handle_bot_command_permission(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    cmd_name = str(d.get("name") or "").strip()
    if not cmd_name:
        raise ValueError("Thiếu name")
    perm = max(0, min(6, int(d.get("permission", 0))))
    found = {"ok": False}

    def _mut(settings: dict) -> dict:
        cmds = settings.get("command")
        if isinstance(cmds, list):
            for cm in cmds:
                if isinstance(cm, dict) and cm.get("name") == cmd_name:
                    cm["permission"] = perm
                    found["ok"] = True
                    break
        elif isinstance(cmds, dict) and cmd_name in cmds:
            cmds[cmd_name]["permission"] = perm
            found["ok"] = True
        return settings

    update_settings(uid, _mut)
    if not found["ok"]:
        raise ValueError("Command not found")
    return {"name": cmd_name, "permission": perm}


def _resolve_target_group_ids(hub, uid: str, d: dict) -> List[str]:
    if d.get("scopeAll") is True:
        dash = handle_bot_dashboard(hub, {"author_id": uid, "lite": True})
        tids = [str(g["id"]) for g in dash.get("groups", []) if g.get("id")]
        if not tids:
            raise ValueError("Chưa có nhóm nào để áp dụng")
        return tids
    if isinstance(d.get("groupIds"), list) and d["groupIds"]:
        tids = list(dict.fromkeys(str(x).strip() for x in d["groupIds"] if str(x).strip()))
        if tids:
            return tids
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    return [gid]


def handle_group_bot_toggle(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    enabled = bool(d.get("enabled", True))
    target_ids = _resolve_target_group_ids(hub, uid, d)

    def _mut(settings: dict) -> dict:
        bm = settings.get("botOn") if isinstance(settings.get("botOn"), dict) else {}
        for gid in target_ids:
            bm[gid] = enabled
        settings["botOn"] = bm
        return settings

    new_settings = update_settings(uid, _mut)
    return {
        "groupIds": target_ids,
        "enabled": enabled,
        "activeGroupsCount": sum(1 for v in (new_settings.get("botOn") or {}).values() if v),
    }


def handle_group_dlauto_toggle(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    enabled = bool(d.get("enabled", True))
    target_ids = _resolve_target_group_ids(hub, uid, d)

    def _mut(settings: dict) -> dict:
        arr = [str(x) for x in settings.get("dlAuto", []) if x] if isinstance(settings.get("dlAuto"), list) else []
        s = set(arr)
        for gid in target_ids:
            if enabled:
                s.add(gid)
            else:
                s.discard(gid)
        settings["dlAuto"] = sorted(s)
        return settings

    new_settings = update_settings(uid, _mut)
    return {"groupIds": target_ids, "enabled": enabled, "dlAuto": list(new_settings.get("dlAuto", []))}


def handle_group_mute_list(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    gid = str(d.get("groupId") or "").strip()
    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    all_map = settings.get("isSlientAll") if isinstance(settings.get("isSlientAll"), dict) else {}
    silent_gp = ((settings.get("silent") or {}).get("group") or {}) if isinstance(settings.get("silent"), dict) else {}
    if gid:
        return {
            "groupId": gid,
            "isSlientAll": bool(all_map.get(gid, False)),
            "muted": dict(silent_gp.get(gid) or {}) if isinstance(silent_gp.get(gid), dict) else {},
        }
    return {
        "isSlientAll": {str(k): bool(v) for k, v in all_map.items() if v},
        "groups": {str(k): dict(v) for k, v in silent_gp.items() if isinstance(v, dict) and v},
    }


def handle_group_mute_set(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    action = str(d.get("action") or "").strip().lower()
    target = str(d.get("uid") or d.get("targetUid") or "").strip()
    duration = max(0, int(d.get("duration_sec", 0) or 0))

    def _mut(settings: dict) -> dict:
        if action in ("mute_all", "unmute_all"):
            am = settings.get("isSlientAll") if isinstance(settings.get("isSlientAll"), dict) else {}
            am[gid] = (action == "mute_all")
            settings["isSlientAll"] = am
        elif action in ("mute", "unmute"):
            if not target:
                raise ValueError("Thiếu uid thành viên")
            silent_root = settings.setdefault("silent", {})
            gp_root = silent_root.setdefault("group", {})
            gmap = gp_root.get(gid) if isinstance(gp_root.get(gid), dict) else {}
            if action == "mute":
                until_ts = (time.time() + duration) if duration > 0 else 0
                gmap[target] = {"until": until_ts, "at": time.time()}
            else:
                gmap.pop(target, None)
            gp_root[gid] = gmap
        else:
            raise ValueError(f"action không hợp lệ: {action}")
        return settings

    update_settings(uid, _mut)
    return handle_group_mute_list(hub, {"author_id": uid, "groupId": gid})


def handle_group_acl_list(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    settings = read_settings(uid) if uid else {}
    acl = settings.get("acl") if isinstance(settings, dict) and isinstance(settings.get("acl"), dict) else {}
    members_map = _load_members_map(uid)
    entries = [
        {"uid": str(u), "name": (members_map.get(str(u)) or {}).get("name") or "", "flags": list(fl)}
        for u, fl in acl.items()
        if isinstance(fl, list) and fl
    ]
    return {"author_id": uid, "count": len(entries), "entries": entries}


def handle_group_acl_set(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    target = str(d.get("uid") or d.get("targetUid") or "").strip()
    if not target:
        raise ValueError("Thiếu uid")
    action = str(d.get("action") or "").strip().lower()
    flag = str(d.get("flag") or "bypass").strip().lower()
    if flag != "bypass":
        raise ValueError("Flag không hợp lệ (chỉ hỗ trợ bypass)")

    def _mut(settings: dict) -> dict:
        acl = settings.get("acl") if isinstance(settings.get("acl"), dict) else {}
        cur = [str(x) for x in acl.get(target, []) if x] if isinstance(acl.get(target), list) else []
        if action == "grant":
            if flag not in cur:
                cur.append(flag)
            acl[target] = cur
        elif action == "revoke":
            cur = [x for x in cur if x != flag]
            if cur:
                acl[target] = cur
            else:
                acl.pop(target, None)
        else:
            raise ValueError(f"action không hợp lệ: {action}")
        settings["acl"] = acl
        return settings

    update_settings(uid, _mut)
    return handle_group_acl_list(hub, {"author_id": uid})


def handle_anti_threshold_get(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    settings = read_settings(uid) if uid else {}
    return {"author_id": uid, **_extract_thresholds_dict(settings if isinstance(settings, dict) else {})}


def handle_anti_threshold_set(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    th = max(1, min(50, int(d.get("threshold", 7))))
    module = str(d.get("module") or "").strip().lower()
    if module.startswith("anti"):
        module = module[4:]
    apply_all = bool(d.get("applyAll", False))
    if module and module not in ANTI_THRESHOLD_MODULES:
        raise ValueError(f"Module không hợp lệ: {module}")

    def _mut(settings: dict) -> dict:
        cfg = settings.get("antiSettings") if isinstance(settings.get("antiSettings"), dict) else {}
        per = cfg.get("moduleThresholds") if isinstance(cfg.get("moduleThresholds"), dict) else {}
        if apply_all:
            cfg["kickThreshold"] = th
            for m in ANTI_THRESHOLD_MODULES:
                per[m] = th
        elif module:
            per[module] = th
        else:
            cfg["kickThreshold"] = th
        cfg["moduleThresholds"] = per
        settings["antiSettings"] = cfg
        return settings

    new_settings = update_settings(uid, _mut)
    return {"author_id": uid, **_extract_thresholds_dict(new_settings)}


def handle_group_violations_list(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    gid = str(d.get("groupId") or "").strip()
    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    av = settings.get("antiViolations") if isinstance(settings.get("antiViolations"), dict) else {}
    dv = settings.get("dailyViolations") if isinstance(settings.get("dailyViolations"), dict) else {}
    if gid:
        return {
            "groupId": gid,
            "antiViolations": dict(av.get(gid) or {}) if isinstance(av.get(gid), dict) else {},
            "dailyViolations": dict(dv.get(gid) or {}) if isinstance(dv.get(gid), dict) else {},
        }
    summary = {}
    for g_k in set(av.keys()) | set(dv.keys()):
        dv_g = dv.get(g_k) if isinstance(dv.get(g_k), dict) else {}
        summary[str(g_k)] = {
            "dailyUsers": len(dv_g),
            "modules": list((av.get(g_k) or {}).keys()) if isinstance(av.get(g_k), dict) else [],
        }
    return {"author_id": uid, "groupsCount": len(summary), "summary": summary}


def handle_group_violations_clear(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    clear_all = bool(d.get("all", False))
    gid = str(d.get("groupId") or "").strip()
    target = str(d.get("uid") or d.get("targetUid") or "").strip()
    mod = str(d.get("module") or "").strip().lower()
    if mod.startswith("anti"):
        mod = mod[4:]

    def _mut(settings: dict) -> dict:
        if clear_all:
            settings["antiViolations"] = {}
            settings["dailyViolations"] = {}
            return settings
        if not gid:
            raise ValueError("Thiếu groupId hoặc all=true")
        av = settings.get("antiViolations") if isinstance(settings.get("antiViolations"), dict) else {}
        dv = settings.get("dailyViolations") if isinstance(settings.get("dailyViolations"), dict) else {}
        if target:
            if isinstance(av.get(gid), dict):
                if mod and isinstance(av[gid].get(mod), dict):
                    av[gid][mod].pop(target, None)
                else:
                    for m_d in av[gid].values():
                        if isinstance(m_d, dict):
                            m_d.pop(target, None)
            if isinstance(dv.get(gid), dict):
                dv[gid].pop(target, None)
        elif mod:
            if isinstance(av.get(gid), dict):
                av[gid].pop(mod, None)
        else:
            av.pop(gid, None)
            dv.pop(gid, None)
        settings["antiViolations"] = av
        settings["dailyViolations"] = dv
        return settings

    update_settings(uid, _mut)
    return {"cleared": True, "all": clear_all, "groupId": gid, "uid": target, "module": mod}


def handle_group_chat_top(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    gid = str(d.get("groupId") or "").strip()
    n = max(1, min(100, int(d.get("n", 15) or 15)))
    if not uid:
        return {"rows": [], "scope": "group" if gid else "global"}
    members_map = _load_members_map(uid)
    if gid:
        rows = chatCounter.get_top_group(uid, gid, n)
        for r in rows:
            u = str(r.get("userId") or "")
            r["name"] = (members_map.get(u) or {}).get("name") or f"User {u[-6:]}"
        return {"scope": "group", "groupId": gid, "rows": rows}
    rows = chatCounter.get_top_global(uid, n)
    cached_groups = load_json(_groups_cache_path(uid), [])
    gnames = {str(g.get("id")): str(g.get("name") or "") for g in cached_groups if isinstance(g, dict) and g.get("id")}
    for r in rows:
        g = str(r.get("groupId") or "")
        r["name"] = gnames.get(g) or f"Nhóm {g[-6:]}"
    return {"scope": "global", "rows": rows}


def handle_system_health(hub, d: dict) -> Dict[str, Any]:
    import sys
    from app.login import data as login_data
    now = time.time()
    status = hub.build_status()
    clients = login_data.get_all_clients()
    bot_details = []
    for key, c in clients.items():
        last_rx = float(getattr(c, "_last_rx_ts", 0.0) or 0.0)
        bot_details.append({
            "key": str(key),
            "uid": str(getattr(c, "uid", "") or ""),
            "name": str(getattr(c, "bot", "") or ""),
            "listening": bool(getattr(c, "listening", False)),
            "prefix": str(getattr(c, "prefix", ",") or ","),
            "commands_count": len(getattr(c, "commands", {}) or {}),
            "last_rx_ago_s": int(now - last_rx) if last_rx > 0 else None,
        })
    return {
        **status,
        "python_ver": sys.version.split()[0],
        "bot_details": bot_details,
    }


def handle_system_cache_clear(hub, d: dict) -> Dict[str, Any]:
    import gc
    from src.services.utils.jsonio import invalidate_settings_cache
    clear_global_bg_cache()
    invalidate_settings_cache()
    max_age = max(0, int(d.get("max_age_sec", 1800) or 1800))
    now = time.time()
    removed = 0
    cache_root = os.path.join("data", "assets", "cache")
    protected = {"event_bg", "web_bg", "check_bg", "giaykhen_bg", "font", "fonts", "pstk_lists", "bin"}
    exts = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp3", ".mp4", ".m4a", ".wav", ".ogg", ".aac", ".tmp"}
    if os.path.isdir(cache_root):
        for cur_root, dirnames, filenames in os.walk(cache_root):
            dirnames[:] = [dn for dn in dirnames if dn.lower() not in protected]
            for fn in filenames:
                low = fn.lower()
                if low == "global_bg.jpg":
                    continue
                if os.path.splitext(low)[1] not in exts:
                    continue
                fp = os.path.join(cur_root, fn)
                try:
                    if (now - os.path.getmtime(fp)) >= max_age:
                        os.remove(fp)
                        removed += 1
                except Exception:
                    pass
    gc.collect()
    st = hub.build_status()
    return {"cleared": True, "removed_files": removed, "ram_mb": st.get("ram_mb")}


def handle_system_turso_sync(hub, d: dict) -> Dict[str, Any]:
    from .turso_store import turso_store
    action = str(d.get("action") or "flush").strip().lower()
    pushed = []
    if action == "push" and turso_store.is_enabled():
        cfg = hub._load_login()
        uids = []
        if isinstance(cfg, dict) and cfg.get("data"):
            turso_store.set_sync("login_json", cfg)
            pushed.append("login_json")
            for b in cfg["data"]:
                if isinstance(b, dict) and b.get("author_id"):
                    uids.append(str(b["author_id"]))
        _, active_uid = _resolve_bot_entry_and_uid(hub, d)
        if active_uid and active_uid not in uids:
            uids.append(active_uid)
        for u in uids:
            safe = _safe_id(u)
            if not safe:
                continue
            settings = read_settings(u)
            if isinstance(settings, dict) and settings:
                turso_store.set_sync(f"bot_settings:{safe}", settings)
                pushed.append(f"bot_settings:{safe}")
            if os.path.isfile(_adv_bundle_path(safe)):
                turso_store.set_sync(f"adv:{safe}", _read_adv_data(safe))
                pushed.append(f"adv:{safe}")
            gc_p = _groups_cache_path(safe)
            if os.path.isfile(gc_p):
                raw_gc = load_json(gc_p, [])
                if isinstance(raw_gc, list) and raw_gc:
                    _turso_sync_groups_cache(safe, raw_gc)
                    pushed.append(f"groups_cache:{safe}")
    turso_store.flush()
    return {"action": action, "pushed": pushed, "turso": turso_store.status()}


# --- Multi-Box Batch, Dedicated Anti/Event, Copy & Per-Account Profile APIs ---

def handle_group_anti_set(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    anti_patch: Dict[str, Any] = {}
    if isinstance(d.get("anti"), dict):
        anti_patch.update(d["anti"])
    shield = str(d.get("shield") or d.get("key") or "").strip()
    if shield:
        if shield == "badWords" and "words" in d:
            anti_patch["badWords"] = d["words"]
        elif isinstance(d.get("enabled"), bool):
            anti_patch[shield] = d["enabled"]
    if not anti_patch:
        raise ValueError("Thiếu shield/enabled hoặc anti dict")
    target_ids = _resolve_target_group_ids(hub, uid, d)
    return handle_group_batch_update(hub, {
        "author_id": uid,
        "groupIds": target_ids,
        "anti": anti_patch,
        "compact": bool(d.get("compact", True)),
    })


def handle_group_events_set(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    ev_patch: Dict[str, bool] = {}
    if isinstance(d.get("events"), dict):
        for ek, ev in d["events"].items():
            if ek in EVENT_KEYS and isinstance(ev, bool):
                ev_patch[ek] = ev
    event_key = str(d.get("event") or d.get("key") or "").strip()
    if event_key and event_key in EVENT_KEYS and isinstance(d.get("enabled"), bool):
        ev_patch[event_key] = d["enabled"]
    if not ev_patch:
        raise ValueError("Thiếu event/enabled hoặc events dict")
    target_ids = _resolve_target_group_ids(hub, uid, d)
    return handle_group_batch_update(hub, {
        "author_id": uid,
        "groupIds": target_ids,
        "events": ev_patch,
        "compact": bool(d.get("compact", True)),
    })


def handle_group_batch_update(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    target_ids = _resolve_target_group_ids(hub, uid, d)
    bot_on = d.get("botOn")
    dl_auto = d.get("dlAuto")
    mute_all = d.get("isSlientAll")
    anti = d.get("anti") if isinstance(d.get("anti"), dict) else None
    events = d.get("events") if isinstance(d.get("events"), dict) else None

    def _mut(settings: dict) -> dict:
        settings["botOn"] = settings["botOn"] if isinstance(settings.get("botOn"), dict) else {}
        settings["eventConfig"] = settings["eventConfig"] if isinstance(settings.get("eventConfig"), dict) else {}
        settings["testMode"] = settings["testMode"] if isinstance(settings.get("testMode"), dict) else {}
        settings["antiBadWord"] = settings["antiBadWord"] if isinstance(settings.get("antiBadWord"), dict) else {}
        settings["isSlientAll"] = settings["isSlientAll"] if isinstance(settings.get("isSlientAll"), dict) else {}
        dl_set = {str(x) for x in settings.get("dlAuto", []) if x} if isinstance(settings.get("dlAuto"), list) else set()

        for gid in target_ids:
            if isinstance(bot_on, bool):
                settings["botOn"][gid] = bot_on
            if isinstance(dl_auto, bool):
                if dl_auto:
                    dl_set.add(gid)
                else:
                    dl_set.discard(gid)
            if isinstance(mute_all, bool):
                settings["isSlientAll"][gid] = mute_all
            if events is not None:
                ec = settings["eventConfig"].get(gid) if isinstance(settings["eventConfig"].get(gid), dict) else {}
                for ek in EVENT_KEYS:
                    if isinstance(events.get(ek), bool):
                        ec[ek] = events[ek]
                settings["eventConfig"][gid] = ec
            if anti is not None:
                for ak in ANTI_LIST_KEYS:
                    if isinstance(anti.get(ak), bool):
                        settings[ak] = _set_list_item(settings.get(ak), gid, anti[ak])
                if isinstance(anti.get("testMode"), bool):
                    settings["testMode"][gid] = anti["testMode"]
                if isinstance(anti.get("antiBadWord"), bool) or "badWords" in anti:
                    bw = settings["antiBadWord"].get(gid) if isinstance(settings["antiBadWord"].get(gid), dict) else {"enabled": False, "words": []}
                    if isinstance(anti.get("antiBadWord"), bool):
                        bw["enabled"] = anti["antiBadWord"]
                    if "badWords" in anti:
                        bw["words"] = _parse_badwords(anti.get("badWords"))
                    settings["antiBadWord"][gid] = bw

        if isinstance(dl_auto, bool):
            settings["dlAuto"] = sorted(dl_set)
        return settings

    new_settings = update_settings(uid, _mut)
    gid0 = target_ids[0]
    b_on, ev_out, anti_out = _extract_group_anti_events(new_settings, gid0)
    return {
        "author_id": uid,
        "updated_count": len(target_ids),
        "groupIds": target_ids,
        "groupId": gid0,
        "botOn": b_on,
        "dlAuto": gid0 in (new_settings.get("dlAuto") or []),
        "isSlientAll": bool((new_settings.get("isSlientAll") or {}).get(gid0, False)),
        "events": ev_out,
        "anti": anti_out,
    }


def handle_group_settings_copy(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    src_gid = str(d.get("fromGroupId") or "").strip()
    if not src_gid:
        raise ValueError("Thiếu fromGroupId")
    if d.get("scopeAll") is True:
        dash = handle_bot_dashboard(hub, {"author_id": uid, "lite": True})
        targets = [str(g["id"]) for g in dash.get("groups", []) if g.get("id") and str(g["id"]) != src_gid]
    else:
        raw_to = d.get("toGroupIds") if isinstance(d.get("toGroupIds"), list) else ([d["toGroupId"]] if d.get("toGroupId") else [])
        targets = list(dict.fromkeys(str(x).strip() for x in raw_to if str(x).strip() and str(x).strip() != src_gid))
    if not targets:
        raise ValueError("Thiếu toGroupIds đích (khác fromGroupId)")

    settings = read_settings(uid) or {}
    src_bot_on, src_ev, src_anti = _extract_group_anti_events(settings, src_gid)
    src_dl = _list_contains(settings.get("dlAuto"), src_gid)
    src_mute = bool((settings.get("isSlientAll") or {}).get(src_gid, False))
    res = handle_group_batch_update(hub, {
        "author_id": uid,
        "groupIds": targets,
        "botOn": src_bot_on,
        "dlAuto": src_dl,
        "isSlientAll": src_mute,
        "events": src_ev,
        "anti": src_anti,
    })
    gr_map = settings.get("groupRules") if isinstance(settings.get("groupRules"), dict) else {}
    if src_gid in gr_map and isinstance(gr_map.get(src_gid), dict):
        src_rule = dict(gr_map[src_gid])
        def _mut_rules(s: dict) -> dict:
            m = s.get("groupRules") if isinstance(s.get("groupRules"), dict) else {}
            for tg in targets:
                m[str(tg)] = dict(src_rule)
            s["groupRules"] = m
            return s
        update_settings(uid, _mut_rules)
    res["fromGroupId"] = src_gid
    return res


def handle_account_settings_get(hub, d: dict) -> Dict[str, Any]:
    entry, uid = _resolve_bot_entry_and_uid(hub, d)
    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    cached_groups = load_json(_groups_cache_path(uid), []) if uid else []
    bot_on_map = settings.get("botOn") if isinstance(settings.get("botOn"), dict) else {}
    acl_map = settings.get("acl") if isinstance(settings.get("acl"), dict) else {}
    client = _resolve_client_for_uid(hub, uid)
    prefix = (entry.get("prefix") if entry else None) or (getattr(client, "prefix", None) if client else None) or ","
    return {
        "author_id": uid,
        "username": (entry.get("username") if entry else None) or (getattr(client, "bot", None) if client else None) or "",
        "prefix": prefix,
        "globalSettings": _build_global_settings_dict(settings),
        "adv": _read_adv_data(uid),
        "bg": _bg_info(uid=uid, include_preview=False),
        "style": _extract_style_dict(settings),
        "antiThresholds": _extract_thresholds_dict(settings),
        "activeGroupsCount": sum(1 for v in bot_on_map.values() if v),
        "totalGroups": len(cached_groups) if isinstance(cached_groups, list) else 0,
        "aclCount": sum(1 for v in acl_map.values() if isinstance(v, list) and v),
    }


def handle_account_settings_copy(hub, d: dict) -> Dict[str, Any]:
    src_uid = _safe_id(d.get("from_author_id") or d.get("fromUid") or "")
    dst_uid = _safe_id(d.get("to_author_id") or d.get("toUid") or "")
    if not src_uid or not dst_uid:
        raise ValueError("Thiếu from_author_id hoặc to_author_id")
    if src_uid == dst_uid:
        raise ValueError("Tài khoản nguồn và đích không được trùng nhau")
    _, owner_id = get_effective_owner_id(d)
    if owner_id:
        _resolve_bot_entry_and_uid(hub, {"author_id": src_uid, "owner_user_id": owner_id})
        _resolve_bot_entry_and_uid(hub, {"author_id": dst_uid, "owner_user_id": owner_id})
    copy_adv = bool(d.get("copyAdv", True))
    copy_global = bool(d.get("copyGlobal", True))
    copy_style = bool(d.get("copyStyle", True))
    copy_thresholds = bool(d.get("copyThresholds", True))
    copy_acl = bool(d.get("copyAcl", False))

    src_settings = read_settings(src_uid) or {}
    copied_keys: List[str] = []

    def _mut(dst: dict) -> dict:
        if copy_global:
            for k in ("privateChatOff", "ghostStatus", "undoMode", "autoAcceptFriend", "cmdAutoReact", "cmdReactIcon", "adminBot", "highAdmin"):
                if k in src_settings:
                    dst[k] = src_settings[k]
                    copied_keys.append(k)
        if copy_style:
            for k in ("titleFontSize", "bodyFontSize", "titleStyle"):
                if k in src_settings:
                    dst[k] = src_settings[k]
                    copied_keys.append(k)
        if copy_thresholds and "antiSettings" in src_settings:
            dst["antiSettings"] = dict(src_settings["antiSettings"])
            copied_keys.append("antiSettings")
        if copy_acl and "acl" in src_settings:
            dst["acl"] = dict(src_settings["acl"])
            copied_keys.append("acl")
        return dst

    if copy_global or copy_style or copy_thresholds or copy_acl:
        update_settings(dst_uid, _mut)

    if copy_adv:
        src_adv = _read_adv_data(src_uid)
        src_adv["last_adv_time"] = 0
        # Keep destination's own group allow/disable lists unless explicitly requested
        if not d.get("copyAdvGroups", False):
            dst_adv = _read_adv_data(dst_uid)
            src_adv["mode"] = dst_adv.get("mode", "blacklist")
            src_adv["allowGroups"] = dst_adv.get("allowGroups", [])
            src_adv["disableGroups"] = dst_adv.get("disableGroups", [])
        _write_adv_data(dst_uid, src_adv)
        copied_keys.append("adv")

    return {"copied": True, "from_author_id": src_uid, "to_author_id": dst_uid, "keys": copied_keys}


# --- User Name Search, Friend Sync & Web Check-in (sangdev.online) APIs ---

def handle_user_friends_sync(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    client = _resolve_client_for_uid(hub, uid)
    if client is None:
        raise ValueError("Chưa có bot nào đang hoạt động để đồng bộ bạn bè")
    if not uid:
        uid = str(getattr(client, "uid", "") or "")
    friends = client.fetchAllFriends() or []
    members_map = _load_members_map(uid)
    synced = 0
    for fr in friends:
        if not isinstance(fr, dict):
            fr = getattr(fr, "__dict__", {}) or {}
        fuid = str(fr.get("userId") or fr.get("uid") or fr.get("id") or "").strip()
        if not fuid:
            continue
        fname = str(fr.get("displayName") or fr.get("zaloName") or "").strip()
        favt = str(fr.get("avatar") or "").strip()
        if fname or favt:
            old = members_map.get(fuid) or {}
            members_map[fuid] = {
                "uid": fuid,
                "name": fname or old.get("name") or "",
                "avatar": favt or old.get("avatar") or "",
            }
            synced += 1
    save_json(_members_cache_path(uid), members_map)
    _turso_sync_members_cache(uid, members_map)
    return {"author_id": uid, "friends_count": synced, "total_cached": len(members_map)}


def handle_user_search(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    q_raw = str(d.get("q") or "").strip()
    q_norm = _strip_vn_accents(q_raw)
    gid_filter = str(d.get("groupId") or "").strip()
    limit = max(1, min(100, int(d.get("limit", 30) or 30)))

    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    admin_set = {str(x) for x in settings.get("adminBot", []) if x}
    high_set = {str(x) for x in settings.get("highAdmin", []) if x}
    dev_set = {str(x) for x in settings.get("developerAdmin", []) if x}
    block_set = {str(x) for x in settings.get("botBlocked", []) if x}
    dc_set = {str(x) for x in settings.get("dontCare", []) if x}
    acl_map = settings.get("acl") if isinstance(settings.get("acl"), dict) else {}
    bypass_set = {str(k) for k, v in acl_map.items() if isinstance(v, list) and "bypass" in v}

    users: Dict[str, Dict[str, Any]] = {}

    def _ensure(muid: str) -> Dict[str, Any]:
        s = str(muid).strip()
        if s not in users:
            users[s] = {"uid": s, "name": "", "avatar": "", "groups": [], "webId": None, "webName": ""}
        return users[s]

    # 1. members_cache_{uid}.json
    for muid, prof in _load_members_map(uid).items():
        u = _ensure(muid)
        if prof.get("name"):
            u["name"] = prof["name"]
        if prof.get("avatar"):
            u["avatar"] = prof["avatar"]

    # 2. Live client._userName_cache
    client = _resolve_client_for_uid(hub, uid)
    ucache = getattr(client, "_userName_cache", None) if client is not None else None
    if isinstance(ucache, dict):
        for muid, entry in list(ucache.items()):
            val = entry[0] if isinstance(entry, tuple) else entry
            if val and str(val) not in ("Null", "Người dùng không xác định"):
                u = _ensure(str(muid))
                if not u["name"]:
                    u["name"] = str(val)

    # 3. groups_cache_{uid}.json -> map uid -> group names
    cached_groups = load_json(_groups_cache_path(uid), []) if uid else []
    allowed_uids_in_grp = None
    if isinstance(cached_groups, list):
        for g in cached_groups:
            if not isinstance(g, dict):
                continue
            gid = str(g.get("id") or "")
            gname = str(g.get("name") or "")
            mems = [str(x) for x in (g.get("memberUids") or []) if x]
            for extra_k in (g.get("creatorId"), *(g.get("adminIds") or [])):
                if extra_k and str(extra_k) not in mems:
                    mems.append(str(extra_k))
            if gid_filter and gid == gid_filter:
                allowed_uids_in_grp = set(mems)
            for muid in mems:
                u = _ensure(muid)
                if gname and gname not in u["groups"] and len(u["groups"]) < 4:
                    u["groups"].append(gname)

    # 4. web_checkin_users.json links (adds linked web names!)
    dd_users = load_json(os.path.join(_data_dir(), "web_checkin_users.json"), {})
    if isinstance(dd_users, dict) and isinstance(dd_users.get("links"), dict):
        for z_uid, info in dd_users["links"].items():
            if not isinstance(info, dict):
                continue
            u = _ensure(str(z_uid))
            u["webId"] = info.get("web_id")
            u["webName"] = str(info.get("web_name") or "")
            if not u["name"] and u["webName"]:
                u["name"] = u["webName"]

    # 5. Ensure all role/ACL UIDs exist even if not in member cache
    for r_uid in (admin_set | high_set | dev_set | block_set | dc_set | bypass_set):
        _ensure(r_uid)

    rows: List[Dict[str, Any]] = []
    for muid, u in users.items():
        if allowed_uids_in_grp is not None and muid not in allowed_uids_in_grp:
            continue
        is_admin = muid in admin_set
        is_high = muid in high_set
        is_dev = muid in dev_set
        is_blocked = muid in block_set
        is_dc = muid in dc_set
        has_bypass = muid in bypass_set
        if q_norm:
            hay = " ".join([
                _strip_vn_accents(u["name"]),
                muid.lower(),
                _strip_vn_accents(u["webName"]),
                " ".join(_strip_vn_accents(gn) for gn in u["groups"]),
            ])
            if q_norm not in hay:
                continue
        rows.append({
            "uid": muid,
            "name": u["name"] or f"User {muid[-6:]}",
            "hasRealName": bool(u["name"]),
            "avatar": u["avatar"],
            "groups": u["groups"],
            "webId": u["webId"],
            "webName": u["webName"],
            "isAdmin": is_admin,
            "isHighAdmin": is_high,
            "isDev": is_dev,
            "isBlocked": is_blocked,
            "isDontCare": is_dc,
            "hasBypass": has_bypass,
        })

    rows.sort(key=lambda r: (
        -(10 if r["isDev"] else 0) - (8 if r["isHighAdmin"] else 0) - (6 if r["isAdmin"] else 0) - (4 if r["hasBypass"] else 0) - (2 if r["hasRealName"] else 0),
        r["name"].lower(),
    ))
    return {"author_id": uid, "q": q_raw, "total": len(rows), "users": rows[:limit]}


def _mask_token(tok: str) -> str:
    s = str(tok or "").strip()
    if not s:
        return ""
    if len(s) <= 10:
        return s[:2] + "..." + s[-2:]
    return s[:6] + "..." + s[-4:]


def _vn_today_str() -> str:
    from datetime import datetime, timedelta, timezone
    return datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")


def _checkin_cfg_path() -> str:
    return os.path.join(_data_dir(), "web_checkin_config.json")


def _checkin_users_path() -> str:
    return os.path.join(_data_dir(), "web_checkin_users.json")


def _load_checkin_cfg_raw() -> Dict[str, Any]:
    default = {
        "enabled": True,
        "daily_limit": 1,
        "api_base": "https://sangdev.online",
        "auth_token": "",
        "fixed_amount": None,
        "streak_rewards": [1000, 1500, 2000, 2500, 3000, 4000, 5000],
        "description_template": "Điểm danh Zalo (Ngày {day})",
        "verify_user_on_link": True,
        "timeout_seconds": 15,
    }
    raw = load_json(_checkin_cfg_path(), {})
    if isinstance(raw, dict):
        default.update(raw)
    default["daily_limit"] = 1
    return default


def handle_checkin_config_get(hub, d: dict) -> Dict[str, Any]:
    cfg = _load_checkin_cfg_raw()
    file_tok = str(cfg.get("auth_token") or "").strip()
    env_tok = str(os.environ.get("WEB_CHECKIN_TOKEN", "") or "").strip()
    eff_tok = file_tok or env_tok
    source = "config" if file_tok else ("env" if env_tok else "none")
    users = load_json(_checkin_users_path(), {"links": {}, "zalo_checkins": {}, "web_checkins": {}})
    if not isinstance(users, dict):
        users = {}
    links = users.get("links") if isinstance(users.get("links"), dict) else {}
    w_ck = users.get("web_checkins") if isinstance(users.get("web_checkins"), dict) else {}
    today = _vn_today_str()
    today_count = sum(1 for v in w_ck.values() if isinstance(v, dict) and v.get("last_date") == today)
    return {
        "enabled": bool(cfg.get("enabled", True)),
        "daily_limit": 1,
        "api_base": str(cfg.get("api_base") or "https://sangdev.online").rstrip("/"),
        "has_token": bool(eff_tok),
        "token_source": source,
        "token_preview": _mask_token(eff_tok),
        "fixed_amount": cfg.get("fixed_amount"),
        "streak_rewards": list(cfg.get("streak_rewards") or [1000, 1500, 2000, 2500, 3000, 4000, 5000]),
        "description_template": str(cfg.get("description_template") or "Điểm danh Zalo (Ngày {day})"),
        "verify_user_on_link": bool(cfg.get("verify_user_on_link", True)),
        "timeout_seconds": int(cfg.get("timeout_seconds") or 15),
        "linked_count": len(links),
        "today_count": today_count,
        "today_vn": today,
    }


def handle_checkin_config_update(hub, d: dict) -> Dict[str, Any]:
    cfg = _load_checkin_cfg_raw()
    if isinstance(d.get("enabled"), bool):
        cfg["enabled"] = d["enabled"]
    if isinstance(d.get("api_base"), str) and d["api_base"].strip():
        ab = d["api_base"].strip().rstrip("/")
        if not ab.startswith(("https://", "http://")):
            raise ValueError("api_base phải bắt đầu bằng https:// hoặc http://")
        cfg["api_base"] = ab
    if d.get("clear_token") is True:
        cfg["auth_token"] = ""
    elif isinstance(d.get("auth_token"), str) and d["auth_token"].strip():
        cfg["auth_token"] = d["auth_token"].strip()
    if "fixed_amount" in d:
        fa = d["fixed_amount"]
        if fa is None or str(fa).strip() == "" or str(fa).strip().lower() in ("streak", "none", "null", "0"):
            cfg["fixed_amount"] = None
        else:
            val = int(fa)
            if val <= 0:
                raise ValueError("fixed_amount phải là số nguyên dương")
            cfg["fixed_amount"] = val
    if "streak_rewards" in d:
        raw_sr = d["streak_rewards"]
        if isinstance(raw_sr, str):
            parts = [p.strip() for p in re.split(r"[,;\s]+", raw_sr) if p.strip()]
        elif isinstance(raw_sr, list):
            parts = raw_sr
        else:
            parts = []
        rewards = [int(x) for x in parts if str(x).strip().isdigit() and int(x) > 0][:7]
        if rewards:
            cfg["streak_rewards"] = rewards
    if isinstance(d.get("description_template"), str) and d["description_template"].strip():
        cfg["description_template"] = d["description_template"].strip()[:160]
    if isinstance(d.get("verify_user_on_link"), bool):
        cfg["verify_user_on_link"] = d["verify_user_on_link"]
    if d.get("timeout_seconds") is not None:
        cfg["timeout_seconds"] = max(5, min(45, int(d["timeout_seconds"])))
    cfg["daily_limit"] = 1

    save_json(_checkin_cfg_path(), cfg)
    try:
        from .turso_store import turso_store
        turso_store.set_sync("cfg:web_checkin_config.json", cfg)
    except Exception:
        pass
    return handle_checkin_config_get(hub, d)


def handle_checkin_test(hub, d: dict) -> Dict[str, Any]:
    from src.command.chat_bot import diemdanh as dd_mod
    cfg = _load_checkin_cfg_raw()
    web_id = max(1, int(d.get("web_id", 1) or 1))
    ok, user, err = dd_mod._inspect_web_user(cfg, web_id)
    if not ok:
        return {"ok": False, "web_id": web_id, "error": err}
    return {
        "ok": True,
        "web_id": web_id,
        "user": {
            "id": user.get("id", web_id),
            "full_name": user.get("full_name"),
            "balance": user.get("balance"),
            "role": user.get("role"),
            "status": user.get("status"),
        },
    }


def handle_checkin_users_list(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    q_norm = _strip_vn_accents(d.get("q") or "").strip()
    users = load_json(_checkin_users_path(), {"links": {}, "zalo_checkins": {}, "web_checkins": {}})
    if not isinstance(users, dict):
        users = {}
    links = users.get("links") if isinstance(users.get("links"), dict) else {}
    z_ck = users.get("zalo_checkins") if isinstance(users.get("zalo_checkins"), dict) else {}
    w_ck = users.get("web_checkins") if isinstance(users.get("web_checkins"), dict) else {}
    members_map = _load_members_map(uid)
    today = _vn_today_str()

    all_z_uids = list(dict.fromkeys(list(links.keys()) + list(z_ck.keys())))
    rows: List[Dict[str, Any]] = []
    for z_uid in all_z_uids:
        lk = links.get(z_uid) if isinstance(links.get(z_uid), dict) else {}
        zc = z_ck.get(z_uid) if isinstance(z_ck.get(z_uid), dict) else {}
        wid = lk.get("web_id") or zc.get("last_web_id")
        wc = w_ck.get(str(wid)) if (wid is not None and isinstance(w_ck.get(str(wid)), dict)) else {}
        z_name = (members_map.get(str(z_uid)) or {}).get("name") or ""
        w_name = str(lk.get("web_name") or "")
        checked_today = (zc.get("last_date") == today) or (wc.get("last_date") == today)
        if q_norm:
            hay = " ".join([_strip_vn_accents(z_name), str(z_uid), _strip_vn_accents(w_name), str(wid or "")])
            if q_norm not in hay:
                continue
        rows.append({
            "zalo_uid": str(z_uid),
            "zalo_name": z_name or f"User {str(z_uid)[-6:]}",
            "web_id": wid,
            "web_name": w_name,
            "linked_at": str(lk.get("linked_at") or ""),
            "checked_today": checked_today,
            "last_date": str(zc.get("last_date") or wc.get("last_date") or ""),
            "streak": int(wc.get("streak", 0) or 0),
            "total_days": int(wc.get("total_days") or zc.get("total_days") or 0),
            "total_earned": int(wc.get("total_earned") or zc.get("total_earned") or 0),
        })
    rows.sort(key=lambda r: (-(1 if r["checked_today"] else 0), -r["total_days"], r["zalo_name"].lower()))
    return {"today_vn": today, "total": len(rows), "users": rows}


def handle_checkin_users_manage(hub, d: dict) -> Dict[str, Any]:
    action = str(d.get("action") or "").strip().lower()
    z_uid = str(d.get("zalo_uid") or d.get("uid") or "").strip()
    wid = str(d.get("web_id") or "").strip()
    users = load_json(_checkin_users_path(), {"links": {}, "zalo_checkins": {}, "web_checkins": {}})
    for k in ("links", "zalo_checkins", "web_checkins"):
        if not isinstance(users.get(k), dict):
            users[k] = {}

    if action == "unlink":
        if not z_uid:
            raise ValueError("Thiếu zalo_uid")
        users["links"].pop(z_uid, None)
    elif action == "reset_today":
        if not z_uid and not wid:
            raise ValueError("Thiếu zalo_uid hoặc web_id")
        if z_uid and isinstance(users["zalo_checkins"].get(z_uid), dict):
            users["zalo_checkins"][z_uid]["last_date"] = ""
            if not wid:
                wid = str(users["zalo_checkins"][z_uid].get("last_web_id") or (users["links"].get(z_uid) or {}).get("web_id") or "")
        if wid and isinstance(users["web_checkins"].get(wid), dict):
            users["web_checkins"][wid]["last_date"] = ""
    else:
        raise ValueError(f"action không hợp lệ: {action}")

    save_json(_checkin_users_path(), users)
    try:
        from .turso_store import turso_store
        turso_store.set_sync("cfg:web_checkin_users.json", users)
    except Exception:
        pass
    return {"ok": True, "action": action, "zalo_uid": z_uid, "web_id": wid}


# --- Per-Box Chat History & Per-Box Command Toggles ---

def handle_group_messages_list(hub, d: dict) -> Dict[str, Any]:
    from .store import ws_store
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    limit = max(1, min(200, int(d.get("limit", 80) or 80)))
    members_map = _load_members_map(uid)
    with ws_store._lock:
        raw_items = list(ws_store._items)
    msgs: List[Dict[str, Any]] = []
    for it in raw_items:
        if not isinstance(it, dict):
            continue
        if str(it.get("tid") or "") != gid:
            continue
        direction = str(it.get("d") or "")
        if direction not in ("in", "out"):
            continue
        if uid and it.get("b") and str(it.get("b")) != uid:
            continue
        sender_id = str(it.get("u") or "")
        prof = members_map.get(sender_id) or {}
        sender_name = "Bot" if direction == "out" else (prof.get("name") or (f"User {sender_id[-6:]}" if sender_id else "Thành viên"))
        msgs.append({
            "t": int(it.get("t") or 0),
            "d": direction,
            "k": str(it.get("k") or ""),
            "u": sender_id,
            "name": sender_name,
            "m": str(it.get("m") or ""),
        })
    if len(msgs) > limit:
        msgs = msgs[-limit:]
    return {"author_id": uid, "groupId": gid, "total": len(msgs), "messages": msgs}


def handle_group_commands_get(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    settings = read_settings(uid) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    raw_cmds = settings.get("command", [])
    maint_set = {str(x) for x in settings.get("maintenance", []) if x} if isinstance(settings.get("maintenance"), list) else set()
    grp_off_map = settings.get("groupCommandsOff") if isinstance(settings.get("groupCommandsOff"), dict) else {}
    off_set = {str(x) for x in (grp_off_map.get(gid) or []) if x} if isinstance(grp_off_map.get(gid), list) else set()
    q_norm = _strip_vn_accents(d.get("q") or "").strip()

    items_src = []
    if isinstance(raw_cmds, list):
        items_src = [c for c in raw_cmds if isinstance(c, dict) and c.get("name")]
    elif isinstance(raw_cmds, dict):
        items_src = [{"name": k, **v} for k, v in raw_cmds.items() if isinstance(v, dict)]

    out: List[Dict[str, Any]] = []
    for c in items_src:
        name = str(c.get("name") or "").strip()
        if not name:
            continue
        desc = str(c.get("description") or "")
        alias = [str(a) for a in (c.get("alias") or []) if a] if isinstance(c.get("alias"), list) else []
        if q_norm:
            hay = _strip_vn_accents(f"{name} {desc} {' '.join(alias)}")
            if q_norm not in hay:
                continue
        g_status = bool(c.get("status", True))
        out.append({
            "name": name,
            "description": desc,
            "alias": alias,
            "permission": int(c.get("permission", 0) or 0),
            "globalStatus": g_status,
            "enabled": (name not in off_set) and g_status,
            "boxOff": name in off_set,
            "maintenance": name in maint_set,
        })
    out.sort(key=lambda x: x["name"].lower())
    return {
        "author_id": uid,
        "groupId": gid,
        "total": len(out),
        "offCount": len(off_set),
        "offList": sorted(off_set),
        "commands": out,
    }


def handle_group_commands_toggle(hub, d: dict) -> Dict[str, Any]:
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    enabled = bool(d.get("enabled", True))
    apply_all = bool(d.get("all", False))
    names: List[str] = []
    if d.get("name"):
        names.append(str(d["name"]).strip())
    if isinstance(d.get("names"), list):
        names.extend(str(x).strip() for x in d["names"] if str(x).strip())
    names = list(dict.fromkeys(x for x in names if x))
    if not apply_all and not names:
        raise ValueError("Thiếu name, names hoặc all=true")

    def _mut(settings: dict) -> dict:
        goff = settings.get("groupCommandsOff") if isinstance(settings.get("groupCommandsOff"), dict) else {}
        cur = {str(x) for x in (goff.get(gid) or []) if x} if isinstance(goff.get(gid), list) else set()
        if apply_all:
            if enabled:
                cur.clear()
            else:
                raw_cmds = settings.get("command", [])
                if isinstance(raw_cmds, list):
                    cur = {str(c["name"]) for c in raw_cmds if isinstance(c, dict) and c.get("name")}
                elif isinstance(raw_cmds, dict):
                    cur = {str(k) for k in raw_cmds.keys()}
        else:
            for nm in names:
                if enabled:
                    cur.discard(nm)
                else:
                    cur.add(nm)
        if cur:
            goff[gid] = sorted(cur)
        else:
            goff.pop(gid, None)
        settings["groupCommandsOff"] = goff
        return settings

    new_settings = update_settings(uid, _mut)
    off_list = list(((new_settings.get("groupCommandsOff") or {}).get(gid)) or [])
    return {
        "author_id": uid,
        "groupId": gid,
        "enabled": enabled,
        "offCount": len(off_list),
        "offList": off_list,
    }


def handle_group_rules_get(hub, d: dict) -> Dict[str, Any]:
    from src.command.groupBot.luat import get_group_rules, render_welcome_caption
    entry, uid = _resolve_bot_entry_and_uid(hub, d)
    gid = str(d.get("groupId") or "").strip()
    if not gid:
        raise ValueError("Thiếu groupId")
    client = _resolve_client_for_uid(hub, uid, strict=True) if uid else None
    prefix = (entry.get("prefix") if entry else None) or (getattr(client, "prefix", None) if client else None) or ","
    cached_groups = load_json(_groups_cache_path(uid), []) if uid else []
    meta = next(
        (g for g in cached_groups if isinstance(g, dict) and str(g.get("id") or "") == gid),
        {},
    )
    gname = str(meta.get("name") or f"Nhóm {gid[-6:]}")
    total_member = int(meta.get("totalMember") or 0)
    cfg = get_group_rules(uid, gid)
    preview, _ = render_welcome_caption(
        cfg["welcomeCaption"],
        prefix=prefix,
        member_uid="",
        member_name="Thành viên mới",
        group_name=gname,
        member_count=total_member,
        rules_text=cfg["content"],
    )
    return {
        "author_id": uid,
        "groupId": gid,
        "groupName": gname,
        "prefix": prefix,
        **cfg,
        "previewCaption": preview,
    }


def handle_group_rules_set(hub, d: dict) -> Dict[str, Any]:
    from src.command.groupBot.luat import DEFAULT_WELCOME_CAPTION, _normalize_rules
    _, uid = _resolve_bot_entry_and_uid(hub, d)
    if not uid:
        raise ValueError("Bot chưa có UID")
    target_ids = _resolve_target_group_ids(hub, uid, d)

    def _mut(settings: dict) -> dict:
        gr_map = settings.get("groupRules") if isinstance(settings.get("groupRules"), dict) else {}
        for gid in target_ids:
            cur = _normalize_rules(gr_map.get(gid))
            if isinstance(d.get("enabled"), bool):
                cur["enabled"] = d["enabled"]
            if d.get("clear") is True:
                cur["content"] = ""
            elif isinstance(d.get("content"), str):
                cur["content"] = d["content"][:4000]
            if isinstance(d.get("welcomeCaptionEnabled"), bool):
                cur["welcomeCaptionEnabled"] = d["welcomeCaptionEnabled"]
            if d.get("resetWelcome") is True:
                cur["welcomeCaption"] = DEFAULT_WELCOME_CAPTION
            elif isinstance(d.get("welcomeCaption"), str):
                wc = d["welcomeCaption"].strip()[:1000]
                cur["welcomeCaption"] = wc or DEFAULT_WELCOME_CAPTION
            gr_map[gid] = cur
        settings["groupRules"] = gr_map
        return settings

    update_settings(uid, _mut)
    out = handle_group_rules_get(hub, {"author_id": uid, "groupId": target_ids[0]})
    out["updated_count"] = len(target_ids)
    out["groupIds"] = target_ids
    return out
