from app.core.index import *
import random
import os
import time
from PIL import Image, ImageDraw, ImageFont
des = {
    'version': "1.0.0",
    'credits': "taipham",
    'description': "AI LÀ TRIỆU PHÚ - trả lời 15 câu hỏi, tiền thắng cộng thẳng vào ví taixiu",
    'category': "Game",
}
MONEY_FILE = "data/taixiu/money.json"
DATA_PATH = "modules/cache/altp.json"
CACHE_DIR = "data/assets/cache/altp"
FONT_BOLD = "assets/font/Opensans/static/Opensans/OpenSans-ExtraBold.ttf"
FONT_REG = "assets/font/Opensans/static/Opensans/OpenSans-Regular.ttf"
PRIZE_LADDER = [200_000, 300_000, 500_000, 1_000_000, 2_000_000, 3_000_000,
                5_000_000, 10_000_000, 15_000_000, 20_000_000, 30_000_000,
                40_000_000, 60_000_000, 85_000_000, 150_000_000]
SAFE_LEVELS = {5, 10}
QUESTIONS = [
    {"q": "Thủ đô của Việt Nam là gì?", "opt": ["Hà Nội", "TP Hồ Chí Minh", "Đà Nẵng", "Huế"], "correct": 0, "tier": 1},
    {"q": "2 + 2 bằng mấy?", "opt": ["3", "4", "5", "6"], "correct": 1, "tier": 1},
    {"q": "Mặt Trời mọc ở hướng nào?", "opt": ["Tây", "Đông", "Nam", "Bắc"], "correct": 1, "tier": 1},
    {"q": "Con vật nào kêu 'gâu gâu'?", "opt": ["Mèo", "Chó", "Gà", "Vịt"], "correct": 1, "tier": 1},
    {"q": "Một tuần có mấy ngày?", "opt": ["5", "6", "7", "8"], "correct": 2, "tier": 1},
    {"q": "Việt Nam giành độc lập năm nào?", "opt": ["1945", "1954", "1975", "1930"], "correct": 0, "tier": 1},
    {"q": "Loài chim nào không biết bay?", "opt": ["Đại bàng", "Chim cánh cụt", "Bồ câu", "Chào mào"], "correct": 1, "tier": 1},
    {"q": "Sông nào dài nhất chảy qua Việt Nam?", "opt": ["Sông Hồng", "Sông Mê Kông", "Sông Đồng Nai", "Sông Mã"], "correct": 1, "tier": 2},
    {"q": "Ai là tác giả Truyện Kiều?", "opt": ["Nguyễn Trãi", "Nguyễn Du", "Hồ Xuân Hương", "Nguyễn Đình Chiểu"], "correct": 1, "tier": 2},
    {"q": "Hành tinh nào gần Mặt Trời nhất?", "opt": ["Trái Đất", "Sao Kim", "Sao Thuỷ", "Sao Hoả"], "correct": 2, "tier": 2},
    {"q": "1 giờ có bao nhiêu phút?", "opt": ["50", "60", "100", "30"], "correct": 1, "tier": 2},
    {"q": "Việt Nam có bao nhiêu tỉnh thành giáp biển (xấp xỉ)?", "opt": ["Khoảng 10", "Khoảng 28", "Khoảng 40", "Khoảng 55"], "correct": 1, "tier": 2},
    {"q": "Quốc kỳ Việt Nam có màu chủ đạo gì?", "opt": ["Xanh - trắng", "Đỏ - vàng", "Trắng - đỏ", "Vàng - xanh"], "correct": 1, "tier": 2},
    {"q": "Núi nào cao nhất Việt Nam?", "opt": ["Fansipan", "Bạch Mã", "Ngọc Linh", "Yên Tử"], "correct": 0, "tier": 2},
    {"q": "Nguyên tố hoá học ký hiệu 'Au' là gì?", "opt": ["Bạc", "Vàng", "Nhôm", "Đồng"], "correct": 1, "tier": 3},
    {"q": "Ai là tác giả thuyết tương đối?", "opt": ["Newton", "Einstein", "Edison", "Tesla"], "correct": 1, "tier": 3},
    {"q": "Đại dương lớn nhất thế giới là?", "opt": ["Đại Tây Dương", "Ấn Độ Dương", "Thái Bình Dương", "Bắc Băng Dương"], "correct": 2, "tier": 3},
    {"q": "Bộ não người có khoảng bao nhiêu tỷ neuron?", "opt": ["1 tỷ", "10 tỷ", "86 tỷ", "200 tỷ"], "correct": 2, "tier": 3},
    {"q": "Ngôn ngữ lập trình Python được đặt tên theo?", "opt": ["Con trăn", "Nhóm hài Monty Python", "Tên người sáng lập", "Không rõ"], "correct": 1, "tier": 3},
    {"q": "Kim tự tháp Giza nằm ở quốc gia nào?", "opt": ["Ai Cập", "Mexico", "Ấn Độ", "Hy Lạp"], "correct": 0, "tier": 3},
    {"q": "Tốc độ ánh sáng xấp xỉ bao nhiêu km/s?", "opt": ["30.000", "300.000", "3.000.000", "3.000"], "correct": 1, "tier": 3},
    {"q": "Con gì có mấy chân?", "opt": ["Con chó", "Con trâu", "Con người", "Con cặc"], "correct": 4, "tier": 11},
    {"q": "Thần làm vua thì gọi thế nào?", "opt": ["Thần tượng", "Thần king", "Ronaldo", "messi"], "correct": 2, "tier": 12},
    {"q": "Vì sao người què không giải được toán", "opt": ["Đéo biết", "Vì toán phải giải từng bước", "Vì họ đéo học toán", "Vì sao cha ơi..."], "correct": 2, "tier": 8},
    {"q": "Messi đã nói gì khi Ronaldo về nước", "opt": ["Ronaldo tuổi lon", "Không nói gì,mặt lạnh hơn dái", "Đéo biết", "A là goat nghe chưa rô"], "correct": 3, "tier": 13},
    {"q": "Đau lòng nhất là gì", "opt": ["", "", "", ""], "correct": 0, "tier": 14},
]
LETTERS = ["A", "B", "C", "D"]
MC_CORRECT = [
    "Chính xác! Quá xuất sắc luôn đó nha!",
    "Đúng rồi! MC đây cũng phải bất ngờ với kiến thức của bạn đó!",
    "Chuẩn không cần chỉnh! Tự tin quá trời hàaa!",
    "Chính xác tuyệt đối! Khán giả trường quay đang vỗ tay rần rần kìa!",
    "Đúng đó! Bạn đang có phong độ cực kỳ ổn định!",
]
MC_WRONG = [
    "Ôi không! Đáng tiếc quá, sai mất rồi bạn ơi!",
    "Ngu vl mỗi thế cũng sai,ngang tuất",
    "Tài lại phải đớp",
    "Sai rồi! Nhưng không sao, thử thách lần sau nhé!",
    "Đáng tiếc! Cuộc chơi coi như dừng lại tại đây rồi.",
]
def load_altp():
    return load_json(DATA_PATH, {})
