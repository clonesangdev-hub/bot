import random
from app.core.index import *
from src.command.games.game_db import (
    get_balance, update_balance, is_banned, need_register,
    fmt, parse_amount,
)
_MIN_BET = 1_000
CHOICES = {
    "keo":  ("kéo",  "✌️"),
    "bua":  ("búa",  "✊"),
    "bao":  ("bao",  "🖐️"),
    "kéo":  ("kéo",  "✌️"),
    "búa":  ("búa",  "✊"),
}
WINS_AGAINST = {"keo":"bao","bua":"keo","bao":"bua"}
def _parse_choice(raw):
    return CHOICES.get(raw.lower().strip())
def keobuabaoCommand(self, message, data, userId, threadId, type):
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
        msg = (
            f"✊ KÉO BÚA BAO\n{'─'*28}\n"
            f"Cú pháp: {prefix}keobuabao [kéo/búa/bao] [tiền]\n"
            f"Alias:   {prefix}kbb [k/b/bao] [tiền]\n\n"
            f"✌️ Kéo | ✊ Búa | 🖐️ Bao\n"
            f"Kéo thắng Bao | Búa thắng Kéo | Bao thắng Búa\n\n"
            f"💰 Thắng: x2 | Hòa: hoàn tiền | Thua: mất cược"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
    choice_raw = args[1].lower().strip()
    shortcuts = {"k":"keo","b":"bua","bao":"bao","keo":"keo","bua":"bua",
                 "kéo":"keo","búa":"bua"}
    choice_key = shortcuts.get(choice_raw)
    if not choice_key:
        self.replyMessageStyle("❌ Chọn: kéo / búa / bao (hoặc k/b)", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    balance = get_balance(userId)
    try:
        bet = round(parse_amount(args[2], balance))
    except Exception:
        self.replyMessageStyle("❌ Số tiền không hợp lệ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if bet < _MIN_BET:
        self.replyMessageStyle(f"❌ Cược tối thiểu {fmt(_MIN_BET)} VNĐ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if bet > balance:
        self.replyMessageStyle(f"❌ Không đủ tiền! Bạn có {fmt(balance)} VNĐ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    bot_choice = random.choice(["keo","bua","bao"])
    c_names    = {"keo":"Kéo","bua":"Búa","bao":"Bao"}
    c_emojis   = {"keo":"✌️","bua":"✊","bao":"🖐️"}
    player_name = c_names[choice_key]
    bot_name    = c_names[bot_choice]
    player_emo  = c_emojis[choice_key]
    bot_emo     = c_emojis[bot_choice]
    if choice_key == bot_choice:
        result, profit, header = "hoa", 0, "🤝 HÒA"
    elif WINS_AGAINST[choice_key] == bot_choice:
        result, profit, header = "win", bet, "✅ THẮNG"
    else:
        result, profit, header = "lose", -bet, "❌ THUA"
    update_balance(userId, profit, win=(result == "win"))
    new_balance = get_balance(userId)
    msg = (
        f"{header}\n{'─'*28}\n"
        f"👤 {name}: {player_emo} {player_name}\n"
        f"🤖 Bot:  {bot_emo} {bot_name}\n"
        f"{'─'*28}\n"
        f"💰 Cược: {fmt(bet)} VNĐ\n"
    )
    if result == "win":
        msg += f"🎉 Thắng: +{fmt(profit)} VNĐ\n"
    elif result == "lose":
        msg += f"😢 Thua: -{fmt(bet)} VNĐ\n"
    else:
        msg += f"🤝 Hoàn lại: {fmt(bet)} VNĐ\n"
    msg += f"📈 Số dư: {fmt(balance)} → {fmt(new_balance)} VNĐ"
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color=("gr" if result == "win" else "yl" if result == "hoa" else "r"), title=("SUCCESS" if result == "win" else "WARNING" if result == "hoa" else "ERROR"), userId=userId)
dependencies = {
    "name": "keobuabao", "alias": ["kbb"],
    "permission": 0, "cooldown": 3,
    "description": "Kéo Búa Bao - đấu với Bot AI",
    "main": keobuabaoCommand,
}