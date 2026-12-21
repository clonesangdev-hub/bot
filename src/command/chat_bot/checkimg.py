from app.core.index import *
from app.core.compat import *
from app.core.compat_bridge import checkImageDirty
def checkimg_command(this, message, data, userId, threadId, type):
    text = (message.text or "").strip()
    parts = text.split(maxsplit=1)
    prefix = getattr(this, "prefix", "!")
    cmd = getattr(this, "rawCommand", "checkimg")
    if len(parts) < 2 or not parts[1].strip():
        return this.sendMWarning(
            f"Cú pháp: {prefix}{cmd} <link ảnh>\n"
            f"Ví dụ: {prefix}{cmd} https://example.com/anh.jpg",
            userId, threadId, type,
        )
    image_url = parts[1].strip()
    try:
        result = checkImageDirty(this, image_url)
    except ZaloAPIException as e:
        return this.sendMFailed(str(e), userId, threadId, type)
    except Exception as e:
        return this.sendMFailed(
            f"Không tải được ảnh hoặc lỗi kết nối: {e}",
            userId, threadId, type,
        )
    is_dirty = None
    if isinstance(result, dict):
        is_dirty = result.get("is_dirty") or result.get("dirty") or result.get("result")
    summary = "⚠️ CÓ THỂ vi phạm (NSFW)" if is_dirty else "✅ Ảnh bình thường"
    return this.sendMSuccess(
        f"{summary}\n\nChi tiết: {result}",
        userId, threadId, type,
    )
dependencies = {
    "name": "checkimg",
    "description": "Kiểm tra ảnh có nội dung nhạy cảm (NSFW) qua Zalo AI",
    "usage": "checkimg <link ảnh>",
    "credits": "taipham",
    "category": "Utility",
    "main": checkimg_command,
}