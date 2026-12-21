import os
import re
import json
import time
import random
import unicodedata
import threading
from app.core.index import *
from app.module.commandLoader import _reply_rich, removeMention
WORDS_FILE = "data/doantu-words.json"
COLOR_GREEN  = "c_15a85f"
COLOR_ORANGE = "c_f27806"
REACT_LIKE     = "👍"
REACT_SAD      = "😢"
REACT_WOW      = "😮"
REACT_CONFUSED = "😕"
DIFFICULTY_PRESETS = {
    "easy":   {"label": "Easy",   "reveal_ratio": 0.45, "reward_min": 350, "reward_max": 800,
               "ttl_ms": 150_000, "max_hints": 3},
    "normal": {"label": "Normal", "reveal_ratio": 0.30, "reward_min": 500, "reward_max": 1100,
               "ttl_ms": 120_000, "max_hints": 2},
    "hard":   {"label": "Hard",   "reveal_ratio": 0.18, "reward_min": 900, "reward_max": 1800,
               "ttl_ms": 120_000, "max_hints": 1},
}
_WORDS_DB: list = []
_words_lock = threading.Lock()
def _load_words_db() -> list:
    global _WORDS_DB
    with _words_lock:
        if _WORDS_DB:
            return _WORDS_DB
        try:
            with open(WORDS_FILE, encoding="utf-8") as f:
                _WORDS_DB = json.load(f)
            logger.errorw(f"[doantu] Loaded {len(_WORDS_DB)} words from database")
        except Exception as e:
            logger.errorw(f"[doantu] Failed to load words database: {e}")
            _WORDS_DB = [
                {"word": "con meo", "category": "Động vật", "explain": "Loài động vật có móng vuốt sắc"},
                {"word": "qua xoai", "category": "Trái cây", "explain": "Trái cây nhiệt đới ngọt"},
            ]
        return _WORDS_DB
_active_games: dict = {}
_used_words: dict = {}
_timers: dict = {}
_glock = threading.Lock()
def _key(tid, uid):
    return (str(tid), str(uid))
def _extract_text(obj) -> str:
    if obj is None:
        return ""
    txt = getattr(obj, "text", None)
    if txt:
        return str(txt)
    if isinstance(obj, dict):
        c = obj.get("text") or obj.get("content")
        if isinstance(c, dict):
            c = c.get("title") or c.get("text")
        if c:
            return str(c)
    content = getattr(obj, "content", None)
    if isinstance(content, dict):
        content = content.get("title") or content.get("text")
    if content:
        return str(content)
    return ""
def _get_raw_text(*objs) -> str:
    for o in objs:
        t = _extract_text(o)
        if t and t.strip():
            return t.strip()
    return ""
def _get_play_text(self, MessageObj, Data) -> str:
    try:
        t = removeMention(self, Data)
        if t and t.strip():
            return t.strip()
    except Exception:
        pass
    return _get_raw_text(MessageObj, Data)
def _normalize_text(s: str) -> str:
    s = str(s or "").strip().lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9\s]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s
def _pick_word(tid: str) -> dict:
    db = _load_words_db()
    with _glock:
        used = _used_words.get(tid, set())
        available = [it for it in db if _normalize_text(it.get("word", "")) not in used]
        if not available:
            _used_words.pop(tid, None)
            available = db
        item = random.choice(available)
        answer = str(item.get("word", "")).strip()
        answer_norm = _normalize_text(answer)
        used = _used_words.setdefault(tid, set())
        used.add(answer_norm)
    return {
        "answer": answer,
        "category": item.get("category", "?"),
        "explain": item.get("explain", ""),
        "answer_norm": answer_norm,
    }
def _make_masked(answer: str, reveal_ratio: float = 0.3) -> str:
    chars = list(answer)
    letters_idx = [i for i, c in enumerate(chars) if c.isalnum()]
    ratio = min(0.8, max(0.05, reveal_ratio or 0.3))
    reveal_count = max(1, int(len(letters_idx) * ratio)) if letters_idx else 0
    pool = list(letters_idx)
    random.shuffle(pool)
    reveal = set(pool[:reveal_count])
    out = []
    for i, c in enumerate(chars):
        if c == " ":
            out.append("   ")
        elif not c.isalnum():
            out.append(c)
        elif i in reveal:
            out.append(c.upper())
        else:
            out.append(" _ ")
    return "".join(out)
def _build_hint_meta(answer: str) -> dict:
    norm = _normalize_text(answer)
    words = [w for w in norm.split(" ") if w]
    word_count = len(words) or 1
    first_letters = " ".join(w[0].upper() for w in words if w)
    last_letters = " ".join(w[-1].upper() for w in words if w)
    length_no_space = len(norm.replace(" ", ""))
    return {
        "word_count": word_count,
        "first_letters": first_letters,
        "last_letters": last_letters,
        "length_no_space": length_no_space,
    }
