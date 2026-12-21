from app.core.index import *
import requests
import random
import os
import time
def get_random_video():
    try:
        response = requests.get('https://nqduan.id.vn/api/video?category=vdgai', timeout=10)
        data = response.json()
        video_list = data if isinstance(data, list) else (data.get('data', []) if isinstance(data, dict) else [])
        if video_list:
            item = random.choice(video_list)
            if isinstance(item, str):
                return item
            return item.get('url') or item.get('video_url') or item.get('link')
    except Exception as e:
        print(f"[vdgai] API Error: {e}")
    return None
def VdgaiCommand(self, message, data, userId, threadId, thread_type):
    try:
        self.replyMessageStyle("🎬 Đang lấy video...", data, threadId, thread_type, color="yl")
        video_url = get_random_video()
        if not video_url:
            self.replyMessageStyle("❌ Không tìm thấy video!", data, threadId, thread_type, color="r")
            return
        thumb = "https://i.imgur.com/3QZ8Z9L.png"
        duration = 10000
        try:
            self.sendRemoteVideo(
                video_url,
                thumb,
                duration,
                threadId,
                thread_type,
                width=720,
                height=1280,
                message=Message(text="🎬 Video Girl"),
                ttl=0
            )
            return
        except Exception as e1:
            print(f"[vdgai] sendRemoteVideo lỗi: {e1}")
        try:
            self.sendRemoteVideo(
                video_url,
                thumb,
                duration,
                threadId,
                thread_type
            )
            return
        except Exception as e2:
            print(f"[vdgai] sendRemoteVideo (no msg) lỗi: {e2}")
        self.replyMessageStyle(
            f"📥 Không gửi được video.\n🔗 {video_url}",
            data, threadId, thread_type, color="yl"
        )
    except Exception as e:
        self.replyMessageStyle(f"❌ Lỗi: {e}", data, threadId, thread_type, color="r")
dependencies = {
    "name": "vdgai",
    "permission": 0,
    "cooldown": 5,
    "description": "Gửi video girl ngẫu nhiên",
    "alias": ["videogirl", "vdg"],
    "main": VdgaiCommand,
}