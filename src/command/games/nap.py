from app.core.index import *
from src.command.games.game_db import get_balance, fmt
def napCommand(self, message, data, userId, threadId, type):
    prefix = getattr(self, "prefix", "_")
    self.replyMessageStyle((
            f"📥 NẠP TIỀN\n{'─'*28}\n"
            f"Để nạp tiền vào tài khoản game:\n"
            f"1. Liên hệ admin nhóm\n"
            f"2. Admin sẽ dùng {prefix}buff [số] [@bạn] để cộng tiền\n\n"
            f"💰 Số dư hiện tại: {fmt(get_balance(str(userId)))} VNĐ"
        ), data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "nap",
    "alias":       ["deposit"],
    "permission":  0,
    "cooldown":    10,
    "description": "Thông tin nạp tiền vào game",
    "main":        napCommand,
}