def save_altp(store):
    save_json(DATA_PATH, store)
def load_money():
    return load_json(MONEY_FILE, {})
def save_money(m):
    save_json(MONEY_FILE, m)
def fmt_tien(n):
    return f"{n:,}".replace(",", ".") + "đ"
def pick_question(tier, exclude_idx):
    pool = [i for i, q in enumerate(QUESTIONS) if q["tier"] == tier and i not in exclude_idx and q["q"].strip()]
    if not pool:
        pool = [i for i, q in enumerate(QUESTIONS) if q["tier"] == tier and q["q"].strip()]
    return random.choice(pool)
def tier_of_level(level):
    if level < 5:
        return 1
    if level < 10:
        return 2
    return 3
def _font(size, bold=False):
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    except Exception:
        return ImageFont.load_default()
def render_question_image(game, out_path):
    W, H = 1000, 660
    img = Image.new("RGB", (W, H), (8, 10, 40))
    d = ImageDraw.Draw(img)
    for y in range(H - 40):
        t = y / H
        d.line([(0, y), (W - 220, y)], fill=(int(10 + 20 * t), int(14 + 20 * t), int(60 + 40 * t)))
    level = game["level"]
    q = QUESTIONS[game["questionIdx"]]
    d.text((30, 20), f"Câu {level + 1}/15", font=_font(26, True), fill=(255, 200, 60))
    d.text((30, 55), f"Mức thưởng: {fmt_tien(PRIZE_LADDER[level])}", font=_font(22, True), fill=(120, 220, 255))
    d.rounded_rectangle((30, 100, W - 250, 190), radius=14, outline=(120, 140, 255), width=3, fill=(20, 24, 80))
    d.text((50, 125), q["q"], font=_font(24, True), fill=(255, 255, 255))
    hidden = set(game.get("hiddenOptions", []))
    y = 220
    for i, opt in enumerate(q["opt"]):
        box_color = (40, 20, 70) if i not in hidden else (15, 15, 15)
        txt_color = (255, 255, 255) if i not in hidden else (70, 70, 70)
        d.rounded_rectangle((30, y, W - 250, y + 70), radius=12, outline=(170, 100, 230), width=3, fill=box_color)
        txt = f"{LETTERS[i]}: {opt}" if i not in hidden else f"{LETTERS[i]}: ---"
        d.text((50, y + 22), txt, font=_font(22), fill=txt_color)
        y += 88
    lx = W - 210
    d.rounded_rectangle((lx, 20, W - 20, H - 50), radius=12, outline=(90, 100, 160), width=2, fill=(12, 14, 45))
    ly = H - 75
    for i in range(14, -1, -1):
        is_cur = (i == level)
        is_safe = (i + 1) in SAFE_LEVELS
        bg = (255, 200, 60) if is_cur else ((40, 70, 130) if is_safe else (20, 22, 60))
        fg = (10, 10, 10) if is_cur else (255, 255, 255)
        d.rectangle((lx + 8, ly, W - 28, ly + 26), fill=bg)
        d.text((lx + 14, ly + 4), f"{i+1}. {fmt_tien(PRIZE_LADDER[i])}", font=_font(13, is_cur), fill=fg)
        ly -= 30
    tro_giup = []
    tro_giup.append("5050 ❌" if game["used"]["5050"] else "5050 ✅")
    tro_giup.append("KG ❌" if game["used"]["kg"] else "KG ✅")
    tro_giup.append("DT ❌" if game["used"]["dt"] else "DT ✅")
    tro_giup.append("ĐổiCâu ❌" if game["used"]["doicau"] else "ĐổiCâu ✅")
    d.text((30, H - 75), "Trợ giúp: " + "  ".join(tro_giup), font=_font(16), fill=(200, 200, 210))
    d.rectangle((0, H - 40, W, H), fill=(20, 8, 45))
    d.line((0, H - 40, W, H - 40), fill=(255, 200, 60), width=2)
    banner_txt = "🎮 AI LÀ TỶ PHÚ 🎮"
    bw = d.textlength(banner_txt, font=_font(22, True))
    d.text(((W - bw) / 2, H - 34), banner_txt, font=_font(22, True), fill=(255, 200, 60))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)
    return W, H
