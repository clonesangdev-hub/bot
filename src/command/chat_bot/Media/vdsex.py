from app.core.index import *
import requests
import random
def get_sexy_video():
    apis = [
        "https://nqduan.id.vn/api/video?category=vdgai",
        "https://nqduan.id.vn/api/video?category=vdgirl",
        "https://api.yunmge.com/api/avideo",
    ]
    random.shuffle(apis)
    for api in apis:
        try:
            r = requests.get(api, timeout=12, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            data = r.json()
            if isinstance(data, dict) and data.get("data"):
                d = data["data"]
                if isinstance(d, dict) and d.get("url"):
                    return d["url"]
                if isinstance(d, list) and d:
                    item = random.choice(d)
                    if isinstance(item, str):
                        return item
                    return item.get("url") or item.get("video_url") or item.get("link")
            video_list = data if isinstance(data, list) else (data.get("data", []) if isinstance(data, dict) else [])
            if video_list:
                item = random.choice(video_list)
                if isinstance(item, str):
                    return item
                return item.get("url") or item.get("video_url") or item.get("link")
        except Exception as e:
            print(f"[vdsex] {api} lỗi: {e}")
            continue
    return None
def VdsexCommand(self, message, data, userId, threadId, thread_type):
    try:
        self.replyMessageStyle("🔥 Đang lấy video sexy...", data, threadId, thread_type, color="yl")
        video_url = get_sexy_video()
        if not video_url:
            self.replyMessageStyle("❌ Không tìm thấy video!", data, threadId, thread_type, color="r")
            return
        thumb = "https://i.imgur.com/3QZ8Z9L.png"
        duration = 15000
        try:
            self.sendRemoteVideo(
                video_url,
                thumb,
                duration,
                threadId,
                thread_type,
                width=720,
                height=1280,
                message=Message(text="🔥 Video Sexy"),
                ttl=0
            )
            return
        except Exception as e1:
            print(f"[vdsex] sendRemoteVideo: {e1}")
        try:
            self.sendRemoteVideo(video_url, thumb, duration, threadId, thread_type)
            return
        except Exception as e2:
            print(f"[vdsex] sendRemoteVideo2: {e2}")
        self.replyMessageStyle(
            f"🔥 Không gửi được file.\n🔗 {video_url}",
            data, threadId, thread_type, color="yl"
        )
    except Exception as e:
        self.replyMessageStyle(f"❌ Lỗi: {e}", data, threadId, thread_type, color="r")
dependencies = {
    "name": "vdsex",
    "permission": 4,
    "cooldown": 8,
    "description": "Gửi video sexy ngẫu nhiên",
    "alias": ["vd18", "sexvd"],
    "main": VdsexCommand,
}