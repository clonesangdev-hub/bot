from app.core.index import *
import os
import time
import requests
from PIL import Image
CACHE_PATH = "modules/cache"
if not os.path.exists(CACHE_PATH):
    os.makedirs(CACHE_PATH)
def MakeCommand(self, message, data, userId, threadId, thread_type):
    content = ""
    try:
        text = message if isinstance(message, str) else str(getattr(message, "text", "") or "")
        if not text:
            text = str(getattr(data, "text", "") or getattr(data, "content", "") or "")
        content = " ".join(text.strip().split()[1:]).strip()
    except Exception as e:
        logger.error(f"[MAKE] Lỗi đọc nội dung lệnh: {e}")
    if not content:
        self.replyMessageStyle(
            "Vui lòng nhập nội dung để vẽ ảnh (ví dụ: make một con mèo đáng yêu)",
            data, threadId, thread_type, color="y", title="VẼ ẢNH", userId=userId
        )
        return
    try:
        image_url = f"https://image.pollinations.ai/prompt/{content}"
        response = requests.get(image_url, stream=True, timeout=30)
        response.raise_for_status()
        os.makedirs(CACHE_PATH, exist_ok=True)
        timestamp = int(time.time())
        img_path = os.path.join(CACHE_PATH, f"make_{timestamp}.jpg")
        with open(img_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        img = Image.open(img_path)
        width, height = img.size
        self.sendLocalImage(img_path, threadId, thread_type, width=width, height=height, ttl=86400000)
        try:
            os.remove(img_path)
        except:
            pass
    except requests.exceptions.RequestException as e:
        logger.error(f"[MAKE] Lỗi request ảnh: {e}")
        self.replyMessageStyle(
            f"Lỗi khi tạo ảnh: {str(e)}",
            data, threadId, thread_type, color="r", title="VẼ ẢNH", userId=userId
        )
    except Exception as e:
        logger.error(f"[MAKE] Lỗi không xác định: {e}")
        self.replyMessageStyle(
            f"Lỗi không xác định: {str(e)}",
            data, threadId, thread_type, color="r", title="VẼ ẢNH", userId=userId
        )
dependencies = {
    "name":        "make",
    "permission":  0,
    "cooldown":    5,
    "description": "Vẽ ảnh theo yêu cầu (AI)",
    "alias":       [],
    "main":        MakeCommand,
}