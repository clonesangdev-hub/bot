import os
import random
import re
import threading
import traceback
import types
from src.services.utils.jsonio import load_json, save_json

LEGACY_CONFIG_PATH = os.path.join("data", "config", "rep_react.json")
PER_ACC_DIR = os.path.join("data", "config", "rep_react")
DEFAULT_POOL = []
REACTION_TYPE = 100000000
_DEFAULT_CONFIG = {
    "enabled": False,
    "chance": 40,
    "custom_icons": [],
    "removed_defaults": [],
}
_CACHE_LOCK = threading.Lock()
_CFG_CACHES: dict = {}


def _safe_uid(uid) -> str:
    raw = str(uid or "").strip()
    if not raw:
        return ""
    return re.sub(r"[^A-Za-z0-9_-]", "", raw)


def _cfg_path(uid="") -> str:
    suid = _safe_uid(uid)
    if not suid:
        return LEGACY_CONFIG_PATH
    return os.path.join(PER_ACC_DIR, f"rep_react_{suid}.json")


def _normalize_cfg(raw) -> dict:
    cfg = dict(raw) if isinstance(raw, dict) else {}
    for k, v in _DEFAULT_CONFIG.items():
        if k not in cfg:
            cfg[k] = list(v) if isinstance(v, list) else v
    if not isinstance(cfg.get("custom_icons"), list):
        cfg["custom_icons"] = []
    if not isinstance(cfg.get("removed_defaults"), list):
        cfg["removed_defaults"] = []
    cfg["enabled"] = bool(cfg.get("enabled", False))
    try:
        cfg["chance"] = max(0, min(100, int(cfg.get("chance", 40))))
    except Exception:
        cfg["chance"] = 40
    return cfg


def _load_config(uid=""):
    suid = _safe_uid(uid)
    cache_key = suid or "__legacy__"
    with _CACHE_LOCK:
        cached = _CFG_CACHES.get(cache_key)
        if isinstance(cached, dict):
            return dict(cached)
    path = _cfg_path(suid)
    if os.path.isfile(path):
        raw = load_json(path, dict(_DEFAULT_CONFIG))
        cfg = _normalize_cfg(raw)
    elif suid and os.path.isfile(LEGACY_CONFIG_PATH):
        # Read-only seed from legacy global file; never write back to legacy
        raw = load_json(LEGACY_CONFIG_PATH, dict(_DEFAULT_CONFIG))
        cfg = _normalize_cfg(raw)
    else:
        cfg = _normalize_cfg(_DEFAULT_CONFIG)
    with _CACHE_LOCK:
        _CFG_CACHES[cache_key] = dict(cfg)
    return dict(cfg)


def _save_config(cfg, uid=""):
    suid = _safe_uid(uid)
    cache_key = suid or "__legacy__"
    clean = _normalize_cfg(cfg)
    with _CACHE_LOCK:
        _CFG_CACHES[cache_key] = dict(clean)
    path = _cfg_path(suid)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save_json(path, clean)
    if suid:
        try:
            from app.ws.turso_store import turso_store
            turso_store.set_debounced(f"rep_react:{suid}", clean, delay=2.5)
        except Exception:
            pass


def invalidate_cache(uid=""):
    suid = _safe_uid(uid)
    with _CACHE_LOCK:
        if suid:
            _CFG_CACHES.pop(suid, None)
        else:
            _CFG_CACHES.clear()


def is_enabled(uid="") -> bool:
    return bool(_load_config(uid).get("enabled", False))


def set_enabled(value: bool, uid=""):
    cfg = _load_config(uid)
    cfg["enabled"] = bool(value)
    _save_config(cfg, uid)


def get_config(uid=""):
    return _load_config(uid)


def set_chance(pct: int, uid="") -> int:
    pct = max(0, min(100, int(pct)))
    cfg = _load_config(uid)
    cfg["chance"] = pct
    _save_config(cfg, uid)
    return pct


def _active_pool(cfg):
    removed = set(cfg.get("removed_defaults", []))
    base = [t for t in DEFAULT_POOL if t not in removed]
    extra = [t for t in cfg.get("custom_icons", []) if t]
    return base + [t for t in extra if t not in base]


def add_icon(text: str, uid="") -> bool:
    cfg = _load_config(uid)
    if text in _active_pool(cfg):
        return False
    removed = list(cfg.get("removed_defaults", []))
    if text in removed:
        removed.remove(text)
        cfg["removed_defaults"] = removed
    else:
        custom = list(cfg.get("custom_icons", []))
        custom.append(text)
        cfg["custom_icons"] = custom
    _save_config(cfg, uid)
    return True


def del_icon(text: str, uid="") -> bool:
    cfg = _load_config(uid)
    custom = list(cfg.get("custom_icons", []))
    removed = list(cfg.get("removed_defaults", []))
    if text in custom:
        custom.remove(text)
        cfg["custom_icons"] = custom
        _save_config(cfg, uid)
        return True
    if text in DEFAULT_POOL and text not in removed:
        removed.append(text)
        cfg["removed_defaults"] = removed
        _save_config(cfg, uid)
        return True
    return False


def _quote_to_message_object(quote):
    msg_id = (
        getattr(quote, "globalMsgId", None)
        or getattr(quote, "msgId", None)
        or getattr(quote, "gMsgId", None)
    )
    cli_id = (
        getattr(quote, "cliMsgId", None)
        or getattr(quote, "clientMsgId", None)
        or getattr(quote, "cMsgId", None)
    )
    msg_type = (
        getattr(quote, "msgType", None)
        or getattr(quote, "cliMsgType", None)
        or "webchat"
    )
    if not msg_id or not cli_id:
        return None
    return types.SimpleNamespace(msgId=msg_id, cliMsgId=cli_id, msgType=msg_type)


def fire_rep(ctx, quote, thread_id, thread_type, blocking=False, uid=""):
    eff_uid = _safe_uid(uid or getattr(ctx, "uid", ""))
    cfg = _load_config(eff_uid)
    if not cfg.get("enabled", False):
        return
    chance = max(0, min(100, int(cfg.get("chance", 40))))
    if random.uniform(0, 100) >= chance:
        return
    obj = _quote_to_message_object(quote)
    if obj is None:
        return
    pool = _active_pool(cfg)
    if not pool:
        return
    icon = random.choice(pool)

    def _fire():
        try:
            ctx.sendReaction(obj, icon, thread_id, thread_type, REACTION_TYPE)
        except Exception:
            traceback.print_exc()

    if blocking:
        _fire()
    else:
        threading.Thread(target=_fire, daemon=True).start()


def handle_rep_react(ctx, message, data, userId, threadId, type):
    try:
        eff_uid = _safe_uid(getattr(ctx, "uid", ""))
        if not is_enabled(eff_uid):
            return
        quote = getattr(data, "quote", None)
        if not quote:
            return
        fire_rep(ctx, quote, threadId, type, uid=eff_uid)
    except Exception:
        traceback.print_exc()
