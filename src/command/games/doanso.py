import random, threading, time
from app.core.index import *
from src.command.games.game_db import (
    get_balance, update_balance, is_banned, need_register,
    fmt, parse_amount,
)
_GAMES: dict = {}
_LOCK  = threading.Lock()
_TIMEOUT = 300
_DEFAULT_MAX    = 100
_DEFAULT_TRIES  = 10
_BASE_REWARD    = 500_000
_REWARD_MULT    = {1:10, 2:8, 3:6, 4:4, 5:3, 6:2, 7:1.5, 8:1.2, 9:1.1, 10:1}
def _cleanup(thread_id):
    with _LOCK:
        _GAMES.pop(str(thread_id), None)
def doansoCommand(self, message, data, userId, threadId, type):
    text   = (message.text or "").strip()
    args   = text.split()
    prefix = getattr(self, "prefix", "_")
    name   = self.userName(userId)
    tid    = str(threadId)
    sub = args[1].lower() if len(args) > 1 else ""
    if sub in ("tao","tạo","new","start","bat","bắt"):
        with _LOCK:
            if tid in _GAMES:
                self.replyMessageStyle(f"❌ Đang có game Đoán Số trong nhóm này!\nDùng {prefix}doanso stop để hủy.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
            try:
                max_n = int(args[2]) if len(args) > 2 else _DEFAULT_MAX
                max_n = max(10, min(1000, max_n))
            except Exception:
                max_n = _DEFAULT_MAX
            tries = _DEFAULT_TRIES
            secret = random.randint(1, max_n)
            _GAMES[tid] = {
                "secret":   secret,
                "max":      max_n,
                "tries":    tries,
                "used":     0,
                "guesses":  [],
                "host":     str(userId),
                "started":  time.time(),
            }
        msg = (
            f"🔢 ĐOÁN SỐ BẮT ĐẦU!\n{'─'*28}\n"
            f"👤 Tạo bởi: {name}\n"
            f"🎯 Số bí ẩn: 1 - {max_n}\n"
            f"🔄 Số lượt: {tries}\n"
            f"{'─'*28}\n"
            f"💬 Gõ số để đoán!\n"
            f"⏰ Tự hủy sau 5 phút không có lượt đoán."
        )
        self.replyMessage(Message(text=msg), data, threadId, type, ttl=0)
        return
    if sub in ("stop","huy","hủy","end"):
        with _LOCK:
            g = _GAMES.pop(tid, None)
        if not g:
            self.replyMessageStyle("❌ Không có game nào đang chạy.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
        self.replyMessageStyle(f"🛑 Game đã hủy!\n🔢 Số bí ẩn là: {g['secret']}", data, threadId, type, ttl=0, color="yl", title="WARNING", userId=userId)
        return
    if not sub or sub in ("help","giup","giúp"):
        msg = (
            f"🔢 ĐOÁN SỐ\n{'─'*28}\n"
            f"  {prefix}doanso tạo [max]  — tạo game mới\n"
            f"  {prefix}doanso stop       — hủy game\n"
            f"  [số bất kỳ]               — đoán số\n\n"
            f"🏆 Thưởng: Đoán ít lượt hơn → thưởng cao hơn"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
    try:
        guess = int(sub)
    except ValueError:
        return
    with _LOCK:
        g = _GAMES.get(tid)
        if not g:
            return
        if time.time() - g["started"] > _TIMEOUT:
            secret = g["secret"]
            _GAMES.pop(tid, None)
            self.replyMessageStyle(f"⏰ Game hết giờ!\n🔢 Số bí ẩn là: {secret}", data, threadId, type, ttl=0, color="yl", title="WARNING", userId=userId)
            return
        g["used"] += 1
        g["guesses"].append(guess)
        g["started"] = time.time()
        remaining = g["tries"] - g["used"]
        if guess == g["secret"]:
            secret = g["secret"]
            used   = g["used"]
            _GAMES.pop(tid, None)
            reward = 0
            err = need_register(userId)
            if not err and not is_banned(userId):
                mult   = _REWARD_MULT.get(used, 1)
                reward = int(_BASE_REWARD * mult)
                update_balance(userId, reward, win=True)
            msg = (
                f"🎉 {name} ĐOÁN ĐÚNG!\n{'─'*28}\n"
                f"🔢 Số bí ẩn: {secret}\n"
                f"🔄 Lượt dùng: {used}/{_DEFAULT_TRIES}\n"
            )
            if reward:
                msg += f"🏆 Thưởng: +{fmt(reward)} VNĐ\n"
                msg += f"💰 Số dư: {fmt(get_balance(userId))} VNĐ"
            self.replyMessageStyle(msg, data, threadId, type, ttl=0, color="gr", title="SUCCESS", userId=userId)
        elif remaining <= 0:
            secret = g["secret"]
            _GAMES.pop(tid, None)
            self.replyMessageStyle(f"😢 Hết lượt!\n🔢 Số bí ẩn là: {secret}", data, threadId, type, ttl=0, color="r", title="ERROR", userId=userId)
        else:
            hint  = "📈 Cao hơn" if guess < g["secret"] else "📉 Thấp hơn"
            guesses_str = " ".join(str(n) for n in g["guesses"])
            msg = (
                f"🔢 {guess} → {hint}!\n"
                f"🔄 Còn {remaining} lượt\n"
                f"📝 Đã đoán: {guesses_str}"
            )
            self.replyMessage(Message(text=msg), data, threadId, type, ttl=30000)
dependencies = {
    "name": "doanso", "alias": ["ds"],
    "permission": 0, "cooldown": 2,
    "description": "Đoán Số - đoán số bí ẩn trong nhóm để nhận thưởng",
    "main": doansoCommand,
}