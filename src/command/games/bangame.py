from app.core.index import *
from src.command.games.game_db import ban, get_player
from src.command.games._account_shared import check_high_admin, get_mentions
def banGameCommand(self, message, data, userId, threadId, type):
    if not check_high_admin(self, userId, threadId):
        self.replyMessageStyle("❌ Lệnh này chỉ dành cho Admin cấp cao (High Admin) trở lên.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    mentions = get_mentions(message, data)
    if not mentions:
        self.replyMessageStyle(f"❌ Tag người chơi cần khóa: {getattr(self, 'prefix', '/')}ban @tên", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    target = str(mentions[0])
    ban(target)
    p = get_player(target)
    tname = p["name"] if p else target
    self.replyMessageStyle(f"🔒 Đã khóa tài khoản của {tname}.", data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "bangame",
    "alias":       ["ban"],
    "permission":  2,
    "cooldown":    3,
    "description": "[High Admin+] Khóa tài khoản người chơi",
    "main":        banGameCommand,
}