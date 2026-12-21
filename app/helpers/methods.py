import os
import time as _t
from collections import OrderedDict
from api.models import *
from api import *

_LOW_MEM = bool(os.environ.get("RENDER") or os.environ.get("LOW_MEM_MODE") == "1")
_USER_CACHE_MAX = 500 if _LOW_MEM else 2000
_GROUP_CACHE_MAX = 200
_CACHE_TTL = 3600
_GROUP_TTL = 1800


class Methods:
    def _get_group_meta_cached(self, threadId: str):
        gid_key = str(threadId)
        cache = getattr(self, "_groupInfo_cache", None)
        if cache is None:
            cache = self._groupInfo_cache = OrderedDict()
        now = _t.time()
        hit = cache.get(gid_key)
        if hit and hit[1] > now:
            cache.move_to_end(gid_key)
            return hit[0]
        try:
            info = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId)
            cache[gid_key] = (info, now + _GROUP_TTL)
            cache.move_to_end(gid_key)
            while len(cache) > _GROUP_CACHE_MAX:
                cache.popitem(last=False)
            return info
        except Exception:
            cache[gid_key] = (None, now + 120)
            return None

    def warmUserNameCache(self, userId: str, name: str) -> None:
        if not name:
            return
        uid_key = str(userId)
        cache = getattr(self, "_userName_cache", None)
        if cache is None:
            cache = self._userName_cache = OrderedDict()
        now = _t.time()
        cache[uid_key] = (str(name), now + _CACHE_TTL)
        if isinstance(cache, OrderedDict):
            cache.move_to_end(uid_key)
            while len(cache) > _USER_CACHE_MAX:
                cache.popitem(last=False)
        elif len(cache) > _USER_CACHE_MAX:
            for k in list(cache.keys())[: _USER_CACHE_MAX // 2]:
                cache.pop(k, None)

    def groupInfo(self, threadId: str) -> str:
        info = self._get_group_meta_cached(threadId)
        if info is None:
            return "Null"
        try:
            return info.get("name", "Group không xác định")
        except Exception:
            return getattr(info, "name", None) or "Null"

    def getGroupTypes(self, threadId: str) -> str:
        info = self._get_group_meta_cached(threadId)
        if not info:
            return "Null"
        try:
            t = info.type if hasattr(info, "type") else info.get("type")
            return "cộng đồng" if t == 2 else "nhóm"
        except Exception:
            return "Null"

    def getGroupTypesE(self, threadId: str) -> str:
        info = self._get_group_meta_cached(threadId)
        if not info:
            return "Null"
        try:
            t = info.type if hasattr(info, "type") else info.get("type")
            return "community" if t == 2 else "group"
        except Exception:
            return "Null"

    def userName(self, userId: str) -> str:
        uid_key = str(userId)
        cache = getattr(self, "_userName_cache", None)
        if cache is None:
            cache = self._userName_cache = OrderedDict()
        now = _t.time()
        hit = cache.get(uid_key)
        if hit and hit[1] > now:
            if isinstance(cache, OrderedDict):
                cache.move_to_end(uid_key)
            return hit[0]
        if len(cache) >= _USER_CACHE_MAX:
            if isinstance(cache, OrderedDict):
                for _ in range(max(1, _USER_CACHE_MAX // 2)):
                    if not cache:
                        break
                    cache.popitem(last=False)
            else:
                for k in list(cache.keys())[: max(1, _USER_CACHE_MAX // 2)]:
                    cache.pop(k, None)
        try:
            info = self.fetchUserInfo(userId)
            profile = (getattr(info, "changed_profiles", None) or {}).get(uid_key) or {}
            name = profile.get("zaloName", "Người dùng không xác định")
            cache[uid_key] = (name, now + _CACHE_TTL)
            return name
        except Exception as e:
            cache[uid_key] = ("Null", now + 300)
            seen = getattr(self, "_username_err_seen", None)
            if seen is None:
                seen = self._username_err_seen = set()
            if uid_key not in seen:
                seen.add(uid_key)
                logger.errorw(f"Lỗi khi lấy thông tin người dùng {userId}: {e}")
            return "Null"

    def get_platform(self, data) -> str:
        try:
            if data.msgType == "chat.reaction":
                return
            raw = data if isinstance(data, dict) else data.__dict__
            platform_type = raw.get("paramsExt", {}).get("platformType")
            return {
                0: "App",
                1: "Web",
                2: "PC"
            }.get(platform_type, "Null")
        except Exception:
            return