def new_game(uid, threadId=None):
    idx = pick_question(1, [])
    return {
        "level": 0,
        "questionIdx": idx,
        "usedQuestionIdx": [idx],
        "hiddenOptions": [],
        "used": {"5050": False, "kg": False, "dt": False, "doicau": False},
        "kgPoll": None,
        "dtRequest": None,
        "threadId": str(threadId) if threadId is not None else None,
        "startTs": int(time.time()),
    }
def send_question(self, game, threadId, type, caption=""):
    fn = os.path.abspath(f"{CACHE_DIR}/altp_{threadId}_{int(time.time()*1000)}.png")
    try:
        w, h = render_question_image(game, fn)
        self.sendLocalImage(imagePath=fn, message=Message(text=caption), threadId=threadId, type=type, width=w, height=h)
    finally:
        try:
            os.remove(fn)
        except Exception:
            pass
def payout_and_end(store, uid, amount, note, self, threadId, type):
    money = load_money()
    money[uid] = money.get(uid, 0) + amount
    save_money(money)
    store.pop(uid, None)
    save_altp(store)
    self.sendSuccess(
        f"{note}\n💰 Tiền thưởng: {fmt_tien(amount)} đã được cộng vào ví.",
        threadId, type, data=None
    )
def process_answer(self, store, uid, letter, threadId, type, data, prefix):
    game = store.get(uid)
    if not game:
        return
    q = QUESTIONS[game["questionIdx"]]
    choice = LETTERS.index(letter.upper())
    if choice in game.get("hiddenOptions", []):
        self.sendError("Đáp án này đã bị loại bởi 50:50, chọn đáp án khác.", threadId, type, data)
        return
    level = game["level"]
    if choice == q["correct"]:
        if level == 14:
            payout_and_end(store, uid, PRIZE_LADDER[14],
                            f"🎉 {random.choice(MC_CORRECT)}\n🏆 BẠN ĐÃ TRẢ LỜI ĐÚNG CẢ 15 CÂU - TRỞ THÀNH TỶ PHÚ!",
                            self, threadId, type)
            return
        game["level"] += 1
        new_idx = pick_question(tier_of_level(game["level"]), game["usedQuestionIdx"])
        game["questionIdx"] = new_idx
        game["usedQuestionIdx"].append(new_idx)
        game["hiddenOptions"] = []
        store[uid] = game
        save_altp(store)
        safe_note = " 🛡️ Bạn vừa qua mốc an toàn, số tiền này chắc chắn giữ được!" if (level + 1) in SAFE_LEVELS else ""
        dang_giu = PRIZE_LADDER[level]
        hoi_dung = (f"Với {fmt_tien(dang_giu)} đang cầm chắc, bạn muốn dừng nhận thưởng ({prefix}altp dung) "
                    f"hay tiếp tục chinh phục câu {game['level']+1}?")
        send_question(self, game, threadId, type,
                       caption=f"🎉 {random.choice(MC_CORRECT)}{safe_note}\n{hoi_dung}\n"
                               f"🆘 Trợ giúp: {prefix}altp 5050 | kg | dt @tag | doicau | dung")
    else:
        guaranteed = 0
        for lv in sorted(SAFE_LEVELS, reverse=True):
            if level + 1 > lv:
                guaranteed = PRIZE_LADDER[lv - 1]
                break
        dap_an_dung = f"{LETTERS[q['correct']]}: {q['opt'][q['correct']]}"
        payout_and_end(store, uid, guaranteed,
                        f"😱 {random.choice(MC_WRONG)}\nĐáp án đúng là {dap_an_dung}. Bạn dừng cuộc chơi ở câu {level+1}.",
                        self, threadId, type)
