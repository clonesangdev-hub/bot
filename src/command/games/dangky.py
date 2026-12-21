from app.core.index import *
from src.command.games.game_db import register
def dangkyCommand(self, message, data, userId, threadId, type):
    name = self.userName(userId)
    res = register(str(userId), name)
    icon = "✅" if res["ok"] else "❌"
    self.replyMessageStyle(f"{icon} {res['msg']}", data, threadId, type, ttl=60000, color=("gr" if res["ok"] else "r"), title=("SUCCESS" if res["ok"] else "ERROR"), userId=userId)
dependencies = {
    "name":        "dangky",
    "alias":       ["dk"],
    "permission":  0,
    "cooldown":    10,
    "description": "Đăng ký tài khoản game",
    "main":        dangkyCommand,
}