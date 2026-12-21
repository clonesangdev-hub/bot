from __future__ import annotations
import os
import re
import time
import random
import logging
import threading
from api.util.Enum import ThreadType
from api.util.msg import Message, Mention
logger = logging.getLogger("quiz")
try:
    from src.services.pillow.drawQuiz import draw_quiz_card
except Exception:
    try:
        from drawQuiz import draw_quiz_card
    except Exception as e:
        logger.error(f"[quiz] import drawQuiz: {e}")
        draw_quiz_card = None
CACHE_DIR = os.path.join("data", "cache", "quiz")
os.makedirs(CACHE_DIR, exist_ok=True)
COLOR_GREEN = "c_15a85f"
COLOR_RED = "c_db342e"
COLOR_YELLOW = "c_f7b503"
QUESTION_BANK = [
    ("Trong lý thuyết nhóm, nhóm con H chuẩn tắc nếu?",
     ["H giao hoán", "gH = Hg với mọi g ∈ G", "H đóng với phép nhân", "H chứa phần tử đơn vị"], 1),
    ("Đạo hàm của sin(x) là?",
     ["cos(x)", "-cos(x)", "tan(x)", "-sin(x)"], 0),
    ("Số nguyên tố nhỏ nhất là?",
     ["0", "1", "2", "3"], 2),
    ("π xấp xỉ bằng?",
     ["3.14", "2.72", "1.41", "1.61"], 0),
    ("Nghiệm của x² - 5x + 6 = 0 là?",
     ["x=1, x=6", "x=2, x=3", "x=-2, x=-3", "x=0, x=5"], 1),
    ("Hành tinh gần Mặt Trời nhất?",
     ["Kim Tinh", "Thủy Tinh", "Hỏa Tinh", "Trái Đất"], 1),
    ("Công thức hóa học của nước?",
     ["CO₂", "H₂O", "O₂", "NaCl"], 1),
    ("DNA viết tắt của?",
     ["Deoxyribonucleic Acid", "Dynamic Network Array", "Digital Native App", "Data Node Access"], 0),
    ("Tốc độ ánh sáng xấp xỉ?",
     ["300.000 km/s", "150.000 km/s", "30.000 km/s", "3.000 km/s"], 0),
    ("Nguyên tố có ký hiệu Fe là?",
     ["Fluorine", "Sắt", "Francium", "Fermium"], 1),
    ("Thủ đô Việt Nam là?",
     ["Hải Phòng", "Đà Nẵng", "Hà Nội", "TP.HCM"], 2),
    ("Việt Nam có bao nhiêu tỉnh thành (2025, khoảng)?",
     ["34", "63", "58", "45"], 0),
    ("Sông dài nhất Việt Nam?",
     ["Sông Hồng", "Sông Đà", "Sông Cửu Long (Mekong)", "Sông Đồng Nai"], 2),
    ("Năm độc lập Việt Nam (Tuyên ngôn)?",
     ["1945", "1954", "1975", "1930"], 0),
    ("Chủ tịch nước đầu tiên của Việt Nam?",
     ["Hồ Chí Minh", "Tôn Đức Thắng", "Lê Duẩn", "Phạm Văn Đồng"], 0),
    ("Vịnh Hạ Long thuộc tỉnh?",
     ["Hải Phòng", "Quảng Ninh", "Nam Định", "Thanh Hóa"], 1),
    ("Món phở truyền thống gốc từ?",
     ["Huế", "Hà Nội / Nam Định", "Sài Gòn", "Đà Lạt"], 1),
    ("Tết Nguyên Đán theo lịch?",
     ["Dương lịch", "Âm lịch", "Bali", "Hijri"], 1),
    ("Áo dài là trang phục truyền thống của?",
     ["Nhật Bản", "Hàn Quốc", "Việt Nam", "Thái Lan"], 2),
    ("HTTP viết tắt của?",
     ["HyperText Transfer Protocol", "High Transfer Text Process", "Host Transfer Type Protocol", "Hyper Tool Transfer Path"], 0),
    ("Ngôn ngữ tạo trang web cấu trúc?",
     ["Python", "HTML", "C++", "SQL"], 1),
    ("Công ty tạo ra Android?",
     ["Apple", "Microsoft", "Google", "Samsung"], 2),
    ("1 byte bằng bao nhiêu bit?",
     ["4", "8", "16", "32"], 1),
    ("AI viết tắt phổ biến là?",
     ["Automatic Input", "Artificial Intelligence", "Advanced Internet", "Analog Interface"], 1),
    ("Quốc gia lớn nhất thế giới (diện tích)?",
     ["Canada", "Trung Quốc", "Mỹ", "Nga"], 3),
    ("Đỉnh Everest thuộc dãy?",
     ["Andes", "Alps", "Himalaya", "Rockies"], 2),
    ("Châu lục đông dân nhất?",
     ["Châu Phi", "Châu Á", "Châu Âu", "Châu Mỹ"], 1),
    ("Thủ đô của Nhật Bản?",
     ["Osaka", "Kyoto", "Tokyo", "Nagoya"], 2),
    ("World Cup bóng đá tổ chức bao nhiêu năm 1 lần?",
     ["2 năm", "3 năm", "4 năm", "5 năm"], 2),
    ("Một trận bóng đá chính thức có bao nhiêu phút (hiệp chính)?",
     ["80", "90", "100", "120"], 1),
    ("Con gì biết bơi nhưng không biết đi?",
     ["Cá", "Vịt", "Rùa", "Ếch"], 0),
    ("Số tiếp theo: 2, 4, 8, 16, …?",
     ["24", "32", "20", "18"], 1),
    ("Trong tiếng Việt, 'từ láy' là?",
     ["Từ ghép nghĩa", "Từ lặp vần/âm", "Từ Hán Việt", "Từ tượng thanh"], 1),
    ("Năm nhuận có bao nhiêu ngày?",
     ["365", "366", "364", "360"], 1),
    ("Màu sắc của lá cây nhờ chất?",
     ["Hemoglobin", "Chlorophyll", "Melanin", "Keratin"], 1),
]
_SESSIONS: dict = {}
_LOCK = threading.Lock()
SESSION_TTL = 300
def _sk(threadId, userId) -> str:
    return f"{threadId}:{userId}"