def _extract_letter(self, message, data):
    try:
        c = removeMention(self, data).strip()
        if c.lower() in ("a", "b", "c", "d"):
            return c.lower()
    except Exception:
        pass
    raw = (getattr(message, "text", "") or "").strip()
    if raw:
        if raw.lower() in ("a", "b", "c", "d"):
            return raw.lower()
        words = raw.split()
        if words and words[-1].lower() in ("a", "b", "c", "d"):
            return words[-1].lower()
    return None
def AltpReply(self, message, data, userId, threadId, type):
    try:
        uid = str(userId)
        store = load_altp()
        game = store.get(uid)
        if not game or str(threadId) != str(game.get("threadId")):
            return
        letter = _extract_letter(self, message, data)
        if not letter:
            return
        prefix = getattr(self, "prefix", ".")
        process_answer(self, store, uid, letter, threadId, type, data, prefix)
    except Exception as e:
        try:
            print(f"[AltpReply] Lỗi: {e}")
        except Exception:
            pass
def altpCommand(self, message, data, userId, threadId, type):
    prefix = getattr(self, "prefix", ".")
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:]
    sub = args[0].lower() if args else ""
    uid = str(userId)
    store = load_altp()
    game = store.get(uid)
    if sub in ("crt", "create", "start"):
        if game:
            self.sendWarning(f"Bạn đang chơi dở 1 ván rồi! Dùng {prefix}altp dung để dừng và nhận thưởng hiện tại trước.", threadId, type, data)
            return
        game = new_game(uid, threadId)
        store[uid] = game
        save_altp(store)
        send_question(self, game, threadId, type,
                       caption=f"🎮 AI LÀ TỶ PHÚ - Bắt đầu!\n👤 Người chơi: {self.userName(uid)}\n"
                               f"👉 Trả lời bằng {prefix}a/b/c/d\n"
                               f"🆘 Trợ giúp: {prefix}altp 5050 | kg | dt @tag | doicau | dung")
        return
    if not game:
        self.sendError(f"Bạn chưa có ván nào đang chơi! Dùng {prefix}altp crt để bắt đầu.", threadId, type, data)
        return
    q = QUESTIONS[game["questionIdx"]]
    if sub in ("a", "b", "c", "d"):
        process_answer(self, store, uid, sub, threadId, type, data, prefix)
        return
    if sub == "5050":
        if game["used"]["5050"]:
            self.sendError("Bạn đã dùng trợ giúp 50:50 rồi.", threadId, type, data)
            return
        wrong = [i for i in range(4) if i != q["correct"]]
        random.shuffle(wrong)
        game["hiddenOptions"] = wrong[:2]
        game["used"]["5050"] = True
        store[uid] = game
        save_altp(store)
        send_question(self, game, threadId, type, caption="✂️ Đã dùng 50:50! Loại bỏ 2 đáp án sai.")
        return
    if sub == "kg":
        if game["used"]["kg"]:
            self.sendError("Bạn đã dùng trợ giúp Khán giả rồi.", threadId, type, data)
            return
        game["used"]["kg"] = True
        game["kgPoll"] = {"endTs": int(time.time()) + 45, "votes": {}}
        store[uid] = game
        save_altp(store)
        self.replyMessage(Message(text=(
            "📊 KHÁN GIẢ TRONG NHÓM ƠI GIÚP VỚI!\n"
            f"Câu hỏi: {q['q']}\n" + "\n".join(f"{LETTERS[i]}: {opt}" for i, opt in enumerate(q["opt"]) if i not in game.get("hiddenOptions", [])) +
            f"\n\n👉 Mọi người (trừ {self.userName(uid)}) bình chọn bằng {prefix}a/b/c/d trong 45 giây!\n"
            f"👀 Xem kết quả: {prefix}altp kgxem"
        )), data, threadId, type)
        return
    if sub == "vote":
        active_game = None
        active_uid = None
        for g_uid, g in store.items():
            if g.get("kgPoll") and g["kgPoll"]["endTs"] > int(time.time()):
                active_game, active_uid = g, g_uid
                break
        if not active_game:
            self.sendError("Hiện không có đợt bình chọn Khán giả nào đang mở.", threadId, type, data)
            return
        if uid == active_uid:
            self.sendError("Bạn là người chơi, không tự bình chọn cho mình được!", threadId, type, data)
            return
        if len(args) < 2 or args[1].lower() not in ("a", "b", "c", "d"):
            self.sendError(f"Cú pháp: {prefix}a/b/c/d", threadId, type, data)
            return
        active_game["kgPoll"]["votes"][uid] = args[1].lower()
        store[active_uid] = active_game
        save_altp(store)
        self.sendSuccess(f"Đã ghi nhận bình chọn của {self.userName(uid)}: {args[1].upper()}", threadId, type, data)
        return
    if sub == "kgxem":
        if not game.get("kgPoll"):
            self.sendError("Bạn chưa dùng trợ giúp Khán giả.", threadId, type, data)
            return
        votes = game["kgPoll"]["votes"]
        remain = game["kgPoll"]["endTs"] - int(time.time())
        if not votes:
            self.sendWarning(f"Chưa có ai bình chọn cả." + (f" Còn {remain}s." if remain > 0 else " Đã hết giờ."), threadId, type, data)
            return
        total = len(votes)
        lines = [f"📊 KẾT QUẢ BÌNH CHỌN THẬT ({total} lượt)" + (f" - còn {remain}s" if remain > 0 else " - đã đóng")]
        for i, opt in enumerate(q["opt"]):
            if i in game.get("hiddenOptions", []):
                continue
            c = sum(1 for v in votes.values() if v == LETTERS[i].lower())
            pct = round(c / total * 100) if total else 0
            lines.append(f"{LETTERS[i]}: {opt} — {c} phiếu ({pct}%)")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "dt":
        if game["used"]["dt"]:
            self.sendError("Bạn đã dùng trợ giúp Điện thoại rồi.", threadId, type, data)
            return
        mentions = extractUids(data)
        if not mentions:
            self.sendError(f"Cú pháp: {prefix}altp dt @tag (chọn 1 người trong nhóm để hỏi ý kiến)", threadId, type, data)
            return
        target_id = str(mentions[0])
        if target_id == uid:
            self.sendError("Không thể tự gọi điện cho chính mình!", threadId, type, data)
            return
        game["used"]["dt"] = True
        game["dtRequest"] = {"targetUid": target_id, "answered": False, "suggestion": None}
        store[uid] = game
        save_altp(store)
        self.replyMessage(Message(text=(
            f"📞 {self.userName(uid)} đang gọi điện hỏi ý kiến {self.userName(target_id)}!\n"
            f"Câu hỏi: {q['q']}\n" + "\n".join(f"{LETTERS[i]}: {opt}" for i, opt in enumerate(q["opt"]) if i not in game.get("hiddenOptions", [])) +
            f"\n\n👉 {self.userName(target_id)} trả lời bằng {prefix}altp goiy a/b/c/d"
        )), data, threadId, type)
        return
    if sub == "goiy":
        owner_uid = None
        for g_uid, g in store.items():
            dr = g.get("dtRequest")
            if dr and dr["targetUid"] == uid and not dr["answered"]:
                owner_uid = g_uid
                break
        if not owner_uid:
            self.sendError("Không có ai đang nhờ bạn tư vấn cả.", threadId, type, data)
            return
        if len(args) < 2 or args[1].lower() not in ("a", "b", "c", "d"):
            self.sendError(f"Cú pháp: {prefix}altp goiy a/b/c/d", threadId, type, data)
            return
        owner_game = store[owner_uid]
        owner_game["dtRequest"]["answered"] = True
        owner_game["dtRequest"]["suggestion"] = args[1].lower()
        store[owner_uid] = owner_game
        save_altp(store)
        self.sendSuccess(
            f"📞 {self.userName(uid)} đã trả lời: \"Theo tôi nghĩ đáp án là {args[1].upper()}\"\n"
            f"👉 Báo lại cho {self.userName(owner_uid)}!",
            threadId, type, data
        )
        return
    if sub == "doicau":
        if game["used"]["doicau"]:
            self.sendError("Bạn đã dùng trợ giúp Đổi câu hỏi rồi.", threadId, type, data)
            return
        game["used"]["doicau"] = True
        new_idx = pick_question(tier_of_level(game["level"]), game["usedQuestionIdx"])
        game["questionIdx"] = new_idx
        game["usedQuestionIdx"].append(new_idx)
        game["hiddenOptions"] = []
        store[uid] = game
        save_altp(store)
        send_question(self, game, threadId, type, caption="🔄 Đã đổi sang câu hỏi khác cùng mức điểm!")
        return
    if sub == "dung":
        level = game["level"]
        guaranteed = 0
        for lv in sorted(SAFE_LEVELS, reverse=True):
            if level >= lv:
                guaranteed = PRIZE_LADDER[lv - 1]
                break
        if level > 0 and guaranteed == 0:
            guaranteed = int(PRIZE_LADDER[level - 1] * 0.5)
        payout_and_end(store, uid, guaranteed, f"🛑 Bạn dừng cuộc chơi tại câu {level+1}.", self, threadId, type)
        return
    self.sendError(f"Lệnh không hợp lệ. Dùng {prefix}altp crt để bắt đầu, {prefix}altp a/b/c/d để trả lời.", threadId, type, data)
dependencies = {
    "name": "altp",
    "permission": PermissionLevel.USER.value,
    "cooldown": 1,
    "description": "AI LÀ TRIỆU PHÚ - trả lời 15 câu, tiền thắng cộng vào ví taixiu",
    "alias": [],
    "main": altpCommand,
}