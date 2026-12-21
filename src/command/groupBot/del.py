import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.core.index import *
MAX_DELETE    = 50
MAX_WORKERS   = 5
MAX_LOG_ITEMS = 3000
def _ensure_log(this) -> dict:
    if not hasattr(this, "_delMsgLog") or not isinstance(this._delMsgLog, dict):
        this._delMsgLog = {}
    return this._delMsgLog
def _ensure_log_lock(this) -> threading.Lock:
    if not hasattr(this, "_delMsgLogLock"):
        this._delMsgLogLock = threading.Lock()
    return this._delMsgLogLock
def _remember_any_message(this, mid, userId, data, threadId, type):
    msgId = getattr(data, "msgId", None) or mid
    cliId = getattr(data, "cliMsgId", None) or getattr(data, "clientMsgId", None)
    if not msgId or not cliId or not threadId:
        return
    log  = _ensure_log(this)
    lock = _ensure_log_lock(this)
    key = f"{msgId}:{cliId}:{threadId}"
    with lock:
        log[key] = {
            "msgId":    str(msgId),
            "cliId":    str(cliId),
            "ownerId":  str(userId),
            "threadId": str(threadId),
            "ts":       time.time(),
        }
        if len(log) > MAX_LOG_ITEMS:
            oldest_key = min(log.items(), key=lambda kv: kv[1]["ts"])[0]
            log.pop(oldest_key, None)
def _onLoad(this):
    if getattr(this, "_del_hooked_onMessage", False):
        return
    this._del_hooked_onMessage = True
    original_onMessage = this.onMessage
    def _patched_onMessage(mid, userId, message, data, threadId, type):
        try:
            _remember_any_message(this, mid, userId, data, threadId, type)
        except Exception as e:
            logger.errorw(f"[DEL] Lỗi ghi nhớ tin nhắn: {e}")
        return original_onMessage(mid, userId, message, data, threadId, type)
    this.onMessage = _patched_onMessage
def _collect_recent_messages(this, thread_id, n, mode, caller_id):
    log  = _ensure_log(this)
    lock = _ensure_log_lock(this)
    with lock:
        snapshot = list(log.values())
    bot_id    = str(this.uid)
    caller_id = str(caller_id)
    def _match(v):
        owner = str(v.get("ownerId"))
        is_bot = owner == bot_id
        if mode == "all":
            return True
        if mode == "bot":
            return is_bot
        return (not is_bot) and owner == caller_id
    items = [
        v for v in snapshot
        if isinstance(v, dict) and str(v.get("threadId")) == str(thread_id)
        and _match(v)
    ]
    items.sort(key=lambda v: v.get("ts", 0), reverse=True)
    return items[:n]
def _clean_mem_ver_list(memVerList):
    out = []
    for x in memVerList or []:
        if not x:
            continue
        if isinstance(x, str) and x.endswith("_0"):
            x = x[:-2]
        out.append(str(x))
    seen = set()
    return [v for v in out if v not in seen and not seen.add(v)]
def _get_group_info(this, threadId):
    try:
        gi = this.fetchGroupInfo(threadId)
        gridInfoMap = getattr(gi, "gridInfoMap", None) or {}
        info = gridInfoMap.get(threadId) or gridInfoMap.get(str(threadId)) or {}
        return dict(info) if not isinstance(info, dict) else info
    except Exception as e:
        logger.errorw(f"[DEL] Lỗi lấy thông tin nhóm: {e}")
        return None
def _get_admin_ids(info):
    for k in ("adminIds", "adminIdList", "admins", "adminList",
              "adminIdMap", "adminMap", "adminUidList", "adminUidMap"):
        if k not in info:
            continue
        v = info.get(k)
        if isinstance(v, dict):
            return [x for x in v.keys() if x]
        if isinstance(v, (list, tuple, set)):
            return [x for x in v if x]
        if isinstance(v, str):
            return [x for x in v.replace(" ", "").split(",") if x]
        return []
    return []
def _bot_has_admin_power(this, threadId):
    info = _get_group_info(this, threadId)
    if info is None:
        return False, "Không lấy được thông tin nhóm (Zalo từ chối hoặc lỗi mạng)."
    bot_id = str(
        getattr(this, "uid", "")
        or getattr(getattr(this, "user", None), "id", "")
        or ""
    )
    admin_ids  = {str(x) for x in _get_admin_ids(info) if x}
    creator_id = str(info.get("creatorId", "") or "")
    if bot_id and (bot_id in admin_ids or bot_id == creator_id):
        return True, None
    return False, "Bot chưa là admin/phó nhóm của nhóm này."