def _get_session(threadId, userId):
    key = _sk(threadId, userId)
    with _LOCK:
        s = _SESSIONS.get(key)
        if not s:
            return None
        if time.time() - s.get("ts", 0) > SESSION_TTL:
            _SESSIONS.pop(key, None)
            return None
        return s
def _set_session(threadId, userId, data: dict):
    key = _sk(threadId, userId)
    data["ts"] = time.time()
    with _LOCK:
        _SESSIONS[key] = data
def _clear_session(threadId, userId):
    with _LOCK:
        _SESSIONS.pop(_sk(threadId, userId), None)
def _notify_classify(text):
    t = (text or "").strip()
    if t.startswith("✅") or t.startswith("🏁") or t.startswith("🛑") or "Bắt đầu quiz" in t[:24] or t.startswith("Đúng!") or t.startswith("Hết quiz") or t.startswith("Đã thoát"):
        return "gr", "SUCCESS"
    if t.startswith("❌") or t.startswith("Sai!"):
        return "r", "ERROR"
    if t.startswith("⚠️") or t.startswith("Dùng:") or t.startswith("Gõ") or "chưa bắt đầu" in t or "Không có quiz" in t or "Cú pháp:" in t or t.startswith("QUIZ"):
        return "yl", "WARNING"
    return None, None
def _send(self, threadId, type, text, data=None, userId=None):
    color, title = _notify_classify(text)
    if color and hasattr(self, "replyMessageStyle"):
        try:
            if data is not None:
                return self.replyMessageStyle(text, data, threadId, type, color=color, title=title, userId=userId)
            return self.sendMessageStyle(text, threadId, type, color=color, title=title, userId=userId)
        except Exception:
            pass
    try:
        if data is not None and hasattr(self, "replyMessage"):
            return self.replyMessage(Message(text=text), data, threadId, type)
    except Exception:
        pass
    try:
        return self.sendMessage(Message(text=text), threadId, type)
    except Exception as e:
        logger.error(f"[quiz] send: {e}")
