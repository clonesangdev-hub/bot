import os
import time
import json
from collections import OrderedDict
from src.services.utils.jsonio import read_settings, write_settings
DEBUG_RECALL = False
_LOW_MEM = bool(os.environ.get("RENDER") or os.environ.get("LOW_MEM_MODE") == "1")
CACHE_MAX_PER_BOT = 250 if _LOW_MEM else 600
CACHE_TTL_SECONDS = 24 * 3600
def _cache(self) -> "OrderedDict":
    if not hasattr(self, "_recall_cache"):
        self._recall_cache = OrderedDict()
    return self._recall_cache
def _testmode_map(self) -> dict:
    settings = read_settings(self.uid)
    return settings.setdefault("testMode", {})
def is_recall_repost_on(self, threadId) -> bool:
    return bool(_testmode_map(self).get(str(threadId)))
def set_recall_repost(self, threadId, on: bool):
    settings = read_settings(self.uid)
    tmap = settings.setdefault("testMode", {})
    if on:
        tmap[str(threadId)] = True
    else:
        tmap.pop(str(threadId), None)
    write_settings(self.uid, settings)
def _first_nonempty(*vals):
    for v in vals:
        if v:
            return v
    return None
def remember_message(self, mid, userId, message, data, threadId, type):
    try:
        msg_type = getattr(data, "msgType", None) or ""
        content = getattr(data, "content", None)
        kind = "text"
        text_val = None
        image_url = None
        link_url = None
        link_title = None
        if msg_type in ("webchat", "chat.text", ""):
            kind = "text"
            text_val = getattr(message, "text", None) or (message if isinstance(message, str) else None)
        elif msg_type == "chat.photo":
            kind = "image"
            image_url = _first_nonempty(
                getattr(content, "href", None) if content else None,
                getattr(content, "oriUrl", None) if content else None,
                getattr(content, "normalUrl", None) if content else None,
                getattr(content, "thumb", None) if content else None,
            )
        elif msg_type in ("chat.link", "chat.recommended"):
            kind = "link"
            link_url = getattr(content, "href", None) if content else None
            link_title = getattr(content, "title", None) if content else None
        else:
            return
        if not (text_val or image_url or link_url):
            return
        cache = _cache(self)
        key = str(mid)
        cache[key] = {
            "senderId": str(userId),
            "senderName": getattr(data, "dName", None) or str(userId),
            "threadId": str(threadId),
            "type": type,
            "kind": kind,
            "text": text_val,
            "image_url": image_url,
            "link_url": link_url,
            "link_title": link_title,
            "sent_ts": time.time(),
        }
        cache.move_to_end(key)
        while len(cache) > CACHE_MAX_PER_BOT:
            cache.popitem(last=False)
    except Exception as e:
        if DEBUG_RECALL:
            print(f"[recall_cache] remember_message lỗi: {e}")
def _content_get(content, field):
    if content is None:
        return None
    if isinstance(content, dict):
        return content.get(field)
    return getattr(content, field, None)
def _extract_original_mid(data):
    content = getattr(data, "content", None)
    candidates = [
        _content_get(content, "globalMsgId"),
        _content_get(content, "msgId"),
        _content_get(content, "destMsgId"),
        _content_get(content, "groupMsgId"),
        getattr(data, "msgId", None),
        getattr(data, "cliMsgId", None),
    ]
    return next((str(c) for c in candidates if c), None)
def handle_recall(self, data, threadId, type):
    try:
        if not is_recall_repost_on(self, threadId):
            return
        if DEBUG_RECALL:
            print(f"[recall_cache] RAW chat.revoke data = {data!r}")
        mid = _extract_original_mid(data)
        cache = _cache(self)
        cached = cache.get(mid) if mid else None
        if not cached:
            if DEBUG_RECALL:
                print(f"[recall_cache] Không tìm thấy cache cho mid={mid} — có thể tin quá cũ hoặc field ID chưa đúng.")
            return
        try:
            from api.util.Enum import PermissionLevel
            if self.checkPermission(cached["senderId"], threadId, PermissionLevel.GROUP_ADMIN.value):
                cache.pop(mid, None)
                return
        except Exception as e:
            if DEBUG_RECALL:
                print(f"[recall_cache] checkPermission lỗi: {e}")
        if time.time() - cached["sent_ts"] > CACHE_TTL_SECONDS:
            cache.pop(mid, None)
            return
        from api.util.msg import Message
        sent_str = time.strftime("%H:%M:%S", time.localtime(cached["sent_ts"]))
        revoke_str = time.strftime("%H:%M:%S", time.localtime())
        if cached["kind"] == "image":
            content_label = "Ảnh..."
        elif cached["kind"] == "link":
            content_label = f"Link: {cached.get('link_title') or cached.get('link_url')}"
        else:
            content_label = cached.get("text") or "(trống)"
        notice = (
            f"👤 {cached['senderName']} đã thu hồi tin nhắn sau...\n"
            f"🕐 Thời gian gửi: {sent_str}\n"
            f"🔔 Thời gian thu hồi: {revoke_str}\n"
            f"📝 Nội Dung: {content_label}"
        )
        self.send(Message(text=notice), threadId, type)
        if cached["kind"] == "image" and cached.get("image_url"):
            try:
                self.sendRemoteImage(cached["image_url"], threadId, type)
            except Exception as e:
                if DEBUG_RECALL:
                    print(f"[recall_cache] gửi lại ảnh lỗi: {e}")
        elif cached["kind"] == "link" and cached.get("link_url"):
            self.send(Message(text=cached["link_url"]), threadId, type)
        cache.pop(mid, None)
    except Exception as e:
        if DEBUG_RECALL:
            print(f"[recall_cache] handle_recall lỗi: {e}")