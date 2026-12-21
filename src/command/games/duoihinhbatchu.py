import os
import json
import time
import random
from api.util.Enum import ThreadType, PermissionLevel
from api.util.msg import Message
try:
    from style import get_title_style, build_title_tag, _ts_load
except Exception:
    def get_title_style(uid, title_key):
        _default_colors = {
            "SUCCESS": "c_15a85f", "WARNING": "c_f7b503", "ERROR": "c_db342e",
            "INFO": "c_1a73e8", "IGNORE": "c_f27806",
        }
        return {"text": title_key, "color": _default_colors.get(title_key, "c_15a85f"),
                "underline": False, "strike": False, "bold": False, "italic": False, "mix": False}
    def build_title_tag(uid, title_key):
        info = get_title_style(uid, title_key)
        parts = [info["color"]]
        if info.get("bold"):
            parts.append("b")
        parts.append("f_12")
        if info.get("italic"):
            parts.append("i")
        return ",".join(parts)
    def _ts_load(uid):
        return {}
DHBC_RESOURCE_PATH   = os.path.dirname(os.path.abspath(__file__))
ANSWER_FILE_PATH     = os.path.join(DHBC_RESOURCE_PATH, "answer.json")
CHECKPOINT_FILE_PATH = os.path.join(DHBC_RESOURCE_PATH, "checkpoint-dhbc.json")
IMAGE_FILE_PATH      = os.path.join(DHBC_RESOURCE_PATH, "image")
os.makedirs(DHBC_RESOURCE_PATH, exist_ok=True)
os.makedirs(IMAGE_FILE_PATH, exist_ok=True)
GAME_TYPE = "Đuổi Hình Bắt Chữ"
COOLDOWN_DURATION_SEC = 3
POINT_USE_MULTI = 5
HINT_MAX_RATIO = 0.2
_active_games: dict = {}
_player_cooldowns: dict = {}
def _get_game(threadId):
    return _active_games.get(str(threadId))
def _set_game(threadId, game):
    _active_games[str(threadId)] = game
def _remove_game(threadId):
    _active_games.pop(str(threadId), None)
def _load_questions():
    try:
        with open(ANSWER_FILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"[dhbc] Lỗi đọc answer.json: {e}")
        return None
