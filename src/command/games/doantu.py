import random, threading, time
from app.core.index import *
from src.command.games.game_db import (
    get_balance, update_balance, is_banned, need_register, fmt,
)
_GAMES: dict = {}
_LOCK        = threading.Lock()
_TIMEOUT     = 300
_WIN_REWARD  = 200_000
_MAX_TRIES   = 8
_WORD_POOL = [
    "học sinh","giáo viên","máy tính","điện thoại","ô tô","xe đạp",
    "bạn bè","gia đình","trường học","thư viện","bệnh viện","siêu thị",
    "cà phê","bún bò","phở gà","bánh mì","trà sữa","nước dừa",
    "con mèo","con chó","con gà","con vịt","con bò","con heo",
    "bầu trời","mặt trăng","mặt trời","ngôi sao","đám mây","mưa rào",
    "mùa xuân","mùa hạ","mùa thu","mùa đông","ngày tết","sinh nhật",
    "bóng đá","cầu lông","bơi lội","chạy bộ","leo núi","đánh cờ",
    "ca sĩ","diễn viên","bác sĩ","kỹ sư","lập trình","thiết kế",
    "hà nội","sài gòn","đà nẵng","huế","nha trang","phú quốc",
    "tiếng việt","tiếng anh","toán học","vật lý","hóa học","sinh học",
]
def _mask_word(word: str, guessed_chars: set) -> str:
    result = []
    for ch in word:
        if ch == " ":
            result.append(" ")
        elif ch in guessed_chars:
            result.append(ch)
        else:
            result.append("_")
    return " ".join(result.split())
def _hint_char(word: str, guessed_chars: set, used_wrong: set) -> tuple:
    remaining = set(ch for ch in word if ch != " " and ch not in guessed_chars)
    return remaining
