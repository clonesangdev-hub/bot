import json
import time
from app.core.index import *
def _now_ms():
    return int(time.time() * 1000)
def _raise_from(data):
    raise ZaloAPIException(
        f"Error #{data.get('error_code')} when sending requests: "
        f"{data.get('error_message') or data.get('data')}"
    )
def _unwrap(self, data):
    if data.get("error_code") == 0 and data.get("data"):
        r = self._decode(data["data"]) if isinstance(data["data"], str) else data["data"]
        if isinstance(r, dict) and r.get("error_code") not in (None, 0):
            return r.get("data") if r.get("error_code") == 0 else r
        return r.get("data") if isinstance(r, dict) and r.get("data") else r
    _raise_from(data)
def getOnlineStatus(self, userId):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"uid": str(userId), "conv_type": 1, "imei": self._imei})
    }
    data = self._post("https://tt-profile-wpa.chat.zalo.me/api/social/profile/lastOnline", params=params).json()
    return _unwrap(self, data)
def getUserByPhone(self, phoneNumber):
    phone = str(phoneNumber or "")
    if phone.startswith("0"):
        phone = "84" + phone[1:]
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "phone": phone, "avatar_size": 240, "language": "vi",
            "imei": self._imei, "reqSrc": 40,
        })
    }
    data = self._post("https://tt-friend-wpa.chat.zalo.me/api/friend/profile/get", params=params).json()
    return _unwrap(self, data)
def getUserByUsername(self, username):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"user_name": str(username or ""), "avatar_size": 240})
    }
    data = self._post("https://tt-friend-wpa.chat.zalo.me/api/friend/search/by-user-name", params=params).json()
    return _unwrap(self, data)
def getRecommendedFriends(self):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"imei": self._imei})
    }
    data = self._post("https://tt-friend-wpa.chat.zalo.me/api/friend/recommendsv2/list", params=params).json()
    return _unwrap(self, data)
def getFriendRequestedList(self):
    params = {"zpw_ver": 667, "zpw_type": self.apiLogintype, "imei": self._imei}
    data = self._get("https://tt-friend-wpa.chat.zalo.me/api/friend/recommendsv2/list", params=params).json()
    if data.get("error_code") == 0 and data.get("data"):
        r = self._decode(data["data"]) if isinstance(data["data"], str) else data["data"]
        return r.get("data") if isinstance(r, dict) and r.get("data") else r
    _raise_from(data)
def getQRProfileUser(self, userIds):
    ids = userIds if isinstance(userIds, list) else [userIds]
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"fids": [str(x) for x in ids]})
    }
    data = self._post("https://tt-friend-wpa.chat.zalo.me/api/friend/mget-qr", params=params).json()
    return _unwrap(self, data)
def getStickersByKeyword(self, keyword):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"keyword": str(keyword or ""), "gif": 1, "guggy": 0, "imei": self._imei})
    }
    data = self._post("https://tt-sticker-wpa.chat.zalo.me/api/message/sticker/suggest/stickers", params=params).json()
    return _unwrap(self, data)
def getStickerCategoryDetail(self, categoryId):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"cid": int(categoryId or 0)})
    }
    data = self._post("https://tt-sticker-wpa.chat.zalo.me/api/message/sticker/category/sticker_detail", params=params).json()
    return _unwrap(self, data)
def getPersonalizedStickerList(self):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"imei": self._imei})
    }
    data = self._post("https://tt-sticker-wpa.chat.zalo.me/api/message/sticker/personalized/list", params=params).json()
    return _unwrap(self, data)
def getStickerListKeyWords(self):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"imei": self._imei})
    }
    data = self._post("https://tt-sticker-wpa.chat.zalo.me/api/message/sticker/suggest/keywords", params=params).json()
    return _unwrap(self, data)
def getTenorToStickerMap(self, keyword):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"keyword": str(keyword or ""), "gif": 1, "guggy": 0, "imei": self._imei})
    }
    data = self._post("https://tt-sticker-wpa.chat.zalo.me/api/message/sticker/tenor/mapping", params=params).json()
    return _unwrap(self, data)
