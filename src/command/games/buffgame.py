from app.core.index import *
from src.command.games.game_db import buff as buff_fn, get_player
from src.command.games._account_shared import check_high_admin, get_mentions, extract_amount_arg
def buffCommand(self, message, data, userId, threadId, type):
    if not check_high_admin(self, userId, threadId):
        self.replyMessageStyle("❌ Lệnh này chỉ dành cho Admin cấp cao (High Admin) trở lên.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    text = (message.text or "").strip().split()
    mentions = get_mentions(message, data)
    prefix = getattr(self, "prefix", "_")
    if len(text) < 2 or not mentions:
        self.replyMessageStyle(f"💎 BUFF TIỀN\nCú pháp: {prefix}buff [số tiền] [@người chơi]", data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId)
        return
    to_uid = str(mentions[0])
    target_p = get_player(to_uid)
    ref_balance = target_p["balance"] if target_p else 0
    try:
        amt = extract_amount_arg(text[1:], ref_balance)
    except Exception:
        self.replyMessageStyle(f"❌ Số tiền không hợp lệ.\nCú pháp: {prefix}buff [số tiền] [@người chơi]", data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId)
        return
    res = buff_fn(to_uid, amt)
    icon = "✅" if res["ok"] else "❌"
    self.replyMessageStyle(f"{icon} {res['msg']}", data, threadId, type, ttl=60000, color=("gr" if res["ok"] else "r"), title=("SUCCESS" if res["ok"] else "ERROR"), userId=userId)
dependencies = {
    "name":        "buffgame",
    "alias":       ["buff"],
    "permission":  2,
    "cooldown":    3,
    "description": "[High Admin+] Cộng/trừ tiền cho người chơi",
    "main":        buffCommand,
}