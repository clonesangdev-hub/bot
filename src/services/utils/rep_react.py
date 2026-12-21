import random
import threading
import traceback
import types
import os
from src.services.utils.jsonio import load_json, save_json
CONFIG_PATH = os.path.join("data", "config", "rep_react.json")
DEFAULT_POOL = []
REACTION_TYPE = 100000000
_DEFAULT_CONFIG = {
    "enabled": False,
    "chance": 40,
    "custom_icons": [],
    "removed_defaults": [],
}
_CFG_CACHE = None
def _load_config():
    global _CFG_CACHE
    if isinstance(_CFG_CACHE, dict):
        return _CFG_CACHE
    cfg = load_json(CONFIG_PATH, dict(_DEFAULT_CONFIG))
    changed = False
    for k, v in _DEFAULT_CONFIG.items():
        if k not in cfg:
            cfg[k] = v
            changed = True
    _CFG_CACHE = cfg
    if changed:
        _save_config(cfg)
    return cfg
def _save_config(cfg):
    global _CFG_CACHE
    _CFG_CACHE = cfg
    save_json(CONFIG_PATH, cfg)
def is_enabled() -> bool:
    return bool(_load_config().get("enabled", False))
def set_enabled(value: bool):
    cfg = _load_config()
    cfg["enabled"] = bool(value)
    _save_config(cfg)
def get_config():
    return _load_config()
def set_chance(pct: int) -> int:
    pct = max(0, min(100, int(pct)))
    cfg = _load_config()
    cfg["chance"] = pct
    _save_config(cfg)
    return pct
def _active_pool(cfg):
    removed = set(cfg.get("removed_defaults", []))
    base = [t for t in DEFAULT_POOL if t not in removed]
    extra = [t for t in cfg.get("custom_icons", []) if t]
    return base + [t for t in extra if t not in base]
def add_icon(text: str) -> bool:
    cfg = _load_config()
    if text in _active_pool(cfg):
        return False
    removed = cfg.get("removed_defaults", [])
    if text in removed:
        removed.remove(text)
        cfg["removed_defaults"] = removed
    else:
        custom = cfg.get("custom_icons", [])
        custom.append(text)
        cfg["custom_icons"] = custom
    _save_config(cfg)
    return True
def del_icon(text: str) -> bool:
    cfg = _load_config()
    custom = cfg.get("custom_icons", [])
    removed = cfg.get("removed_defaults", [])
    if text in custom:
        custom.remove(text)
        cfg["custom_icons"] = custom
        _save_config(cfg)
        return True
    if text in DEFAULT_POOL and text not in removed:
        removed.append(text)
        cfg["removed_defaults"] = removed
        _save_config(cfg)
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
def fire_rep(ctx, quote, thread_id, thread_type, blocking=False):
    cfg = _load_config()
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
        if not is_enabled():
            return
        quote = getattr(data, "quote", None)
        if not quote:
            return
        fire_rep(ctx, quote, threadId, type)
    except Exception:
        traceback.print_exc()