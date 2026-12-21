import json
import os
import random
import tempfile
import time
import uuid
import requests
from ..util import utilzone
_util = utilzone
from ..util.pack import *
from ..app import appstate
from ..models import *
_STYLE_MODULE_CACHE_SEND = {"module": None}
_STYLE_CANDIDATE_PATHS_SEND = [
    "src/command/chat_bot/style.py",
    "src/commands/chat_bot/style.py",
]
def _find_style_by_scan_send():
    for base in ("src", "."):
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", "node_modules", ".git")]
            if "style.py" in files:
                return os.path.abspath(os.path.join(root, "style.py"))
    return None
def _import_style_safe_send():
    if _STYLE_MODULE_CACHE_SEND["module"] is not None:
        return _STYLE_MODULE_CACHE_SEND["module"]
    import importlib.util
    found_path = None
    for rel in _STYLE_CANDIDATE_PATHS_SEND:
        if os.path.isfile(rel):
            found_path = os.path.abspath(rel)
            break
    if not found_path:
        found_path = _find_style_by_scan_send()
    if not found_path:
        return None
    try:
        spec = importlib.util.spec_from_file_location("style", found_path)
        if not spec or not spec.loader:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _STYLE_MODULE_CACHE_SEND["module"] = module
        try:
            import sys as _sys
            _sys.modules.setdefault("style", module)
        except Exception:
            pass
        return module
    except Exception:
        return None
_COLOR_TO_TITLE_KEY = {
    "gr": "SUCCESS",
    "r":  "ERROR",
    "yl": "WARNING",
    "or": "IGNORE",
}
def _build_title_styled_text(self, color, title, userId, threadType, title_size, body_size, text):
    def dem_ki_tu_utf16_units(chuoi: str) -> int:
        return len(chuoi.encode("utf-16-le")) // 2
    color_map = {"gr": "15a85f", "r": "db342e", "yl": "f7b503", "or": "f27806"}
    nl        = chr(10)
    styles    = []
    cursor    = 0
    full_text = ""
    mention   = None
    if userId is not None:
        try:
            uname = self.userName(str(userId))
        except Exception:
            uname = str(userId)
        uname_len = dem_ki_tu_utf16_units(uname)
        if threadType == ThreadType.GROUP:
            from api.util.msg import Mention as _Mention
            mention = _Mention(userId, offset=0, length=uname_len)
        full_text += uname + nl
        cursor    += uname_len + 1
    style_mod = _import_style_safe_send()
    ts_all = {}
    if style_mod is not None:
        try:
            ts_all = style_mod._ts_load(self.uid) or {}
        except Exception:
            ts_all = {}
    _bold_all   = ts_all.get("bold_all", False)
    _gc_all     = ts_all.get("gc_all", False)
    _gcv_all    = ts_all.get("gcv_all", False)
    _italic_all = ts_all.get("italic_all", False)
    if title:
        title_key = _COLOR_TO_TITLE_KEY.get((color or "").lower())
        if isinstance(title, str) and title.upper() in ("SUCCESS", "WARNING", "FAILED", "ERROR", "INFO", "IGNORE"):
            title_key = title.upper()
        applied_via_style = False
        if style_mod is not None and title_key:
            try:
                info = style_mod.get_title_style(self.uid, title_key)
                display_title = info["text"] if info["text"] else title
                tag_len = dem_ki_tu_utf16_units(display_title)
                if info.get("mix"):
                    mix_ranges = list(style_mod.build_mix_styles(
                        self.uid, display_title, start_cursor=cursor,
                        bold=info["bold"], underline=info["underline"], strike=info["strike"],
                        italic=info["italic"],
                    ))
                    styles.extend(mix_ranges)
                else:
                    tag_parts = [info["color"]]
                    if info["bold"]:
                        tag_parts.append("b")
                    tag_parts.append(f"f_{title_size}")
                    if info["underline"]:
                        tag_parts.append("u")
                    if info["strike"]:
                        tag_parts.append("s")
                    if info["italic"]:
                        tag_parts.append("i")
                    styles.append({"start": cursor, "len": tag_len, "st": ",".join(tag_parts)})
                full_text += display_title + nl
                cursor    += tag_len + 1
                applied_via_style = True
            except Exception:
                applied_via_style = False
        if not applied_via_style:
            hex_color = color_map.get((color or "").lower(), color or "ffffff")
            tag_len = dem_ki_tu_utf16_units(title)
            t_parts = [f"c_{hex_color}"]
            if _bold_all:
                t_parts.append("b")
            t_parts.append(f"f_{title_size}")
            if _gc_all or _gcv_all:
                t_parts.append("u")
            if _gcv_all:
                t_parts.append("s")
            if _italic_all:
                t_parts.append("i")
            styles.append({
                "start": cursor,
                "len":   tag_len,
                "st":    ",".join(t_parts),
            })
            full_text += title + nl
            cursor    += tag_len + 1
    body_len = dem_ki_tu_utf16_units(text)
    if body_len > 0:
        b_parts = []
        if _bold_all:
            b_parts.append("b")
        if _gc_all or _gcv_all:
            b_parts.append("u")
        if _gcv_all:
            b_parts.append("s")
        if _italic_all:
            b_parts.append("i")
        b_parts.append(f"f_{body_size}")
        styles.append({
            "start": cursor,
            "len":   body_len,
            "st":    ",".join(b_parts),
        })
        full_text += text
    return full_text, styles, mention
