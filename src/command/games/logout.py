from app.core.index import *
from src.command.games.game_db import get_player, fmt
def logoutCommand(self, message, data, userId, threadId, type):
    p = get_player(str(userId))
    if not p:
        self.replyMessageStyle("❌ Bạn chưa đăng ký tài khoản.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    self.replyMessageStyle(f"👋 {p['name']} đã đăng xuất!\n💰 Số dư: {fmt(p['balance'])} VNĐ", data, threadId, type, ttl=30000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "logout",
    "alias":       ["dangxuat"],
    "permission":  0,
    "cooldown":    5,
    "description": "Đăng xuất tài khoản game",
    "main":        logoutCommand,
}