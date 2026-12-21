from app.core.index import *
from src.command.games.game_db import get_player, fmt, parse_amount
_MIN_TRANSFER = 1_000
def check_high_admin(self, userId, threadId) -> bool:
    try:
        return self.permissionLevel(str(userId), threadId) >= PermissionLevel.HIGH_ADMIN.value
    except Exception:
        return False
def get_mentions(message, data=None):
    out = list(getattr(message, "mentions", []) or [])
    if out:
        return out
    raw = None
    if data is not None:
        raw = data.get("mentions") if isinstance(data, dict) else getattr(data, "mentions", None)
    if isinstance(raw, str):
        try:
            import json as _json
            raw = _json.loads(raw)
        except Exception:
            raw = []
    for m in raw or []:
        uid = (m.get("uid") if isinstance(m, dict) else getattr(m, "uid", None))
        if uid is not None and str(uid) != "-1":
            out.append(str(uid))
    return out
def check_frozen(self, userId, threadId, type, data=None):
    try:
        from src.command.games.game_db import get_player
        p = get_player(str(userId))
    except Exception:
        return False
    if not p or not p.get("banned"):
        return False
    try:
        if data is not None:
            self.replyMessageStyle("Tài khoản của bạn đang trong trạng thái đóng băng.",
                                   data, threadId, type, color="r", title="FAILED", userId=str(userId))
        else:
            self.sendMessageStyle("Tài khoản của bạn đang trong trạng thái đóng băng.",
                                  threadId, type, color="r", title="FAILED", userId=str(userId))
    except Exception:
        pass
    return True
def extract_amount_arg(args, balance: int = 0):
    def _looks_like_amount(a: str) -> bool:
        if a.lower() in ("all", "allin", "tatca", "hetsach"):
            return True
        core = a.lower().rstrip("kmb")
        core = core.replace(".", "", 1) if core.count(".") == 1 else core
        return core.isdigit() and core != ""
    for a in args:
        if _looks_like_amount(a):
            return parse_amount(a, balance)
    raise ValueError("Không tìm thấy số tiền hợp lệ trong lệnh.")