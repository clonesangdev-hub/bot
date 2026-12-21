import json
import urllib.parse
from app.core.index import *
def _send_link(self, url, data, thread_id, thread_type, user_id):
    self.replyMessageStyle(
        url, data, thread_id, thread_type,
        color="or", title="GETLINK", userId=user_id
    )
def _send_error(self, data, thread_id, thread_type, user_id):
    self.replyMessageStyle(
        "Vui lòng reply hình ảnh, gif, file, video cần getlink.", data, thread_id, thread_type,
        color="r", title="GETLINK", userId=user_id
    )
def GetlinkCommand(self, message_obj, data, user_id, thread_id, thread_type):
    msg_type = getattr(data, "msgType", "") or ""
    if msg_type == "chat.photo":
        content = getattr(data, "content", None)
        href = getattr(content, "href", "") if content else ""
        if href:
            img_url = urllib.parse.unquote(href.replace("\\/", "/"))
            return _send_link(self, img_url, data, thread_id, thread_type, user_id)
        return _send_error(self, data, thread_id, thread_type, user_id)
    quoted = getattr(data, "quote", None)
    if quoted:
        attach = getattr(quoted, "attach", None)
        if attach:
            try:
                attach_data = json.loads(attach) if isinstance(attach, str) else attach
            except (json.JSONDecodeError, TypeError):
                return _send_error(self, data, thread_id, thread_type, user_id)
            url = (attach_data or {}).get("hdUrl") or (attach_data or {}).get("href")
            if url:
                return _send_link(self, url, data, thread_id, thread_type, user_id)
    return _send_error(self, data, thread_id, thread_type, user_id)
dependencies = {
    "name":        "gl",
    "permission":  0,
    "cooldown":    3,
    "description": "Getlink hình ảnh, file, gif, video",
    "alias":       ["getlink"],
    "main":        GetlinkCommand,
}