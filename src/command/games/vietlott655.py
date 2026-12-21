import random
from app.core.index import *
from src.command.games.game_db import (
    get_balance, update_balance, is_banned, need_register,
    fmt, parse_amount,
)
_MIN_BET  = 10_000
_TICKET   = 10_000
_PRIZE    = {3:5, 4:50, 5:500, 6:5000}
def _draw():
    return sorted(random.sample(range(1,56), 6))
def _parse_numbers(raw_list):
    nums = []
    for r in raw_list:
        try:
            n = int(r)
            if 1 <= n <= 55:
                nums.append(n)
        except ValueError:
            pass
    return sorted(set(nums))
def vietlott655Command(self, message, data, userId, threadId, type):
    text   = (message.text or "").strip()
    args   = text.split()
    prefix = getattr(self, "prefix", "_")
    name   = self.userName(userId)
    err = need_register(userId)
    if err:
        self.replyMessageStyle(err, data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if is_banned(userId):
        self.replyMessageStyle("❌ Tài khoản bị khóa.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if len(args) < 2:
        msg = (
            f"🎫 VIETLOTT 6/55\n{'─'*30}\n"
            f"Cú pháp:\n"
            f"  {prefix}vietlott655 random [tiền]\n"
            f"  {prefix}vl655 [n1] [n2]...[n6] [tiền]\n\n"
            f"• Chọn 6 số từ 1-55 (hoặc random)\n"
            f"• Giá 1 vé: {fmt(_TICKET)} VNĐ\n\n"
            f"🏆 Giải thưởng:\n"
            f"  3 số khớp → x5  | 4 số → x50\n"
            f"  5 số khớp → x500| 6 số → JACKPOT x5000"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
    balance  = get_balance(userId)
    is_rand  = args[1].lower() in ("random","r","rand")
    if is_rand:
        chosen = _draw()
        bet_raw = args[2] if len(args) > 2 else str(_TICKET)
    else:
        nums_raw = args[1:-1]
        bet_raw  = args[-1]
        chosen   = _parse_numbers(nums_raw)
        if len(chosen) != 6:
            self.replyMessageStyle(f"❌ Cần đúng 6 số từ 1-55!\nBạn cung cấp: {len(chosen)} số hợp lệ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    try:
        bet = round(parse_amount(bet_raw, balance))
    except Exception:
        bet = _TICKET
    bet = max(_TICKET, bet)
    tickets = bet // _TICKET
    bet     = tickets * _TICKET
    if bet > balance:
        self.replyMessageStyle(f"❌ Không đủ tiền!\nBạn có: {fmt(balance)} VNĐ\nCần:    {fmt(bet)} VNĐ ({tickets} vé)", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    drawn   = _draw()
    matches = len(set(chosen) & set(drawn))
    mult    = _PRIZE.get(matches, 0)
    profit  = (bet * mult) - bet if mult else -bet
    update_balance(userId, profit, win=(mult > 0))
    new_balance = get_balance(userId)
    chosen_str = " ".join(f"[{n:02d}]" for n in chosen)
    drawn_str  = " ".join(
        f"**[{n:02d}]**" if n in chosen else f"[{n:02d}]"
        for n in drawn
    )
    header = "🎉 TRÚNG THƯỞNG" if mult else "😢 KHÔNG TRÚNG"
    msg = (
        f"🎫 VIETLOTT 6/55\n{'─'*30}\n"
        f"👤 {name} ({tickets} vé)\n"
        f"🎯 Số bạn chọn:\n  {chosen_str}\n"
        f"🎰 Kết quả quay:\n  {drawn_str}\n"
        f"{'─'*30}\n"
        f"🔢 Khớp: {matches}/6 số\n"
    )
    if mult:
        msg += f"🏆 Giải thưởng: x{mult} (Thắng +{fmt(bet*mult - bet)} VNĐ)\n"
    else:
        msg += f"😢 Thua: -{fmt(bet)} VNĐ\n"
    msg += f"📈 Số dư: {fmt(balance)} → {fmt(new_balance)} VNĐ"
    self.replyMessageStyle(msg, data, threadId, type, ttl=90000, color=("gr" if mult else "r"), title=("SUCCESS" if mult else "ERROR"), userId=userId)
dependencies = {
    "name": "vietlott655", "alias": ["vl655","vietlott"],
    "permission": 0, "cooldown": 10,
    "description": "Vietlott 6/55 - chọn 6 số may mắn từ 1-55",
    "main": vietlott655Command,
}