def _load_checkpoint():
    try:
        with open(CHECKPOINT_FILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _save_checkpoint(checkpoint_data):
    try:
        with open(CHECKPOINT_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(checkpoint_data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"[dhbc] Lỗi ghi checkpoint-dhbc.json: {e}")
def _cp_key(botId, threadId):
    return f"{botId}_{threadId}"
def _empty_cp_entry():
    return {"currentQuestionId": None, "completedQuestions": [], "revealedLetters": []}
def get_random_question(botId, threadId):
    questions_data = _load_questions()
    if not questions_data or not questions_data.get("questions"):
        return None
    checkpoint_data = _load_checkpoint()
    key = _cp_key(botId, threadId)
    if key not in checkpoint_data:
        checkpoint_data[key] = _empty_cp_entry()
    bot_cp = checkpoint_data[key]
    all_questions = questions_data["questions"]
    completed_ids = bot_cp.get("completedQuestions", [])
    available = [q for q in all_questions if q["id"] not in completed_ids]
    if not available:
        bot_cp["completedQuestions"] = []
        bot_cp["currentQuestionId"] = None
        bot_cp["revealedLetters"] = []
        _save_checkpoint(checkpoint_data)
        return get_random_question(botId, threadId)
    selected = random.choice(available)
    bot_cp["currentQuestionId"] = selected["id"]
    bot_cp["revealedLetters"] = []
    _save_checkpoint(checkpoint_data)
    return selected
def get_current_question(botId, threadId):
    questions_data = _load_questions()
    if not questions_data or not questions_data.get("questions"):
        return None
    checkpoint_data = _load_checkpoint()
    bot_cp = checkpoint_data.get(_cp_key(botId, threadId))
    if not bot_cp or not bot_cp.get("currentQuestionId"):
        return None
    qid = bot_cp["currentQuestionId"]
    return next((q for q in questions_data["questions"] if q["id"] == qid), None)
def get_revealed_letters(botId, threadId):
    checkpoint_data = _load_checkpoint()
    bot_cp = checkpoint_data.get(_cp_key(botId, threadId))
    return (bot_cp or {}).get("revealedLetters", [])
def save_revealed_letters(botId, threadId, revealed_letters):
    checkpoint_data = _load_checkpoint()
    key = _cp_key(botId, threadId)
    if key not in checkpoint_data:
        checkpoint_data[key] = _empty_cp_entry()
    checkpoint_data[key]["revealedLetters"] = revealed_letters
    _save_checkpoint(checkpoint_data)
def mark_question_completed(botId, threadId, question_id):
    checkpoint_data = _load_checkpoint()
    key = _cp_key(botId, threadId)
    if key not in checkpoint_data:
        checkpoint_data[key] = _empty_cp_entry()
    bot_cp = checkpoint_data[key]
    if question_id not in bot_cp.get("completedQuestions", []):
        bot_cp.setdefault("completedQuestions", []).append(question_id)
    bot_cp["currentQuestionId"] = None
    bot_cp["revealedLetters"] = []
    _save_checkpoint(checkpoint_data)
def get_image_path(question_id):
    return os.path.join(IMAGE_FILE_PATH, f"{question_id}.jpg")
def _normalize_symbol_name(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("đ", "d").replace("Đ", "D")
    return s
def create_hint(answer: str) -> str:
    words = answer.split(" ")
    hint_parts = []
    for word in words:
        hint_parts.append("🔲" * len(word))
    return "  ".join(hint_parts)
def create_hint_with_revealed_letters(answer: str, revealed_letters: list) -> str:
    words = answer.split(" ")
    hint = ""
    letter_index = 0
    out_words = []
    for word in words:
        w = ""
        for ch in word:
            if letter_index in revealed_letters:
                w += ch.upper()
            else:
                w += "🔲"
            letter_index += 1
        out_words.append(w)
    return "  ".join(out_words)
_CIRCLED_LETTERS = {
    "a": "Ⓐ", "b": "Ⓑ", "c": "Ⓒ", "d": "Ⓓ", "e": "Ⓔ", "f": "Ⓕ", "g": "Ⓖ",
    "h": "Ⓗ", "i": "Ⓘ", "j": "Ⓙ", "k": "Ⓚ", "l": "Ⓛ", "m": "Ⓜ", "n": "Ⓝ",
    "o": "Ⓞ", "p": "Ⓟ", "q": "Ⓠ", "r": "Ⓡ", "s": "Ⓢ", "t": "Ⓣ", "u": "Ⓤ",
    "v": "Ⓥ", "w": "Ⓦ", "x": "Ⓧ", "y": "Ⓨ", "z": "Ⓩ",
}
def create_letter_hints(answer: str) -> str:
    cleaned = _normalize_symbol_name(answer)
    letters = [c for c in cleaned if not c.isspace()]
    hint_letters = []
    for letter in letters:
        cl = _CIRCLED_LETTERS.get(letter.lower())
        if cl:
            hint_letters.append(cl)
    fake_letters = list("abcdefghijklmnopqrstuvwxyz")
    unique_answer_letters = {l.lower() for l in letters}
    available_fake = [l for l in fake_letters if l.lower() not in unique_answer_letters]
    needed_fake_count = 18 - len(hint_letters)
    fake_index = 0
    while needed_fake_count > 0 and fake_index < len(available_fake) and len(hint_letters) < 18:
        cl = _CIRCLED_LETTERS.get(available_fake[fake_index])
        if cl:
            hint_letters.append(cl)
        fake_index += 1
        needed_fake_count -= 1
    random.shuffle(hint_letters)
    return " ".join(hint_letters)
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_RED    = "c_db342e"
def _utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
def _send_titled(self, threadId, type, title, body, color_hex=COLOR_GREEN):
    display_title = title
    ts_all = {}
    try:
        ts_all = _ts_load(self.uid) or {}
    except Exception:
        ts_all = {}
    _bold_all   = ts_all.get("bold_all", False)
    _gc_all     = ts_all.get("gc_all", False)
    _gcv_all    = ts_all.get("gcv_all", False)
    _italic_all = ts_all.get("italic_all", False)
    default_parts = [color_hex]
    if _bold_all:
        default_parts.append("b")
    default_parts.append("f_16")
    if _gc_all or _gcv_all:
        default_parts.append("u")
    if _gcv_all:
        default_parts.append("s")
    if _italic_all:
        default_parts.append("i")
    tag = ",".join(default_parts)
    if title in ("SUCCESS", "WARNING", "ERROR", "INFO", "IGNORE", "FAILED"):
        try:
            title_key = "ERROR" if title == "FAILED" else title
            info = get_title_style(self.uid, title_key)
            display_title = info["text"]
            t_parts = [info["color"]]
            if info.get("bold"):
                t_parts.append("b")
            t_parts.append("f_16")
            if info.get("underline"):
                t_parts.append("u")
            if info.get("strike"):
                t_parts.append("s")
            if info.get("italic"):
                t_parts.append("i")
            tag = ",".join(t_parts)
        except Exception:
            pass
    title_len = _utf16_len(display_title)
    style_list = [{"start": 0, "len": title_len, "st": tag}]
    if body:
        body_parts = []
        if _bold_all:
            body_parts.append("b")
        if _gc_all or _gcv_all:
            body_parts.append("u")
        if _gcv_all:
            body_parts.append("s")
        if _italic_all:
            body_parts.append("i")
        if body_parts:
            body_parts.append("f_12")
            body_start = title_len + 1
            style_list.append({"start": body_start, "len": _utf16_len(body), "st": ",".join(body_parts)})
    full_text = f"{display_title}\n{body}" if body else display_title
    try:
        msg = Message(text=full_text)
        msg.style = json.dumps({"styles": style_list, "ver": 0})
        return self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[dhbc] _send_titled lỗi: {e}")
        try:
            return self.sendMessage(Message(text=full_text), threadId, type)
        except Exception:
            return None
def _send_warning(self, threadId, type, body):
    return _send_titled(self, threadId, type, "WARNING", body, COLOR_YELLOW)
def _send_success(self, threadId, type, body):
    return _send_titled(self, threadId, type, "SUCCESS", body, COLOR_GREEN)
def _send_failed(self, threadId, type, body):
    return _send_titled(self, threadId, type, "FAILED", body, COLOR_RED)
def _send_game_image(self, threadId, type, image_path, caption_text):
    if not os.path.exists(image_path):
        _send_failed(self, threadId, type,
                     f"Không tìm thấy file ảnh: {image_path}\n"
                     f"Hãy đặt ảnh đúng tên \"<id>.jpg\" (ví dụ 1.jpg) vào thư mục "
                     f"{IMAGE_FILE_PATH}")
        return None
    try:
        from PIL import Image as PILImage
        with PILImage.open(image_path) as im:
            w, h = im.size
    except Exception:
        w, h = 720, 720
    caption_msg = Message(text=caption_text)
    try:
        return self.sendLocalImage(image_path, threadId, type, width=w, height=h, message=caption_msg)
    except Exception as e:
        logger.error(f"[dhbc] Lỗi gửi ảnh câu hỏi: {e}")
        _send_titled(self, threadId, type, "SUCCESS", caption_text, COLOR_GREEN)
        return None
def _rank_get_point(botId, threadId, uid):
    return None
def _rank_use_point(botId, threadId, uid, amount):
    pass
def _rank_update(botId, threadId, uid, name, group_name, score_add):
    pass
def start_game(self, data, threadId, type, senderId=None, senderName=None):
    botId = self.uid
    threadId = str(threadId)
    if _get_game(threadId):
        _send_warning(self, threadId, type,
                      "Đang có một ván Đuổi Hình Bắt Chữ diễn ra trong nhóm này rồi!\n"
                      "Gõ \"check\" để xem lại câu hỏi hiện tại.")
        return
    question_data = get_current_question(botId, threadId)
    if not question_data:
        question_data = get_random_question(botId, threadId)
        if not question_data:
            _send_failed(self, threadId, type,
                        "Có lỗi xảy ra khi khởi tạo trò chơi (không đọc được câu hỏi).\n"
                        "Kiểm tra lại file answer.json.")
            return
    image_path = get_image_path(question_data["id"])
    hint = create_hint(question_data["answer"])
    letter_hints = create_letter_hints(question_data["answer"])
    revealed_letters = get_revealed_letters(botId, threadId)
    game = {
        "questionId": question_data["id"],
        "answer": question_data["answer"],
        "imagePath": image_path,
        "hint": hint,
        "letterHints": letter_hints,
        "guesses": 0,
        "players": {},
        "revealedLetters": revealed_letters,
    }
    _set_game(threadId, game)
    display_hint = (
        create_hint_with_revealed_letters(question_data["answer"], revealed_letters)
        if revealed_letters else hint
    )
    caption = (
        f"📝 Trò chơi Đuổi Hình Bắt Chữ đã bắt đầu!\n"
        f"🎯 Hãy đoán từ dựa trên hình ảnh bên trên\n\n"
        f"📝 Đáp án ({len(question_data['answer'].split(' '))} từ):\n{display_hint}\n"
        f"🔤 Gợi ý chữ cái: {letter_hints}"
    )
    _send_game_image(self, threadId, type, image_path, caption)
def stop_game(self, threadId, type, senderName="Admin"):
    threadId = str(threadId)
    game = _get_game(threadId)
    if not game:
        _send_warning(self, threadId, type, "Không có ván Đuổi Hình Bắt Chữ nào đang diễn ra.")
        return
    _remove_game(threadId)
    _send_titled(self, threadId, type, "SUCCESS",
                 f"🎯 Admin {senderName} đã kết thúc phiên game.\n"
                 f"Đáp án là: \"{game['answer']}\"", COLOR_GREEN)
def _advance_next_question(self, threadId, type, botId):
    threadId = str(threadId)
    question_data = get_random_question(botId, threadId)
    if not question_data:
        _remove_game(threadId)
        return
    image_path = get_image_path(question_data["id"])
    hint = create_hint(question_data["answer"])
    letter_hints = create_letter_hints(question_data["answer"])
    revealed_letters = get_revealed_letters(botId, threadId)
    game = {
        "questionId": question_data["id"],
        "answer": question_data["answer"],
        "imagePath": image_path,
        "hint": hint,
        "letterHints": letter_hints,
        "guesses": 0,
        "players": {},
        "revealedLetters": revealed_letters,
    }
    _set_game(threadId, game)
    display_hint = (
        create_hint_with_revealed_letters(question_data["answer"], revealed_letters)
        if revealed_letters else hint
    )
    caption = (
        f"🎮 Câu hỏi mới!\nHãy đoán từ dựa trên hình ảnh bên trên\n\n"
        f"📝 Đáp án ({len(question_data['answer'].split(' '))} từ): {display_hint}\n"
        f"🔤 Gợi ý chữ cái: {letter_hints}"
    )
    _send_game_image(self, threadId, type, image_path, caption)
def _local_remove_mention(self, data) -> str:
    try:
        content = data.get("content", "")
        if isinstance(content, dict):
            content = content.get("title", content)
        mentions = data.get("mentions") or []
        if not isinstance(content, str):
            return ""
        if isinstance(mentions, str):
            try:
                mentions = json.loads(mentions)
            except Exception:
                mentions = []
        if not isinstance(mentions, list):
            mentions = []
        mentions = sorted(mentions, key=lambda x: x.get("pos", 0), reverse=True)
        for m in mentions:
            pos = m.get("pos", 0)
            length = m.get("len", 0)
            content = content[:pos] + content[pos + length:]
        return " ".join(content.split()).strip()
    except Exception:
        return ""
def _get_remove_mention():
    try:
        from commandLoader import removeMention
        return removeMention
    except Exception:
        return _local_remove_mention
def dhbc_intercept(self, message, data, userId, threadId, type):
    threadId_s = str(threadId)
    game = _get_game(threadId_s)
    if not game:
        return False
    botId = self.uid
    removeMention = _get_remove_mention()
    content = removeMention(self, data).strip().lower()
    if not content:
        return False
    senderId = str(userId)
    senderName = None
    try:
        senderName = data.get("dName") or data.get("name")
    except Exception:
        pass
    if not senderName:
        senderName = "Người chơi"
    is_admin_level = False
    try:
        is_admin_level = self.permissionLevel(userId, threadId) >= PermissionLevel.GROUP_ADMIN.value
    except Exception:
        pass
    if content == "goiy":
        answer_letters_only = game["answer"].replace(" ", "")
        import math
        max_reveal = math.ceil(len(answer_letters_only) * HINT_MAX_RATIO)
        current_reveal_count = len(game.get("revealedLetters", []))
        if current_reveal_count >= max_reveal:
            _send_warning(self, threadId_s, type,
                          f"🔒 Gợi ý đã được sử dụng tối đa mức cho phép "
                          f"({max_reveal}/{max_reveal} chữ cái)!")
            return True
        if not is_admin_level:
            point_request = (current_reveal_count + 1) * POINT_USE_MULTI
            current_point = _rank_get_point(botId, threadId_s, senderId)
            if current_point is not None and current_point < point_request:
                _send_warning(self, threadId_s, type,
                              f"Bạn không đủ {current_point}/{point_request} điểm "
                              f"để sử dụng gợi ý!")
                return True
            if current_point is not None:
                _rank_use_point(botId, threadId_s, senderId, point_request)
        answer_letters = game["answer"].replace(" ", "")
        revealed = game.get("revealedLetters", [])
        available_positions = [i for i in range(len(answer_letters)) if i not in revealed]
        if not available_positions:
            _send_warning(self, threadId_s, type, "🔒 Tất cả chữ cái đã được tiết lộ!")
            return True
        random_position = random.choice(available_positions)
        revealed.append(random_position)
        game["revealedLetters"] = revealed
        save_revealed_letters(botId, threadId_s, revealed)
        new_hint = create_hint_with_revealed_letters(game["answer"], revealed)
        who = "Admin" if is_admin_level else senderName
        cost_note = "" if is_admin_level else f" (Tốn {(current_reveal_count + 1) * POINT_USE_MULTI} điểm)"
        _send_success(self, threadId_s, type,
                      f"💡 {who} đã sử dụng gợi ý!{cost_note}\n\n"
                      f"📝 Đáp án cập nhật: {new_hint}\n"
                      f"🔤 Gợi ý chữ cái: {game['letterHints']}\n\n"
                      f"📊 Đã tiết lộ: {len(revealed)}/{max_reveal} chữ cái")
        return True
    if content == "check":
        revealed = game.get("revealedLetters", [])
        hint = (
            create_hint_with_revealed_letters(game["answer"], revealed)
            if revealed else create_hint(game["answer"])
        )
        caption = (
            f"🎯 Hãy đoán từ dựa trên hình ảnh bên trên\n\n"
            f"📝 Đáp án ({len(game['answer'].split(' '))} từ): {hint}\n"
            f"🔤 Gợi ý chữ cái: {game['letterHints']}"
        )
        _send_game_image(self, threadId_s, type, game["imagePath"], caption)
        return True
    content_reply_lower = content.strip()
    answer_lower = game["answer"].strip().lower()
    if content_reply_lower == answer_lower:
        cd_key = f"{threadId_s}-{senderId}"
        last_guess = _player_cooldowns.get(cd_key)
        now = time.time()
        if last_guess and (now - last_guess) < COOLDOWN_DURATION_SEC:
            return True
        _player_cooldowns[cd_key] = now
        game["guesses"] = game.get("guesses", 0) + 1
        game.setdefault("players", {})
        game["players"][senderId] = game["players"].get(senderId, 0) + 1
        score = len(game["answer"])
        _send_success(self, threadId_s, type,
                      f"🎉 Chúc mừng! Bạn đã đoán đúng từ \"{game['answer']}\", "
                      f"+{score} điểm 🎉.")
        try:
            group_name = data.get("gName", "") if hasattr(data, "get") else ""
        except Exception:
            group_name = ""
        _rank_update(botId, threadId_s, senderId, senderName, group_name, score)
        mark_question_completed(botId, threadId_s, game["questionId"])
        _remove_game(threadId_s)
        _advance_next_question(self, threadId_s, type, botId)
        return True
    content_words = content_reply_lower.split()
    answer_words = answer_lower.split()
    is_same_word_count = len(content_words) == len(answer_words)
    content_letters = content.replace(" ", "").lower()
    answer_letters = game["answer"].replace(" ", "").lower()
    is_same_letter_count = len(content_letters) == len(answer_letters)
    if is_same_word_count and is_same_letter_count and content_letters:
        match_count = sum(
            1 for a, b in zip(answer_letters, content_letters) if a == b
        )
        similarity = (match_count / len(answer_letters)) * 100 if answer_letters else 0
        answer_norm = list(_normalize_symbol_name(answer_letters))
        content_norm = list(_normalize_symbol_name(content_letters))
        all_letters_in_hints = all(l in content_norm for l in answer_norm)
        if similarity >= 80:
            _send_titled(self, threadId_s, type, "FAILED",
                        "❌ Bạn đã trả lời gần đúng, hãy suy nghĩ kỹ hơn chút!", COLOR_RED)
            return True
        elif all_letters_in_hints:
            _send_titled(self, threadId_s, type, "FAILED",
                        "❌ Cố lên, gần với đáp án đúng rồi, suy nghĩ kỹ hơn nào!", COLOR_RED)
            return True
    if is_same_word_count and content_letters:
        try:
            self.sendMultiReaction(data, "❌", threadId_s, type, 102229, numreact=1)
        except Exception as e:
            logger.error(f"[dhbc] Lỗi thả react đoán sai: {e}")
    return False
def dhbcCommand(self, message, data, userId, threadId, type):
    try:
        removeMention = _get_remove_mention()
        text = removeMention(self, data).strip()
        tokens = text.split()
        args = tokens[1:] if tokens else []
        sub = args[0].lower() if args else "start"
        senderName = None
        try:
            senderName = data.get("dName") or data.get("name")
        except Exception:
            pass
        senderName = senderName or "Admin"
        if sub in ("stop", "end", "dung"):
            level_ok = False
            try:
                level_ok = self.permissionLevel(userId, threadId) >= PermissionLevel.GROUP_ADMIN.value
            except Exception:
                pass
            if not level_ok:
                _send_warning(self, threadId, type, "Chỉ Group Admin trở lên mới được dừng ván chơi.")
                return
            stop_game(self, threadId, type, senderName)
            return
        start_game(self, data, threadId, type, userId, senderName)
    except Exception as e:
        logger.error(f"[dhbc] Lỗi lệnh: {e}")
        try:
            _send_failed(self, threadId, type, f"Lỗi: {e}")
        except Exception:
            pass
dependencies = {
    "name": "dhbc",
    "alias": ["duoihinhbatchu", "dhbatchu"],
    "permission": 0,
    "cooldown": 2,
    "description": "Game Đuổi Hình Bắt Chữ (&dhbc / &dhbc stop, gõ trơn 'goiy'/'check'/đáp án khi đang chơi)",
    "intercept": dhbc_intercept,
    "main": dhbcCommand,
}