def getGroupInfoByLink(self, link):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "link": str(link or ""), "avatar_size": 120,
            "member_avatar_size": 120, "mpage": 1,
        })
    }
    data = self._post("https://tt-group-wpa.chat.zalo.me/api/group/link/ginfo", params=params).json()
    return _unwrap(self, data)
def joinGroupByLink(self, link):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"link": str(link or ""), "clientLang": "vi"})
    }
    data = self._post("https://tt-group-wpa.chat.zalo.me/api/group/link/join", params=params).json()
    return _unwrap(self, data)
def getLinkGroupFromID(self, groupId):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"grid": str(groupId or ""), "imei": self._imei})
    }
    data = self._post("https://tt-group-wpa.chat.zalo.me/api/group/link/detail", params=params).json()
    return _unwrap(self, data)
def getInfoMultiGroup(self, groupIds):
    ids = groupIds if isinstance(groupIds, list) else [groupIds]
    gridVerMap = {str(gid): 0 for gid in ids}
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"gridVerMap": json.dumps(gridVerMap)})
    }
    data = self._post("https://tt-group-wpa.chat.zalo.me/api/group/getmg-v2", params=params).json()
    return _unwrap(self, data)
def getMemberInGroup(self, memberIds):
    ids = memberIds if isinstance(memberIds, list) else [memberIds]
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "friend_pversion_map": [str(x) if str(x).endswith("_0") else f"{x}_0" for x in ids]
        })
    }
    data = self._post("https://tt-profile-wpa.chat.zalo.me/api/social/group/members", params=params).json()
    return _unwrap(self, data)
def getRecentMessage(self, groupId, globalMsgId=10000000000000000, count=50):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "groupId": str(groupId), "globalMsgId": int(globalMsgId), "count": int(count),
            "msgIds": [], "imei": self._imei, "src": 1,
        }),
        "nretry": 0,
    }
    data = self._post("https://tt-group-cm.chat.zalo.me/api/cm/getrecentv2", params=params).json()
    return _unwrap(self, data)
def addQuickMessage(self, keyword, title, media=None):
    p = {
        "keyword": str(keyword or ""),
        "message": {"title": str(title or ""), "params": ""},
        "type": 1 if media else 0,
        "imei": self._imei,
    }
    if media and isinstance(media, dict):
        p["media"] = {"items": [{
            "type": 0,
            "photoId": str(media.get("photoId", "") or ""),
            "title": str(media.get("title", "") or ""),
            "width": str(media.get("width", "") or ""),
            "height": str(media.get("height", "") or ""),
            "previewThumb": str(media.get("previewThumb", "") or media.get("thumbUrl", "") or ""),
            "rawUrl": str(media.get("rawUrl", "") or media.get("normalUrl", "") or media.get("hdUrl", "") or ""),
            "thumbUrl": str(media.get("thumbUrl", "") or ""),
            "normalUrl": str(media.get("normalUrl", "") or media.get("hdUrl", "") or ""),
            "hdUrl": str(media.get("hdUrl", "") or media.get("normalUrl", "") or ""),
        }]}
    params = {"zpw_ver": 667, "zpw_type": self.apiLogintype, "params": self._encode(p)}
    data = self._get("https://quickmessage.chat.zalo.me/api/quickmessage/create", params=params).json()
    return _unwrap(self, data)
def addUnreadMark(self, threadId, cliMsgId, fromUid, ts, isGroup=False):
    conv = {"id": str(threadId), "cliMsgId": int(cliMsgId or 0), "fromUid": str(fromUid or ""), "ts": int(ts or 0)}
    key = "convsGroup" if isGroup else "convsUser"
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"param": json.dumps({key: [conv], "imei": self._imei})})
    }
    data = self._post("https://tt-convers-wpa.chat.zalo.me/api/conv/addUnreadMark", params=params).json()
    return _unwrap(self, data)