def _parse_difficulty(arg: str) -> str:
    a = str(arg or "").strip().lower()
    if a in ("e", "easy", "de", "dễ", "dễ dàng", "1"):
        return "easy"
    if a in ("n", "normal", "thuong", "thường", "2"):
        return "normal"
    if a in ("h", "hard", "kho", "khó", "3"):
        return "hard"
    return "normal"
def _render_puzzle_text(masked, category, reward, clue, ttl_ms, difficulty_label) -> str:
    return (
        "🎮 GAME ĐOÁN TỪ\n"
        f"🎚️ Chế độ: {difficulty_label}\n"
        f"🏷️ Chủ đề: {category}\n"
        f"💡 Gợi ý: {clue or 'Không có'}\n"
        f"🧩 Từ khóa: {masked}\n"
        f"💰 Thưởng: {reward:,} coins\n"
        f"⏱️ Hết hạn: {round(ttl_ms / 1000)}s\n\n"
        "Cách chơi:\n"
        "• Gõ đáp án trực tiếp (không cần reply)\n"
        "• Gõ \"1\" hoặc \"hint\" - Xin gợi ý\n"
        "• Gõ \"2\" hoặc \"skip\" - Bỏ qua\n"
        "• Đúng → 👍 | Sai → 😢"
    )
def _msgobj_from(obj):
    try:
        if obj is None:
            return None
        msg_id = getattr(obj, "msgId", None)
        cli_id = getattr(obj, "cliMsgId", None) or getattr(obj, "clientId", None)
        if isinstance(obj, dict):
            msg_id = msg_id or obj.get("msgId")
            cli_id = cli_id or obj.get("cliMsgId") or obj.get("clientId")
        msg_type = getattr(obj, "msgType", None) or "webchat"
        if not (msg_id and cli_id):
            return None
        return MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType=msg_type)
    except Exception:
        return None
def _react(ctx, data, tid, tt, emoji):
    mobj = _msgobj_from(data)
    if not mobj:
        return
    try:
        ctx.sendMultiReaction(mobj, emoji, tid, tt, 102229, numreact=1)
    except Exception:
        pass
def _styled_reply(ctx, data, tid, tt, uid, title, title_color, msg):
    parts = []
    try:
        name = ctx.userName(uid)
    except Exception:
        name = None
    if name:
        parts.append((f"@{name}\n", "b"))
    parts.append((f"{title}\n", f"{title_color}+b"))
    parts.append((msg, "b"))
    return _reply_rich(ctx, data, tid, tt, parts)
def _ok(ctx, data, tid, tt, uid, msg):
    return _styled_reply(ctx, data, tid, tt, uid, "SUCCESS", COLOR_GREEN, msg)
def _err(ctx, data, tid, tt, uid, msg):
    return _styled_reply(ctx, data, tid, tt, uid, "WARNING", COLOR_ORANGE, msg)
def _bold(ctx, data, tid, tt, msg):
    result = None
    if data is not None:
        try:
            result = _reply_rich(ctx, data, tid, tt, [(msg, "b")])
        except Exception as e:
            logger.errorw(f"[doantu] _bold reply lỗi: {e}")
    if result is None:
        try:
            result = ctx.sendMessage(msg, tid, tt)
        except Exception:
            result = None
    return result
def _add_money(uid: str, amount: int):
    try:
        import sys
        tt = sys.modules.get("chat_bot.tutien")
        if tt and hasattr(tt, "_load_user") and hasattr(tt, "_save_user"):
            u = tt._load_user(uid)
            u["money"] = u.get("money", 0) + amount
            tt._save_user(uid, u)
            return
    except Exception as e:
        logger.errorw(f"[doantu] reward tutien: {e}")
    try:
        path = f"data/players/{uid}.json"
        os.makedirs("data/players", exist_ok=True)
        d = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        d["money"] = d.get("money", 0) + amount
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
    except Exception as e:
        logger.errorw(f"[doantu] reward fallback: {e}")
def _cancel_timer(key):
    t = _timers.pop(key, None)
    if t:
        try: t.cancel()
        except Exception: pass
def _on_timeout(key, ctx, thread_id, thread_type):
    with _glock:
        record = _active_games.pop(key, None)
    _timers.pop(key, None)
    if not record:
        return
    msg = (
        "⏰ HẾT THỜI GIAN!\n"
        f"⌛ Đã hết {round(record['ttl_ms'] / 1000)} giây\n"
        f"✅ Đáp án đúng: {record['answer']}\n"
        f"💡 Giải thích: {record['explain']}\n\n"
        '🎮 Chơi lại: gõ "doantu"'
    )
    _bold(ctx, None, thread_id, thread_type, msg)
