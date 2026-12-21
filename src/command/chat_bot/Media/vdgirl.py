from app.core.index import *
import requests
import random
usage_tracker = {}
def get_fallback_video():
    try:
        response = requests.get('https://nqduan.id.vn/api/video?category=vdgirl', timeout=10)
        data = response.json()
        video_list = data if isinstance(data, list) else (data.get('data', []) if isinstance(data, dict) else [])
        if video_list:
            item = random.choice(video_list)
            if isinstance(item, str):
                return item
            return item.get('url') or item.get('video_url') or item.get('link')
    except Exception as e:
        print(f"[vdgirl] API Error: {e}")
    return None
def VdgirlCommand(self, message, data, userId, threadId, thread_type):
    try:
        raw = (getattr(message, "text", None) or str(message) or "").strip()
        prefix = getattr(self, "prefix", "") or ""
        body = raw[len(prefix):].strip() if prefix and raw.startswith(prefix) else raw
        parts = body.split(None, 1)
        arg = parts[1].strip() if len(parts) > 1 else ""
        if arg and ("tiktok" in arg.lower() or "vm.tiktok" in arg.lower()):
            self.replyMessageStyle("📹 Đang lưu TikTok...", data, threadId, thread_type, color="yl")
            usage_count = usage_tracker.get(userId, 0) + 1
            usage_tracker[userId] = usage_count
            panel = (
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📊 Bảng thông tin dịch vụ\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 Người dùng: {userId}\n"
                f"🎬 Dịch vụ: bonz video gái\n"
                f"⭐ Cấp bậc: Thành viên\n"
                f"📈 Số lượt: {usage_count}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            self.replyMessageStyle(panel, data, threadId, thread_type, color="g")
            return
        self.replyMessageStyle("🎬 Đang lấy video...", data, threadId, thread_type, color="yl")
        video_url = get_fallback_video()
        if not video_url:
            self.replyMessageStyle("❌ Không có video khả dụng.", data, threadId, thread_type, color="r")
            return
        usage_count = usage_tracker.get(userId, 0) + 1
        usage_tracker[userId] = usage_count
        try:
            self.sendRemoteVideo(video_url, threadId, thread_type, message=Message(text="🎬 Video Girl"))
        except Exception:
            try:
                self.sendVideo(video_url, threadId, thread_type, message=Message(text="🎬 Video Girl"))
            except Exception:
                self.replyMessageStyle(f"📥 Link video:\n{video_url}", data, threadId, thread_type, color="g")
    except Exception as e:
        self.replyMessageStyle(f"❌ Lỗi: {e}", data, threadId, thread_type, color="r")
dependencies = {
    "name": "vdgirl",
    "permission": 0,
    "cooldown": 5,
    "description": "Gửi video girl ngẫu nhiên",
    "alias": ["vg", "videogirl"],
    "main": VdgirlCommand,
}