from app.core.index import *
from src.command.games.game_db import top_players, fmt
def rankCommand(self, message, data, userId, threadId, type):
    players = top_players(10)
    if not players:
        self.replyMessageStyle("❌ Chưa có người chơi nào đăng ký.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    medals = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
    rows = []
    for i, (uid, p) in enumerate(players):
        marker = " ◄ Bạn" if uid == str(userId) else ""
        rows.append(f"{medals[i]} {p['name']}: {fmt(p['balance'])} VNĐ{marker}")
    msg = f"🏆 TOP 10 GIÀU NHẤT\n{'─'*28}\n" + "\n".join(rows)
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "rank",
    "alias":       ["xephang", "top"],
    "permission":  0,
    "cooldown":    10,
    "description": "Bảng xếp hạng người giàu nhất",
    "main":        rankCommand,
}