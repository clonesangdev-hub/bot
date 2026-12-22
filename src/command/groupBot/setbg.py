from app.core.index import *
from src.services.pillow.globalBg import GLOBAL_BG_PATH, get_global_bg_path, clear_global_bg_cache
from PIL import Image
from io import BytesIO
import os, json, urllib.parse, requests


def _extract_img_url(data) -> str:
    def _from_obj(obj):
        if obj is None:
            return ""
        if isinstance(obj, str):
            s = obj.strip()
            if not s or s[0] not in ("{", "["):
                return ""
            try:
                obj = json.loads(s)
            except Exception:
                return ""
        if isinstance(obj, list):
            for it in obj:
                u = _from_obj(it)
                if u:
                    return u
            return ""
        if isinstance(obj, dict):
            for k in ("hdUrl", "href", "oriUrl", "normalUrl", "rawUrl", "thumbUrl", "thumb"):
                v = obj.get(k)
                if isinstance(v, str) and v.strip().startswith(("http://", "https://")):
                    return v.strip()
        return ""

    msg_type = (getattr(data, "msgType", "") or "").lower()
    url = ""
    if msg_type != "chat.recommended":
        url = _from_obj(getattr(data, "content", None))
    if not url:
        url = _from_obj(getattr(data, "attach", None))
    if not url:
        q = getattr(data, "quote", None)
        if q:
            url = _from_obj(getattr(q, "attach", None)) or _from_obj(getattr(q, "content", None))
    if not url:
        return ""
    url = urllib.parse.unquote(str(url).replace("\\/", "/"))
    return url.replace("/jxl", "/jpg").replace(".jxl", ".jpg")


def _ok(this, text, threadId, type, userId, data=None):
    if data is not None and hasattr(this, "replyMessageStyle"):
        return this.replyMessageStyle(text, data, threadId, type, color="gr", title="GLOBAL BG", userId=userId)
    this.sendMessageStyle(text, threadId, type, color="gr", title="GLOBAL BG", userId=userId)


def _err(this, text, threadId, type, userId, data=None):
    if data is not None and hasattr(this, "replyMessageStyle"):
        return this.replyMessageStyle(text, data, threadId, type, color="r", title="ERROR", userId=userId)
    this.sendMessageStyle(text, threadId, type, color="r", title="ERROR", userId=userId)


def _info(this, text, threadId, type, userId, data=None):
    if data is not None and hasattr(this, "replyMessageStyle"):
        return this.replyMessageStyle(text, data, threadId, type, color="or", title="GLOBAL BG", userId=userId)
    this.sendMessageStyle(text, threadId, type, color="or", title="GLOBAL BG", userId=userId)


def setbgCommand(this, message, data, userId, threadId, type):
    raw_text = (getattr(message, "text", None) if not isinstance(message, str) else message) or ""
    parts = raw_text.strip().split()
    args = parts[1:] if len(parts) > 1 else []
    sub = args[0].lower() if args else ""

    if sub in ("off", "reset", "xoa", "del", "remove", "clear"):
        removed = False
        if os.path.isfile(GLOBAL_BG_PATH):
            try:
                os.remove(GLOBAL_BG_PATH)
                removed = True
            except Exception as e:
                return _err(this, f"Không xóa được ảnh nền chung: {e}", threadId, type, userId, data)
        clear_global_bg_cache()
        if removed:
            return _ok(
                this,
                "Đã tắt nền chung cho tất cả ảnh.\nCác card sẽ quay về nền mặc định ngay lập tức.",
                threadId, type, userId, data,
            )
        return _info(
            this,
            "Hiện chưa có ảnh nền chung nào đang bật.",
            threadId, type, userId, data,
        )

    img_url = _extract_img_url(data)
    if img_url:
        try:
            r = requests.get(img_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            if not r.content:
                raise ValueError("Dữ liệu ảnh trống")
            with Image.open(BytesIO(r.content)) as im:
                rgb = im.convert("RGB")
                os.makedirs(os.path.dirname(GLOBAL_BG_PATH), exist_ok=True)
                rgb.save(GLOBAL_BG_PATH, format="JPEG", quality=95)
                w, h = rgb.size
            clear_global_bg_cache()
            return _ok(
                this,
                f"Đã cập nhật nền chung ({w}x{h}) cho TẤT CẢ ảnh card!\nÁp dụng ngay, không cần khởi động lại bot.\nDùng ,setbg off để gỡ nền.",
                threadId, type, userId, data,
            )
        except Exception as e:
            return _err(this, f"Không lưu được ảnh nền: {e}", threadId, type, userId, data)

    cur = get_global_bg_path()
    if cur:
        try:
            with Image.open(cur) as im:
                w, h = im.size
            status = f"ĐANG BẬT ({w}x{h})"
        except Exception:
            status = "ĐANG BẬT"
    else:
        status = "ĐANG TẮT"

    return _info(
        this,
        f"Trạng thái nền chung: {status}\n\n"
        f"Cách dùng:\n"
        f"• Gửi ảnh kèm mô tả ,setbg\n"
        f"• Hoặc reply ảnh rồi gõ ,setbg\n"
        f"• Tắt/gỡ nền: ,setbg off",
        threadId, type, userId, data,
    )


dependencies = {
    "name": "setbg",
    "alias": ["setbg", "nenall", "setbgall", "bgall"],
    "permission": 2,
    "description": "Đặt hoặc gỡ ảnh nền chung cho tất cả card của bot",
    "cooldown": 3,
    "main": setbgCommand,
}