def _do_start_game(ctx, data, uid, tid, thread_id, thread_type, diff_key):
    diff = DIFFICULTY_PRESETS.get(diff_key, DIFFICULTY_PRESETS["normal"])
    picked = _pick_word(tid)
    masked = _make_masked(picked["answer"], diff["reveal_ratio"])
    reward_base = random.randint(diff["reward_min"], diff["reward_max"])
    ttl_ms = diff["ttl_ms"]
    text = _render_puzzle_text(masked, picked["category"], reward_base,
                                picked["explain"], ttl_ms, diff["label"])
    record = {
        "thread_id": tid, "created_by": uid,
        "answer": picked["answer"], "answer_norm": picked["answer_norm"],
        "explain": picked["explain"], "difficulty": diff_key,
        "reward_base": reward_base, "reward_current": reward_base,
        "max_hints": diff["max_hints"], "hints_used": 0,
        "wrong_attempts": 0, "hint_meta": _build_hint_meta(picked["answer"]),
        "created_at": time.time(), "ttl_ms": ttl_ms,
    }
    key = _key(tid, uid)
    with _glock:
        _active_games[key] = record
        _cancel_timer(key)
        t = threading.Timer(ttl_ms / 1000, _on_timeout, args=(key, ctx, thread_id, thread_type))
        t.daemon = True
        _timers[key] = t
        t.start()
    return _bold(ctx, data, thread_id, thread_type, text)
def _cmd_help(ctx, data, tid, thread_id, thread_type, uid):
    prefix = getattr(ctx, "prefix", ">")
    msg = (
        "📖 MENU ĐOÁN TỪ\n"
        f"{prefix}doantu                   – Chơi độ Normal (mặc định)\n"
        f"{prefix}doantu easy|normal|hard  – Chọn độ khó\n\n"
        "Khi có ván đang chờ của bạn:\n"
        "• Gõ đáp án trực tiếp (không cần prefix)\n"
        '• Gõ "1"/"hint" – Xin gợi ý (trừ bớt phần thưởng)\n'
        '• Gõ "2"/"skip" – Bỏ qua ván này\n'
        "• Sai 3 lần → thua, hết giờ → bot tự báo đáp án."
    )
    return _bold(ctx, data, thread_id, thread_type, msg)
def _doantu_command_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    uid = str(UserId)
    tid = str(ThreadId)
    raw   = _get_play_text(self, MessageObj, Data)
    parts = raw.split(None, 1)
    arg   = re.sub(r"@\S+", "", parts[1]).strip() if len(parts) > 1 else ""
    sub   = arg.split()[0].lower() if arg else ""
    if sub in ("help", "hd", "huongdan", "hướng", "?"):
        return _cmd_help(self, Data, tid, ThreadId, ThreadType, uid)
    key = _key(tid, uid)
    with _glock:
        existing = _active_games.get(key)
    if existing:
        return _bold(self, Data, ThreadId, ThreadType,
            "⚠️ Bạn đang có 1 ván Đoán Từ chưa xong — gõ đáp án, "
            '"hint" để xin gợi ý, hoặc "skip" để bỏ qua trước khi chơi ván mới.')
    diff_key = _parse_difficulty(sub)
    return _do_start_game(self, Data, uid, tid, ThreadId, ThreadType, diff_key)
def DoanTuCommand(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    try:
        return _doantu_command_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType)
    except Exception as e:
        logger.errorw(f"[doantu] DoanTuCommand lỗi: {e}")
        try:
            self.replyMessageStyle(f"Lệnh đoán từ gặp lỗi: {e}", Data, ThreadId, ThreadType, color="r", title="ERROR", userId=UserId)
        except Exception:
            pass
def _handle_hint(ctx, data, thread_id, thread_type, uid, key, record):
    if record["hints_used"] >= record["max_hints"]:
        _react(ctx, data, thread_id, thread_type, REACT_CONFUSED)
        return _bold(ctx, data, thread_id, thread_type,
            f"⚠️ Đã hết lượt gợi ý! ({record['hints_used']}/{record['max_hints']})\n"
            "💪 Tự suy nghĩ nào!")
    record["hints_used"] += 1
    penalty = int(record["reward_base"] * 0.25)
    record["reward_current"] = max(50, record["reward_current"] - penalty)
    meta = record["hint_meta"]
    hints = [
        f"📊 Số từ: {meta['word_count']}",
        f"🔤 Chữ cái đầu: {meta['first_letters']}",
        f"🔤 Chữ cái cuối: {meta['last_letters']}",
        f"📏 Độ dài (không khoảng trắng): {meta['length_no_space']} ký tự",
    ]
    idx = record["hints_used"] - 1
    hint_text = hints[idx] if idx < len(hints) else hints[-1]
    with _glock:
        _active_games[key] = record
    _react(ctx, data, thread_id, thread_type, REACT_WOW)
    return _bold(ctx, data, thread_id, thread_type,
        f"💡 Gợi ý {record['hints_used']}/{record['max_hints']}:\n{hint_text}\n"
        f"💰 Phần thưởng còn: {record['reward_current']:,} coins")
