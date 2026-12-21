from app.core.index import *
from api.app.apiclient import ZaloAPI
from api.util.Enum import PermissionLevel
def t(self, text):
    return text
def _perm_level(self, userId, threadId=""):
    try:
        return int(self.permissionLevel(str(userId), threadId or ""))
    except Exception:
        return 0
def isAdminRoot(self, userId, threadId=""):
    return _perm_level(self, userId, threadId) >= PermissionLevel.ROOT_OWNER.value
def isAdminHigh(self, userId, threadId=""):
    return _perm_level(self, userId, threadId) >= PermissionLevel.HIGH_ADMIN.value
def isAdminBot(self, userId, threadId=""):
    return _perm_level(self, userId, threadId) >= PermissionLevel.BOT_ADMIN.value
def isDeveloper(self, userId, threadId=""):
    return _perm_level(self, userId, threadId) >= PermissionLevel.DEVELOPER.value
def isAdminDev(self, userId, threadId=""):
    return _perm_level(self, userId, threadId) >= PermissionLevel.DEVELOPER.value
def isAdmin(self, userId, threadId=""):
    return _perm_level(self, userId, threadId) >= PermissionLevel.BOT_ADMIN.value
def sendMWarning(self, msg, userId, threadId, threadType, data=None):
    if data is not None:
        return self.replyMessageStyle(msg, data, threadId, threadType,
                                       color="yl", title="WARNING", userId=userId)
    return self.sendMessageStyle(msg, threadId, threadType,
                                 color="yl", title="WARNING", userId=userId)
def sendMSuccess(self, msg, userId, threadId, threadType, data=None):
    if data is not None:
        return self.replyMessageStyle(msg, data, threadId, threadType,
                                       color="gr", title="SUCCESS", userId=userId)
    return self.sendMessageStyle(msg, threadId, threadType,
                                 color="gr", title="SUCCESS", userId=userId)
def sendMFailed(self, msg, userId, threadId, threadType, data=None):
    if data is not None:
        return self.replyMessageStyle(msg, data, threadId, threadType,
                                       color="r", title="ERROR", userId=userId)
    return self.sendMessageStyle(msg, threadId, threadType,
                                 color="r", title="ERROR", userId=userId)
def getAvatar(self, uid, avatarSize=None):
    try:
        info = self.fetchUserInfo(uid)
        profile = info.changed_profiles.get(str(uid), {}) if hasattr(info, "changed_profiles") else {}
        avatar = (profile.get("avatar") if isinstance(profile, dict) else getattr(profile, "avatar", None)) or ""
        if avatar.startswith("//"):
            avatar = "https:" + avatar
        return {"bk_full_avatar": avatar, "avatar": avatar, "thumbSrc": avatar}
    except Exception:
        return None
def uploadAttachment(self, file_path, thread_id, thread_type):
    try:
        result = self._uploadImage(file_path, thread_id, thread_type)
        url = None
        if isinstance(result, dict):
            url = result.get("normalUrl") or result.get("hdUrl") or result.get("thumbUrl")
        if not url:
            print(f"[uploadAttachment] KHÔNG TÌM THẤY URL. result = {result!r}")
        return {"fileUrl": url}
    except Exception as e:
        import traceback
        print(f"[uploadAttachment] LỖI: {e}")
        traceback.print_exc()
        return {"fileUrl": None}
def sendMultiImage(self, urls, threadId, threadType):
    import os as _os, time as _time, requests as _requests
    for url in urls or []:
        if not url:
            continue
        try:
            if url.startswith("//"):
                url = "https:" + url
            path = f"modules/cache/mimg_{int(_time.time()*1000)}.jpg"
            _os.makedirs(_os.path.dirname(path), exist_ok=True)
            r = _requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
            self.sendLocalImage(path, threadId, threadType, message=None)
            try:
                _os.remove(path)
            except Exception:
                pass
        except Exception:
            continue
def sendFile(self, fileUrl, threadId, threadType, fileName="default", local_path=None, **kwargs):
    return self.sendRemoteFile(fileUrl, threadId, threadType, fileName=fileName, local_path=local_path)
def uploadImage(self, imagePath, threadId, threadType):
    return self._uploadImage(imagePath, threadId, threadType)
for _fn in (t, sendMWarning, sendMSuccess, sendMFailed, getAvatar, uploadAttachment, sendMultiImage, sendFile, uploadImage,
            isAdminRoot, isAdminHigh, isAdminBot, isDeveloper, isAdminDev, isAdmin):
    if not hasattr(ZaloAPI, _fn.__name__):
        setattr(ZaloAPI, _fn.__name__, _fn)