class SendAPi:
    def send(self, message, threadId, type=ThreadType.USER, mark_message=None, ttl=0):
        threadId = str(int(threadId) or self.uid)
        if message.mention:
            return self.sendMentionMessage(message, threadId, ttl)
        else:
            return self.sendMessage(message, threadId, type, mark_message, ttl)
    def sendMessage(
        self,
        message,
        threadId,
        threadType,
        mark_message=None,
        ttl=0
    ):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0,
        }
        clientId = utilzone.now()
        payload = {
            "params": {
                "message": message.text,
                "clientId": clientId,
                "imei": self._imei,
                "ttl": ttl,
            }
        }
        if mark_message and mark_message.lower() in ("important", "urgent"):
            payload["params"]["metaData"] = {
                "urgency": 1 if mark_message.lower() == "important" else 2
            }
        if message.style:
            payload["params"]["textProperties"] = message.style
        if message.mention:
            payload["params"]["mentionInfo"] = message.mention
        if threadType == ThreadType.USER:
            url = "https://tt-chat2-wpa.chat.zalo.me/api/message/sms"
            payload["params"]["toid"] = str(threadId)
        elif threadType == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/sendmsg"
            payload["params"]["visibility"] = 0
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException(
                    "Error #1337 when sending requests: Data is None"
                )
            results = self._decode(results)
            results = results.get("data") or results
            if isinstance(results, dict):
                results["clientId"] = clientId
            elif isinstance(results, str):
                try:
                    results = json.loads(results)
                    results["clientId"] = clientId
                except Exception:
                    raise ZaloAPIException(
                        f"Error #1337 when sending requests: {results}"
                    )
            return (
                Group.fromDict(results, None)
                if threadType == ThreadType.GROUP
                else User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(
            f"Error #{error_code} when sending requests: {error_message}"
        )
    def HAYBGI(self, message, threadId, threadType=ThreadType.GROUP, ttl=0):
        if threadType != ThreadType.GROUP:
            raise ZaloUserError("HAYBGI chi ho tro GROUP")
        return self.sendbug(message, str(threadId), threadType, ttl=ttl)
    def sendbug(self, message, threadId, threadType, clientId=None, mark_message=None, ttl=0):
        params = {"zpw_ver": 645,"zpw_type": self.apiLogintype,"nretry": 0,}
        clientId = clientId or utilzone.now()
        payload = {"params": {"message": message.text,"clientId": clientId,"imei": self._imei,"ttl": ttl,}}
        if mark_message and mark_message.lower() in ("important", "urgent"):
            payload["params"]["metaData"] = {"urgency": 1 if mark_message.lower() == "important" else 2}
        if message.style:
            payload["params"]["textProperties"] = message.style
        if message.mention:
            payload["params"]["mentionInfo"] = message.mention
        if threadType == ThreadType.USER:
            url = "https://tt-chat2-wpa.chat.zalo.me/api/message/sms"
            payload["params"]["toid"] = str(threadId)
        elif threadType == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/sendmsg"
            payload["params"]["grid"] = str(threadId)
            payload["params"]["visibility"] = 0
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException("Error #1337 when sending requests: Data is None")
            results = self._decode(results)
            results = results.get("data") or results
            if isinstance(results, dict):
                results["clientId"] = clientId
            elif isinstance(results, str):
                try:
                    results = json.loads(results)
                    results["clientId"] = clientId
                except Exception:
                    raise ZaloAPIException(f"Error #1337 when sending requests: {results}")
            return Group.fromDict(results, None) if threadType == ThreadType.GROUP else User.fromDict(results, None)
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendMessageStyle(self, message, threadId, threadType, ttl=0,
                          color=None, title=None, mention=None, userId=None):
        import json
        if isinstance(message, str):
            text      = message
            style_str = None
            mention   = mention
        else:
            text      = message.text or ""
            style_str = message.style if getattr(message, "style", None) else None
            mention   = mention if mention is not None else getattr(message, "mention", None)
        if color or title or userId is not None:
            from src.services.utils.jsonio import read_settings
            _style_cfg = read_settings(self.uid)
            title_size = _style_cfg.get("titleFontSize", 12)
            body_size  = _style_cfg.get("bodyFontSize", 11)
            full_text, styles, _built_mention = _build_title_styled_text(
                self, color, title, userId, threadType, title_size, body_size, text
            )
            if _built_mention is not None:
                mention = _built_mention
            style_str = json.dumps({"styles": styles, "ver": 0}) if styles else style_str
            text      = full_text
        from api.util.msg import Message as _Message
        msg = _Message(text=text, style=style_str, mention=mention)
        return self.send(msg, threadId, threadType, ttl=ttl)
    def replyMessageStyle(self, message,   replyMsg, threadId, threadType, ttl=0,
                          color=None, title=None, mention=None, userId=None):
        import json
        params = {"zpw_ver": 645, "zpw_type": self.apiLogintype, "nretry": 0}
        if isinstance(message, str):
            text      = message
            style_str = None
            mention   = mention
        else:
            text      = message.text or ""
            style_str = message.style if getattr(message, "style", None) else None
            mention   = mention if mention is not None else getattr(message, "mention", None)
        if color or title or userId is not None:
            from src.services.utils.jsonio import read_settings
            _style_cfg = read_settings(self.uid)
            title_size = _style_cfg.get("titleFontSize", 12)
            body_size  = _style_cfg.get("bodyFontSize", 11)
            full_text, styles, _built_mention = _build_title_styled_text(
                self, color, title, userId, threadType, title_size, body_size, text
            )
            if _built_mention is not None:
                mention = _built_mention
            style_str = json.dumps({"styles": styles, "ver": 0}) if styles else style_str
            text      = full_text
        payload = {
            "params": {
                "message": text,
                "clientId": utilzone.now(),
                "qmsgOwner": str(int(getattr(replyMsg, "uidFrom", self.uid)) or self.uid),
                "qmsgId": getattr(replyMsg, "msgId", ""),
                "qmsgCliId": getattr(replyMsg, "cliMsgId", ""),
                "qmsgType": utilzone.getClientMessageType(getattr(replyMsg, "msgType", 0)),
                "qmsg": "" if not isinstance(getattr(replyMsg, "content", ""), str) else getattr(replyMsg, "content", ""),
                "qmsgTs": getattr(replyMsg, "ts", 0),
                "qmsgAttach": json.dumps({}),
                "qmsgTTL": 0,
                "ttl": ttl
            }
        }
        if not isinstance(getattr(replyMsg, "content", None), str):
            payload["params"]["qmsg"] = ""
            payload["params"]["qmsgAttach"] = json.dumps(
                getattr(getattr(replyMsg, "content", None), "toDict", lambda: {})()
            )
        if style_str:
            payload["params"]["textProperties"] = style_str
        mention_val = mention if mention is not None else (
            getattr(message, "mention", None) if not isinstance(message, str) else None
        )
        if mention_val is not None:
            payload["params"]["mentionInfo"] = str(mention_val) if not isinstance(mention_val, str) else mention_val
        if threadType == ThreadType.USER:
            url = "https://tt-chat2-wpa.chat.zalo.me/api/message/quote"
            payload["params"]["toid"] = str(threadId)
        elif threadType == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/quote"
            payload["params"]["visibility"] = 0
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results is None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return results
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def replyMessage(
        self,
        message,
        replyMsg,
        threadId,
        threadType,
        ttl=0
    ):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0,
        }
        clientId = utilzone.now()
        payload = {
            "params": {
                "message": message.text,
                "clientId": clientId,
                "qmsgOwner": str(int(replyMsg.uidFrom) or self.uid),
                "qmsgId": replyMsg.msgId,
                "qmsgCliId": replyMsg.cliMsgId,
                "qmsgType": utilzone.getClientMessageType(replyMsg.msgType),
                "qmsg": replyMsg.content,
                "qmsgTs": replyMsg.ts,
                "qmsgAttach": json.dumps({}),
                "qmsgTTL": 0,
                "ttl": ttl,
            }
        }
        if not isinstance(replyMsg.content, str):
            payload["params"]["qmsg"] = ""
            payload["params"]["qmsgAttach"] = json.dumps(
                replyMsg.content.toDict()
            )
        if message.style:
            payload["params"]["textProperties"] = message.style
        if message.mention:
            payload["params"]["mentionInfo"] = message.mention
        if threadType == ThreadType.USER:
            url = "https://tt-chat2-wpa.chat.zalo.me/api/message/quote"
            payload["params"]["toid"] = str(threadId)
        elif threadType == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/quote"
            payload["params"]["visibility"] = 0
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException(
                    "Error #1337 when sending requests: Data is None"
                )
            results = self._decode(results)
            results = results.get("data") or results
            if isinstance(results, dict):
                results["clientId"] = clientId
            elif isinstance(results, str):
                try:
                    results = json.loads(results)
                    results["clientId"] = clientId
                except Exception:
                    raise ZaloAPIException(
                        f"Error #1337 when sending requests: {results}"
                    )
            return (
                Group.fromDict(results, None)
                if threadType == ThreadType.GROUP
                else User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(
            f"Error #{error_code} when sending requests: {error_message}"
        )
    def sendMentionMessage(self, message, groupId, ttl=0):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0,
        }
        clientId = utilzone.now()
        payload = {
            "params": {
                "grid": str(groupId),
                "message": message.text,
                "mentionInfo": message.mention,
                "clientId": clientId,
                "visibility": 0,
                "ttl": ttl,
            }
        }
        if message.style:
            payload["params"]["textProperties"] = message.style
        payload["params"] = self._encode(payload["params"])
        response = self._post(
            "https://tt-group-wpa.chat.zalo.me/api/group/mention",
            params=params,
            data=payload,
        )
        data = response.json()
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException(
                    "Error #1337 when sending requests: Data is None"
                )
            results = self._decode(results)
            results = results.get("data") or results
            if isinstance(results, dict):
                results["clientId"] = clientId
            elif isinstance(results, str):
                try:
                    results = json.loads(results)
                    results["clientId"] = clientId
                except Exception:
                    raise ZaloAPIException(
                        f"Error #1337 when sending requests: {results}"
                    )
            return Group.fromDict(results, None)
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(
            f"Error #{error_code} when sending requests: {error_message}"
        )
    def sendReaction(
        self,
        messageObject,
        reactionIcon,
        threadId,
        threadType,
        reactionType=75
    ):
        params = {
            "zpw_ver": 647,
            "zpw_type": 30,
        }
        payload = {
            "params": {
                "react_list": [
                    {
                        "message": json.dumps(
                            {
                                "rMsg": [
                                    {
                                        "gMsgID": int(messageObject.msgId),
                                        "cMsgID": int(messageObject.cliMsgId),
                                        "msgType": utilzone.getClientMessageType(
                                            messageObject.msgType
                                        ),
                                    }
                                ],
                                "rIcon": reactionIcon,
                                "rType": reactionType,
                                "source": 6,
                            }
                        ),
                        "clientId": utilzone.now(),
                    }
                ],
                "imei": self._imei,
            }
        }
        if threadType == ThreadType.USER:
            url = "https://reaction.chat.zalo.me/api/message/reaction"
            payload["params"]["toid"] = str(threadId)
        elif threadType == ThreadType.GROUP:
            url = "https://reaction.chat.zalo.me/api/group/reaction"
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException(
                    "Error #1337 when sending requests: Data is None"
                )
            results = self._decode(results)
            results = results.get("data") or results
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except Exception:
                    raise ZaloAPIException(
                        f"Error #1337 when sending requests: {results}"
                    )
            return (
                Group.fromDict(results, None)
                if threadType == ThreadType.GROUP
                else User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(
            f"Error #{error_code} when sending requests: {error_message}"
        )
    def sendMultiReaction(
        self,
        messageObject,
        reactionIcon,
        threadId,
        threadType,
        reactionType=75,
        numreact=1
    ):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
        }
        payload = {
            "params": {
                "react_list": [
                    {
                        "message": {
                            "rMsg": [],
                            "rIcon": reactionIcon,
                            "rType": reactionType,
                            "source": 6,
                        },
                        "clientId": utilzone.now(),
                    }
                ],
                "imei": self._imei,
            }
        }
        if not isinstance(messageObject, dict):
            raise ZaloUserError("Reaction type is invalid")
        for _ in range(numreact):
            payload["params"]["react_list"][0]["message"]["rMsg"].append(
                {
                    "gMsgID": int(messageObject.msgId),
                    "cMsgID": int(messageObject.cliMsgId),
                    "msgType": utilzone.getClientMessageType(
                        messageObject.msgType
                    ),
                }
            )
        if threadType == ThreadType.USER:
            url = "https://reaction.chat.zalo.me/api/message/reaction"
            payload["params"]["toid"] = str(threadId)
        elif threadType == ThreadType.GROUP:
            url = "https://reaction.chat.zalo.me/api/group/reaction"
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"]["react_list"][0]["message"] = json.dumps(
            payload["params"]["react_list"][0]["message"]
        )
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException(
                    "Error #1337 when sending requests: Data is None"
                )
            results = self._decode(results)
            results = results.get("data") or results
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except Exception:
                    raise ZaloAPIException(
                        f"Error #1337 when sending requests: {results}"
                    )
            return (
                Group.fromDict(results, None)
                if threadType == ThreadType.GROUP
                else User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(
            f"Error #{error_code} when sending requests: {error_message}"
        )
    def sendRemoteFile(self, fileUrl, threadId, type, fileName="default", fileSize=None, extension="vrxx", ttl=0, local_path=None):
        fileChecksum = None
        if local_path and os.path.exists(local_path):
            with open(local_path, "rb") as file:
                fileChecksum = hashlib.md5(file.read()).hexdigest()
        elif not fileSize:
            try:
                with self._state._session.get(fileUrl) as response:
                    if response.status_code == 200:
                        fileSize = int(response.headers.get("Content-Length", len(response.content)))
                        fileChecksum = hashlib.md5(response.content).hexdigest()
                    else:
                        fileSize = 0
                        fileChecksum = hashlib.md5(b"").hexdigest()
            except:
                raise ZaloAPIException("Unable to get url content")
        else:
            fileChecksum = hashlib.md5(b"").hexdigest()
        has_extension = fileName.rsplit(".")
        extension = has_extension[-1:][0] if len(has_extension) >= 2 else extension
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        payload = {
            "params": {
                "fileId": str(int(utilzone.now() * 2)),
                "checksum": fileChecksum,
                "checksumSha": "",
                "extension": extension,
                "totalSize": fileSize,
                "fileName": fileName,
                "clientId": utilzone.now(),
                "fType": 1,
                "fileCount": 0,
                "fdata": "{}",
                "fileUrl": fileUrl,
                "zsource": 401,
                "ttl": ttl
            }
        }
        if type == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/asyncfile/msg"
            payload["params"]["toid"] = str(threadId)
            payload["params"]["imei"] = self._imei
        elif type == ThreadType.GROUP:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/asyncfile/msg"
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results is None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendRemoteVideo(self, videoUrl, thumbnailUrl, duration, threadId, type, width=1280, height=720, message=None, ttl=0):
        try:
            with self._state._session.head(videoUrl) as response:
                if response.status_code == 200:
                    fileSize = int(response.headers.get("Content-Length", len(response.content)))
                else:
                    fileSize = 0
        except Exception as e:
            raise ZaloAPIException(f"Unable to get url content: {e}")
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        payload = {
            "params": {
                "clientId": str(utilzone.now()),
                "ttl": ttl,
                "zsource": 704,
                "msgType": 5,
                "msgInfo": json.dumps({
                    "videoUrl": str(videoUrl),
                    "thumbUrl": str(thumbnailUrl),
                    "duration": int(duration),
                    "width": int(width),
                    "height": int(height),
                    "fileSize": fileSize,
                    "properties": {
                        "color": -1,
                        "size": -1,
                        "type": 1003,
                        "subType": 0,
                        "ext": {
                            "sSrcType": -1,
                            "sSrcStr": "",
                            "msg_warning_type": 0
                        }
                    },
                    "title": message.text or "" if message else ""
                })
            }
        }
        if message and message.mention:
            payload["params"]["mentionInfo"] = message.mention
        if type == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/forward"
            payload["params"]["toId"] = str(threadId)
            payload["params"]["imei"] = self._imei
        elif type == ThreadType.GROUP:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/forward"
            payload["params"]["visibility"] = 0
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def _is_original_mark_enabled(self, threadId) -> bool:
        try:
            path = f"data/config/bot/Data-{self.uid}.json"
            if not os.path.exists(path):
                return True
            with open(path, "r", encoding="utf-8") as f:
                settings = json.load(f)
            disabled_list = settings.get("disabledOriginalMark", [])
            return str(threadId) not in disabled_list and threadId not in disabled_list
        except Exception:
            return True
    def sendRemoteImage(self, image_url, threadId, type, width=2560, height=2560, message=None, ttl=0):
        try:
            return self.sendOriginalImage(image_url, threadId, type, width=width, height=height, message=message, ttl=ttl)
        except Exception as e:
            pass
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0,
        }
        clientId = utilzone.now()
        payload = {
            "params": {
                "photoId": int(clientId * 2),
                "clientId": int(clientId),
                "desc": message.text if message else "",
                "width": width,
                "height": height,
                "rawUrl": image_url,
                "thumbUrl": image_url,
                "hdUrl": image_url,
                "thumbSize": "0",
                "fileSize": "0",
                "hdSize": "0",
                "is_original": 1,
                "isOriginal": 1,
                "zsource": -1,
                "jcp": json.dumps(
                    {"sendSource": 1, "convertible": "jxl", "is_original": 1, "isOriginal": 1}
                ),
                "ttl": ttl,
                "imei": self._imei,
            }
        }
        if message and message.mention:
            payload["params"]["mentionInfo"] = message.mention
        if type == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/photo_original/send"
            payload["params"]["toid"] = str(threadId)
            payload["params"]["normalUrl"] = image_url
            payload["params"]["rawUrl"] = image_url
            payload["params"]["hdUrl"] = image_url
        elif type == ThreadType.GROUP:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/photo_original/send"
            payload["params"]["grid"] = str(threadId)
            payload["params"]["oriUrl"] = image_url
            payload["params"]["rawUrl"] = image_url
            payload["params"]["hdUrl"] = image_url
            payload["params"]["normalUrl"] = image_url
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException(
                    "Error #1337 when sending image: Data is None"
                )
            results = self._decode(results)
            results = results.get("data") or results
            if isinstance(results, dict):
                results["clientId"] = clientId
            elif isinstance(results, str):
                try:
                    results = json.loads(results)
                    results["clientId"] = clientId
                except Exception:
                    raise ZaloAPIException(
                        f"Error #1337 when sending image: {results}"
                    )
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP
                else User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(
            f"Error #{error_code} when sending image: {error_message}"
        )
    def sendOriginalImage(self, image_url, threadId, type, width=2560, height=2560, message=None, ttl=0):
        resp = requests.get(image_url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        ext = os.path.splitext(image_url.split("?")[0])[1].lower()
        if ext not in (".jpg", ".jpeg", ".png"):
            ext = ".jpg"
        tmp_path = os.path.join(tempfile.gettempdir(), f"ori_{uuid.uuid4().hex}{ext}")
        with open(tmp_path, "wb") as f:
            f.write(resp.content)
        if width == 2560 and height == 2560:
            try:
                from PIL import Image as _PILImage
                with _PILImage.open(tmp_path) as _im:
                    width, height = _im.size
            except Exception:
                pass
        try:
            return self.sendLocalImage(
                tmp_path, threadId, type, width=width, height=height, message=message, ttl=ttl,
            )
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    def sendRemoteVoice(self, voiceUrl, threadId, type, fileSize=None, ttl=0):
        if not fileSize:
            try:
                head = self._state._session.head(voiceUrl, timeout=10, allow_redirects=True)
                if head.status_code == 200 and head.headers.get("Content-Length"):
                    fileSize = int(head.headers["Content-Length"])
            except Exception:
                pass
        if not fileSize:
            try:
                with self._state._session.get(voiceUrl, stream=True, timeout=15) as response:
                    if response.status_code == 200:
                        cl = response.headers.get("Content-Length")
                        fileSize = int(cl) if cl else len(response.content)
                    else:
                        fileSize = 0
            except Exception:
                fileSize = 0
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        payload = {
            "params": {
                "ttl": ttl,
                "zsource": -1,
                "msgType": 3,
                "clientId": str(utilzone.now()),
                "msgInfo": json.dumps({
                    "voiceUrl": str(voiceUrl),
                    "m4aUrl": str(voiceUrl),
                    "fileSize": int(fileSize)
                })
            }
        }
        if type == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/forward"
            payload["params"]["toId"] = str(threadId)
            payload["params"]["imei"] = self._imei
        else:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/forward"
            payload["params"]["visibility"] = 0
            payload["params"]["grid"] = str(threadId)
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendLocalImage(self, imagePath, threadId, type, width=2560, height=2560, message=None, custom_payload=None, ttl=0):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        if (width == 2560 and height == 2560) and os.path.exists(imagePath):
            try:
                from PIL import Image as _PILImage
                with _PILImage.open(imagePath) as _im:
                    width, height = _im.size
            except Exception:
                pass
        if custom_payload:
            if type == ThreadType.USER:
                url = "https://tt-files-wpa.chat.zalo.me/api/message/photo_original/send"
            elif type == ThreadType.GROUP:
                url = "https://tt-files-wpa.chat.zalo.me/api/group/photo_original/send"
            else:
                raise ZaloUserError("Thread type is invalid")
            payload = custom_payload
        else:
            uploadImage = self._uploadImage(imagePath, threadId, type)
            if os.environ.get("ORI_DEBUG"):
                print("\n[ORI_DEBUG] ===== Response THẬT từ _uploadImage() =====")
                try:
                    print(json.dumps(uploadImage, ensure_ascii=False, indent=2, default=str))
                except Exception:
                    print(repr(uploadImage))
                print(f"[ORI_DEBUG] Dung lượng file local thật: {os.path.getsize(imagePath)} bytes")
                print("[ORI_DEBUG] ============================================\n")
            if not isinstance(uploadImage, dict) or "normalUrl" not in uploadImage:
                err_code = uploadImage.get("error_code") if isinstance(uploadImage, dict) else None
                err_msg = uploadImage.get("error_message") if isinstance(uploadImage, dict) else None
                raise ZaloAPIException(
                    f"Upload ảnh thất bại, không nhận được normalUrl từ Zalo "
                    f"(error_code={err_code}, error_message={err_msg}, file={imagePath})"
                )
            real_size = os.path.getsize(imagePath) if os.path.exists(imagePath) else 0
            file_size_str = str(uploadImage.get("fileSize") or uploadImage.get("totalSize") or real_size)
            hd_size_str = str(uploadImage.get("hdSize") or uploadImage.get("totalSize") or real_size)
            thumb_size_str = str(uploadImage.get("thumbSize") or uploadImage.get("totalSize") or real_size)
            hd_url = uploadImage.get("hdUrl") or uploadImage["normalUrl"]
            normal_url = uploadImage["normalUrl"]
            thumb_url = uploadImage.get("thumbUrl") or normal_url
            raw_url = hd_url
            payload = {
                "params": {
                    "photoId": uploadImage.get("photoId", int(utilzone.now() * 2)),
                    "clientId": uploadImage.get("clientFileId", int(utilzone.now() - 1000)),
                    "desc": message.text if message else "" or "",
                    "width": width,
                    "height": height,
                    "rawUrl": raw_url,
                    "thumbUrl": thumb_url,
                    "hdUrl": hd_url,
                    "thumbSize": thumb_size_str,
                    "fileSize": file_size_str,
                    "hdSize": hd_size_str,
                    "is_original": 1,
                    "isOriginal": 1,
                    "zsource": -1,
                    "jcp": json.dumps({"sendSource": 1, "convertible": "jxl", "is_original": 1, "isOriginal": 1}),
                    "ttl": ttl,
                    "imei": self._imei
                }
            }
            if message and message.mention:
                payload["params"]["mentionInfo"] = message.mention
            if type == ThreadType.USER:
                url = "https://tt-files-wpa.chat.zalo.me/api/message/photo_original/send"
                payload["params"]["toid"] = str(threadId)
                payload["params"]["normalUrl"] = normal_url
                payload["params"]["rawUrl"] = raw_url
                payload["params"]["hdUrl"] = hd_url
            elif type == ThreadType.GROUP:
                url = "https://tt-files-wpa.chat.zalo.me/api/group/photo_original/send"
                payload["params"]["grid"] = str(threadId)
                payload["params"]["oriUrl"] = hd_url
                payload["params"]["rawUrl"] = raw_url
                payload["params"]["hdUrl"] = hd_url
                payload["params"]["normalUrl"] = normal_url
            else:
                raise ZaloUserError("Thread type is invalid")
        if os.environ.get("ORI_DEBUG"):
            print("\n[ORI_DEBUG] ===== Payload SẮP GỬI tới photo_original/send =====")
            print(f"[ORI_DEBUG] URL: {url}")
            print(f"[ORI_DEBUG] body params (trước khi encode): {json.dumps(payload['params'], ensure_ascii=False, indent=2, default=str)}")
            print("[ORI_DEBUG] ====================================================\n")
        client_id_used = payload["params"].get("clientId")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        if os.environ.get("ORI_DEBUG"):
            print("\n[ORI_DEBUG] ===== Response THẬT từ photo_original/send =====")
            print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
            try:
                if data.get("error_code") == 0 and data.get("data"):
                    _decoded_dbg = self._decode(data["data"]) if isinstance(data["data"], str) else data["data"]
                    print("[ORI_DEBUG] --- sau decode ---")
                    print(json.dumps(_decoded_dbg, ensure_ascii=False, indent=2, default=str))
            except Exception as _e:
                print(f"[ORI_DEBUG] (không decode được: {_e})")
            print("[ORI_DEBUG]\n")
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            if isinstance(results, dict) and client_id_used is not None and not results.get("clientId"):
                results["clientId"] = client_id_used
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendOriginalImageTest(self, imagePath, threadId, type, message=None):
        uploadImage = self._uploadImage(imagePath, threadId, type)
        if not isinstance(uploadImage, dict) or "normalUrl" not in uploadImage:
            raise ZaloAPIException(
                f"Upload ảnh test thất bại: {uploadImage!r}"
            )
        try:
            from PIL import Image as _PILImage
            with _PILImage.open(imagePath) as _im:
                real_w, real_h = _im.size
        except Exception:
            real_w, real_h = 2560, 2560
        real_size = str(os.path.getsize(imagePath))
        base_url = uploadImage["normalUrl"]
        hd_url = uploadImage.get("hdUrl", base_url)
        def _post_variant(label, jcp_val, zsource_val, extra_params=None, use_original_endpoint=True):
            params = {"zpw_ver": 645, "zpw_type": self.apiLogintype, "nretry": 0}
            body = {
                "photoId": uploadImage.get("photoId", int(utilzone.now() * 2)),
                "clientId": uploadImage.get("clientFileId", int(utilzone.now() - 1000)),
                "desc": f"[TEST {label}]",
                "width": real_w,
                "height": real_h,
                "rawUrl": hd_url,
                "thumbUrl": uploadImage.get("thumbUrl", base_url),
                "hdUrl": hd_url,
                "thumbSize": str(uploadImage.get("thumbSize") or real_size),
                "fileSize": str(uploadImage.get("fileSize") or real_size),
                "hdSize": str(uploadImage.get("hdSize") or real_size),
                "is_original": 1,
                "isOriginal": 1,
                "zsource": zsource_val,
                "ttl": 0,
                "imei": self._imei,
            }
            if jcp_val is not None:
                body["jcp"] = json.dumps(jcp_val)
            if extra_params:
                body.update(extra_params)
            endpoint = "photo_original/send" if use_original_endpoint else "photo/send"
            if type == ThreadType.USER:
                url = f"https://tt-files-wpa.chat.zalo.me/api/message/{endpoint}"
                body["toid"] = str(threadId)
                body["normalUrl"] = base_url
                body["rawUrl"] = hd_url
                body["hdUrl"] = hd_url
            elif type == ThreadType.GROUP:
                url = f"https://tt-files-wpa.chat.zalo.me/api/group/{endpoint}"
                body["grid"] = str(threadId)
                body["oriUrl"] = hd_url
                body["rawUrl"] = hd_url
                body["hdUrl"] = hd_url
                body["normalUrl"] = base_url
            else:
                raise ZaloUserError("Thread type is invalid")
            payload = {"params": self._encode(body)}
            try:
                response = self._post(url, params=params, data=payload)
                data = response.json()
                ok = data.get("error_code") == 0
                print(f"[ORI_TEST] {label}: {'OK gửi được' if ok else 'LỖI'} — error_code={data.get('error_code')} msg={data.get('error_message')}")
            except Exception as e:
                print(f"[ORI_TEST] {label}: EXCEPTION {e}")
            time.sleep(1.2)
        variants = [
            ("A-baseline", {"sendSource": 1, "convertible": "jxl", "is_original": 1, "isOriginal": 1}, -1, None, True),
            ("B-bo_convertible", {"sendSource": 1, "is_original": 1}, -1, None, True),
            ("C-khong_jcp", None, -1, None, True),
            ("D-zsource_0", {"sendSource": 1, "convertible": "jxl", "is_original": 1}, 0, None, True),
            ("E-zsource_1", {"sendSource": 1, "convertible": "jxl", "is_original": 1}, 1, None, True),
            ("F-sendSource_0", {"sendSource": 0, "convertible": "jxl", "is_original": 1}, -1, None, True),
            ("G-endpoint_photo_thuong", {"sendSource": 1, "convertible": "jxl"}, -1, None, False),
        ]
        for label, jcp_val, zsource_val, extra, use_ori in variants:
            _post_variant(label, jcp_val, zsource_val, extra, use_ori)
        return f"Đã gửi {len(variants)} biến thể test, xem caption [TEST ...]."
    def sendMultiRemoteImage(self, imageUrlList, threadId, type, width=2560, height=2560, message=None, ttl=0):
        if not isinstance(imageUrlList, list) or len(imageUrlList) < 1:
            raise ZaloUserError("image url must be a list to be able to send multiple at once.")
        tmp_files = []
        try:
            for url in imageUrlList:
                ext = os.path.splitext(url.split("?")[0])[1].lower()
                if ext not in (".jpg", ".jpeg", ".png"):
                    ext = ".jpg"
                tmp_path = os.path.join(tempfile.gettempdir(), f"ori_m_{uuid.uuid4().hex}{ext}")
                resp = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                with open(tmp_path, "wb") as f:
                    f.write(resp.content)
                tmp_files.append(tmp_path)
            return self.sendMultiLocalImage(tmp_files, threadId, type, width=width, height=height, message=message, ttl=ttl)
        except Exception:
            pass
        finally:
            for p in tmp_files:
                try:
                    os.remove(p)
                except Exception:
                    pass
        uploadData = []
        groupLayoutId = str(utilzone.now())
        for i, imageUrl in enumerate(imageUrlList):
            payload = {
                "params": {
                    "photoId": int(utilzone.now() * 2),
                    "clientId": int(utilzone.now() - 1000),
                    "desc": message.text if message else "" or "",
                    "width": width,
                    "height": height,
                    "groupLayoutId": groupLayoutId,
                    "totalItemInGroup": len(imageUrlList),
                    "isGroupLayout": 1,
                    "idInGroup": i,
                    "rawUrl": imageUrl,
                    "thumbUrl": imageUrl,
                    "hdUrl": imageUrl,
                    "thumbSize": "0",
                    "fileSize": "0",
                    "hdSize": "0",
                    "is_original": 1,
                    "isOriginal": 1,
                    "zsource": -1,
                    "jcp": json.dumps({"sendSource": 1, "convertible": "jxl", "is_original": 1, "isOriginal": 1}),
                    "ttl": ttl,
                    "imei": self._imei
                }
            }
            if message and message.mention:
                payload["params"]["mentionInfo"] = message.mention
            if type == ThreadType.USER:
                payload["params"]["toid"] = str(threadId)
                payload["params"]["normalUrl"] = imageUrl
                payload["params"]["rawUrl"] = imageUrl
                payload["params"]["hdUrl"] = imageUrl
                url = "https://tt-files-wpa.chat.zalo.me/api/message/photo_original/send"
            elif type == ThreadType.GROUP:
                payload["params"]["grid"] = str(threadId)
                payload["params"]["oriUrl"] = imageUrl
                payload["params"]["rawUrl"] = imageUrl
                payload["params"]["hdUrl"] = imageUrl
                payload["params"]["normalUrl"] = imageUrl
                url = "https://tt-files-wpa.chat.zalo.me/api/group/photo_original/send"
            else:
                raise ZaloUserError("Thread type is invalid")
            payload["params"] = self._encode(payload["params"])
            response = self._post(url, params={"zpw_ver": 645, "zpw_type": self.apiLogintype, "nretry": 0}, data=payload)
            data = response.json()
            results = data.get("data") if data.get("error_code") == 0 else None
            if results:
                results = self._decode(results)
                results = results.get("data") if results.get("data") else results
                if results is None:
                    results = {"error_code": 1337, "error_message": "Data is None"}
                if isinstance(results, str):
                    try:
                        results = json.loads(results)
                    except:
                        results = {"error_code": 1337, "error_message": results}
                uploadData.append(
                    Group.fromDict(results, None)
                    if type == ThreadType.GROUP else
                    User.fromDict(results, None)
                )
            else:
                error_code = data.get("error_code")
                error_message = data.get("error_message") or data.get("data")
                raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendMultiLocalImage(self, imagePathList, threadId, type, width=2560, height=2560, message=None, ttl=0):
        uploadData = []
        if not isinstance(imagePathList, list) or len(imagePathList) < 1:
            raise ZaloUserError("image path must be a list to be able to send multiple at once.")
        groupLayoutId = str(utilzone.now())
        for i, imagePath in enumerate(imagePathList):
            cur_w, cur_h = width, height
            if (cur_w == 2560 and cur_h == 2560) and os.path.exists(imagePath):
                try:
                    from PIL import Image as _PILImage
                    with _PILImage.open(imagePath) as _im:
                        cur_w, cur_h = _im.size
                except Exception:
                    pass
            uploadImage = self._uploadImage(imagePath, threadId, type)
            if not isinstance(uploadImage, dict) or "normalUrl" not in uploadImage:
                err_code = uploadImage.get("error_code") if isinstance(uploadImage, dict) else None
                err_msg = uploadImage.get("error_message") if isinstance(uploadImage, dict) else None
                raise ZaloAPIException(
                    f"Upload ảnh thất bại, không nhận được normalUrl từ Zalo "
                    f"(error_code={err_code}, error_message={err_msg}, file={imagePath})"
                )
            real_size = os.path.getsize(imagePath) if os.path.exists(imagePath) else 0
            file_size_str = str(uploadImage.get("fileSize") or uploadImage.get("totalSize") or real_size)
            hd_size_str = str(uploadImage.get("hdSize") or uploadImage.get("totalSize") or real_size)
            thumb_size_str = str(uploadImage.get("thumbSize") or uploadImage.get("totalSize") or real_size)
            hd_url = uploadImage.get("hdUrl") or uploadImage["normalUrl"]
            normal_url = uploadImage["normalUrl"]
            thumb_url = uploadImage.get("thumbUrl") or normal_url
            raw_url = hd_url
            payload = {
                "params": {
                    "photoId": uploadImage.get("photoId", int(utilzone.now() * 2)),
                    "clientId": uploadImage.get("clientFileId", int(utilzone.now() - 1000)),
                    "desc": message.text if message else "" or "",
                    "width": cur_w,
                    "height": cur_h,
                    "groupLayoutId": groupLayoutId,
                    "totalItemInGroup": len(imagePathList),
                    "isGroupLayout": 1,
                    "idInGroup": i,
                    "rawUrl": raw_url,
                    "thumbUrl": thumb_url,
                    "hdUrl": hd_url,
                    "thumbSize": thumb_size_str,
                    "fileSize": file_size_str,
                    "hdSize": hd_size_str,
                    "is_original": 1,
                    "isOriginal": 1,
                    "zsource": -1,
                    "jcp": json.dumps({"sendSource": 1, "convertible": "jxl", "is_original": 1, "isOriginal": 1}),
                    "ttl": ttl,
                    "imei": self._imei
                }
            }
            if message and message.mention:
                payload["params"]["mentionInfo"] = message.mention
            if type == ThreadType.USER:
                payload["params"]["toid"] = str(threadId)
                payload["params"]["normalUrl"] = normal_url
                payload["params"]["rawUrl"] = raw_url
                payload["params"]["hdUrl"] = hd_url
            elif type == ThreadType.GROUP:
                payload["params"]["grid"] = str(threadId)
                payload["params"]["oriUrl"] = hd_url
                payload["params"]["rawUrl"] = raw_url
                payload["params"]["hdUrl"] = hd_url
                payload["params"]["normalUrl"] = normal_url
            else:
                raise ZaloUserError("Thread type is invalid")
            data = self.sendLocalImage(imagePath, threadId, type, cur_w, cur_h, message, custom_payload=payload)
            uploadData.append(data.toDict())
        return (
            Group.fromDict(uploadData, None)
            if type == ThreadType.GROUP else
            User.fromDict(uploadData, None)
        )
    def sendLocalGif(self, gifPath, thumbnailUrl, threadId, type, gifName="vrxx.gif", width=500, height=500, ttl=0):
        if not os.path.exists(gifPath):
            raise ZaloUserError(f"{gifPath} not found")
        files = [("chunkContent", open(gifPath, "rb"))]
        gifSize = len(open(gifPath, "rb").read())
        gifName = gifName if gifName else gifPath if "/" not in gifPath else gifPath.rstrip("/")[1]
        fileChecksum = hashlib.md5(open(gifPath, "rb").read()).hexdigest()
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "type": 1,
            "params": {
                "clientId": str(utilzone.now()),
                "fileName": gifName,
                "totalSize": gifSize,
                "width": width,
                "height": height,
                "msg": "",
                "type": 1,
                "ttl": ttl,
                "thumb": thumbnailUrl,
                "checksum": fileChecksum,
                "totalChunk": 1,
                "chunkId": 1
            }
        }
        if type == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/gif"
            params["params"]["toid"] = str(threadId)
        elif type == ThreadType.GROUP:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/gif"
            params["params"]["visibility"] = 0
            params["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        params["params"] = self._encode(params["params"])
        response = self._post(url, params=params, files=files)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendSticker(self, stickerType, stickerId, cateId, threadId, type, ttl=0):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        payload = {
            "params": {
                "stickerId": int(stickerId),
                "cateId": int(cateId),
                "type": int(stickerType),
                "clientId": utilzone.now(),
                "imei": self._imei,
                "ttl": ttl,
            }
        }
        if type == ThreadType.USER:
            url = "https://tt-chat2-wpa.chat.zalo.me/api/message/sticker"
            payload["params"]["zsource"] = 106
            payload["params"]["toid"] = str(threadId)
        elif type == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/sticker"
            payload["params"]["zsource"] = 103
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendCustomSticker(
        self,
        staticImgUrl,
        animationImgUrl,
        threadId,
        threadType,
        reply=None,
        width=None,
        height=None,
        ttl=0,
        ai=False
    ):
        width = int(width) if width else 0
        height = int(height) if height else 0
        params = {
            "zpw_ver": 669,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        payload = {
            "params": {
                "clientId": utilzone.now(),
                "title": "",
                "oriUrl": staticImgUrl,
                "thumbUrl": staticImgUrl,
                "hdUrl": staticImgUrl,
                "width": width,
                "height": height,
                "properties": json.dumps({
                    "subType": 0,
                    "color": -1,
                    "size": -1,
                    "type": 3,
                    "ext": json.dumps({
                        "sSrcStr": "",
                        "sSrcType": -1
                    })
                }),
                "contentId": utilzone.now(),
                "thumb_height": width,
                "thumb_width": height,
                "webp": json.dumps({
                    "width": width,
                    "height": height,
                    "url": animationImgUrl
                }),
                "zsource": -1,
                "ttl": ttl
            }
        }
        if ai:
            payload["params"]["jcp"] = json.dumps({
                "pStickerType": 1
            })
        if reply:
            payload["params"]["refMessage"] = str(reply)
        if threadType == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/photo_url"
            payload["params"]["toId"] = str(threadId)
        elif threadType == ThreadType.GROUP:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/photo_url"
            payload["params"]["visibility"] = 0
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if isinstance(results, dict) and results.get("data") else results
            if results is None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except Exception:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if threadType == ThreadType.GROUP
                else User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendLink(self, linkUrl, title, threadId, type, thumbnailUrl=None, domainUrl=None, desc=None, message=None, ttl=0):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        }
        payload = {
            "params": {
                "msg": message.text if message else "" or "",
                "href": linkUrl,
                "src": domainUrl or "",
                "title": str(title),
                "desc": desc or "",
                "thumb": thumbnailUrl or "",
                "type": 0,
                "media": json.dumps({
                    "type": 0,
                    "count": 0,
                    "mediaTitle": "",
                    "artist": "",
                    "streamUrl": "",
                    "stream_icon": ""
                }),
                "ttl": ttl,
                "clientId": utilzone.now()
            }
        }
        if message and message.mention:
            payload["params"]["mentionInfo"] = message.mention
        if type == ThreadType.USER:
            url = "https://tt-chat4-wpa.chat.zalo.me/api/message/link"
            payload["params"]["toid"] = str(threadId)
        elif type == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/sendlink"
            payload["params"]["imei"] = self._imei
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendCall(self, target_id, callid_random):
        payload = {
            "params": {
                "calleeId": target_id,
                "callId": callid_random,
                "codec": "[]\n",
                "typeRequest": 1,
                "imei": self._imei
            }
        }
        payload["params"] = self._encode(payload["params"])
        call_url1 = f'https://voicecall-wpa.chat.zalo.me/api/voicecall/requestcall?zpw_ver=646&zpw_type={self.typeLogin}'
        response = self._post(call_url1, params=payload["params"], data=payload)
        json_data = json.loads(response.text)
        call_payload = {
                "params": {
                    'calleeId': target_id,
                    'rtcpAddress': "171.244.25.88:4601",
                    'rtpAddress': "171.244.25.88:4601",
                    'codec': '[{"dynamicFptime":0,"frmPtime":20,"name":"opus/16000/1","payload":112}]\n',
                    'session': callid_random,
                    'callId': callid_random,
                    'imei': self._imei,
                    'subCommand': 3
                }
        }
        call_payload["params"] = self._encode(call_payload["params"])
        call_url2 = f'https://voicecall-wpa.chat.zalo.me/api/voicecall/request?zpw_ver=646&zpw_type={self.typeLogin}'
        response = self._post(call_url2, params=call_payload["params"], data=call_payload)
    def sendReport(self, user_id, type, reason=0, content=None):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        }
        payload = {
            "params": {
                "idTo": str(user_id),
                "objId": "person.profile"
            }
        }
        content = content if content and not reason else "" if not content and not reason else ""
        if content:
            payload["params"]["content"] = content
        payload["params"]["reason"] = str( random.randint(1, 3) if not content else reason )
        payload["params"] = self._encode(payload["params"])
        response = self._post("https://tt-profile-wpa.chat.zalo.me/api/report/abuse-v2", params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def setPinnedConversations(self, pinned, threadId, type):
        ids = threadId if isinstance(threadId, list) else [threadId]
        prefix = "g" if type == ThreadType.GROUP else "u"
        params = {"zpw_ver": 667, "zpw_type": self.apiLogintype}
        payload = {
            "params": self._encode({
                "actionType": 1 if pinned else 2,
                "conversations": [f"{prefix}{str(tid)}" for tid in ids],
            })
        }
        response = self._post(
            "https://tt-convers-wpa.chat.zalo.me/api/pinconvers/updatev2",
            params=params, data=payload,
        )
        data = response.json()
        if data.get("error_code") == 0 and data.get("data"):
            r = self._decode(data["data"])
            return r.get("data") if r.get("error_code") == 0 else r
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendBusinessCard(self, userId, qrCodeUrl, threadId, type, phone=None, ttl=0):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        payload = {
            "params": {
                "ttl": ttl,
                "msgType": 6,
                "clientId": str(utilzone.now()),
                "msgInfo": {
                    "contactUid": str(userId),
                    "qrCodeUrl": str(qrCodeUrl)
                }
            }
        }
        if phone:
            payload["params"]["msgInfo"]["phone"] = str(phone)
        if type == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/forward"
            payload["params"]["toId"] = str(threadId)
            payload["params"]["imei"] = self._imei
        else:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/forward"
            payload["params"]["visibility"] = 0
            payload["params"]["grid"] = str(threadId)
        payload["params"]["msgInfo"] = json.dumps(payload["params"]["msgInfo"])
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            results = results.get("data") if results.get("data") else results
            if results == None:
                results = {"error_code": 1337, "error_message": "Data is None"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except:
                    results = {"error_code": 1337, "error_message": results}
            return (
                Group.fromDict(results, None)
                if type == ThreadType.GROUP else
                User.fromDict(results, None)
            )
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def sendCardBank(self, data, banknum, nameAccBank, bank, bin_code, threadId, type):
        if not banknum:
            raise ZaloAPIException("Missing bank account number")
        if not nameAccBank:
            raise ZaloAPIException("Missing account owner name")
        if not bank:
            raise ZaloAPIException("Missing bank name")
        params = {
            "zpw_ver": 648,
            "zpw_type": self.apiLogintype
        }
        t_type = 1 if type == ThreadType.GROUP else 0
        payload = {
            "params": {
                "binBank": bin_code,
                "numAccBank": banknum,
                "nameAccBank": nameAccBank,
                "cliMsgId": data.cliMsgId,
                "tsMsg": data.ts if t_type == 0 else threadId,
                "destUid": threadId,
                "destType": t_type
            }
        }
        payload["params"] = self._encode(payload["params"])
        response = self._post("https://zimsg.chat.zalo.me/api/transfer/card",
            params=params,
            data=payload)
        resp = response.json()
        if resp.get("error_code") == 0:
            results = resp.get("data")
            if results:
                results = self._decode(results)
                if isinstance(results, dict):
                    results = results.get("data") or results
            if results is None:
                results = {"error_code": 0, "error_message": "Successful"}
            if isinstance(results, str):
                try:
                    results = json.loads(results)
                except Exception:
                    results = {"raw": results}
            return results
        error_code = resp.get("error_code")
        error_message = resp.get("error_message") or resp.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")