def _handle_skip(ctx, data, thread_id, thread_type, uid, key, record):
    with _glock:
        _active_games.pop(key, None)
    _cancel_timer(key)
    _react(ctx, data, thread_id, thread_type, REACT_CONFUSED)
    return _bold(ctx, data, thread_id, thread_type,
        f"❌ Đã bỏ qua!\n✅ Đáp án: {record['answer']}\n💡 Giải thích: {record['explain']}")
def _handle_correct(ctx, data, thread_id, thread_type, uid, key, record):
    with _glock:
        _active_games.pop(key, None)
    _cancel_timer(key)
    _react(ctx, data, thread_id, thread_type, REACT_LIKE)
    _add_money(uid, record["reward_current"])
    try:
        name = ctx.userName(uid) or "Bạn"
    except Exception:
        name = "Bạn"
    lines = [
        "🎉 CHÍNH XÁC!",
        f"🏆 {name} đoán đúng!",
        f"✅ Đáp án: {record['answer']}",
        f"💡 Giải thích: {record['explain']}",
        f"💰 +{record['reward_current']:,} coins",
    ]
    if record["hints_used"] > 0:
        lines.append(f"💡 Đã dùng {record['hints_used']} gợi ý")
    return _ok(ctx, data, thread_id, thread_type, uid, "\n".join(lines))
def _handle_wrong(ctx, data, thread_id, thread_type, uid, key, record):
    record["wrong_attempts"] = record.get("wrong_attempts", 0) + 1
    _react(ctx, data, thread_id, thread_type, REACT_SAD)
    if record["wrong_attempts"] >= 3:
        with _glock:
            _active_games.pop(key, None)
        _cancel_timer(key)
        return _err(ctx, data, thread_id, thread_type, uid,
            "💔 BẠN ĐÃ THUA!\n"
            f"❌ Đã sai {record['wrong_attempts']} lần\n"
            f"✅ Đáp án đúng: {record['answer']}\n"
            f"💡 Giải thích: {record['explain']}\n\n"
            '🎮 Chơi lại: gõ "doantu"')
    with _glock:
        _active_games[key] = record
    remain = 3 - record["wrong_attempts"]
    return _err(ctx, data, thread_id, thread_type, uid,
        f"❌ Sai rồi! (Sai {record['wrong_attempts']}/3 lần)\n"
        f"💪 Còn {remain} cơ hội. Thử lại nha!")
def _doantu_intercept_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    tid = str(ThreadId)
    uid = str(UserId)
    key = _key(tid, uid)
    with _glock:
        record = _active_games.get(key)
    if not record:
        return False
    raw = _get_play_text(self, MessageObj, Data)
    if not raw:
        return False
    if re.match(r'^[>!./\\]', raw):
        return False
    guess = raw.strip()
    if not guess:
        return False
    guess_norm = _normalize_text(guess)
    if guess_norm in ("1", "hint", "goiy", "gợi ý", "help"):
        _handle_hint(self, Data, ThreadId, ThreadType, uid, key, record)
        return True
    if guess_norm in ("2", "skip", "bo", "bỏ", "next"):
        _handle_skip(self, Data, ThreadId, ThreadType, uid, key, record)
        return True
    if guess_norm == record["answer_norm"]:
        _handle_correct(self, Data, ThreadId, ThreadType, uid, key, record)
        return True
    if len(guess) >= 3:
        _handle_wrong(self, Data, ThreadId, ThreadType, uid, key, record)
        return True
    return False
def DoanTuIntercept(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    tid = str(ThreadId)
    uid = str(UserId)
    try:
        return _doantu_intercept_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType)
    except Exception as e:
        logger.errorw(f"[doantu] DoanTuIntercept lỗi: {e}")
        try:
            key = _key(tid, uid)
            with _glock:
                still_active = key in _active_games
            if still_active:
                self.replyMessageStyle(f"Lượt đoán gặp lỗi: {e}", Data, ThreadId, ThreadType, color="r", title="ERROR", userId=uid)
        except Exception:
            pass
        return False
dependencies = {
    "name":        "doantu",
    "aliases":     ["dt", "duoihinh"],
    "permission":  0,
    "cooldown":    5,
    "description": "Game đoán từ ẩn chữ + gợi ý + nhiều mức độ khó — dùng: >doantu [easy|normal|hard]",
    "main":        DoanTuCommand,
    "intercept":   DoanTuIntercept,
}