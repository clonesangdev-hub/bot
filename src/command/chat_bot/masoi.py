from app.core.index import *
import random
import time
des = {
    'version': "1.0.0",
    'credits': "taipham",
    'description': "MA SÓI - game suy luận, tạo phòng riêng, chia vai qua tin nhắn riêng, ngày/đêm, bỏ phiếu",
}
DATA_PATH = "modules/cache/masoi.json"
MIN_PLAYERS = 5
ROLES = {
    "soi":            {"label": "🐺 Ma Sói",         "team": "soi"},
    "soitrang":       {"label": "🐺 Sói Trắng",      "team": "soi"},
    "soitientri":     {"label": "🐺 Sói Tiên Tri",   "team": "soi"},
    "dan":            {"label": "👤 Dân Làng",       "team": "dan"},
    "tientri":        {"label": "🔮 Tiên Tri",       "team": "dan"},
    "baove":          {"label": "🛡️ Bảo Vệ",         "team": "dan"},
    "phuthuy":        {"label": "🧪 Phù Thủy",       "team": "dan"},
    "thosan":         {"label": "🏹 Thợ Săn",        "team": "dan"},
    "gialang":        {"label": "🧓 Già Làng",       "team": "dan"},
    "cupid":          {"label": "💘 Cupid",          "team": "dan"},
    "hiepsi":         {"label": "🛡️ Hiệp Sĩ",        "team": "dan"},
    "thamtu":         {"label": "🔍 Thám Tử",        "team": "dan"},
    "thoisao":        {"label": "🎺 Người Thổi Sáo", "team": "trunglap"},
    "solo":           {"label": "🗡️ Kẻ Đơn Độc",     "team": "trunglap"},
}
ROLE_GUIDE = {
    "soi":         "Mỗi đêm, nhắn riêng cho bot: .masoi giet <số> để chọn 1 người cắn (cả bầy Sói thống nhất qua bàn bạc riêng).",
    "dan":         "Bạn không có hành động đêm. Ban ngày hãy suy luận và bỏ phiếu.",
    "tientri":     "Mỗi đêm, nhắn riêng cho bot: .masoi soi <số> để soi phe của 1 người.",
    "baove":       "Mỗi đêm, nhắn riêng cho bot: .masoi baove <số> để bảo vệ 1 người khỏi bị cắn.",
    "phuthuy":     "Mỗi đêm có 1 lần .masoi cuu để cứu người bị cắn, và 1 lần .masoi doc <số> để đầu độc.",
    "soitrang":    "Bạn là Sói, biết các Sói khác nhưng KHÔNG cắn cùng. Mỗi 2 đêm 1 lần: .masoi giettrang <số> để giết 1 người bất kỳ (kể cả Sói khác). Thắng khi là Sói DUY NHẤT còn sống.",
    "soitientri":  "Bạn là Sói, mỗi đêm .masoi soisoi <số> để biết phe của 1 người (chỉ mình bạn biết).",
    "thosan":      "Không có hành động đêm. Khi bạn chết (bị cắn hoặc bị treo cổ), bạn được bắn trả ngay 1 người: .masoi ban <số>.",
    "gialang":     "Không có hành động đêm. Lần đầu tiên bị Sói cắn, bạn sống sót (mất 'phép màu' đó, lần sau bị cắn sẽ chết bình thường).",
    "cupid":       "CHỈ đêm 1: .masoi ghepdoi <số1> <số2> để se duyên 2 người. Nếu 1 trong 2 người chết, người còn lại cũng chết theo vì đau lòng.",
    "hiepsi":      "Không có hành động chủ động. Nếu bạn bị Sói cắn chết, 1 Sói bất kỳ trong bầy cũng chết theo (phản đòn).",
    "thamtu":      "Mỗi NGÀY (không phải đêm), .masoi dieutra <số> để biết phe của 1 người.",
    "thoisao":     "Mỗi đêm, .masoi thoisao <số1> <số2> để làm mê hoặc 2 người. Thắng khi TẤT CẢ người còn sống đều bị mê hoặc.",
    "solo":        "Mỗi đêm, .masoi tuygiet <số> để tự tay giết 1 người. Thắng khi bạn là người sống sót DUY NHẤT.",
}
def load_games():
    return load_json(DATA_PATH, {})
