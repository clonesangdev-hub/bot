from app.core.index import *
from PIL import Image
import os, hashlib, threading, random, requests
CACHE_DIR = "data/assets/cache/hon"
os.makedirs(CACHE_DIR, exist_ok=True)
GIF_LINKS = [
    "https://i.imgur.com/0rKeVFp.gif",
    "https://i.imgur.com/V4JnRiq.gif",
]
_cache_lock = threading.Lock()
def _cache_path_for(link):
    h = hashlib.md5(link.encode()).hexdigest()
    return os.path.join(CACHE_DIR, f"{h}.gif")
def _pad_to_square(path):
    try:
        im = Image.open(path)
        w, h = im.size
        if w == h:
            return
        size = max(w, h)
        pad_left = (size - w) // 2
        pad_top = (size - h) // 2
        frames = []
        durations = []
        try:
            n_frames = im.n_frames
        except Exception:
            n_frames = 1
        for i in range(n_frames):
            im.seek(i)
            frame = im.convert("RGBA")
            canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            canvas.paste(frame, (pad_left, pad_top))
            frames.append(canvas)
            durations.append(im.info.get("duration", 80))
        if len(frames) > 1:
            frames[0].save(
                path, "GIF", save_all=True, append_images=frames[1:],
                duration=durations, loop=0, disposal=2,
            )
        else:
            frames[0].save(path, "GIF")
    except Exception:
        pass
def _ensure_cached(link):
    cached_path = _cache_path_for(link)
    with _cache_lock:
        if os.path.exists(cached_path):
            return cached_path
        try:
            resp = requests.get(
                link, timeout=15,
                headers={"User-Agent": "Mozilla/5.0", "Accept": "image/*,*/*;q=0.8"},
            )
            if resp.status_code != 200 or not resp.content:
                return None
            with open(cached_path, "wb") as f:
                f.write(resp.content)
            _pad_to_square(cached_path)
            return cached_path
        except Exception:
            return None
def _prewarm_cache():
    for link in GIF_LINKS:
        try:
            _ensure_cached(link)
        except Exception:
            pass
threading.Thread(target=_prewarm_cache, daemon=True).start()
def honCommand(self, message, data, userId, threadId, thread_type):
    mentions = data.get("mentions") or []
    if not mentions:
        self.replyMessageStyle("❌ Bạn cần tag người muốn hôn!", data, threadId, thread_type, color="r", title="ERROR", userId=userId)
        return
    receiver_id = mentions[0].get("uid")
    random_link = random.choice(GIF_LINKS)
    name = "Người này"
    try:
        user_info = self.fetchUserInfo(receiver_id)
        profile = user_info.get("changed_profiles", {}).get(receiver_id) if user_info else None
        if profile and profile.get("displayName"):
            name = profile["displayName"]
    except Exception:
        pass
    gif_path = _ensure_cached(random_link)
    if not gif_path:
        self.replyMessageStyle("❌ Không tải được ảnh, thử lại sau!", data, threadId, thread_type, color="r", title="ERROR", userId=userId)
        return
    msg = f"💋 {name} vừa được hôn nhẹ một cái~"
    try:
        self.sendLocalImage(
            imagePath=gif_path,
            message=Message(text=msg, mentions=[{"uid": receiver_id, "pos": msg.index(name), "len": len(name)}]),
            threadId=threadId,
            type=thread_type,
        )
    except Exception:
        pass
dependencies = {
    "name": "hon",
    "aliases": ["hôn", "kiss"],
    "version": "1.0.0",
    "role": 0,
    "author": "ksksj",
    "description": "hôn người bạn tag",
    "category": "Hành động",
    "usage": "hon [@tag]",
    "cooldowns": 2,
    "onCommand": honCommand,
}