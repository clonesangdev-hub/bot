from app.core.index import *
from src.command.games.game_db import get_balance, parse_amount, fmt
def rutCommand(self, message, data, userId, threadId, type):
    text = (message.text or "").strip().split()
    bal = get_balance(str(userId))
    prefix = getattr(self, "prefix", "_")
    try:
        amt = round(parse_amount(text[1], bal)) if len(text) > 1 else bal
    except Exception:
        amt = bal
    self.replyMessageStyle((
            f"📤 YÊU CẦU RÚT TIỀN\n{'─'*28}\n"
            f"💰 Số tiền muốn rút: {fmt(amt)} VNĐ\n"
            f"📊 Số dư hiện tại: {fmt(bal)} VNĐ\n\n"
            f"Vui lòng liên hệ admin nhóm để được xử lý.\n"
            f"Admin dùng: {prefix}buff [-{amt}] [@bạn]"
        ), data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "rut",
    "alias":       ["withdraw"],
    "permission":  0,
    "cooldown":    10,
    "description": "Yêu cầu rút tiền từ game",
    "main":        rutCommand,
}