from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
_HELP = """📍{p}{c} on | off   — Bật/tắt lọc ảnh/video nhạy cảm (18+)
⚠️ Lưu ý: module này cần một dịch vụ kiểm duyệt ảnh (NSFW detection API)
để hoạt động chính xác. Hàm _is_sensitive_image() trong file antinude.py
hiện chỉ là điểm nối (hook) — hãy gắn API kiểm duyệt bạn đang dùng vào đó
(ví dụ self.detectNSFW(url)); nếu chưa có, module sẽ không tự chặn được gì."""
def _get_media_url(data):
    content = getattr(data, "content", None)
    if isinstance(content, dict):
        return content.get("href") or content.get("thumb")
    href  = getattr(content, "href", None) if content else None
    thumb = getattr(content, "thumb", None) if content else None
    return href or thumb
def _is_sensitive_image(self, data) -> bool:
    url = _get_media_url(data)
    if not url:
        return False
    if hasattr(self, "detectNSFW"):
        try:
            return bool(self.detectNSFW(url))
        except Exception:
            return False
    return False
def antiNudeMessage(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if threadId not in settings.get("antiNude", []):
        return
    mt = getattr(data, "msgType", "") or getattr(message, "msgType", "") or ""
    if "photo" not in mt and "image" not in mt and "video" not in mt:
        return
    try:
        grInfo    = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId, {})
        adminIds  = grInfo.get("adminIds", [])
        creatorId = grInfo.get("creatorId")
    except Exception:
        return
    if userId == creatorId or userId in adminIds:
        return
    if admin_of_bot(self, threadId, userId):
        return
    if not _is_sensitive_image(self, data):
        return
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
    except Exception:
        pass
    threshold = get_kick_threshold(self.uid, module="nude")
    count     = add_violation(self.uid, threadId, userId, module="nude")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "nude"):
            try:
                self.replyMessageStyle(
                    warn_text("hien nhom nay khong cho phep gui anh/video nhay cam", count, threshold),
                    None, threadId, type,
                    color="yl", title="WARRING",
                )
            except Exception:
                pass
        return
    try:
        self.replyMessageStyle(
            f"Gửi ảnh/video nhạy cảm quá {threshold} lần, đã bị kick khỏi nhóm!",
            None, threadId, type,
            color="r", title="WARRING",
        )
    except Exception:
        pass
    try:
        self.kickUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="nude")
def antiNudeCommand(self, message, data, userId, threadId, type):
    p        = self.prefix
    c        = self.rawCommand
    parts    = message.text.strip().split()
    settings = read_settings(self.uid)
    antinude = settings.setdefault("antiNude", [])
    enabled  = threadId in antinude
    if len(parts) < 2:
        enabled = not enabled
    else:
        action = parts[1].lower()
        if action == "on":
            enabled = True
        elif action == "off":
            enabled = False
        else:
            return self.replyMessageStyle(
                _HELP.format(p=p, c=c),
                None, threadId, type,
                color="yl", title="WARRING",
            )
    if enabled and threadId not in antinude:
        antinude.append(threadId)
    if not enabled and threadId in antinude:
        antinude.remove(threadId)
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        f"AntiNude đã được {'bật' if enabled else 'tắt'}.",
        None, threadId, type,
        color="gr", title="SUCCESS",
    )
dependencies = {
    "name":        "antinude",
    "permission":  2,
    "description": "Chặn ảnh/video nhạy cảm (18+) trong nhóm — cần tích hợp API kiểm duyệt riêng",
    "cooldown":    1,
    "main":        antiNudeCommand,
}