AutoReplyScope = {"AllUsers": 0, "SpecificUsers": 1, "AllGroups": 2, "SpecificGroups": 3}
def createAutoReply(self, content, isEnable=True, startTime=None, endTime=None, scope=0, uids=None):
    st = int(startTime or _now_ms())
    et = int(endTime or (st + 100 * 365 * 24 * 60 * 60 * 1000))
    uidsList = uids if isinstance(uids, list) else ([uids] if uids else [])
    if scope in (1, 3) and not uidsList:
        raise ZaloUserError("uids required when scope is 1 (SpecificUsers) or 3 (SpecificGroups)")
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "cliLang": "vi", "enable": bool(isEnable), "content": str(content or ""),
            "startTime": st, "endTime": et, "recurrence": ["RRULE:FREQ=DAILY;"],
            "scope": int(scope), "uids": [str(x) for x in uidsList],
        })
    }
    data = self._post("https://auto-rep-msg.chat.zalo.me/api/autoreply/create", params=params).json()
    return _unwrap(self, data)
def deleteAutoReply(self, ruleId):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"cliLang": "vi", "id": str(ruleId or "")})
    }
    data = self._post("https://auto-rep-msg.chat.zalo.me/api/autoreply/delete", params=params).json()
    return _unwrap(self, data)
def getAutoReplyList(self):
    params = {"zpw_ver": 667, "zpw_type": self.apiLogintype, "version": 0, "cliLang": "vi"}
    data = self._get("https://auto-rep-msg.chat.zalo.me/api/autoreply/list", params=params).json()
    if data.get("error_code") == 0 and data.get("data"):
        r = self._decode(data["data"]) if isinstance(data["data"], str) else data["data"]
        return r.get("data") if isinstance(r, dict) and r.get("data") else r
    _raise_from(data)
ReminderRepeatMode = {"None": 0, "Daily": 1, "Weekly": 2, "Monthly": 3, "Yearly": 4}
def createReminder(self, title, threadId, type, emoji="⏰", startTime=None, repeat=0):
    st = int(startTime or _now_ms())
    if type == ThreadType.USER:
        p = {
            "objectData": json.dumps({
                "toUid": str(threadId), "type": 0, "color": -16245706,
                "emoji": str(emoji or "⏰"), "startTime": st, "duration": -1,
                "params": {"title": str(title or "")}, "needPin": False,
                "repeat": int(repeat or 0), "creatorUid": str(getattr(self, "uid", "") or ""), "src": 1,
            }),
            "imei": self._imei,
        }
        url = "https://groupboard-wpa.chat.zalo.me/api/board/oneone/create"
    elif type == ThreadType.GROUP:
        p = {
            "grid": str(threadId), "type": 0, "color": -16245706,
            "emoji": str(emoji or "⏰"), "startTime": st, "duration": -1,
            "params": json.dumps({"title": str(title or "")}),
            "repeat": int(repeat or 0), "src": 1, "imei": self._imei, "pinAct": 0,
        }
        url = "https://groupboard-wpa.chat.zalo.me/api/board/topic/createv2"
    else:
        raise ZaloUserError("Thread type is invalid")
    params = {"zpw_ver": 667, "zpw_type": self.apiLogintype}
    data = self._post(url, params=params, data={"params": self._encode(p)}).json()
    return _unwrap(self, data)
def sendToDo(self, message, content, assignees, dueDate=-1, description=""):
    threadId = str(getattr(message, "threadId", "") or "")
    isGroup = str(getattr(getattr(message, "type", None), "value", "") or "").lower() == "group"
    cliMsgId_holder = getattr(message, "data", None)
    cliMsgId = getattr(cliMsgId_holder, "cliMsgId", None) if cliMsgId_holder else None
    msgId_holder = getattr(message, "data", None)
    msgId = getattr(msgId_holder, "msgId", None) if msgId_holder else None
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "assignees": json.dumps([int(x) for x in (assignees if isinstance(assignees, list) else [assignees])]),
            "dueDate": int(dueDate or -1),
            "content": str(content or ""),
            "description": str(description or ""),
            "extra": json.dumps({
                "msgId": msgId, "toUid": threadId, "isGroup": bool(isGroup),
                "cliMsgId": cliMsgId, "msgType": 1, "mention": [],
                "ownerMsgUId": getattr(self, "uid", None), "message": str(content or ""),
            }),
            "dateDefaultType": 0, "status": -1, "watchers": "[]",
            "schedule": None, "src": 5, "imei": self._imei,
        })
    }
    data = self._post("https://board-wpa.chat.zalo.me/api/board/personal/todo/create", params=params).json()
    return _unwrap(self, data)