def _send_img(self, path, threadId, type, w=900, h=700):
    try:
        self.sendLocalImage(path, threadId, type, width=w, height=h)
        return True
    except TypeError:
        try:
            self.sendLocalImage(imagePath=path, threadId=threadId, type=type)
            return True
        except Exception as e:
            logger.error(f"[quiz] sendLocalImage: {e}")
    except Exception as e:
        logger.error(f"[quiz] sendLocalImage: {e}")
    return False
def _render_and_send(self, threadId, type, session):
    if draw_quiz_card is None:
        q = session["questions"][session["idx"]]
        opts = "\n".join(f"{'ABCD'[i]}. {o}" for i, o in enumerate(q[1]))
        text = (
            f"🧠 QUIZ  ·  Câu {session['idx']+1}/{len(session['questions'])}  ·  Điểm: {session['score']}\n"
            f"{q[0]}\n{opts}\n"
            f"Trả lời: A/B/C/D · Thoát: quiz end"
        )
        _send(self, threadId, type, text)
        return
    q = session["questions"][session["idx"]]
    out = os.path.join(CACHE_DIR, f"q_{threadId}_{session['idx']}_{int(time.time()*1000)}.png")
    try:
        w, h = draw_quiz_card(
            question=q[0],
            options=q[1],
            q_index=session["idx"] + 1,
            q_total=len(session["questions"]),
            score=session["score"],
            out_path=out,
        )
        _send_img(self, out, threadId, type, w, h)
    except Exception as e:
        logger.error(f"[quiz] draw: {e}")
        _send(self, threadId, type, f"Lỗi vẽ quiz: {e}", None, session.get("userId"))
    finally:
        try:
            os.remove(out)
        except Exception:
            pass
def _start(self, threadId, type, userId, n: int = 5, data=None):
    n = max(1, min(n, 20))
    bank = list(QUESTION_BANK)
    if n <= len(bank):
        questions = random.sample(bank, n)
    else:
        questions = [random.choice(bank) for _ in range(n)]
    session = {
        "questions": questions,
        "idx": 0,
        "score": 0,
        "userId": str(userId),
    }
    _set_session(threadId, userId, session)
    _send(self, threadId, type, f"Bắt đầu quiz {n} câu! Gõ A/B/C/D để trả lời.", data, userId)
    _render_and_send(self, threadId, type, session)
def _answer(self, threadId, type, userId, choice: str, data=None):
    session = _get_session(threadId, userId)
    if not session:
        _send(self, threadId, type, f"Bạn chưa bắt đầu quiz. Gõ: {self.prefix}quiz start", data, userId)
        return
    choice = choice.strip().upper()
    if choice not in ("A", "B", "C", "D"):
        _send(self, threadId, type, "Chọn A, B, C hoặc D.", data, userId)
        return
    q = session["questions"][session["idx"]]
    correct_idx = q[2]
    ans_idx = "ABCD".index(choice)
    correct_letter = "ABCD"[correct_idx]
    correct_text = q[1][correct_idx]
    if ans_idx == correct_idx:
        session["score"] += 1
        feedback = f"Đúng! +1 điểm\nĐáp án: {correct_letter}. {correct_text}"
    else:
        feedback = f"Sai!\nĐáp án đúng: {correct_letter}. {correct_text}"
    session["idx"] += 1
    session["ts"] = time.time()
    _send(self, threadId, type, feedback, data, userId)
    if session["idx"] >= len(session["questions"]):
        total = len(session["questions"])
        score = session["score"]
        _clear_session(threadId, userId)
        pct = int(100 * score / total) if total else 0
        if pct >= 80:
            rank = "🏅 Tiến sĩ danh dự!"
        elif pct >= 60:
            rank = "🎓 Giỏi lắm!"
        elif pct >= 40:
            rank = "📚 Cố gắng thêm nhé"
        else:
            rank = "😅 Ôn lại thôi nào"
        _send(
            self, threadId, type,
            f"Hết quiz!\nĐiểm: {score}/{total} ({pct}%)\n{rank}",
            data, userId,
        )
        return
    _set_session(threadId, userId, session)
    _render_and_send(self, threadId, type, session)
