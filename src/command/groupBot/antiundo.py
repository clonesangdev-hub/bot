from app.core.index import *
import json
from src.services.utils.recall_cache import is_recall_repost_on, set_recall_repost
BRAND_RED = "db342e"
def _dem_utf16(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
def brand_styled_msg(rest_text: str, rest_color: str = None) -> "Message":
    brand = "Pham Taii"
    full_text = f"{brand} {rest_text}"
    styles = [
        {"start": 0, "len": _dem_utf16(brand), "st": f"c_{BRAND_RED},b,f_16"},
    ]
    if rest_color:
        styles.append({
            "start": _dem_utf16(brand) + 1,
            "len": _dem_utf16(rest_text),
            "st": f"c_{rest_color},b,f_16",
        })
    return Message(text=full_text, style=json.dumps({"styles": styles, "ver": 0}))
def testSwitchCommand(self, message, data, userId, threadId, type):
    parts = (getattr(message, "text", None) or "").strip().split()
    sub = parts[1].lower() if len(parts) >= 2 else ""
    if sub == "":
        state = is_recall_repost_on(self, threadId)
        status_text = "chống thu hồi: BẬT ✅" if state else "chống thu hồi: TẮT"
        self.replyMessageStyle(status_text, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
        return
    if not self.checkPermission(str(userId), threadId, PermissionLevel.GROUP_ADMIN.value):
        self.replyMessageStyle("Không có quyền dùng lệnh này.", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    if sub in ("on", "bat", "bật"):
        set_recall_repost(self, threadId, True)
        self.replyMessageStyle("Đã BẬT chống thu hồi tin nhắn.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
    elif sub in ("off", "tat", "tắt"):
        set_recall_repost(self, threadId, False)
        self.replyMessageStyle("Đã TẮT chống thu hồi tin nhắn.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
    else:
        self.replyMessageStyle(f"Cú pháp: {self.prefix}antiundo on/off", data, threadId, type, color="yl", title="WARNING", userId=userId)
dependencies = {
    "name":        "antiundo",
    "permission":  0,
    "cooldown":    0,
    "description": "Bật/tắt tự động gửi lại tin nhắn (text/ảnh/link) khi bị thu hồi trong nhóm",
    "alias":       [],
    "main":        testSwitchCommand,
}