def deleteChat(self, threadId, type, cliMsgId=None, ownerId=None, globalMsgId=None, onlyMe=True):
    params = {"zpw_ver": 667, "zpw_type": self.apiLogintype}
    clientId = int(cliMsgId or _now_ms())
    owner = str(ownerId or self.uid)
    conver = {"ownerId": owner, "cliMsgId": clientId, "globalMsgId": int(globalMsgId or 0)}
    payloadParams = {"cliMsgId": clientId, "conver": conver, "onlyMe": 1 if onlyMe else 0, "imei": self._imei}
    if type == ThreadType.USER:
        url = "https://tt-chat-wpa.chat.zalo.me/api/message/deleteconver"
        payloadParams["toid"] = str(threadId)
    elif type == ThreadType.GROUP:
        url = "https://tt-group-wpa.chat.zalo.me/api/group/deleteconver"
        payloadParams["grid"] = str(threadId)
    else:
        raise ZaloUserError("Thread type is invalid")
    data = self._post(url, params=params, data={"params": self._encode(payloadParams)}).json()
    return _unwrap(self, data)
def parseLink(self, link):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({"link": str(link or ""), "version": 1, "imei": self._imei})
    }
    data = self._post("https://tt-files-wpa.chat.zalo.me/api/message/parselink", params=params).json()
    return _unwrap(self, data)
def updateProfile(self, name, dob, gender, desc="", cate="", addr="", website="", email=""):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "profile": json.dumps({"name": str(name or ""), "dob": str(dob or ""), "gender": int(gender or 0)}),
            "biz": json.dumps({
                "desc": str(desc or ""), "cate": str(cate or ""), "addr": str(addr or ""),
                "website": str(website or ""), "email": str(email or ""),
            }),
            "language": "vi",
        })
    }
    data = self._post("https://tt-profile-wpa.chat.zalo.me/api/social/profile/update", params=params).json()
    return _unwrap(self, data)
UpdateSettingsType = {
    "ViewBirthday": "view_birthday",
    "ShowOnlineStatus": "show_online_status",
    "DisplaySeenStatus": "display_seen_status",
    "ReceiveMessage": "receive_message",
    "AcceptCall": "accept_stranger_call",
    "AddFriendViaPhone": "add_friend_via_phone",
    "AddFriendViaQR": "add_friend_via_qr",
    "AddFriendViaGroup": "add_friend_via_group",
    "AddFriendViaContact": "add_friend_via_contact",
    "DisplayOnRecommendFriend": "display_on_recommend_friend",
    "ArchivedChat": "archivedChatStatus",
    "QuickMessage": "quickMessageStatus",
}
def updateSettings(self, settingType, value):
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({str(settingType): int(value)})
    }
    data = self._get("https://wpa.chat.zalo.me/api/setting/update", params=params).json()
    if data.get("error_code") == 0 and data.get("data"):
        r = self._decode(data["data"]) if isinstance(data["data"], str) else data["data"]
        return r.get("data") if isinstance(r, dict) and r.get("data") else r
    _raise_from(data)