def save_games(g):
    save_json(DATA_PATH, g)
def new_game(hostId):
    return {
        "state": "lobby",
        "hostId": hostId,
        "players": [],
        "gameGroupId": None,
        "roles": {},
        "alive": [],
        "phase": None,
        "day": 0,
        "night": {},
        "witchUsed": {"heal": False, "poison": False},
        "votes": {},
        "lovers": [],
        "charmed": [],
        "gialangShield": True,
        "soitrangLastUse": 0,
        "hunterPending": None,
    }
def player_number(game, uid):
    return game["players"].index(uid) + 1 if uid in game["players"] else None
def uid_by_number(game, num):
    if 1 <= num <= len(game["players"]):
        return game["players"][num - 1]
    return None
def alive_list_text(self, game):
    lines = []
    for i, uid in enumerate(game["players"], 1):
        status = "🟢" if uid in game["alive"] else "💀"
        try:
            name = self.userName(uid)
        except Exception:
            name = uid
        lines.append(f"{status} {i}. {name}")
    return "\n".join(lines)
def assign_roles(n):
    roles = []
    n_soi = max(1, n // 4)
    roles += ["soi"] * n_soi
    if n >= 6:
        roles.append("soitrang")
    if n >= 5:
        roles.append("tientri")
    if n >= 6:
        roles.append("baove")
    if n >= 7:
        roles.append("phuthuy")
    if n >= 8:
        roles.append("thosan")
    if n >= 9:
        roles.append("gialang")
    if n >= 10:
        roles.append("cupid")
    if n >= 11:
        roles.append("hiepsi")
    if n >= 12:
        roles.append("thamtu")
    if n >= 13:
        roles.append("soitientri")
    if n >= 14:
        roles.append("thoisao")
    if n >= 15:
        roles.append("solo")
    while len(roles) < n:
        roles.append("dan")
    roles = roles[:n]
    random.shuffle(roles)
    return roles
def _kill(self, game, target_uid, cause, log_lines):
    if target_uid not in game["alive"]:
        return
    if cause == "wolf" and game["roles"].get(target_uid) == "gialang" and game["gialangShield"]:
        game["gialangShield"] = False
        try: nm = self.userName(target_uid)
        except Exception: nm = target_uid
        log_lines.append(f"🧓 {nm} bị cắn nhưng là Già Làng, sống sót lần này!")
        return
    game["alive"].remove(target_uid)
    try: nm = self.userName(target_uid)
    except Exception: nm = target_uid
    tag = {"wolf": "bị Sói cắn chết", "lynch": "bị treo cổ", "poison": "trúng độc mà chết",
           "heartbreak": "đau lòng mà chết theo người yêu", "reflect": "bị Hiệp Sĩ phản đòn giết chết",
           "solo": "bị ám sát"}.get(cause, "đã chết")
    log_lines.append(f"💀 {nm} (số {player_number(game, target_uid)}) {tag}.")
    if game["roles"].get(target_uid) == "thosan":
        game["hunterPending"] = target_uid
        log_lines.append(f"🏹 {nm} là Thợ Săn! Hãy nhắn riêng .masoi ban <số> để bắn trả trước khi tiếp tục.")
    if target_uid in game.get("lovers", []):
        other = [u for u in game["lovers"] if u != target_uid]
        if other and other[0] in game["alive"]:
            _kill(self, game, other[0], "heartbreak", log_lines)
    if cause == "wolf" and game["roles"].get(target_uid) == "hiepsi":
        soi_alive = [u for u in game["alive"] if ROLES[game["roles"][u]]["team"] == "soi"]
        if soi_alive:
            victim = random.choice(soi_alive)
            _kill(self, game, victim, "reflect", log_lines)
def check_win(game):
    alive_roles = {u: game["roles"][u] for u in game["alive"]}
    teams = [ROLES[r]["team"] for r in alive_roles.values()]
    if len(alive_roles) == 1:
        only_uid = next(iter(alive_roles))
        if game["roles"][only_uid] == "solo":
            return "solo"
    soi_alive = [u for u, r in alive_roles.items() if ROLES[r]["team"] == "soi"]
    if len(soi_alive) == 1 and game["roles"][soi_alive[0]] == "soitrang":
        return "soitrang"
    charmed = set(game.get("charmed", []))
    if game["alive"] and all(u in charmed for u in game["alive"]):
        thoisao_alive = [u for u, r in alive_roles.items() if r == "thoisao"]
        if thoisao_alive:
            return "thoisao"
    n_soi = sum(1 for t in teams if t == "soi")
    n_dan = sum(1 for t in teams if t in ("dan",))
    if n_soi == 0:
        return "dan"
    if n_soi >= n_dan:
        return "soi"
    return None
def send_pm(self, uid, text):
    try:
        self.send(Message(text=text), uid, ThreadType.USER)
    except Exception as e:
        print(f"[masoi] Lỗi gửi tin riêng cho {uid}: {e}")
def masoiCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:] if len(parts) > 1 else []
    sub = args[0].lower() if args else ""
    uid = str(userId)
    games = load_games()
    gkey = str(threadId)
    if not sub:
        masoiMenu(self, message, data, userId, threadId, type)
        return
    if sub == "taophong":
        if type != ThreadType.GROUP:
            self.sendError("Chỉ tạo phòng Ma Sói trong nhóm.", threadId, type, data)
            return
        if gkey in games and games[gkey]["state"] != "ended":
            self.sendWarning("Nhóm này đang có 1 ván Ma Sói chưa kết thúc rồi!", threadId, type, data)
            return
        g = new_game(uid)
        g["players"].append(uid)
        games[gkey] = g
        save_games(games)
        self.sendSuccess(
            f"🐺 Đã tạo phòng Ma Sói! Chủ phòng đã tự động tham gia.\n"
            f"👉 .masoi tg để tham gia | .masoi batdau để bắt đầu (tối thiểu {MIN_PLAYERS} người)",
            threadId, type, data
        )
        return
    if gkey not in games:
        self.sendError("Nhóm này chưa có phòng Ma Sói nào. Dùng .masoi taophong để tạo.", threadId, type, data)
        return
    g = games[gkey]
    if sub == "tg" or sub == "thamgia":
        if g["state"] != "lobby":
            self.sendError("Phòng đã bắt đầu chơi hoặc đã kết thúc, không thể tham gia.", threadId, type, data)
            return
        if uid in g["players"]:
            self.sendWarning("Bạn đã tham gia phòng rồi.", threadId, type, data)
            return
        g["players"].append(uid)
        games[gkey] = g
        save_games(games)
        self.sendSuccess(f"✅ Đã tham gia! Hiện có {len(g['players'])} người chơi.", threadId, type, data)
        return
    if sub == "list":
        lines = [f"👥 Danh sách người chơi ({len(g['players'])}):"]
        for i, pid in enumerate(g["players"], 1):
            try: nm = self.userName(pid)
            except Exception: nm = pid
            lines.append(f"{i}. {nm}")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "xoaphong":
        if uid != g["hostId"]:
            self.sendError("Chỉ chủ phòng mới được xóa phòng.", threadId, type, data)
            return
        del games[gkey]
        save_games(games)
        self.sendSuccess("🗑️ Đã xóa phòng.", threadId, type, data)
        return
    if sub == "batdau":
        if uid != g["hostId"]:
            self.sendError("Chỉ chủ phòng mới được bắt đầu ván chơi.", threadId, type, data)
            return
        if g["state"] != "lobby":
            self.sendError("Ván chơi đã bắt đầu hoặc đã kết thúc rồi.", threadId, type, data)
            return
        if len(g["players"]) < MIN_PLAYERS:
            self.sendError(f"Cần tối thiểu {MIN_PLAYERS} người chơi (hiện có {len(g['players'])}).", threadId, type, data)
            return
        try:
            new_group = self.createGroup(name="🐺 Ma Sói", members=g["players"])
            new_gid = str(
                getattr(new_group, "groupId", None) or getattr(new_group, "grid", None)
                or (new_group.get("groupId") if isinstance(new_group, dict) else None)
                or (new_group.get("grid") if isinstance(new_group, dict) else None)
            )
        except Exception as e:
            self.sendError(f"Không tạo được nhóm riêng: {e}", threadId, type, data)
            return
        roles = assign_roles(len(g["players"]))
        g["roles"] = {pid: r for pid, r in zip(g["players"], roles)}
        g["alive"] = list(g["players"])
        g["gameGroupId"] = new_gid
        g["state"] = "playing"
        g["phase"] = "night"
        g["day"] = 1
        g["night"] = {}
        g["witchUsed"] = {"heal": False, "poison": False}
        games[gkey] = g
        games[new_gid] = g
        save_games(games)
        for pid in g["players"]:
            role = g["roles"][pid]
            info = ROLES[role]
            send_pm(
                self, pid,
                f"🎭 VAI TRÒ CỦA BẠN: {info['label']}\n"
                f"Phe: {'🐺 Sói' if info['team']=='soi' else '👤 Dân Làng'}\n"
                f"━━━━━━━━━━━━━━\n{ROLE_GUIDE[role]}\n"
                f"(Xem lại bằng .masoi xemvai)"
            )
        self.replyMessage(
            Message(text=(
                "🌙 ĐÊM 1 BẮT ĐẦU!\n"
                "━━━━━━━━━━━━━━\n"
                f"{len(g['players'])} người chơi đã nhận vai qua tin nhắn riêng.\n"
                "Sói/Tiên Tri/Bảo Vệ/Phù Thủy hãy nhắn riêng cho bot để hành động.\n"
                "Chủ phòng gõ .masoi ketthucdem khi mọi người đã xong."
            )),
            data, new_gid, ThreadType.GROUP
        )
        return
    if sub == "duyet":
        if not g["gameGroupId"] or gkey != g["gameGroupId"]:
            self.sendError("Lệnh này chỉ dùng trong nhóm chơi Ma Sói riêng.", threadId, type, data)
            return
        try:
            pending = self.viewGroupPending(g["gameGroupId"])
            pend_ids = [str(x) for x in getattr(pending, "pendingMems", []) or []]
        except Exception as e:
            self.sendError(f"Không lấy được danh sách chờ duyệt: {e}", threadId, type, data)
            return
        if not pend_ids:
            self.sendSuccess("Không có ai đang chờ duyệt.", threadId, type, data)
            return
        approve = [p for p in pend_ids if p in g["players"]]
        reject = [p for p in pend_ids if p not in g["players"]]
        if approve:
            self.handleGroupPending(approve, g["gameGroupId"], isApprove=True)
        if reject:
            self.handleGroupPending(reject, g["gameGroupId"], isApprove=False)
        self.sendSuccess(f"✅ Duyệt {len(approve)} người chơi | ❌ Từ chối {len(reject)} người không tham gia ván.", threadId, type, data)
        return
    if sub == "ban":
        if g.get("hunterPending") != uid:
            self.sendError("Bạn không ở trạng thái chờ bắn trả.", threadId, type, data)
            return
        if len(args) < 2 or not args[1].isdigit():
            self.sendError("Cú pháp: .masoi ban <số>", threadId, type, data)
            return
        target = uid_by_number(g, int(args[1]))
        if not target or target not in g["alive"]:
            self.sendError("Số không hợp lệ.", threadId, type, data)
            return
        lines = []
        g["hunterPending"] = None
        _kill(self, g, target, "reflect", lines)
        games[gkey] = g
        games[g["gameGroupId"]] = g
        save_games(games)
        self.replyMessage(Message(text="🏹 Phát súng cuối cùng!\n" + "\n".join(lines)), data, threadId, type)
        return
    if sub == "dieutra":
        if g["roles"].get(uid) != "thamtu":
            self.sendError("Chỉ Thám Tử dùng được lệnh này.", threadId, type, data)
            return
        if g["phase"] != "day":
            self.sendError("Chỉ dùng được ban ngày.", threadId, type, data)
            return
        if len(args) < 2 or not args[1].isdigit():
            self.sendError("Cú pháp: .masoi dieutra <số>", threadId, type, data)
            return
        target = uid_by_number(g, int(args[1]))
        if not target:
            self.sendError("Số không hợp lệ.", threadId, type, data)
            return
        team = ROLES[g["roles"][target]]["team"]
        send_pm(self, uid, f"🔍 Số {args[1]}: {'🐺 SÓI' if team=='soi' else '👤 Dân Làng/Trung Lập'}")
        return
    if sub == "xemvai":
        role = g["roles"].get(uid)
        if not role:
            self.sendError("Bạn không có vai trò trong ván này.", threadId, type, data)
            return
        info = ROLES[role]
        send_pm(self, uid, f"🎭 Vai trò của bạn: {info['label']}\n{ROLE_GUIDE[role]}")
        return
    if g["state"] != "playing":
        self.sendError("Ván chơi chưa bắt đầu.", threadId, type, data)
        return
    if uid not in g["roles"]:
        self.sendError("Bạn không tham gia ván này.", threadId, type, data)
        return
    if sub in ("giet", "soi", "baove", "cuu", "doc", "giettrang", "soisoi", "ghepdoi", "thoisao2", "tuygiet"):
        if g["phase"] != "night":
            self.sendError("Không phải ban đêm.", threadId, type, data)
            return
        if uid not in g["alive"]:
            self.sendError("Bạn đã chết.", threadId, type, data)
            return
        my_role = g["roles"][uid]
        if sub == "giet":
            if my_role != "soi":
                self.sendError("Chỉ Sói mới dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: .masoi giet <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target or target not in g["alive"]:
                self.sendError("Số thứ tự không hợp lệ hoặc người đó đã chết.", threadId, type, data)
                return
            g["night"]["kill"] = target
            send_pm(self, uid, f"🐺 Bạn đã chọn cắn {player_number(g, target)}.")
        elif sub == "soi":
            if my_role != "tientri":
                self.sendError("Chỉ Tiên Tri mới dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: .masoi soi <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
                return
            team = ROLES[g["roles"][target]]["team"]
            send_pm(self, uid, f"🔮 Kết quả soi số {args[1]}: {'🐺 SÓI' if team=='soi' else '👤 Dân Làng'}")
        elif sub == "baove":
            if my_role != "baove":
                self.sendError("Chỉ Bảo Vệ mới dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: .masoi baove <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
                return
            g["night"]["protect"] = target
            send_pm(self, uid, f"🛡️ Bạn đã bảo vệ số {args[1]} đêm nay.")
        elif sub == "cuu":
            if my_role != "phuthuy":
                self.sendError("Chỉ Phù Thủy mới dùng được lệnh này.", threadId, type, data)
                return
            if g["witchUsed"]["heal"]:
                self.sendError("Bạn đã dùng bình cứu rồi.", threadId, type, data)
                return
            g["night"]["heal"] = True
            g["witchUsed"]["heal"] = True
            send_pm(self, uid, "🧪 Bạn đã dùng bình cứu đêm nay.")
        elif sub == "doc":
            if my_role != "phuthuy":
                self.sendError("Chỉ Phù Thủy mới dùng được lệnh này.", threadId, type, data)
                return
            if g["witchUsed"]["poison"]:
                self.sendError("Bạn đã dùng bình độc rồi.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: .masoi doc <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
                return
            g["night"]["poison"] = target
            g["witchUsed"]["poison"] = True
            send_pm(self, uid, f"☠️ Đã đầu độc số {args[1]}.")
        elif sub == "giettrang":
            if my_role != "soitrang":
                self.sendError("Chỉ Sói Trắng dùng được lệnh này.", threadId, type, data)
                return
            if g["day"] - g["soitrangLastUse"] < 2:
                self.sendError("Mỗi 2 đêm mới dùng lại được.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: .masoi giettrang <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target or target not in g["alive"]:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            g["night"]["soitrangKill"] = target
            g["soitrangLastUse"] = g["day"]
            send_pm(self, uid, f"🐺 Đã chọn giết số {args[1]}.")
        elif sub == "soisoi":
            if my_role != "soitientri":
                self.sendError("Chỉ Sói Tiên Tri dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: .masoi soisoi <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            team = ROLES[g["roles"][target]]["team"]
            send_pm(self, uid, f"🔮 Số {args[1]}: {'🐺 SÓI' if team=='soi' else '👤 Dân Làng'}")
        elif sub == "ghepdoi":
            if my_role != "cupid":
                self.sendError("Chỉ Cupid dùng được lệnh này.", threadId, type, data)
                return
            if g["day"] != 1 or g["lovers"]:
                self.sendError("Chỉ ghép đôi được đêm 1, và chỉ 1 lần.", threadId, type, data)
                return
            if len(args) < 3 or not args[1].isdigit() or not args[2].isdigit():
                self.sendError("Cú pháp: .masoi ghepdoi <số1> <số2>", threadId, type, data)
                return
            t1, t2 = uid_by_number(g, int(args[1])), uid_by_number(g, int(args[2]))
            if not t1 or not t2 or t1 == t2:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            g["lovers"] = [t1, t2]
            send_pm(self, uid, f"💘 Đã ghép đôi số {args[1]} và số {args[2]}.")
            send_pm(self, t1, f"💘 Bạn và số {args[2]} đã yêu nhau. Người kia chết thì bạn cũng chết theo.")
            send_pm(self, t2, f"💘 Bạn và số {args[1]} đã yêu nhau. Người kia chết thì bạn cũng chết theo.")
        elif sub == "thoisao2":
            if my_role != "thoisao":
                self.sendError("Chỉ Người Thổi Sáo dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 3 or not args[1].isdigit() or not args[2].isdigit():
                self.sendError("Cú pháp: .masoi thoisao2 <số1> <số2>", threadId, type, data)
                return
            t1, t2 = uid_by_number(g, int(args[1])), uid_by_number(g, int(args[2]))
            if not t1 or not t2:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            for t in (t1, t2):
                if t not in g["charmed"]:
                    g["charmed"].append(t)
            send_pm(self, uid, f"🎺 Đã mê hoặc số {args[1]} và số {args[2]}.")
        elif sub == "tuygiet":
            if my_role != "solo":
                self.sendError("Chỉ Kẻ Đơn Độc dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: .masoi tuygiet <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target or target not in g["alive"]:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            g["night"]["soloKill"] = target
            send_pm(self, uid, f"🗡️ Đã chọn giết số {args[1]}.")
        games[gkey] = g
        games[g["gameGroupId"]] = g
        games[str(threadId)] = g
        save_games(games)
        return
    if sub == "ketthucdem":
        if uid != g["hostId"]:
            self.sendError("Chỉ chủ phòng mới kết thúc đêm.", threadId, type, data)
            return
        if g["phase"] != "night":
            self.sendError("Hiện không phải ban đêm.", threadId, type, data)
            return
        n = g["night"]
        lines = [f"☀️ NGÀY {g['day']} - BÌNH MINH", "━━━━━━━━━━━━━━"]
        before = len(lines)
        killed = n.get("kill")
        if killed and killed != n.get("protect") and not n.get("heal"):
            _kill(self, g, killed, "wolf", lines)
        if n.get("poison"):
            _kill(self, g, n["poison"], "poison", lines)
        if n.get("soitrangKill"):
            _kill(self, g, n["soitrangKill"], "wolf", lines)
        if n.get("soloKill"):
            _kill(self, g, n["soloKill"], "solo", lines)
        if len(lines) == before:
            lines.append("🎉 Không ai chết đêm qua!")
        g["night"] = {}
        g["votes"] = {}
        g["phase"] = "day"
        games[gkey] = g
        games[g["gameGroupId"]] = g
        save_games(games)
        winner = check_win(g)
        if winner:
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"🏆 PHE {'SÓI' if winner=='soi' else 'DÂN LÀNG'} CHIẾN THẮNG!")
            g["state"] = "ended"
            games[gkey] = g
            games[g["gameGroupId"]] = g
            save_games(games)
        else:
            lines.append("━━━━━━━━━━━━━━")
            lines.append(alive_list_text(self, g))
            lines.append("👉 Thảo luận rồi .masoi vote <số> để bầu treo cổ. Chủ phòng gõ .masoi ketthucngay khi xong.")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "vote":
        if g["phase"] != "day":
            self.sendError("Không phải ban ngày.", threadId, type, data)
            return
        if uid not in g["alive"]:
            self.sendError("Bạn đã chết, không thể bỏ phiếu.", threadId, type, data)
            return
        if len(args) < 2 or not args[1].isdigit():
            self.sendError("Cú pháp: .masoi vote <số>", threadId, type, data)
            return
        target = uid_by_number(g, int(args[1]))
        if not target or target not in g["alive"]:
            self.sendError("Số thứ tự không hợp lệ hoặc người đó đã chết.", threadId, type, data)
            return
        g["votes"][uid] = target
        games[gkey] = g
        games[g["gameGroupId"]] = g
        save_games(games)
        self.sendSuccess(f"🗳️ Đã bầu số {args[1]}.", threadId, type, data)
        return
    if sub == "ketthucngay":
        if uid != g["hostId"]:
            self.sendError("Chỉ chủ phòng mới kết thúc ngày.", threadId, type, data)
            return
        if g["phase"] != "day":
            self.sendError("Hiện không phải ban ngày.", threadId, type, data)
            return
        tally = {}
        for voter, target in g["votes"].items():
            tally[target] = tally.get(target, 0) + 1
        lines = ["🗳️ KẾT QUẢ BỎ PHIẾU", "━━━━━━━━━━━━━━"]
        if tally:
            hanged = max(tally, key=tally.get)
            top_votes = [t for t, c in tally.items() if c == tally[hanged]]
            if len(top_votes) > 1:
                lines.append("⚖️ Số phiếu bằng nhau, không ai bị treo cổ!")
            else:
                _kill(self, g, hanged, "lynch", lines)
        else:
            lines.append("Không ai bỏ phiếu, không ai bị treo cổ.")
        g["votes"] = {}
        games[gkey] = g
        games[g["gameGroupId"]] = g
        save_games(games)
        winner = check_win(g)
        if winner:
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"🏆 PHE {'SÓI' if winner=='soi' else 'DÂN LÀNG'} CHIẾN THẮNG!")
            g["state"] = "ended"
        else:
            g["day"] += 1
            g["phase"] = "night"
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"🌙 ĐÊM {g['day']} bắt đầu, những ai có hành động hãy nhắn riêng cho bot.")
        games[gkey] = g
        games[g["gameGroupId"]] = g
        save_games(games)
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "roiphong":
        if uid in g["players"] and g["state"] == "lobby":
            g["players"].remove(uid)
            games[gkey] = g
            save_games(games)
            self.sendSuccess("Bạn đã rời phòng.", threadId, type, data)
        else:
            self.sendError("Không thể rời khi ván đã bắt đầu (dùng để tránh gian lận).", threadId, type, data)
        return
    self.replyMessageStyle(
        f"Lệnh không hợp lệ. Gõ .masoi để xem menu.",
        data, threadId, type, color="yl", title="MA SÓI", userId=userId
    )
def masoiMenu(self, message, data, userId, threadId, type):
    text = (
        "🐺 MA SÓI\n━━━━━━━━━━━━━━\n"
        "SẢNH: .masoi taophong | tg | list | batdau | xoaphong\n"
        "ĐÊM (nhắn riêng): .masoi giet | soi | baove | cuu | doc <số>\n"
        ".masoi giettrang | soisoi | ghepdoi | thoisao2 | tuygiet <số>\n"
        ".masoi ketthucdem - chủ phòng chốt đêm\n"
        "NGÀY: .masoi vote <số> | dieutra <số> | ketthucngay\n"
        "KHÁC: .masoi duyet | xemvai | roiphong | ban <số>"
    )
    self.replyMessageStyle(text, data, threadId, type, color="yl", title="WARNING", userId=userId)
dependencies = {
    "name": "masoi",
    "permission": PermissionLevel.USER.value,
    "cooldown": 0,
    "description": "Game Ma Sói: tạo phòng riêng, chia vai qua tin nhắn riêng, chu kỳ ngày/đêm, bỏ phiếu",
    "alias": ["ms"],
    "main": masoiCommand,
}