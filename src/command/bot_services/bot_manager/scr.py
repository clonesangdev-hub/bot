from app.core.index import *
from api.util.Enum import MsgStyle
def _ok(self, msg, data, threadId, type):
    self.replyMessageStyle(msg, data, threadId, type,
                           color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.name)
def _warn(self, msg, data, threadId, type):
    self.replyMessageStyle(msg, data, threadId, type,
                           color=MsgStyle.WARNING.value, title=MsgStyle.WARNING.name)
def is_private_chat_off(self) -> bool:
    settings = read_settings(self.uid)
    return bool(settings.get("privateChatOff"))
def scrCommand(self, message, data, userId, threadId, type):
    p = self.prefix
    c = self.rawCommand
    parts = (message.text or "").strip().split()
    settings = read_settings(self.uid)
    enabled  = not settings.get("privateChatOff")
    if len(parts) < 2:
        return _warn(self,
            f"📍Use: {p}{c} on | off\n"
            f"Trạng thái hiện tại: {'BẬT' if enabled else 'TẮT'}",
            data, threadId, type
        )
    action = parts[1].lower()
    if action in ("on", "bat", "bật"):
        settings.pop("privateChatOff", None)
        write_settings(self.uid, settings)
        return _ok(self, "Đã BẬT: bot sẽ phản hồi tin nhắn riêng (chat 1-1).", data, threadId, type)
    if action in ("off", "tat", "tắt"):
        settings["privateChatOff"] = True
        write_settings(self.uid, settings)
        return _ok(self, "Đã TẮT: bot sẽ không phản hồi tin nhắn riêng (chat 1-1) nữa.", data, threadId, type)
    return _warn(self, f"📍Use: {p}{c} on | off", data, threadId, type)
dependencies = {
    "name":        "scr",
    "permission":  2,
    "description": "Bật/tắt bot phản hồi tin nhắn riêng (chat 1-1)",
    "cooldown":    3,
    "main":        scrCommand,
}