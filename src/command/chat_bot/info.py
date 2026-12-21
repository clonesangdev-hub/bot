import os
import time
from app.core.index import *
from app.core.compat import *
from functions.services.artistcore.infoCard import CreateUserInfoCard
CACHE_PATH = "modules/cache"
def _target_uid(data, message, user_id):
    mentions = extractUids(data)
    if mentions:
        return str(mentions[0])
    quote = getattr(data, "quote", None) or getattr(message, "quote", None)
    if quote is not None:
        owner = getattr(quote, "ownerId", None)
        if owner:
            return str(owner)
    return str(user_id)
def InfoCommand(self, message, data, user_id, thread_id, thread_type):
    uid = _target_uid(data, message, user_id)
    try:
        info = self.fetchUserInfo(uid)
        changed = getattr(info, "changed_profiles", None) or {}
        profile = changed.get(str(uid))
        if not profile:
            return self.sendMFailed(f"Không tìm thấy người dùng với UID: {uid}", user_id, thread_id, thread_type)
        avatar_info = self.getAvatar(uid)
        if isinstance(avatar_info, dict):
            av = avatar_info.get("bk_full_avatar") or avatar_info.get("avatar") or avatar_info.get("thumbSrc")
            if av and not (isinstance(profile, dict)):
                try:
                    profile.avatar = av
                except Exception:
                    pass
        os.makedirs(CACHE_PATH, exist_ok=True)
        out_path = os.path.join(CACHE_PATH, f"info_card_{int(time.time())}.jpg")
        req_name = None
        req_avatar_url = None
        if str(user_id) != str(uid):
            try:
                req_av = self.getAvatar(user_id)
                req_avatar_url = (req_av or {}).get("bk_full_avatar") or (req_av or {}).get("avatar")
                req_info = self.fetchUserInfo(user_id)
                req_prof = (getattr(req_info, "changed_profiles", None) or {}).get(str(user_id))
                req_name = getattr(req_prof, "zaloName", None) or getattr(req_prof, "displayName", None) if req_prof else None
            except Exception:
                pass
        CreateUserInfoCard(out_path, profile, req_avatar_url, req_name)
        with Image_size(out_path) as (w, h):
            self.sendLocalImage(out_path, thread_id, thread_type, width=w, height=h, message=None)
        try:
            os.remove(out_path)
        except Exception:
            pass
    except Exception as e:
        self.sendMFailed(f"Không lấy được info người dùng.\n\n{e}", user_id, thread_id, thread_type)
class Image_size:
    def __init__(self, path):
        self.path = path
    def __enter__(self):
        from PIL import Image
        self._im = Image.open(self.path)
        return self._im.size
    def __exit__(self, *a):
        self._im.close()
dependencies = {
    "name":        "info",
    "permission":  0,
    "cooldown":    5,
    "description": "Xem info Zalo (bản thân / tag / trả lời tin) — card ảnh gốc",
    "alias":       ["userinfo", "inf"],
    "main":        InfoCommand,
}