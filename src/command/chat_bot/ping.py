import time
from app.core.index import *
def PingCommand(self, message_obj, data, user_id, thread_id, thread_type):
    start_time = time.time()
    self.replyMessageStyle(
        "Đang check...", data, thread_id, thread_type,
        color="or", title="PING", userId=user_id
    )
    ping_ms = (time.time() - start_time) * 1000
    text = f"🏓 Pong! Độ trễ hiện tại: {ping_ms:.2f}ms"
    self.sendMentionStyle(text, user_id, thread_id, thread_type)
dependencies = {
    "name":        "ping",
    "permission":  0,
    "cooldown":    3,
    "description": "Xem ping của bot",
    "alias":       [],
    "main":        PingCommand,
}