def checkImageDirty(self, imageUrl):
    import requests as _req
    r = _req.get(str(imageUrl or ""), timeout=30)
    r.raise_for_status()
    resp = self._post("https://api.zalo.ai/v1/dirtycontent/filter", files={"img_bytes": r.content})
    if resp.status_code in (401, 403):
        raise ZaloAPIException(
            "Tài khoản Zalo hiện tại KHÔNG có quyền dùng Zalo AI "
            "(dirtycontent/filter). Đây là dịch vụ riêng của Zalo AI "
            "Platform, cần tài khoản Zalo Business/Developer đã được cấp "
            f"quyền — không liên quan tới lỗi code. (HTTP {resp.status_code})"
        )
    data = resp.json()
    if isinstance(data, dict) and data.get("error_code") not in (None, 0):
        raise ZaloAPIException(
            f"Zalo AI từ chối yêu cầu (error_code={data.get('error_code')}): "
            f"{data.get('error_message') or data.get('data') or 'Không có quyền dùng Zalo AI với tài khoản này.'}"
        )
    if isinstance(data, dict) and data.get("data") is not None:
        return data["data"]
    return data
def setPinnedConversations(self, pinned, threadId, type):
    ids = threadId if isinstance(threadId, list) else [threadId]
    prefix = "g" if type == ThreadType.GROUP else "u"
    params = {
        "zpw_ver": 667, "zpw_type": self.apiLogintype,
        "params": self._encode({
            "actionType": 1 if pinned else 2,
            "conversations": [f"{prefix}{str(tid)}" for tid in ids],
        })
    }
    data = self._post("https://tt-convers-wpa.chat.zalo.me/api/pinconvers/updatev2", params=params).json()
    return _unwrap(self, data)
def uploadThumbnail(self, filePath, threadId, type):
    params = {"zpw_ver": 667, "zpw_type": self.apiLogintype}
    clientId = _now_ms()
    payloadParams = {"clientId": clientId, "imei": self._imei}
    if type == ThreadType.USER:
        url = "https://tt-files-wpa.chat.zalo.me/api/message/upthumb"
        payloadParams["toid"] = str(threadId)
    elif type == ThreadType.GROUP:
        url = "https://tt-files-wpa.chat.zalo.me/api/group/upthumb"
        payloadParams["grid"] = str(threadId)
    else:
        raise ZaloUserError("Thread type is invalid")
    with open(filePath, "rb") as f:
        fileContent = f.read()
    import os as _os
    data = self._post(url, params=params, files={"fileContent": (_os.path.basename(filePath), fileContent, "image/png")}).json()
    if data.get("error_code") == 0 and data.get("data"):
        r = self._decode(data["data"])
        r = r.get("data") if r.get("error_code") == 0 else r
        if isinstance(r, dict):
            r["clientId"] = clientId
        return r
    _raise_from(data)
def sendMessageForward(self, message, threadId, type, ttl=0):
    if isinstance(message, str):
        content = message
    else:
        content = (
            getattr(message, "text", None)
            or getattr(message, "msg", None)
            or getattr(getattr(message, "data", None), "content", None)
            or str(message or "")
        )
    content = str(content or "").strip()
    if not content:
        raise ZaloUserError("Missing message content for forward")
    clientId = str(_now_ms())
    msgInfo = json.dumps({"message": content})
    decorLog = json.dumps(None)
    is_group = type == ThreadType.GROUP or str(getattr(type, "name", type)).upper() in ("GROUP", "1")
    if is_group:
        url = "https://tt-files-wpa.chat.zalo.me/api/group/mforward"
        body = {
            "grids": [{"clientId": clientId, "grid": str(threadId), "ttl": int(ttl or 0)}],
            "ttl": int(ttl or 0),
            "msgType": "1",
            "totalIds": 1,
            "msgInfo": msgInfo,
            "decorLog": decorLog,
        }
    else:
        url = "https://tt-files-wpa.chat.zalo.me/api/message/mforward"
        body = {
            "toIds": [{"clientId": clientId, "toUid": str(threadId), "ttl": int(ttl or 0)}],
            "imei": self._imei,
            "ttl": int(ttl or 0),
            "msgType": "1",
            "totalIds": 1,
            "msgInfo": msgInfo,
            "decorLog": decorLog,
        }
    params = {
        "zpw_ver": 667,
        "zpw_type": self.apiLogintype,
        "params": self._encode(body),
    }
    data = self._post(url, params=params).json()
    return _unwrap(self, data)