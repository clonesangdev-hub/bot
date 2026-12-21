from app.core.index import *
from app.core.compat import *
import time
REQUIRED_PERM = 4
MAX_UNAUTH_ATTEMPTS = 2
_unauth_attempts: dict[tuple, int] = {}
def _send_title_body(self, title, body, threadId, thread_type, color="gr", userId=None, data=None):
    try:
        if data is not None and hasattr(self, "replyMessageStyle"):
            self.replyMessageStyle(body or "", data, threadId, thread_type, color=color, title=title, userId=userId)
        else:
            self.sendMessageStyle(body or "", threadId, thread_type, color=color, title=title, userId=userId)
        return True
    except Exception as e:
        print(f"[LEAVE] gui tin title/body loi: {e}")
        try:
            full_text = f"{title}\n{body}" if body else title
            self.sendMessage(Message(text=full_text), threadId, thread_type)
        except Exception as e2:
            print(f"[LEAVE] fallback gui tin thuong cung loi: {e2}")
        return False
def _is_admin_protected(self, uid):
    try:
        s = read_settings(self.uid)
        uid = str(uid)
        return (
            uid in s.get("developerAdmin", [])
            or uid in s.get("highAdmin", [])
            or uid in s.get("adminBot", [])
        )
    except Exception:
        return False
def _silent_block_user(self, userId, threadId=None):
    try:
        s = read_settings(self.uid)
        bl = s.setdefault("botBlocked", [])
        uid = str(userId)
        if uid not in bl:
            bl.append(uid)
            write_settings(self.uid, s)
        print(f"[LEAVE][ANTISPAM] Da them {uid} vao botBlocked (silent).")
        return True
    except Exception as e:
        print(f"[LEAVE][ANTISPAM] Loi khi block am tham {userId}: {e}")
        return False
def _leave_group(self, threadId):
    for fn_name in ("leaveGroup", "leave_group", "removeGroup"):
        fn = getattr(self, fn_name, None)
        if not fn:
            continue
        try:
            fn(threadId, True)
            return True
        except Exception as e:
            print(f"[LEAVE] {fn_name}(threadId, True) that bai: {e}")
    return False
def handle_leave(this, message, data, userId, threadId, type):
    if type != ThreadType.GROUP:
        this.replyMessageStyle("Lệnh này chỉ dùng trong nhóm.", data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    has_perm = False
    try:
        has_perm = bool(this.checkPermission(str(userId), threadId, REQUIRED_PERM))
    except Exception as e:
        print(f"[LEAVE] checkPermission loi: {e}")
    if not has_perm:
        key = (str(threadId), str(userId))
        _unauth_attempts[key] = _unauth_attempts.get(key, 0) + 1
        attempts = _unauth_attempts[key]
        _send_title_body(this, "FAILED", "Bạn không đủ quyền dùng lệnh này.",
                          threadId, type, color="r", userId=userId, data=data)
        if attempts >= MAX_UNAUTH_ATTEMPTS:
            if not _is_admin_protected(this, userId):
                _silent_block_user(this, userId, threadId)
            _unauth_attempts.pop(key, None)
        return
    _unauth_attempts.pop((str(threadId), str(userId)), None)
    text = "Bye mấy bé nha /-heart /-heart"
    _send_title_body(this, "SUCCESS", text, threadId, type, color="gr", userId=userId, data=data)
    time.sleep(1.2)
    ok = _leave_group(this, threadId)
    if not ok:
        body_text = (
            "Bot không rời được nhóm này. Xem log '[LEAVE] leaveGroup(threadId, True) that bai' "
            "để biết lỗi thật (VD: bot không còn trong nhóm, mất quyền, lỗi mạng...)."
        )
        print(f"[LEAVE] KHÔNG rời được nhóm {threadId} — {body_text}")
        _send_title_body(this, "FAILED", body_text, threadId, type, color="r", userId=userId, data=data)
dependencies = {
    "name": "leave",
    "permission": 4,
    "cooldown": 0,
    "description": "Bot chao tam biet (tag dung nguoi goi lenh, khong reply) roi roi khoi nhom",
    "alias": [],
    "main": handle_leave,
}