def delCommand(this, message, data, userId, threadId, type):
    p = this.prefix
    c = this.rawCommand
    text = (getattr(message, "text", "") or "").strip()
    cmd_name = getattr(this, "commandName", "del")
    m = re.match(rf"^\W*{re.escape(cmd_name)}\b", text, re.IGNORECASE)
    arg = text[m.end():].strip() if m else text.strip()
    num_match = re.search(r"\d+", arg)
    if not num_match:
        return this.replyMessageStyle(
            "📍del <n> all - xoá tin của mọi người + bot (cần bot là admin/phó nhóm)\n"
            "📍del <n> - xoá tin của chính bạn (không đụng tin bot)\n"
            "📍del <n> b - xoá tin của bot",
            data, threadId, type,
            color="or", title="CAUTION", userId=userId
        )
    n = int(num_match.group(0))
    if n <= 0:
        return this.replyMessageStyle(
            "Số tin nhắn phải lớn hơn 0.", data, threadId, type,
            color="or", title="CAUTION", userId=userId
        )
    n = min(n, MAX_DELETE)
    if re.search(r"\ball\b", arg, re.IGNORECASE):
        mode = "all"
    elif re.search(r"\bb\b", arg, re.IGNORECASE):
        mode = "bot"
    else:
        mode = "self"
    if mode == "all":
        has_power, reason = _bot_has_admin_power(this, threadId)
        if not has_power:
            return this.replyMessageStyle(
                f"Không thể xoá tin của người khác: {reason}\n"
                "Hãy cấp quyền Admin hoặc Phó nhóm cho bot rồi thử lại.\n"
                f"(Bot vẫn có thể tự xoá tin của chính nó bằng \"{p}{c} <n> b\".)",
                data, threadId, type,
                color="r", title="ERROR", userId=userId
            )
    targets = _collect_recent_messages(this, threadId, n, mode, userId)
    if not targets:
        return this.replyMessageStyle(
            "Không tìm thấy tin nhắn để xoá trong đoạn chat này.",
            data, threadId, type,
            color="or", title="CAUTION", userId=userId
        )
    log  = _ensure_log(this)
    lock = _ensure_log_lock(this)
    def _delete_one(it):
        msgId, cliId, ownerId = it.get("msgId"), it.get("cliId"), it.get("ownerId")
        try:
            this.deleteMessage(msgId, ownerId, cliId, threadId)
            return True, None
        except Exception as e:
            logger.errorw(f"[DEL] Xoá lỗi msgId={msgId} ownerId={ownerId}: {e}")
            return False, str(e)
        finally:
            key = f"{msgId}:{cliId}:{threadId}"
            with lock:
                log.pop(key, None)
    def _do_delete():
        ok_count = 0
        fail_count = 0
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            futures = [pool.submit(_delete_one, it) for it in targets]
            for f in as_completed(futures):
                ok, _err = f.result()
                if ok:
                    ok_count += 1
                else:
                    fail_count += 1
        if fail_count == 0:
            this.sendReaction(data, "Xoá rồi", threadId, type, 100000000)
        elif ok_count == 0:
            this.replyMessageStyle(
                f"Xoá thất bại {fail_count} tin nhắn. "
                "Nguyên nhân thường gặp: bot chưa có quyền admin/phó nhóm để xoá tin người khác.",
                data, threadId, type,
                color="r", title="ERROR", userId=userId
            )
        else:
            this.replyMessageStyle(
                f"Đã xoá {ok_count} tin, thất bại {fail_count} tin "
                "(có thể do bot thiếu quyền admin/phó nhóm với một số tin của người khác).",
                data, threadId, type,
                color="or", title="CAUTION", userId=userId
            )
    threading.Thread(target=_do_delete, daemon=True).start()
    return
dependencies = {
    "name":        "del",
    "permission":  3,
    "description": "Xoá tin nhắn: del <n> (tin mình) | del <n> b (tin bot) | del <n> all (tin mọi người, cần bot admin/phó nhóm)",
    "cooldown":    3,
    "onLoad":      _onLoad,
    "main":        delCommand,
}