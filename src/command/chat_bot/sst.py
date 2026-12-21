from app.core.index import *
import json
import time
from src.services.utils.jsonio import load_json, save_json
_STORE_PATH  = "data/config/sticker_namdam.json"
_ADMIN_LEVEL = PermissionLevel.BOT_ADMIN.value
_MAX_TIMES   = 20
_DELAY_SEC   = 0.6
def _load_store() -> dict:
    return load_json(_STORE_PATH, default={}) or {}
def _save_store(d: dict):
    save_json(_STORE_PATH, d)
def _extract_sticker_info(quote) -> dict:
    raw = getattr(quote, "attach", None)
    if not raw:
        return {}
    try:
        d = json.loads(raw) if isinstance(raw, str) else dict(raw)
    except Exception:
        return {}
    sticker_id = d.get("id") or d.get("stickerId") or d.get("stickerID")
    cate_id    = d.get("catId") or d.get("cateId") or d.get("cateID")
    s_type     = d.get("type") or d.get("stickerType") or 1
    if sticker_id is None or cate_id is None:
        return {}
    try:
        return {
            "stickerId": int(sticker_id),
            "cateId":    int(cate_id),
            "type":      int(s_type),
        }
    except (TypeError, ValueError):
        return {}
def SstCommand(this, message, data, userId, threadId, type):
    p    = this.prefix
    c    = this.commandName
    text = (getattr(message, "text", None) or "").strip()
    args = text.split()
    sub  = args[1].lower() if len(args) > 1 else ""
    store = _load_store()
    if sub == "set":
        if not this.checkPermission(str(userId), str(threadId), _ADMIN_LEVEL):
            return this._sendNoPermission(data, str(userId), threadId, type, _ADMIN_LEVEL)
        quote = getattr(data, "quote", None)
        if not quote:
            return this.replyMessageStyle(
                f"Hãy quote (trả lời) đúng tin nhắn sticker nắm đấm rồi gõ {p}{c} set.",
                data, threadId, type, color="yl", title="NẮM ĐẤM", userId=userId,
            )
        info = _extract_sticker_info(quote)
        if not info:
            raw = getattr(quote, "attach", "")
            return this.replyMessageStyle(
                "Không đọc được stickerId/cateId từ tin nhắn được quote "
                "(có thể tin đó không phải sticker gốc của Zalo).\n\n"
                f"Dữ liệu thô: {raw}",
                data, threadId, type, color="r", title="NẮM ĐẤM", userId=userId,
            )
        store.update(info)
        _save_store(store)
        return this.replyMessageStyle(
            f"Đã lưu sticker nắm đấm!\n"
            f"stickerId: {info['stickerId']}\n"
            f"cateId   : {info['cateId']}\n"
            f"type     : {info['type']}\n\n"
            f"Từ giờ gõ {p}{c} <số lần> là gửi được.",
            data, threadId, type, color="gr", title="NẮM ĐẤM", userId=userId,
        )
    if sub in ("info", "check"):
        if not store:
            return this.replyMessageStyle(
                f"Chưa lưu sticker nào. Quote sticker nắm đấm rồi gõ {p}{c} set.",
                data, threadId, type, color="yl", title="NẮM ĐẤM", userId=userId,
            )
        return this.replyMessageStyle(
            f"stickerId: {store.get('stickerId')}\n"
            f"cateId   : {store.get('cateId')}\n"
            f"type     : {store.get('type')}",
            data, threadId, type, color="gr", title="NẮM ĐẤM", userId=userId,
        )
    if not store:
        return this.replyMessageStyle(
            f"Chưa có sticker nào được lưu.\n"
            f"Cách thiết lập lần đầu:\n"
            f"1) Nhắn/kiếm 1 tin nhắn sticker nắm đấm trong đoạn chat này.\n"
            f"2) Quote đúng tin đó, gõ: {p}{c} set",
            data, threadId, type, color="yl", title="NẮM ĐẤM", userId=userId,
        )
    times = 1
    if sub.isdigit():
        times = max(1, min(int(sub), _MAX_TIMES))
    elif sub:
        return this.replyMessageStyle(
            f"Cú pháp: {p}{c} <số lần>  (VD: {p}{c} 5, tối đa {_MAX_TIMES})",
            data, threadId, type, color="yl", title="NẮM ĐẤM", userId=userId,
        )
    sent = 0
    try:
        for i in range(times):
            this.sendSticker(
                store.get("type", 1),
                store["stickerId"],
                store["cateId"],
                threadId, type,
            )
            sent += 1
            if i < times - 1:
                time.sleep(_DELAY_SEC)
    except Exception as e:
        return this.replyMessageStyle(
            f"Đã gửi {sent}/{times} lần thì lỗi: {e}",
            data, threadId, type, color="r", title="NẮM ĐẤM", userId=userId,
        )
dependencies = {
    "name":        "sst",
    "permission":  4,
    "cooldown":    3,
    "description": "Gửi sticker nắm đấm Zalo, lặp lại N lần (sst <số lần>)",
    "main":        SstCommand,
}