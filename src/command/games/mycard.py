import time
from app.core.index import *
from src.command.games.game_db import get_player, fmt
def mycardCommand(self, message, data, userId, threadId, type):
    p = get_player(str(userId))
    if not p:
        self.replyMessageStyle(f"❌ Bạn chưa đăng ký!\n📝 Dùng {getattr(self, 'prefix', '/')}dangky để đăng ký.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    total_w = p.get("total_win", 0)
    total_l = p.get("total_lose", 0)
    games = p.get("games", 0)
    wr = f"{total_w/(total_w+total_l)*100:.1f}%" if (total_w + total_l) > 0 else "N/A"
    msg = (
        f"🪪 THÔNG TIN TÀI KHOẢN\n{'─'*28}\n"
        f"👤 Tên: {p['name']}\n"
        f"💰 Số dư: {fmt(p['balance'])} VNĐ\n"
        f"{'─'*28}\n"
        f"🎮 Ván đã chơi: {games}\n"
        f"🏆 Tổng thắng:  {fmt(total_w)} VNĐ\n"
        f"😢 Tổng thua:   {fmt(total_l)} VNĐ\n"
        f"📊 Tỉ lệ thắng: {wr}\n"
        f"{'─'*28}\n"
        f"📅 Đăng ký: {p.get('reg_time', 'N/A')}\n"
        f"🎁 Daily: {'Đã nhận hôm nay' if p.get('last_daily') == time.strftime('%Y-%m-%d') else 'Chưa nhận'}"
    )
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "mycard",
    "alias":       ["taikhoan", "card"],
    "permission":  0,
    "cooldown":    5,
    "description": "Xem thông tin tài khoản và số dư",
    "main":        mycardCommand,
}