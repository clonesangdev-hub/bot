import json
import os
import time
import threading
from collections import OrderedDict
from ..util import utilzone
from ..app import appstate
from ..models import *

_FETCH_CACHE_DISABLED = os.environ.get("DISABLE_FETCH_CACHE") == "1"
_FETCH_CACHE_LOCK = threading.Lock()
_USER_FETCH_TTL = 120
_GROUP_FETCH_TTL = 120
_USER_FETCH_MAX = 150
_GROUP_FETCH_MAX = 100
class FetchAPi:
    def fetchAccountInfo(self):
        params = {
            "params": self._encode({
                "avatar_size": 120,
                "imei": self._imei
            }),
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "os": 8,
            "browser": 0
        }
        response = self._get("https://tt-profile-wpa.chat.zalo.me/api/social/profile/me-v2", params=params)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("error_code") == 0 else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return User.fromDict(results, None)
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def fetchPhoneNumber(self, phoneNumber, language="vi"):
        _p = str(phoneNumber).strip().lstrip("+").replace(" ", "").replace("-", "")
        if _p.startswith("84"):
            phone = _p
        elif _p.startswith("0"):
            phone = "84" + _p[1:]
        else:
            phone = "84" + _p
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "params": self._encode({
                "phone": phone,
                "avatar_size": 240,
                "language": language,
                "imei": self._imei,
                "reqSrc": 85
            })
        }
        response = self._get("https://tt-friend-wpa.chat.zalo.me/api/friend/profile/get", params=params)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("error_code") == 0 else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return User.fromDict(results, None)
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def fetchUserInfo(self, userId):
        is_scalar = not isinstance(userId, (list, tuple, set, dict))
        cache_key = str(userId) if is_scalar else None
        if is_scalar and not _FETCH_CACHE_DISABLED:
            with _FETCH_CACHE_LOCK:
                cache = getattr(self, "_fetch_user_cache", None)
                if cache is None:
                    cache = self._fetch_user_cache = OrderedDict()
                hit = cache.get(cache_key)
                if hit and hit[1] > time.time():
                    cache.move_to_end(cache_key)
                    return hit[0]
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        }
        payload = {
            "params": {
                "phonebook_version": int(utilzone.now() / 1000),
                "friend_pversion_map": [],
                "avatar_size": 120,
                "language": "vi",
                "show_online_status": 1,
                "imei": self._imei
            }
        }
        if isinstance(userId, list):
            for i in range(len(userId)):
                userId[i] = str(userId[i]) + "_0"
            payload["params"]["friend_pversion_map"] = userId
        else:
            payload["params"]["friend_pversion_map"].append(str(userId) + "_0")
        payload["params"] = self._encode(payload["params"])
        response = self._post("https://tt-profile-wpa.chat.zalo.me/api/social/friend/getprofiles/v2", params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("error_code") == 0 else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            obj = User.fromDict(results, None)
            if is_scalar and not _FETCH_CACHE_DISABLED and not (isinstance(results, dict) and results.get("error_code")):
                with _FETCH_CACHE_LOCK:
                    cache = getattr(self, "_fetch_user_cache", None)
                    if cache is None:
                        cache = self._fetch_user_cache = OrderedDict()
                    cache[cache_key] = (obj, time.time() + _USER_FETCH_TTL)
                    cache.move_to_end(cache_key)
                    while len(cache) > _USER_FETCH_MAX:
                        cache.popitem(last=False)
            return obj
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def fetchGroupInfo(self, groupId):
        is_scalar = not isinstance(groupId, (list, tuple, set, dict))
        cache_key = str(groupId) if is_scalar else None
        if is_scalar and not _FETCH_CACHE_DISABLED:
            with _FETCH_CACHE_LOCK:
                cache = getattr(self, "_fetch_group_cache", None)
                if cache is None:
                    cache = self._fetch_group_cache = OrderedDict()
                hit = cache.get(cache_key)
                if hit and hit[1] > time.time():
                    cache.move_to_end(cache_key)
                    return hit[0]
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        }
        payload = {
            "params": {
                "gridVerMap": {}
            }
        }
        if isinstance(groupId, dict):
            for i in groupId:
                payload["params"]["gridVerMap"][str(i)] = 0
        else:
            payload["params"]["gridVerMap"][str(groupId)] = 0
        payload["params"]["gridVerMap"] = json.dumps(payload["params"]["gridVerMap"])
        payload["params"] = self._encode(payload["params"])
        response = self._post("https://tt-group-wpa.chat.zalo.me/api/group/getmg-v2", params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("error_code") == 0 else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            obj = Group.fromDict(results, None)
            if is_scalar and not _FETCH_CACHE_DISABLED and not (isinstance(results, dict) and results.get("error_code")):
                with _FETCH_CACHE_LOCK:
                    cache = getattr(self, "_fetch_group_cache", None)
                    if cache is None:
                        cache = self._fetch_group_cache = OrderedDict()
                    cache[cache_key] = (obj, time.time() + _GROUP_FETCH_TTL)
                    cache.move_to_end(cache_key)
                    while len(cache) > _GROUP_FETCH_MAX:
                        cache.popitem(last=False)
            return obj
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def fetchAllFriends(self):
        params = {
            "params": self._encode({
                "incInvalid": 0,
                "page": 1,
                "count": 20000,
                "avatar_size": 120,
                "actiontime": 0
            }),
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        response = self._get("https://profile-wpa.chat.zalo.me/api/social/friend/getfriends", params=params)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            datas = []
            if results.get("data"):
                for data in results.get("data"):
                    datas.append(User(**data))
            return datas
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def fetchAllGroups(self):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        }
        response = self._get("https://tt-group-wpa.chat.zalo.me/api/group/getlg/v4", params=params)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("error_code") == 0 else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return Group.fromDict(results, None)
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")