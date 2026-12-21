import os
import re
import time
import requests
from PIL import Image
from app.core.index import *
from app.core.compat import *
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def get_uid(this, data, userId):
    uids = extractUids(data) or []
    if uids:
        return uids[0]
    quote = getattr(data, "quote", None)
    if quote:
        ownerId = getattr(quote, "ownerId", None)
        if ownerId:
            return str(ownerId)
    return userId
def enhance_zalo_url(url):
    url = str(url or "").strip()
    if not url.startswith("http"):
        return url
    base = url.split("?")[0]
    enhanced = re.sub(r"/w\d+/", "/w0/", base)
    return enhanced + "?w=1920"
def _safe_notice(this, text, userId, threadId, type, data=None, kind="warning"):
    color = "or" if kind == "warning" else "r"
    title = "CẢNH BÁO" if kind == "warning" else "LỖI"
    try:
        return this.replyMessageStyle(text, data, threadId, type, color=color, title=title, userId=userId)
    except Exception as e:
        print(f"[cover] _safe_notice: replyMessageStyle loi: {e}")
def handle_cover(this, message, data, userId, threadId, type):
    cover_path = None
    try:
        target_uid = get_uid(this, data, userId)
        profile = {}
        try:
            info = this.fetchUserInfo(target_uid)
            if info is not None:
                if hasattr(info, "changed_profiles"):
                    profile = info.changed_profiles.get(str(target_uid), {}) or {}
                elif isinstance(info, dict):
                    profile = info.get(str(target_uid), {}) or {}
        except Exception as e:
            print(f"[cover] fetchUserInfo error: {e}")
            profile = {}
        if not isinstance(profile, dict):
            profile = {}
        if not profile:
            return _safe_notice(this, "Không lấy được thông tin người dùng.", userId, threadId, type, data=data, kind="failed")
        cover_url = profile.get("cover") or profile.get("coverUrl") or profile.get("bgavatar")
        if not cover_url or not str(cover_url).strip().startswith("http"):
            return _safe_notice(this, "Người này chưa có ảnh bìa.", userId, threadId, type, data=data, kind="warning")
        cover_url = enhance_zalo_url(str(cover_url).strip())
        timestamp = int(time.time() * 1000)
        cache_dir = os.path.join(os.getcwd(), "assets", "cache")
        os.makedirs(cache_dir, exist_ok=True)
        cover_path = os.path.join(cache_dir, f"cover_{timestamp}.jpg")
        try:
            r = requests.get(cover_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                orig_url = str(profile.get("cover") or "")
                if orig_url and orig_url != cover_url:
                    r = requests.get(orig_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                return _safe_notice(this, "Tải ảnh bìa thất bại.", userId, threadId, type, data=data, kind="failed")
            with open(cover_path, "wb") as f:
                f.write(r.content)
        except Exception as e:
            print(f"[cover] download error: {e}")
            return _safe_notice(this, "Tải ảnh bìa thất bại.", userId, threadId, type, data=data, kind="failed")
        with Image.open(cover_path) as im:
            width, height = im.size
        target_name = this.userName(str(target_uid))
        caption = f"@{target_name}\nẢnh bìa của {target_name}"
        mention = Mention(str(target_uid), length=_dem_utf16(f"@{target_name}"), offset=0)
        msg = Message(text=caption, mention=mention)
        this.sendLocalImage(cover_path, threadId, type, width=width, height=height, message=msg, ttl=0)
    except Exception as e:
        import traceback
        print(f"[cover] EXCEPTION: {e}")
        traceback.print_exc()
        _safe_notice(this, f"Có lỗi xảy ra: {e}", userId, threadId, type, data=data, kind="failed")
    finally:
        if cover_path and os.path.exists(cover_path):
            try:
                os.remove(cover_path)
            except Exception:
                pass
dependencies = {
    "name":        "cv",
    "permission":  0,
    "cooldown":    5,
    "description": "Gửi ảnh bìa của người được tag/reply, kèm caption tag người đó",
    "alias":       ["bia", "bianguoi"],
    "main":        handle_cover,
}