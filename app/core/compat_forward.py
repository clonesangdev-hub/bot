import json
import time
from app.core.index import *
def sendMessageForward(self, message, threadId, thread_type, ttl=0):
    params = {
        "zpw_ver": 667,
        "zpw_type": self.apiLogintype,
    }
    client_id = int(time.time() * 1000)
    grids = [{"clientId": client_id, "ttl": int(ttl or 0)}]
    if getattr(message, "link", None):
        payload_params = {
            "grids":    grids,
            "ttl":      int(ttl or 0),
            "msgType":  "3",
            "totalIds": 1,
            "msgInfo":  json.dumps({
                "link":      str(getattr(message, "link", "")),
                "linkTitle": str(getattr(message, "title", "") or getattr(message, "link", "")),
                "linkDesc":  str(getattr(message, "desc", "") or ""),
                "linkThumb": str(getattr(message, "thumb", "") or ""),
                "linkType":  "",
                "message":   str(getattr(message, "msg", "") or ""),
                "extData":   json.dumps({
                    "redirect_url": "",
                    "src": "",
                    "mediaTitle": "",
                    "streamUrl": "",
                    "type": 0,
                    "linkType": 0,
                    "artist": "",
                    "count": "",
                    "stream_icon": "",
                    "mediaId": "",
                    "video_duration": 0,
                    "arid": 0,
                    "href":      str(getattr(message, "link", "")),
                    "tType": 1,
                    "tWidth": 0,
                    "tHeight": 0,
                    "brand_name": "Zalo Video",
                    "local_path_thumb_link": "",
                    "thumb_renew": str(getattr(message, "thumb", "") or ""),
                    "thumb_src_type": 1,
                    "width": 250,
                    "height": 250,
                }),
            }),
        }
    else:
        payload_params = {
            "grids":    grids,
            "ttl":      int(ttl or 0),
            "msgType":  "1",
            "totalIds": 1,
            "msgInfo":  json.dumps({
                "message": str(getattr(message, "text", "") or ""),
            }),
        }
    if thread_type == ThreadType.USER:
        url = "https://tt-files-wpa.chat.zalo.me/api/message/mforward"
        payload_params["toIds"] = payload_params.pop("grids")
        payload_params["toIds"][0]["toUid"] = str(threadId)
        payload_params["toIds"][0]["imei"]  = self._imei
    elif thread_type == ThreadType.GROUP:
        url = "https://tt-files-wpa.chat.zalo.me/api/group/mforward"
        payload_params["visibility"]              = 0
        payload_params["grids"][0]["grid"]  = str(threadId)
        payload_params["grids"][0]["imei"]  = self._imei
    else:
        raise ZaloUserError("Thread type is invalid")
    payload = {"params": self._encode(payload_params)}
    response = self._post(url, params=params, data=payload)
    data = response.json()
    if data.get("error_code") == 0:
        results = data.get("data")
        if not results:
            raise ZaloAPIException("Error #1337: Data is None")
        if isinstance(results, str):
            results = self._decode(results)
        results = results.get("data") or results
        if isinstance(results, dict):
            results["clientId"] = client_id
        return (
            Group.fromDict(results, None)
            if thread_type == ThreadType.GROUP
            else User.fromDict(results, None)
        )
    raise ZaloAPIException(
        f"Error #{data.get('error_code')} when sending requests: "
        f"{data.get('error_message') or data.get('data')}"
    )