def _end(self, threadId, type, userId, data=None):
    session = _get_session(threadId, userId)
    if not session:
        _send(self, threadId, type, "Không có quiz nào đang chạy.", data, userId)
        return
    score = session["score"]
    done = session["idx"]
    total = len(session["questions"])
    _clear_session(threadId, userId)
    _send(self, threadId, type, f"Đã thoát quiz.\nĐiểm tạm: {score} (đã làm {done}/{total})", data, userId)
def quizCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    text = (getattr(message, "text", None) or str(message) or "").strip()
    raw = text
    parts = text.split()
    if not parts:
        return
    cmd0 = parts[0].lower().lstrip("._/")
    if len(parts) == 1 and parts[0].upper() in ("A", "B", "C", "D"):
        if _get_session(threadId, uid):
            _answer(self, threadId, type, uid, parts[0], data)
            return
        return
    if cmd0 not in ("quiz", "qz", "cauhoi"):
        return
    sub = parts[1].lower() if len(parts) > 1 else ""
    rest = parts[2:] if len(parts) > 2 else []
    if sub in ("", "help", "huongdan", "?"):
        _send(
            self, threadId, type,
            f"QUIZ THÁCH THỨC TIẾN SĨ\n"
            f"Cú pháp: {self.prefix}quiz start [số_câu] | A/B/C/D | {self.prefix}quiz end",
            data, userId,
        )
        return
    if sub in ("start", "batdau", "new", "begin"):
        n = 5
        if rest:
            m = re.search(r"\d+", rest[0])
            if m:
                n = int(m.group())
        elif re.search(r"\d+", sub):
            n = int(re.search(r"\d+", sub).group())
        _start(self, threadId, type, uid, n, data)
        return
    if sub in ("end", "stop", "thoat", "quit", "exit"):
        _end(self, threadId, type, uid, data)
        return
    if sub.upper() in ("A", "B", "C", "D"):
        _answer(self, threadId, type, uid, sub, data)
        return
    _send(self, threadId, type, f"Cú pháp: {self.prefix}quiz start | A/B/C/D | {self.prefix}quiz end", data, userId)
_original_listener = None
def _install_quiz_hook(self):
    global _original_listener
    if getattr(self, "_quiz_hook_installed", False):
        return
    for attr in ("messageListener", "onMessage", "_on_message"):
        if not hasattr(self, attr):
            continue
        orig = getattr(self, attr)
        if not callable(orig):
            continue
        def wrapped(*args, **kwargs):
            try:
                msg = kwargs.get("message") or (args[2] if len(args) > 2 else None)
                data = kwargs.get("data") or (args[3] if len(args) > 3 else None)
                userId = kwargs.get("userId") or (args[1] if len(args) > 1 else None)
                threadId = kwargs.get("threadId") or (args[4] if len(args) > 4 else None)
                typ = kwargs.get("type") or (args[5] if len(args) > 5 else ThreadType.GROUP)
                text = ""
                if msg is not None:
                    text = (getattr(msg, "text", None) or str(msg) or "").strip()
                if text.upper() in ("A", "B", "C", "D") and userId and threadId:
                    if _get_session(threadId, userId):
                        _answer(self, threadId, typ, userId, text, data)
                        return None
            except Exception:
                pass
            return orig(*args, **kwargs)
        try:
            setattr(self, attr, wrapped)
            self._quiz_hook_installed = True
            logger.info(f"[quiz] hook {attr} OK")
            return
        except Exception as e:
            logger.error(f"[quiz] hook {attr}: {e}")
dependencies = {
    "name":        "quiz",
    "permission":  0,
    "cooldown":    0,
    "description": "Quiz thách thức tiến sĩ (canvas)",
    "alias":       ["quiz", "qz", "cauhoi"],
    "main":        quizCommand,
    "onLoad":      _install_quiz_hook,
}