import os
import random
import threading
import time
import traceback
from src.services.utils.jsonio import load_json, save_json
CONFIG_PATH = os.path.join("data", "config", "reactor_burst.json")
DEFAULT_POOL = []
REACTION_TYPE = 100000000
_DEFAULT_CONFIG = {
    "enabled": True,
    "burst_count": 6,
    "delay_ms": 150,
    "custom_icons": [],
    "removed_defaults": [],
}
def _load_config():
    cfg = load_json(CONFIG_PATH, dict(_DEFAULT_CONFIG))
    changed = False
    for k, v in _DEFAULT_CONFIG.items():
        if k not in cfg:
            cfg[k] = v
            changed = True
    if changed:
        _save_config(cfg)
    return cfg
def _save_config(cfg):
    save_json(CONFIG_PATH, cfg)
def is_enabled() -> bool:
    return bool(_load_config().get("enabled", True))
def set_enabled(value: bool):
    cfg = _load_config()
    cfg["enabled"] = bool(value)
    _save_config(cfg)
def get_config():
    return _load_config()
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
def set_count(n: int) -> int:
    n = max(1, int(n))
    cfg = _load_config()
    cfg["burst_count"] = n
    _save_config(cfg)
    return n
def set_delay_ms(ms: int) -> int:
    ms = max(0, int(ms))
    cfg = _load_config()
    cfg["delay_ms"] = ms
    _save_config(cfg)
    return ms
def fire_burst(ctx, message_object, thread_id, thread_type, icons=None, blocking=False):
    cfg = _load_config()
    if not cfg.get("enabled", True):
        return
    if ctx is None or message_object is None:
        return
    if not (hasattr(message_object, "msgId") and hasattr(message_object, "cliMsgId")):
        return
    count = max(1, int(cfg.get("burst_count", 6)))
    delay_s = max(0.0, float(cfg.get("delay_ms", 150)) / 1000.0)
    pool = _active_pool(cfg)
    if not pool:
        return
    sequence = icons if icons else random.choices(pool, k=count)
    def _fire():
        for i, icon in enumerate(sequence):
            try:
                ctx.sendReaction(message_object, icon, thread_id, thread_type, REACTION_TYPE)
            except Exception:
                traceback.print_exc()
            if i < len(sequence) - 1:
                time.sleep(delay_s)
    if blocking:
        _fire()
    else:
        threading.Thread(target=_fire, daemon=True).start()