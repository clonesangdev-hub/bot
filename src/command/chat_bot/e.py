from app.core.index import *
import random
_sent = set()
def _collect_candidates(self, exclude_current_msg_text=None):
    cache = getattr(self, "_recall_cache", None)
    if not cache:
        return []
    prefix = getattr(self, "prefix", "") or ""
    bot_uid = str(getattr(self, "uid", ""))
    candidates = []
    for item in cache.values():
        if item.get("kind") != "text":
            continue
        if str(item.get("senderId")) == bot_uid:
            continue
        text = (item.get("text") or "").strip()
        if not text:
            continue
        if prefix and text.startswith(prefix):
            continue
        if exclude_current_msg_text and text == exclude_current_msg_text:
            continue
        candidates.append(text)
    return candidates
def eCommand(self, message, data, userId, threadId, type):
    current_text = getattr(message, "text", None)
    candidates = _collect_candidates(self, exclude_current_msg_text=current_text)
    if not candidates:
        self.replyMessageStyle(
            "Chưa có tin nhắn nào trong bộ nhớ để phản hồi.",
            data, threadId, type, color="r", title="Ê"
        )
        return
    available = [t for t in candidates if t not in _sent]
    if not available:
        _sent.clear()
        available = candidates
    chosen = random.choice(available)
    _sent.add(chosen)
    if len(_sent) > 500:
        _sent.clear()
    self.replyMessageStyle(
        chosen,
        data, threadId, type, color="gr", title="SUCCESS"
    )
dependencies = {
    "name": "ê",
    "permission": 0,
    "cooldown": 3,
    "description": "Phản hồi ngẫu nhiên 1 tin nhắn cũ từ tất cả các nhóm (không rep lại tin của bạn)",
    "alias": ["e"],
    "main": eCommand,
}