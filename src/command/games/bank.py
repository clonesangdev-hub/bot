from app.core.index import *
from src.command.games.game_db import get_player, get_balance, transfer, fmt
from src.command.games._account_shared import get_mentions, extract_amount_arg, _MIN_TRANSFER
def bankCommand(self, message, data, userId, threadId, type):
    text = (message.text or "").strip()
    args = text.split()
    prefix = getattr(self, "prefix", "_")
    mentions = get_mentions(message, data)
    p = get_player(str(userId))
    if not p:
        self.replyMessageStyle(f"❌ Bạn chưa đăng ký!\n📝 Dùng {prefix}dangky.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    if p.get("banned"):
        self.replyMessageStyle("❌ Tài khoản bị khóa.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    if len(args) < 2 or not mentions:
        bal = p["balance"]
        msg = (
            f"💳 CHUYỂN TIỀN\n{'─'*28}\n"
            f"Cú pháp: {prefix}bank [số tiền] [@người nhận]\n\n"
            f"💰 Số dư của bạn: {fmt(bal)} VNĐ\n"
            f"Tối thiểu: {fmt(_MIN_TRANSFER)} VNĐ"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId)
        return
    to_uid = str(mentions[0])
    to_p = get_player(to_uid)
    if not to_p:
        self.replyMessageStyle("❌ Người nhận chưa đăng ký tài khoản.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    try:
        amount = round(extract_amount_arg(args[1:], p["balance"]))
    except Exception:
        self.replyMessageStyle(f"❌ Số tiền không hợp lệ.\nCú pháp: {prefix}bank [số tiền] [@người nhận]", data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId)
        return
    if amount < _MIN_TRANSFER:
        self.replyMessageStyle(f"❌ Tối thiểu {fmt(_MIN_TRANSFER)} VNĐ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
        return
    res = transfer(str(userId), to_uid, amount)
    icon = "✅" if res["ok"] else "❌"
    extra = f"\n💰 Số dư của bạn: {fmt(get_balance(str(userId)))} VNĐ" if res["ok"] else ""
    self.replyMessageStyle(f"{icon} {res['msg']}{extra}", data, threadId, type, ttl=60000, color=("gr" if res["ok"] else "r"), title=("SUCCESS" if res["ok"] else "ERROR"), userId=userId)
dependencies = {
    "name":        "bank",
    "alias":       ["chuyen"],
    "permission":  0,
    "cooldown":    5,
    "description": "Chuyển tiền cho người chơi khác",
    "main":        bankCommand,
}