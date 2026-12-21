from app.core.index import *
from src.command.games.game_db import get_player, fmt
def loginCommand(self, message, data, userId, threadId, type):
    p = get_player(str(userId))
    if not p:
        self.replyMessageStyle(f"❌ Bạn chưa có tài khoản!\n📝 Dùng {getattr(self, 'prefix', '/')}dangky để đăng ký.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    if p.get("banned"):
        self.replyMessageStyle("❌ Tài khoản bị khóa. Liên hệ admin.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    msg = (
        f"✅ ĐĂNG NHẬP THÀNH CÔNG\n{'─'*28}\n"
        f"👤 {p['name']}\n"
        f"💰 Số dư: {fmt(p['balance'])} VNĐ\n"
        f"🎮 Số ván: {p.get('games', 0)}\n"
        f"📅 Đăng ký: {p.get('reg_time', 'N/A')}"
    )
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "login",
    "alias":       ["dangnhap"],
    "permission":  0,
    "cooldown":    5,
    "description": "Đăng nhập tài khoản game (xem thông tin)",
    "main":        loginCommand,
}