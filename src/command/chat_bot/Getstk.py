from app.core.index import *
import json
import os
import requests
import time
def GetstickerCommand(self, message, data, userId, threadId, thread_type):
    try:
        quote = getattr(data, "quote", None) or getattr(message, "quote", None)
        if not quote:
            self.replyMessageStyle("❌ Hãy reply vào 1 sticker.", data, threadId, thread_type, color="r")
            return
        attach_str = getattr(quote, "attach", None)
        if not attach_str:
            self.replyMessageStyle("❌ Tin nhắn reply không phải sticker.", data, threadId, thread_type, color="r")
            return
        try:
            attach = json.loads(attach_str) if isinstance(attach_str, str) else attach_str
        except Exception:
            self.replyMessageStyle("❌ Không đọc được sticker.", data, threadId, thread_type, color="r")
            return
        sticker_url = (
            attach.get("href")
            or attach.get("stickerUrl")
            or attach.get("url")
            or attach.get("thumbUrl")
            or attach.get("normalUrl")
            or attach.get("hdUrl")
        )
        if not sticker_url and "id" in attach:
            sid = attach.get("id")
            cat = attach.get("catId") or attach.get("cateId") or ""
            sticker_url = f"https://zalo-api.zadn.vn/api/emoticon/sticker/id?id={sid}"
        if not sticker_url:
            self.replyMessageStyle("❌ Không tìm thấy ảnh sticker.", data, threadId, thread_type, color="r")
            return
        cache_dir = "modules/cache"
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, f"sticker_{int(time.time())}.png")
        r = requests.get(sticker_url, stream=True, timeout=20, headers={
            "User-Agent": "Mozilla/5.0"
        })
        if r.status_code != 200:
            self.replyMessageStyle(f"❌ Tải sticker fail (HTTP {r.status_code})", data, threadId, thread_type, color="r")
            return
        with open(path, "wb") as f:
            for chunk in r.iter_content(16384):
                f.write(chunk)
        try:
            self.sendLocalImage(path, threadId, thread_type, ttl=0)
        except Exception as e:
            self.replyMessageStyle(f"❌ Gửi ảnh lỗi: {e}", data, threadId, thread_type, color="r")
        finally:
            try:
                if os.path.exists(path):
                    os.remove(path)
            except:
                pass
    except Exception as e:
        self.replyMessageStyle(f"❌ Lỗi: {e}", data, threadId, thread_type, color="r")
dependencies = {
    "name": "get",
    "permission": 0,
    "cooldown": 2,
    "description": "Reply sticker để lấy ảnh sticker",
    "alias": ["getsticker", "stick"],
    "main": GetstickerCommand,
}