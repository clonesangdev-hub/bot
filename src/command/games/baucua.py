import random
from app.core.index import *
from src.command.games.game_db import (
    get_balance, update_balance, is_banned, need_register,
    fmt, parse_amount,
)
_MIN_BET = 1_000
SYMBOLS = ["bầu","cua","tôm","cá","gà","nai"]
SYM_EMO = {"bầu":"🎃","cua":"🦀","tôm":"🦐","cá":"🐟","gà":"🐓","nai":"🦌"}
ALIASES  = {
    "bau":"bầu","bầu":"bầu",
    "cua":"cua",
    "tom":"tôm","tôm":"tôm",
    "ca":"cá","cá":"cá",
    "ga":"gà","gà":"gà",
    "nai":"nai",
}
def _roll():
    return [random.choice(SYMBOLS) for _ in range(3)]
def _fmt_dice(dice):
    return "  ".join(f"{SYM_EMO[s]}{s}" for s in dice)
def _parse_sym(raw):
    return ALIASES.get(raw.lower().strip())
def baucuaCommand(self, message, data, userId, threadId, type):
    text   = (message.text or "").strip()
    args   = text.split()
    prefix = getattr(self, "prefix", "_")
    name   = self.userName(userId)
    err = need_register(userId)
    if err:
        self.replyMessageStyle(err, data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if is_banned(userId):
        self.replyMessageStyle("❌ Tài khoản bị khóa.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if len(args) < 3:
        sym_list = " | ".join(f"{SYM_EMO[s]}{s}" for s in SYMBOLS)
        msg = (
            f"🦀 BẦU CUA TÔM CÁ\n{'─'*30}\n"
            f"Cú pháp: {prefix}baucua [con] [tiền]\n"
            f"Alias:   {prefix}bc [con] [tiền]\n\n"
            f"Con vật: {sym_list}\n\n"
            f"💰 Thắng tùy số mặt khớp:\n"
            f"   1 mặt: x2 | 2 mặt: x3 | 3 mặt: x4"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
    sym = _parse_sym(args[1])
    if not sym:
        valid = ", ".join(SYMBOLS)
        self.replyMessageStyle(f"❌ Con vật không hợp lệ!\nChọn: {valid}", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    balance = get_balance(userId)
    try:
        bet = round(parse_amount(args[2], balance))
    except Exception:
        self.replyMessageStyle("❌ Số tiền không hợp lệ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if bet < _MIN_BET:
        self.replyMessageStyle(f"❌ Cược tối thiểu {fmt(_MIN_BET)} VNĐ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if bet > balance:
        self.replyMessageStyle(f"❌ Không đủ tiền! Bạn có {fmt(balance)} VNĐ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    dice   = _roll()
    hits   = dice.count(sym)
    profit = bet * hits if hits > 0 else -bet
    update_balance(userId, profit, win=hits > 0)
    new_balance = get_balance(userId)
    header = "✅ THẮNG" if hits > 0 else "❌ THUA"
    msg = (
        f"{header}\n{'─'*30}\n"
        f"👤 {name}\n"
        f"🎲 {_fmt_dice(dice)}\n"
        f"🎯 Bạn chọn: {SYM_EMO[sym]}{sym}\n"
        f"📊 Khớp: {hits}/3 mặt\n{'─'*30}\n"
        f"💰 Cược: {fmt(bet)} VNĐ\n"
    )
    if hits > 0:
        msg += f"🎉 Thắng: +{fmt(abs(profit))} VNĐ (x{hits+1})\n"
    else:
        msg += f"😢 Thua: -{fmt(bet)} VNĐ\n"
    msg += f"📈 Số dư: {fmt(balance)} → {fmt(new_balance)} VNĐ"
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color=("gr" if hits > 0 else "r"), title=("SUCCESS" if hits > 0 else "ERROR"), userId=userId)
dependencies = {
    "name": "baucua", "alias": ["bc"],
    "permission": 0, "cooldown": 3,
    "description": "Bầu Cua Tôm Cá - đặt cược con vật trên 3 xúc xắc",
    "main": baucuaCommand,
}