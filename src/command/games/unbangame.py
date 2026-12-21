from app.core.index import *
from src.command.games.game_db import unban, get_player
from src.command.games._account_shared import check_high_admin, get_mentions
def unbanGameCommand(self, message, data, userId, threadId, type):
    if not check_high_admin(self, userId, threadId):
        self.replyMessageStyle("❌ Lệnh này chỉ dành cho Admin cấp cao (High Admin) trở lên.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    mentions = get_mentions(message, data)
    if not mentions:
        self.replyMessageStyle(f"❌ Tag người chơi cần mở khóa: {getattr(self, 'prefix', '/')}unban @tên", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    target = str(mentions[0])
    unban(target)
    p = get_player(target)
    tname = p["name"] if p else target
    self.replyMessageStyle(f"🔓 Đã mở khóa tài khoản của {tname}.", data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "unbangame",
    "alias":       ["unban"],
    "permission":  2,
    "cooldown":    3,
    "description": "[High Admin+] Mở khóa tài khoản người chơi",
    "main":        unbanGameCommand,
}