def doantuCommand(self, message, data, userId, threadId, type):
    text   = (message.text or "").strip()
    args   = text.split(None, 2)
    prefix = getattr(self, "prefix", "_")
    name   = self.userName(userId)
    tid    = str(threadId)
    uid    = str(userId)
    sub = args[1].lower() if len(args) > 1 else ""
    if sub in ("tao","tạo","new","start","bat","bắt"):
        with _LOCK:
            if tid in _GAMES:
                self.replyMessageStyle(f"❌ Đang có game Đoán Từ!\nDùng {prefix}doantu stop để hủy.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
            word = random.choice(_WORD_POOL)
            _GAMES[tid] = {
                "word":        word,
                "guessed":     set(),
                "wrong":       set(),
                "tries":       0,
                "host":        uid,
                "started":     time.time(),
                "winner":      None,
            }
        hint = _mask_word(word, set())
        total_chars = len([c for c in word if c != " "])
        msg = (
            f"🔠 ĐOÁN TỪ BẮT ĐẦU!\n{'─'*28}\n"
            f"👑 Tạo bởi: {name}\n"
            f"📝 Từ bí ẩn ({total_chars} ký tự):\n"
            f"   {hint}\n"
            f"{'─'*28}\n"
            f"💬 Gõ 1 chữ cái hoặc đoán cả từ!\n"
            f"🔄 Tối đa {_MAX_TRIES} lần đoán sai\n"
            f"⏰ Tự hủy sau 5 phút"
        )
        self.replyMessage(Message(text=msg), data, threadId, type, ttl=0); return
    if sub in ("stop","huy","hủy","end"):
        with _LOCK:
            g = _GAMES.pop(tid, None)
        if not g:
            self.replyMessageStyle("❌ Không có game nào đang chạy.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
        self.replyMessageStyle(f"🛑 Game đã hủy!\n🔤 Từ bí ẩn là: «{g['word']}»", data, threadId, type, ttl=0, color="yl", title="WARNING", userId=userId); return
    if not sub or sub == "help":
        msg = (
            f"🔠 ĐOÁN TỪ\n{'─'*28}\n"
            f"  {prefix}doantu tạo  — tạo game mới\n"
            f"  {prefix}doantu stop — hủy game\n\n"
            f"Trong game:\n"
            f"  Gõ 1 chữ cái → đoán ký tự\n"
            f"  Gõ cả từ     → đoán toàn bộ\n"
            f"🏆 Đoán đúng nhận {fmt(_WIN_REWARD)} VNĐ"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
    with _LOCK:
        g = _GAMES.get(tid)
        if not g:
            return
        if time.time() - g["started"] > _TIMEOUT:
            word = g["word"]
            _GAMES.pop(tid, None)
            self.replyMessageStyle(f"⏰ Game hết giờ!\n🔤 Từ bí ẩn là: «{word}»", data, threadId, type, ttl=0, color="yl", title="WARNING", userId=userId)
            return
        word    = g["word"]
        guessed = g["guessed"]
        wrong   = g["wrong"]
        guess   = sub.strip().lower()
        if not guess:
            return
        if len(guess.split()) > 1 or len(guess) > 2:
            if guess == word:
                _GAMES.pop(tid, None)
                err = need_register(uid)
                if not err:
                    update_balance(uid, _WIN_REWARD, win=True)
                    bal = get_balance(uid)
                    reward_str = f"🏆 Thưởng: +{fmt(_WIN_REWARD)} VNĐ\n💰 Số dư: {fmt(bal)} VNĐ"
                else:
                    reward_str = ""
                msg = (
                    f"🎉 {name} ĐOÁN ĐÚNG!\n{'─'*28}\n"
                    f"🔤 Từ bí ẩn: «{word}»\n"
                    f"🔄 Đã dùng: {g['tries']} lần sai\n"
                    f"{reward_str}"
                )
                self.replyMessageStyle(msg, data, threadId, type, ttl=0, color="gr", title="SUCCESS", userId=userId)
            else:
                g["tries"] += 1
                remaining  = _MAX_TRIES - g["tries"]
                if remaining <= 0:
                    _GAMES.pop(tid, None)
                    self.replyMessageStyle(f"❌ Hết lượt đoán sai!\n🔤 Từ bí ẩn là: «{word}»", data, threadId, type, ttl=0, color="r", title="ERROR", userId=userId)
                else:
                    mask = _mask_word(word, guessed)
                    wrong_str = " ".join(sorted(wrong)) if wrong else "chưa có"
                    self.replyMessageStyle(f"❌ Sai rồi! Còn {remaining} lần.\n📝 {mask}\n🚫 Sai: {wrong_str}", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
            return
        if len(guess) != 1 or not guess.isalpha():
            return
        if guess in guessed or guess in wrong:
            self.replyMessageStyle(f"⚠️ Chữ «{guess}» đã được đoán rồi!", data, threadId, type, ttl=15000, color="yl", title="WARNING", userId=userId)
            return
        if guess in word:
            guessed.add(guess)
            remaining_chars = _hint_char(word, guessed, wrong)
            mask = _mask_word(word, guessed)
            if not remaining_chars:
                _GAMES.pop(tid, None)
                err = need_register(uid)
                if not err:
                    update_balance(uid, _WIN_REWARD // 2, win=True)
                    bal = get_balance(uid)
                    reward_str = f"🏆 Thưởng: +{fmt(_WIN_REWARD//2)} VNĐ\n💰 Số dư: {fmt(bal)} VNĐ"
                else:
                    reward_str = ""
                self.replyMessageStyle(f"🎉 {name} hoàn thành!\n🔤 Từ: «{word}»\n{reward_str}", data, threadId, type, ttl=0, color="gr", title="SUCCESS", userId=userId)
            else:
                self.replyMessageStyle(f"✅ «{guess}» có trong từ!\n📝 {mask}\n🔤 Còn {len(remaining_chars)} ký tự", data, threadId, type, ttl=30000, color="gr", title="SUCCESS", userId=userId)
        else:
            wrong.add(guess)
            g["tries"] += 1
            remaining_tries = _MAX_TRIES - g["tries"]
            mask = _mask_word(word, guessed)
            wrong_str = " ".join(sorted(wrong))
            if remaining_tries <= 0:
                _GAMES.pop(tid, None)
                self.replyMessageStyle(f"❌ Hết lượt!\n🔤 Từ bí ẩn là: «{word}»", data, threadId, type, ttl=0, color="r", title="ERROR", userId=userId)
            else:
                self.replyMessageStyle(f"❌ «{guess}» không có trong từ!\n📝 {mask}\n🚫 Sai ({g['tries']}): {wrong_str}\n🔄 Còn {remaining_tries} lần sai", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
dependencies = {
    "name": "doantu", "alias": ["dt"],
    "permission": 0, "cooldown": 1,
    "description": "Đoán Từ - đoán từ bí ẩn từng chữ cái trong nhóm",
    "main": doantuCommand,
}