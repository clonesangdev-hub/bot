import os
import time
import json
import requests
from PIL import Image
from app.core.index import *
from app.core.compat import *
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
def fetch_avatar_hd(this, userId, avatar_size=640):
    params = {"zpw_ver": 645, "zpw_type": this.apiLogintype}
    p = {"fid": str(userId), "imei": this._imei, "avatar_size": int(avatar_size)}
    payload = {"params": this._encode(p)}
    resp = this._post(
        "https://tt-profile-wpa.chat.zalo.me/api/social/profile/avatar",
        params=params, data=payload,
    )
    data = resp.json()
    if data.get("error_code") != 0:
        return None
    d = data.get("data")
    if isinstance(d, str):
        r = this._decode(d) or {}
        result = r.get("data") if r.get("error_code") == 0 else r
    elif isinstance(d, dict):
        result = d
    else:
        result = {}
    if not result:
        return None
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except Exception:
            return None
    avatar = (
        result.get("bk_full_avatar")
        or result.get("avatar")
        or result.get("thumbSrc")
    )
    if avatar and avatar.startswith("//"):
        avatar = "https:" + avatar
    return avatar
def handle_pfp(this, message, data, userId, threadId, type):
    try:
        target_uid = get_uid(this, data, userId)
        avatar_url = None
        try:
            avatar_url = fetch_avatar_hd(this, target_uid, avatar_size=640)
        except Exception as e:
            print(f"[av] fetch_avatar_hd lỗi: {e}")
        if not avatar_url:
            avatar_info = this.getAvatar(target_uid, avatarSize=1200)
            if isinstance(avatar_info, dict):
                avatar_url = (
                    avatar_info.get("bk_full_avatar")
                    or avatar_info.get("avatar")
                    or avatar_info.get("thumbSrc")
                )
        if not avatar_url:
            return this.sendMFailed("Không tìm thấy avatar", userId, threadId, type)
        timestamp = int(time.time() * 1000)
        cache_dir = os.path.join(os.getcwd(), "assets", "cache")
        os.makedirs(cache_dir, exist_ok=True)
        pfp_path = os.path.join(cache_dir, f"pfp_{timestamp}.jpg")
        try:
            r = requests.get(avatar_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                return this.sendMFailed("Tải avatar thất bại", userId, threadId, type)
            with open(pfp_path, "wb") as f:
                f.write(r.content)
        except Exception:
            return this.sendMFailed("Tải avatar thất bại", userId, threadId, type)
        try:
            with Image.open(pfp_path) as im:
                w, h = im.size
            this.sendLocalImage(pfp_path, threadId, type, width=w, height=h)
        except Exception as e:
            print(f"[av] Gửi ảnh lỗi: {e}")
            this.sendMFailed(f"Gửi ảnh lỗi: {e}", userId, threadId, type)
        if os.path.exists(pfp_path):
            try:
                os.remove(pfp_path)
            except Exception:
                pass
    except Exception as e:
        print(f"[av] Lỗi: {e}")
        try:
            this.sendMFailed(f"Failed: {e}", userId, threadId, type)
        except Exception as e2:
            print(f"[av] sendMFailed cũng lỗi: {e2}")
dependencies = {
    "name": "av",
    "permission": 0,
    "description": "Lấy avatar chất lượng cao nhất (full size) của người tag/reply",
    "cooldown": 5,
    "alias": ["avfull", "avhq"],
    "main": handle_pfp,
}