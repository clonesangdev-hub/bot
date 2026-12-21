from app.core.index import *
import os
import re
import math as _math
import random
import time
import json
import threading
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
des = {
    'version': "1.0.0",
    'credits': "taipham",
    'description': "MA SÓI - game suy luận, tạo phòng riêng, chia vai qua tin nhắn riêng, ngày/đêm, bỏ phiếu",
}
DATA_PATH = "modules/cache/masoi.json"
MIN_PLAYERS = 5
BOARD_H = 900
BOARD_W = 1640
LOBBY_H = BOARD_H
LOBBY_W = BOARD_W
ROLES = {
    "soi":            {"label": "🐺 Ma Sói",           "team": "soi"},
    "soiDauDan":      {"label": "👑 Sói Đầu Đàn",      "team": "soi"},
    "soitrang":       {"label": "🤍 Sói Trắng",        "team": "soi"},
    "soitientri":     {"label": "🔮 Sói Tiên Tri",     "team": "soi"},
    "soicon":         {"label": "🐺 Sói Con",           "team": "soi"},
    "soilua":         {"label": "🔥 Sói Lửa",          "team": "soi"},
    "soinguyen":      {"label": "☠️ Sói Nguyền",        "team": "soi"},
    "soima":          {"label": "👻 Sói Ma",            "team": "soi"},
    "soimomong":      {"label": "🌙 Sói Mơ Mộng",      "team": "soi"},
    "kephanbo":       {"label": "🗡️ Kẻ Phản Bội",      "team": "soi"},
    "dan":            {"label": "👤 Dân Làng",          "team": "dan"},
    "tientri":        {"label": "🔮 Tiên Tri",          "team": "dan"},
    "phuthuy":        {"label": "🧪 Phù Thủy",          "team": "dan"},
    "baove":          {"label": "🛡️ Bảo Vệ",            "team": "dan"},
    "thosan":         {"label": "🏹 Thợ Săn",           "team": "dan"},
    "gialang":        {"label": "👴 Già Làng",          "team": "dan"},
    "cupid":          {"label": "💘 Cupid",             "team": "dan"},
    "hiepsi":         {"label": "⚔️ Hiệp Sĩ",          "team": "dan"},
    "thamtu":         {"label": "🕵️ Thám Tử",           "team": "dan"},
    "truonglang":     {"label": "👑 Trưởng Làng",       "team": "dan"},
    "huongtoi":       {"label": "🧭 Hướng Tới",         "team": "dan"},
    "nguoicamco":     {"label": "🚩 Người Cầm Cờ",      "team": "dan"},
    "nguoibenh":      {"label": "🤒 Người Bệnh",        "team": "dan"},
    "tientritapsu":   {"label": "📖 Tiên Tri Tập Sự",   "team": "dan"},
    "thaybo":         {"label": "🌟 Thầy Bói",          "team": "dan"},
    "bansat":         {"label": "🔨 Bán Sắt",           "team": "dan"},
    "carot":          {"label": "🥕 Cà Rốt",            "team": "dan"},
    "antrom":         {"label": "🦊 Ăn Trộm",           "team": "dan"},
    "goidem":         {"label": "🎁 Gối Đêm",           "team": "dan"},
    "nguoitheodoi":   {"label": "👁️ Người Theo Dõi",    "team": "dan"},
    "kengoc":         {"label": "🤡 Kẻ Ngốc",           "team": "dan"},
    "bacsi":          {"label": "👨‍⚕️ Bác Sĩ",            "team": "dan"},
    "giapsi":         {"label": "🛡️ Giáp Sĩ",           "team": "dan"},
    "luongy":         {"label": "🌿 Lương Y",           "team": "dan"},
    "tientrihaoquang": {"label": "☀️ Tiên Tri Hào Quang","team": "dan"},
    "thaycung":       {"label": "🙏 Thầy Cúng",         "team": "dan"},
    "xathu":          {"label": "🎯 Xạ Thủ",            "team": "dan"},
    "thosanquaithu":  {"label": "👾 Thợ Săn Quái Thú",  "team": "dan"},
    "nguoiduthu":     {"label": "📨 Người Đưa Thư",     "team": "dan"},
    "cubengaytho":    {"label": "🧒 Cậu Bé Ngày Thơ",   "team": "dan"},
    "tientridacnguyet":{"label": "🌙 Tiên Tri Đặc Nguyệt","team": "dan"},
    "nguoigacdem":    {"label": "🕯️ Người Gác Đêm",     "team": "dan"},
    "cugiauytín":     {"label": "🧔 Cụ Già Uy Tín",     "team": "dan"},
    "nguoicoguyen":   {"label": "⚓ Người Cố Nguyện",   "team": "dan"},
    "thaycam":        {"label": "🌊 Thầy Cảm",          "team": "dan"},
    "thayphap":       {"label": "📜 Thầy Pháp",         "team": "dan"},
    "anhemsinhdoi":   {"label": "👬 Anh Em Sinh Đôi",   "team": "dan"},
    "nhantreca":      {"label": "🎋 Nhân Tre Cả",       "team": "dan"},
    "danlang2":       {"label": "🏡 Dân Làng",          "team": "dan"},
    "he":             {"label": "🎭 Hề",                "team": "trunglap"},
    "thoisao":        {"label": "🎵 Người Thổi Sáo",   "team": "trunglap"},
    "chandoi":        {"label": "😞 Chán Đời",          "team": "trunglap"},
    "satnhanhangloa": {"label": "🔪 Sát Nhân Hàng Loạt","team": "trunglap"},
    "keamsat":        {"label": "🎯 Kẻ Ám Sát",        "team": "trunglap"},
}
ROLE_GUIDE = {
    "soi":              "Mỗi đêm nhắn riêng: !can <số> để cắn 1 người. Cả bầy Sói thống nhất mục tiêu qua bàn bạc.",
    "soiDauDan":        "Quyết định mục tiêu cắn cuối cùng khi bầy Sói bất đồng. Dùng: !can <số>. Có 2 phiếu vote ban ngày.",
    "soitrang":         "Sói phản bội. Dùng: !gietsoi <số> (1 lần trong game) để giết 1 Sói khác. Thắng khi là Sói DUY NHẤT còn sống.",
    "soitientri":       "Mỗi đêm: !soisoi <số> để biết phe của 1 người (chỉ mình bạn biết, không bị ảnh hưởng bởi Sói Ma).",
    "soicon":           "Không có hành động chủ động. Khi bạn chết, bầy Sói nổi giận — đêm đó Sói được cắn thêm 1 người.",
    "soilua":           "1 lần trong game: !canlua <số1> <số2> để cắn 2 người trong cùng 1 đêm.",
    "soinguyen":        "Mỗi đêm: !can <số>. Nạn nhân bị cắn có xác suất trở thành Sói (tối đa 2 lần kích hoạt).",
    "soima":            "Không bị Tiên Tri phát hiện chính xác (Tiên Tri sẽ nhận kết quả mơ hồ). Nội tại, luôn hoạt động.",
    "soimomong":        "2 đêm đầu chưa biết đồng đội. Từ đêm 3 tự động gia nhập bầy Sói và nhận thông tin danh tính.",
    "kephanbo":         "Không bị Sói cắn đêm 1. Sau đêm đầu tự động biết danh tính toàn bộ phe Sói. Nội tại.",
    "dan":              "Không có kỹ năng đặc biệt. Suy luận và bỏ phiếu ban ngày để tìm Sói.",
    "tientri":          "Mỗi đêm: !soi <số> để biết phe (Sói/Dân) của 1 người.",
    "phuthuy":          "Mỗi đêm: !cuu để cứu người bị cắn đêm đó (1 lần/game). !doc <số> để đầu độc (1 lần/game).",
    "baove":            "Mỗi đêm: !baove <số> để bảo vệ 1 người. Không bảo vệ cùng người 2 đêm liên tiếp.",
    "thosan":           "Khi chết (bất kỳ nguyên nhân nào): !ban <số> để bắn chết 1 người (1 lần khi chết).",
    "gialang":          "Lần đầu bị Sói cắn sẽ sống sót (nội tại). Lần sau bị cắn sẽ chết bình thường.",
    "cupid":            "CHỈ đêm 1: !ghepdoi <số1> <số2> để ghép đôi. Nếu 1 trong 2 chết, người còn lại cũng chết theo.",
    "hiepsi":           "1 lần trong game: !thachdau <số> để thách đấu. Nếu đối phương là Sói thì Sói chết, không phải thì bạn chết.",
    "thamtu":           "Mỗi NGÀY: !dieutra <số> để điều tra và biết phe của 1 người.",
    "truonglang":       "Có 2 phiếu vote ban ngày (nội tại). Không có hành động đêm.",
    "huongtoi":         "Mỗi đêm: !huong <số> để biết đúng vai trò của 1 người (không bị Sói Ma đánh lừa).",
    "nguoicamco":       "Khi còn sống, nếu hòa phiếu sẽ ưu tiên phe Dân (nội tại). Mất hiệu lực khi chết.",
    "nguoibenh":        "1 lần trong game: !giamach <số> để tự cứu bản thân khỏi bị giết.",
    "tientritapsu":     "Mỗi đêm: !soi <số> nhưng kết quả sai 1 lần đầu, đúng từ đêm sau trở đi.",
    "thaybo":           "Mỗi đêm: !boiboi <số> để biết 2 trong số các vai trò của 1 người (có thể sai 1 vai).",
    "bansat":           "Nội tại: có thể sống sót 1 lần Sói cắn ban đêm (chỉ 1 lần). Không có hành động chủ động.",
    "carot":            "Nội tại: luôn tăng sức tin tưởng khi bị Sói điều tra — Sói Tiên Tri sẽ thấy bạn là Dân dù thế nào.",
    "antrom":           "1 lần trong game: !antrom <số> để xóa dấu vết của người đó khỏi kết quả điều tra đêm đó.",
    "goidem":           "Mỗi đêm: !goidem <số1> <số2> để đề nghị 2 người đổi vai trò cho nhau (cả 2 phải đồng ý).",
    "nguoitheodoi":     "Mỗi đêm: !theodo <số> để xem ai đã đến nhà người đó (biết danh tính).",
    "kengoc":           "Nội tại: Tiên Tri soi bạn luôn ra kết quả 'Dân'. Không có hành động đêm.",
    "bacsi":            "Mỗi đêm: !cuu <số> để bảo vệ 1 người. Không cứu cùng người 2 đêm liên tiếp. Không cứu được người bị độc.",
    "giapsi":           "1 lần trong game: !giap để kích hoạt giáp — chịu được 1 phiếu treo cổ ngày hôm đó.",
    "luongy":           "Mỗi ngày: !chua <số> để chữa lành 1 người — giải trừ mọi hiệu ứng tiêu cực đang có.",
    "tientrihaoquang":  "Mỗi đêm: !soi <số>. Nếu mục tiêu chết thì tiết lộ vai trò thật cho cả làng.",
    "thaycung":         "1 lần đặc biệt: !hoisinh <số> để hồi sinh 1 người đã chết (không thể hồi sinh người bị treo).",
    "xathu":            "Nội tại: khi bị Sói tấn công, bắn chết lại 1 Sói ngẫu nhiên rồi mất kỹ năng này mãi mãi.",
    "thosanquaithu":    "Giết được Sói sẽ không chết. Nhưng sau đó mất kỹ năng: !ban <số> khi chết.",
    "nguoiduthu":       "Mỗi ngày: !thu <nội dung> để gửi 1 tin nhắn ẩn danh tới người được hệ thống chỉ định.",
    "cubengaytho":      "Nội tại: không thể bị treo cổ. Có thể bị cắn, bị độc, bị bắn — nhưng bỏ phiếu không giết được bạn.",
    "tientridacnguyet":  "Mỗi 2 đêm: !soi <số>. Biết chính xác 2 người — nhưng chỉ biết 1 đúng.",
    "nguoigacdem":      "Nội tại: biết ai đã hành động đêm trước (tên nhưng không biết họ làm gì).",
    "cugiauytín":       "Khi nói chuyện, làng tin bạn hơn: lời nói của bạn có sức ảnh hưởng cao hơn. Nội tại.",
    "nguoicoguyen":     "Khi chết, trao lại vai trò của mình cho 1 người còn sống (ngẫu nhiên). Nội tại.",
    "thaycam":          "Nội tại: tự động cảm nhận khi Sói đến nhà mình — nhận cảnh báo nhưng không chặn được.",
    "thayphap":         "Mỗi ngày: !kiemtra <số> để biết người đó có kỹ năng không (không biết kỹ năng là gì).",
    "anhemsinhdoi":     "Nếu 1 chết thì người kia được biết và mạnh hơn (buff tùy vai). Nội tại.",
    "nhantreca":        "Nội tại: có khả năng trông tre chắn — miễn nhiễm 1 lần với kỹ năng của Sói Nguyền.",
    "danlang2":         "Không có kỹ năng đặc biệt. Suy luận và bỏ phiếu ban ngày để tìm Sói.",
    "he":               "Không có kỹ năng. Thắng khi bị dân làng bỏ phiếu treo cổ. Nếu chết vì Sói hay độc thì thua.",
    "thoisao":          "Mỗi đêm: !mehoac <số1> <số2> để mê hoặc 2 người. Thắng khi TẤT CẢ người còn sống đều bị mê hoặc.",
    "chandoi":          "Không có kỹ năng. Chỉ thắng khi bị Sói cắn chết. Bị treo/độc/bắn đều thua.",
    "satnhanhangloa":   "Mỗi đêm: !giet <số> để giết 1 người. Thắng khi là người cuối cùng còn sống.",
    "keamsat":          "Đầu game nhận 2–3 mục tiêu bí mật. Dùng: !amsat <số> để ám sát đúng mục tiêu. Hoàn thành hết thì thắng ngay.",
}
def load_games():
    return load_json(DATA_PATH, {})
def save_games(g):
    save_json(DATA_PATH, g)
def _gen_room_code(games):
    codes = games.get("_codes", {})
    for _ in range(50):
        code = f"{random.randint(1000, 9999)}"
        owner_gkey = codes.get(code)
        owner = games.get(owner_gkey) if owner_gkey else None
        if not owner or owner.get("state") == "ended":
            return code
    return f"{random.randint(10000, 99999)}"
def new_game(hostId, code=None):
    return {
        "state": "lobby",
        "hostId": hostId,
        "code": code,
        "players": [],
        "gameGroupId": None,
        "roles": {},
        "alive": [],
        "phase": None,
        "daySubPhase": None,
        "day": 0,
        "night": {},
        "witchUsed": {"heal": False, "poison": False},
        "votes": {},
        "vote_count": {},
        "player_states": {},
        "lovers": [],
        "charmed": [],
        "gialangShield": True,
        "bansatShield": True,
        "soitrangLastUse": 0,
        "hunterPending": None,
        "lastProtect": None,
        "amsatTargets": [],
        "amsatDone": [],
        "wolfExtraKill": 0,
        "soiluaUsed": False,
        "soinguyenUsed": False,
        "hiepsiUsed": False,
        "thaycungUsed": False,
        "giapsiUsed": False,
        "giapsiActive": False,
        "giamachUsed": False,
        "antromUsed": False,
        "heWon": False,
        "chandoiWon": False,
        "nightVisitors": {},
        "revealed": {},
        "deathCause": {},
    }
def player_number(game, uid):
    return game["players"].index(uid) + 1 if uid in game["players"] else None
def _find_playing_gkey_for_uid(games, uid):
    seen_game_ids = set()
    for k, g in games.items():
        if k == "_codes" or not isinstance(g, dict):
            continue
        game_identity = id(g)
        if game_identity in seen_game_ids:
            continue
        seen_game_ids.add(game_identity)
        if g.get("state") == "playing" and uid in g.get("players", []):
            return g.get("gameGroupId") or k
    return None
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
def assign_roles(n, role_pool=None):
    if role_pool:
        roles = list(role_pool)
        random.shuffle(roles)
        return roles[:n]
    roles = []
    n_soi = max(1, n // 4)
    special_wolves = ["soiDauDan", "soitrang", "soitientri", "soicon", "soilua", "soinguyen", "soima", "soimomong", "kephanbo"]
    random.shuffle(special_wolves)
    roles.append("soi")
    for _ in range(n_soi - 1):
        if special_wolves:
            roles.append(special_wolves.pop(0))
        else:
            roles.append("soi")
    special_villagers = [
        "tientri", "baove", "phuthuy", "thosan", "gialang",
        "cupid", "hiepsi", "thamtu", "truonglang", "thaybo",
        "huongtoi", "bacsi", "giapsi", "thaycung", "xathu",
        "cubengaytho", "nguoitheodoi", "luongy", "nguoiduthu",
        "thayphap", "bansat", "nguoicamco", "nguoibenh", "cugiauytín"
    ]
    random.shuffle(special_villagers)
    if n >= 7 and random.random() < 0.6:
        neutrals = ["he", "thoisao", "chandoi", "satnhanhangloa", "keamsat"]
        roles.append(random.choice(neutrals))
    max_specials = max(1, n - len(roles) - max(1, n // 5))
    for _ in range(min(max_specials, len(special_villagers))):
        if len(roles) < n:
            roles.append(special_villagers.pop(0))
    while len(roles) < n:
        roles.append("dan")
    roles = roles[:n]
    random.shuffle(roles)
    return roles
def _kill(self, game, target_uid, cause, log_lines):
    if target_uid not in game["alive"]:
        return
    if cause == "wolf" and game["roles"].get(target_uid) == "gialang" and game.get("gialangShield", True):
        game["gialangShield"] = False
        try: nm = self.userName(target_uid)
        except Exception: nm = target_uid
        log_lines.append(f"🧓 {nm} bị cắn nhưng là Già Làng, sống sót lần này!")
        return
    if cause == "wolf" and game["roles"].get(target_uid) == "bansat" and game.get("bansatShield", True):
        game["bansatShield"] = False
        try: nm = self.userName(target_uid)
        except Exception: nm = target_uid
        log_lines.append(f"🔨 {nm} bị cắn nhưng là Bán Sắt kiên cường, sống sót lần này!")
        return
    if cause == "lynch" and game["roles"].get(target_uid) == "he":
        game["heWon"] = True
    if cause == "wolf" and game["roles"].get(target_uid) == "chandoi":
        game["chandoiWon"] = True
    game["alive"].remove(target_uid)
    game.setdefault("deathCause", {})[target_uid] = cause
    game.setdefault("deathRound", {})[target_uid] = game.get("day")
    game.setdefault("revealed", {})[target_uid] = game["roles"].get(target_uid)
    try: nm = self.userName(target_uid)
    except Exception: nm = target_uid
    tag = {"wolf": "bị Sói cắn chết", "lynch": "bị treo cổ", "poison": "trúng độc mà chết",
           "heartbreak": "đau lòng mà chết theo người yêu", "reflect": "bị phản đòn giết chết",
           "solo": "bị ám sát"}.get(cause, "đã chết")
    log_lines.append(f"💀 {nm} (số {player_number(game, target_uid)}) {tag}.")
    if game["roles"].get(target_uid) == "soicon":
        game["wolfExtraKill"] = 1
        log_lines.append("🐺 Sói Con đã chết! Bầy Sói nổi giận, đêm sau sẽ được cắn thêm 1 người!")
    if game["roles"].get(target_uid) in ("thosan", "thosanquaithu"):
        game["hunterPending"] = target_uid
        log_lines.append(f"🏹 {nm} là Thợ Săn! Hãy nhắn riêng !ban <số> để bắn trả trước khi tiếp tục.")
    if cause == "wolf" and game["roles"].get(target_uid) == "xathu":
        soi_alive = [u for u in game["alive"] if ROLES.get(game["roles"].get(u), {}).get("team") == "soi"]
        if soi_alive:
            victim = random.choice(soi_alive)
            log_lines.append(f"🎯 Xạ Thủ {nm} trước khi chết đã kịp bóp cò bắn hạ 1 con Sói!")
            _kill(self, game, victim, "reflect", log_lines)
    if cause == "wolf" and game["roles"].get(target_uid) == "hiepsi":
        soi_alive = [u for u in game["alive"] if ROLES.get(game["roles"].get(u), {}).get("team") == "soi"]
        if soi_alive:
            victim = random.choice(soi_alive)
            log_lines.append(f"⚔️ Hiệp Sĩ {nm} đã phản đòn cảm tử kéo theo 1 con Sói chết cùng!")
            _kill(self, game, victim, "reflect", log_lines)
    if target_uid in game.get("lovers", []):
        other = [u for u in game["lovers"] if u != target_uid]
        if other and other[0] in game["alive"]:
            _kill(self, game, other[0], "heartbreak", log_lines)
    if game["roles"].get(target_uid) == "anhemsinhdoi":
        other_twins = [u for u in game["alive"] if game["roles"].get(u) == "anhemsinhdoi" and u != target_uid]
        for tw in other_twins:
            send_pm(self, tw, "👬 Người anh em sinh đôi của bạn đã ngã xuống! Bạn nhận được ý chí kiên cường.")
    if game["roles"].get(target_uid) == "nguoicoguyen":
        alive_dan = [u for u in game["alive"] if ROLES.get(game["roles"].get(u), {}).get("team") == "dan"]
        if alive_dan:
            heir = random.choice(alive_dan)
            log_lines.append("⚓ Người Cố Nguyện đã để lại di nguyện bảo hộ cho một người dân làng!")
            send_pm(self, heir, "⚓ Bạn đã nhận được phước lành từ Người Cố Nguyện trước khi chết.")
def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2
def _bold_message(text):
    msg = Message(text=text)
    try:
        msg.style = json.dumps({
            "styles": [{"start": 0, "len": _utf16_len(text), "st": "b"}],
            "ver": 0,
        })
    except Exception:
        pass
    return msg
def _win_message(winner):
    msgs = {
        "soi":           "🐺 PHE SÓI CHIẾN THẮNG! Bầy Sói đã thống trị ngôi làng!",
        "dan":           "☀️ PHE DÂN LÀNG CHIẾN THẮNG! Ngôi làng đã được bình yên trở lại!",
        "soitrang":      "🤍 SÓI TRẮNG CHIẾN THẮNG! Kẻ phản bội cuối cùng là người duy nhất còn lại!",
        "thoisao":       "🎵 NGƯỜI THỔI SÁO CHIẾN THẮNG! Toàn bộ làng đã bị mê hoặc!",
        "satnhanhangloa":"🔪 SÁT NHÂN HÀNG LOẠT CHIẾN THẮNG! Chỉ còn lại một kẻ đứng giữa đống xác!",
        "keamsat":       "🎯 KẺ ÁM SÁT CHIẾN THẮNG! Toàn bộ mục tiêu đã bị tiêu diệt!",
        "he":            "🎭 HỀ CHIẾN THẮNG! Hắn đã thành công bị treo cổ như mong muốn!",
        "chandoi":       "😞 CHÁN ĐỜI CHIẾN THẮNG! Cuối cùng cũng được Sói kết liễu!",
        "lovers":        "💘 CẶP TÌNH NHÂN CHIẾN THẮNG! Họ đã sống sót cùng nhau đến phút cuối!",
    }
    return f"🏆 {msgs.get(winner, 'CHIẾN THẮNG!')}"
def check_win(game):
    if game.get("heWon"):
        return "he"
    if game.get("chandoiWon"):
        return "chandoi"
    if game.get("state") == "ended":
        return "keamsat"
    alive_roles = {u: game["roles"][u] for u in game["alive"]}
    teams = [ROLES.get(r, {}).get("team", "dan") for r in alive_roles.values()]
    lovers = game.get("lovers", [])
    if len(lovers) == 2 and len(game["alive"]) == 2 and set(game["alive"]) == set(lovers):
        return "lovers"
    if len(alive_roles) == 1:
        only_uid = next(iter(alive_roles))
        if game["roles"][only_uid] == "satnhanhangloa":
            return "satnhanhangloa"
    soi_alive = [u for u, r in alive_roles.items() if ROLES.get(r, {}).get("team") == "soi"]
    if len(soi_alive) == 1 and game["roles"][soi_alive[0]] == "soitrang":
        return "soitrang"
    charmed = set(game.get("charmed", []))
    thoisao_alive = [u for u, r in alive_roles.items() if r == "thoisao"]
    if thoisao_alive and game["alive"] and all(u in charmed for u in game["alive"]):
        return "thoisao"
    n_soi = sum(1 for t in teams if t == "soi")
    n_dan = sum(1 for t in teams if t == "dan")
    n_neutral = sum(1 for t in teams if t == "trunglap")
    if n_soi == 0:
        return "dan"
    if n_soi >= (n_dan + n_neutral):
        return "soi"
    return None
def send_pm(self, uid, text):
    try:
        self.send(Message(text=text), uid, ThreadType.USER)
    except Exception as e:
        print(f"[MASOI ERROR] send_pm error: {e}")
def send_pm_image(self, uid, img_path, caption="", delete_after_send=True):
    return _send_temp_image(self, img_path, uid, ThreadType.USER, text=caption, delete_after_send=delete_after_send)
def _send_temp_image(self, img_path, threadId, type, text="", delete_after_send=True):
    if not img_path or not os.path.exists(img_path):
        print(f"[MASOI ERROR] File ảnh không tồn tại: {img_path}")
        return None
    try:
        with Image.open(img_path) as _im:
            img_w, img_h = _im.size
    except Exception as e:
        print(f"[MASOI ERROR] Không thể đọc kích thước ảnh {img_path}: {e}")
        img_w, img_h = BOARD_W, BOARD_H
    msg_obj = Message(text=text) if text else Message(text="")
    sent = None
    try:
        sent = self.sendLocalImage(
            imagePath=img_path,
            message=msg_obj,
            threadId=threadId,
            type=type,
            width=img_w,
            height=img_h
        )
    except Exception as e1:
        print(f"[MASOI ERROR] sendLocalImage với keyword args thất bại: {e1}")
        try:
            sent = self.sendLocalImage(
                img_path,
                threadId,
                type,
                message=msg_obj,
                width=img_w,
                height=img_h
            )
        except Exception as e2:
            print(f"[MASOI ERROR] sendLocalImage với positional args thất bại: {e2}")
            try:
                if hasattr(self, "_uploadImage") and hasattr(self, "sendRemoteImage"):
                    res = self._uploadImage(img_path, threadId, type)
                    img_url = None
                    if isinstance(res, dict):
                        img_url = res.get("normalUrl") or res.get("hdUrl")
                    elif isinstance(res, str) and res.startswith("http"):
                        img_url = res
                    if img_url:
                        sent = self.sendRemoteImage(img_url, threadId, type, width=img_w, height=img_h, message=msg_obj)
            except Exception as e3:
                print(f"[MASOI ERROR] Fallback sendRemoteImage thất bại: {e3}")
    if sent:
        if delete_after_send:
            try:
                if os.path.exists(img_path):
                    os.remove(img_path)
            except OSError:
                pass
    else:
        print(f"[MASOI WARNING] Gửi ảnh thất bại, giữ lại file để kiểm tra: {img_path}")
    return sent
def _try_delete_message(self, threadId, type, msg_id):
    if not msg_id:
        pass
        return False
    candidates = ("deleteMessage", "recallMessage", "undoMessage", "removeMessage")
    found_any = False
    for name in candidates:
        fn = getattr(self, name, None)
        if not callable(fn):
            continue
        found_any = True
        try:
            fn(msg_id, threadId, type)
            return True
        except Exception as e1:
            try:
                fn(threadId=threadId, type=type, msgId=msg_id)
                return True
            except Exception as e2:
                pass
                continue
    if not found_any:
        pass
    return False
def _schedule_delete_message(self, threadId, type, msg_id, delay_seconds):
    if not msg_id:
        return
    def _job():
        _try_delete_message(self, threadId, type, msg_id)
    t = threading.Timer(delay_seconds, _job)
    t.daemon = True
    t.start()
_LOBBY_TIMER_FLAGS: dict = {}
LOBBY_TIMER_SECONDS = 60
def _start_lobby_timer(self, msg_id, cli_id, threadId, type):
    key = f"lobby:{threadId}"
    token = object()
    _LOBBY_TIMER_FLAGS[key] = token
    def _loop():
        for i in range(LOBBY_TIMER_SECONDS, 0, -1):
            if _LOBBY_TIMER_FLAGS.get(key) is not token:
                break
            try:
                self.sendMultiReaction(
                    MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType="webchat"),
                    "🕐", threadId, type, 102229, numreact=i
                )
                time.sleep(1)
                if _LOBBY_TIMER_FLAGS.get(key) is not token:
                    break
                self.sendMultiReaction(
                    MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType="webchat"),
                    "", threadId, type, -1, numreact=i
                )
            except Exception as e:
                pass
                break
        if _LOBBY_TIMER_FLAGS.get(key) is token:
            _LOBBY_TIMER_FLAGS.pop(key, None)
    threading.Thread(target=_loop, daemon=True).start()
def _stop_lobby_timer(threadId):
    key = f"lobby:{threadId}"
    _LOBBY_TIMER_FLAGS.pop(key, None)
def _send_lobby(self, threadId, type, g, caption=""):
    old_msg_id = g.get("lobbyMsgId")
    _stop_lobby_timer(threadId)
    try:
        img_path = render_lobby_image(self, g)
        if not img_path or not os.path.exists(img_path):
            print(f"[MASOI ERROR] render_lobby_image thất bại: {img_path}")
            return None
        try:
            with Image.open(img_path) as _im:
                img_w, img_h = _im.size
        except Exception:
            img_w, img_h = BOARD_W, BOARD_H
        img_url = None
        sent = None
        try:
            if hasattr(self, "_uploadImage") and hasattr(self, "sendRemoteImage"):
                res = self._uploadImage(img_path, threadId, type)
                if isinstance(res, dict):
                    img_url = res.get("normalUrl") or res.get("hdUrl")
                elif isinstance(res, str) and res.startswith("http"):
                    img_url = res
        except Exception as e:
            img_url = None
        if img_url:
            try:
                sent = self.sendRemoteImage(img_url, threadId, type, width=img_w, height=img_h)
            except Exception as e:
                sent = None
        if not sent:
            try:
                sent = self.sendLocalImage(
                    imagePath=img_path,
                    threadId=threadId,
                    type=type,
                    width=img_w,
                    height=img_h,
                )
            except Exception as e1:
                try:
                    sent = self.sendLocalImage(
                        img_path,
                        threadId,
                        type,
                        width=img_w,
                        height=img_h,
                    )
                except Exception as e2:
                    print(f"[MASOI ERROR] _send_lobby sendLocalImage thất bại: {e2}")
        if sent:
            try:
                if os.path.exists(img_path):
                    os.remove(img_path)
            except OSError:
                pass
            if old_msg_id:
                _try_delete_message(self, threadId, type, old_msg_id)
        else:
            print(f"[MASOI WARNING] Gửi ảnh sảnh thất bại, giữ lại file để kiểm tra: {img_path}")
        try:
            mid = getattr(sent, "msgId", None) or getattr(sent, "clientId", None)
            cli = getattr(sent, "clientId", None) or getattr(sent, "cliMsgId", None)
            if mid:
                mid_str = str(mid)
                g["lobbyMsgId"] = mid_str
                ids_list = g.setdefault("lobbyMsgIds", [])
                if mid_str not in ids_list:
                    ids_list.append(mid_str)
                del ids_list[:-20]
                games = load_games()
                gkey = str(threadId)
                if gkey in games:
                    games[gkey]["lobbyMsgId"] = mid_str
                    persisted_ids = games[gkey].setdefault("lobbyMsgIds", [])
                    if mid_str not in persisted_ids:
                        persisted_ids.append(mid_str)
                    del persisted_ids[:-20]
                    save_games(games)
                if cli:
                    _start_lobby_timer(self, str(mid), str(cli), threadId, type)
        except Exception:
            pass
        return sent
    except Exception as e:
        print(f"[MASOI ERROR] _send_lobby gặp ngoại lệ: {e}")
        return None
def _resolve_night(self, g):
    n = g["night"]
    lines = [f"☀️ NGÀY {g['day']} - BÌNH MINH", "━━━━━━━━━━━━━━"]
    before = len(lines)
    killed = n.get("kill")
    if killed and killed != n.get("protect") and not n.get("heal"):
        _kill(self, g, killed, "wolf", lines)
    if n.get("poison"):
        _kill(self, g, n["poison"], "poison", lines)
    if n.get("soitrangKill"):
        stk = n["soitrangKill"]
        if stk != n.get("protect"):
            _kill(self, g, stk, "wolf", lines)
    if n.get("soloKill"):
        slk = n["soloKill"]
        if slk != n.get("protect"):
            _kill(self, g, slk, "solo", lines)
    if n.get("amsatKill"):
        ak = n["amsatKill"]
        if ak != n.get("protect"):
            _kill(self, g, ak, "solo", lines)
            g.setdefault("amsatDone", [])
            g["amsatDone"].append(ak)
            remaining = [t for t in g.get("amsatTargets", []) if t not in g["amsatDone"] and t in g["alive"]]
            amsat_uid = next((u for u, r in g["roles"].items() if r == "keamsat" and u in g["alive"]), None)
            if amsat_uid:
                if not remaining:
                    lines.append("🎯 Kẻ Ám Sát đã hoàn thành toàn bộ nhiệm vụ!")
                    g["state"] = "ended"
                else:
                    send_pm(self, amsat_uid, f"🎯 Còn {len(remaining)} mục tiêu chưa xong.")
    if len(lines) == before:
        lines.append("🎉 Không ai chết đêm qua!")
    g["night"] = {}
    g["votes"] = {}
    g["phase"] = "day"
    g["daySubPhase"] = "discuss"
    winner = check_win(g)
    if winner:
        lines.append("━━━━━━━━━━━━━━")
        lines.append(_win_message(winner))
        g["state"] = "ended"
    else:
        lines.append("━━━━━━━━━━━━━━")
        lines.append(alive_list_text(self, g))
    return lines, winner
def _resolve_day(self, g):
    tally = {}
    for voter, target in g["votes"].items():
        tally[target] = tally.get(target, 0) + 1
    lines = ["🗳️ KẾT QUẢ BỎ PHIẾU", "━━━━━━━━━━━━━━"]
    if tally:
        sorted_t = sorted(tally.items(), key=lambda x: -x[1])
        top_uid, top_count = sorted_t[0]
        second_count = sorted_t[1][1] if len(sorted_t) > 1 else 0
        if top_count - second_count <= 1:
            lines.append("⚖️ Chênh lệch phiếu không đủ (≤1), không ai bị treo cổ!")
        else:
            _kill(self, g, top_uid, "lynch", lines)
    else:
        lines.append("Không ai bỏ phiếu, không ai bị treo cổ.")
    g["votes"] = {}
    winner = check_win(g)
    if winner:
        lines.append("━━━━━━━━━━━━━━")
        lines.append(_win_message(winner))
        g["state"] = "ended"
    else:
        g["day"] += 1
        g["phase"] = "night"
        g["daySubPhase"] = None
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"🌙 ĐÊM {g['day']} bắt đầu, những ai có hành động hãy nhắn riêng cho bot.")
    return lines, winner
_active_timers = {}
_timer_lock = threading.Lock()
NIGHT_DURATION = 120
DAY_DISCUSS_DURATION = 90
DAY_VOTE_DURATION = 60
def _phase_board_and_caption(self, g):
    if g["phase"] == "night":
        path = render_night_board(self, g, g["day"], NIGHT_DURATION)
        caption = f"🌙 Đêm {g['day']} bắt đầu — {NIGHT_DURATION} giây. Ai có kỹ năng thì nhắn riêng cho bot."
    elif g.get("daySubPhase") == "vote":
        path = render_day_board(self, g, g["day"], DAY_VOTE_DURATION)
        caption = (f"🗳️ Hết giờ thảo luận! Ngày {g['day']} — {DAY_VOTE_DURATION} giây "
                   f"để BỎ PHIẾU: !vote <số>.")
    else:
        path = render_day_board(self, g, g["day"], DAY_DISCUSS_DURATION)
        caption = (f"☀️ Ngày {g['day']} bắt đầu — {DAY_DISCUSS_DURATION} giây để bàn luận "
                   f"(chưa bỏ phiếu được). Sau đó sẽ có {DAY_VOTE_DURATION} giây để !vote <số>.")
    return path, caption
def _resolve_and_advance(self, gkey_play):
    with _timer_lock:
        _active_timers.pop(gkey_play, None)
        games_local = load_games()
        g2 = games_local.get(gkey_play)
        if not g2 or g2["state"] != "playing":
            return
        cur_phase = g2["phase"]
        cur_sub = g2.get("daySubPhase")
        winner = None
        if cur_phase == "night":
            lines, winner = _resolve_night(self, g2)
        elif cur_phase == "day" and cur_sub == "discuss":
            g2["daySubPhase"] = "vote"
            g2["vote_count"] = {}
            lines = [f"⏳ Hết {DAY_DISCUSS_DURATION}s thảo luận!",
                     f"🗳️ Bắt đầu {DAY_VOTE_DURATION}s BỎ PHIẾU: !vote <số>."]
        else:
            if g2.get("votes"):
                try:
                    vt_path = render_vote_tally_image(self, g2)
                    _send_temp_image(self, vt_path, gkey_play, ThreadType.GROUP)
                except Exception as e:
                    print(f"[MASOI ERROR] render_vote_tally_image error: {e}")
            lines, winner = _resolve_day(self, g2)
        games_local[gkey_play] = g2
        games_local[g2["gameGroupId"]] = g2
        save_games(games_local)
        try:
            self.send(Message(text="\n".join(lines)), gkey_play, ThreadType.GROUP)
        except Exception as e:
            pass
        if winner:
            try:
                fin_path = render_final_result(self, g2, winner)
                _send_temp_image(self, fin_path, gkey_play, ThreadType.GROUP)
            except Exception as e:
                print(f"[MASOI ERROR] render_final_result error: {e}")
            return
        try:
            path, caption = _phase_board_and_caption(self, g2)
            old_board_msg_id = g2.get("boardMsgId")
            sent = _send_temp_image(self, path, gkey_play, ThreadType.GROUP)
            if old_board_msg_id:
                _try_delete_message(self, gkey_play, ThreadType.GROUP, old_board_msg_id)
            new_board_msg_id = str(getattr(sent, "msgId", None) or getattr(sent, "clientId", None) or "")
            if new_board_msg_id:
                g2["boardMsgId"] = new_board_msg_id
                games_local[gkey_play] = g2
                games_local[g2["gameGroupId"]] = g2
                save_games(games_local)
        except Exception as e:
            pass
        if cur_phase == "day" and cur_sub == "vote":
            g2["vote_count"] = {}
            games_local[gkey_play] = g2
            games_local[g2["gameGroupId"]] = g2
            save_games(games_local)
    _start_phase_timer(self, gkey_play)
def _start_phase_timer(self, gkey_play):
    with _timer_lock:
        old = _active_timers.pop(gkey_play, None)
        if old:
            old.cancel()
        games_local = load_games()
        g = games_local.get(gkey_play)
        if not g or g["state"] != "playing":
            return
        phase = g["phase"]
        if phase == "night":
            duration = NIGHT_DURATION
        elif g.get("daySubPhase") == "vote":
            duration = DAY_VOTE_DURATION
        else:
            duration = DAY_DISCUSS_DURATION
        g["phase_end_ts"] = time.time() + duration
        games_local[gkey_play] = g
        if g.get("hostId"):
            games_local[g["hostId"]] = g
        save_games(games_local)
        t = threading.Timer(duration, lambda: _resolve_and_advance(self, gkey_play))
        t.daemon = True
        _active_timers[gkey_play] = t
        t.start()
DIRECT_TRIGGERS = {
    "tp":        "taophong",
    "taophong":  "taophong",
    "crt":       "taophong",
    "tg":        "tg",
    "thamgia":   "tg",
    "ms":        "menu",
    "masoi":     "menu",
    "list":      "list",
    "xoaphong":  "xoaphong",
    "batdau":    "batdau",
    "duyet":     "duyet",
    "roiphong":  "roiphong",
    "roi":       "roiphong",
    "tinhtao":   "tinhtao",
    "showrole":  "showrole",
    "xemvai":    "xemvai",
    "cuu":       "cuu",
    "soi":       "soi",
    "giet":      "giet",
    "baove":     "baove",
    "ghepdoi":   "ghepdoi",
    "can":       "can",
    "doc":       "doc",
    "gietsoi":   "gietsoi",
    "giettrang": "giettrang",
    "soisoi":    "soisoi",
    "mehoac":    "mehoac",
    "thoisao2":  "thoisao2",
    "tuygiet":   "tuygiet",
    "amsat":     "amsat",
    "vote":      "vote",
    "ban":       "ban",
    "dieutra":   "dieutra",
    "xemvote":   "xemvote",
    "xemvotall": "xemvotall",
    "check":     "check",
    "tphong":    "check",
    "trogiup":   "trogiup",
    "huy":       "huy",
    "test":      "test",
}
def _resolve_command_text(message, data):
    try:
        content = getattr(data, "content", None)
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, dict):
            for k in ("text", "title"):
                v = content.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
    except Exception:
        pass
    return (getattr(message, "text", "") or "").strip()
def masoiCommand(self, message, data, userId, threadId, type):
    raw = _resolve_command_text(message, data)
    parts = raw.split()
    uid = str(userId)
    trigger_word = re.sub(r"^[^a-zA-Z0-9]+", "", parts[0]).lower() if parts else ""
    if trigger_word in DIRECT_TRIGGERS:
        sub = DIRECT_TRIGGERS[trigger_word]
        args = [sub] + parts[1:]
    else:
        sub = ""
        args = []
    if sub == "menu" and trigger_word in ("masoi", "ms") and len(parts) >= 3 and parts[1].lower() == "ban":
        sub = "ban"
        args = ["ban"] + parts[2:]
    if sub == "test" or (len(parts) >= 2 and parts[1].lower() == "test"):
        masoiTestCommand(self, message, data, userId, threadId, type)
        return
    games = load_games()
    if type == ThreadType.USER:
        gkey = _find_playing_gkey_for_uid(games, uid)
        if gkey is None:
            gkey = str(threadId)
    else:
        gkey = str(threadId)
    has_quote = bool(getattr(data, "quote", None))
    if has_quote and sub not in DIRECT_TRIGGERS and gkey in games:
        g_quote = games[gkey]
        if g_quote["state"] == "lobby" and uid not in g_quote["players"]:
            if len(g_quote["players"]) >= 16:
                self.sendError("Phòng đã đủ 16 người chơi, không thể tham gia thêm.", threadId, type, data)
                return
            g_quote["players"].append(uid)
            games[gkey] = g_quote
            save_games(games)
            _send_lobby(self, threadId, type, g_quote,
                        caption=f"✅ Đã tham gia (qua trả lời tin nhắn sảnh)! Hiện có {len(g_quote['players'])} người chơi.")
            return
    if not sub or sub == "menu":
        masoiMenu(self, message, data, userId, threadId, type)
        return
    if sub == "taophong":
        if type != ThreadType.GROUP:
            self.sendError("Chỉ tạo phòng Ma Sói trong nhóm.", threadId, type, data)
            return
        if gkey in games and games[gkey]["state"] != "ended":
            self.sendWarning("Nhóm này đang có 1 ván Ma Sói chưa kết thúc rồi!", threadId, type, data)
            return
        code = _gen_room_code(games)
        g = new_game(uid, code=code)
        g["players"].append(uid)
        games[gkey] = g
        games.setdefault("_codes", {})[code] = gkey
        save_games(games)
        _send_lobby(self, threadId, type, g,
                    caption=(f"🔑 Mã phòng: {code}\n"
                             f"👉 gõ tg để tham gia (hoặc tg {code} từ nhóm khác) "
                             f"· batdau để bắt đầu (tối thiểu {MIN_PLAYERS} người)"))
        return
    if sub in ("tg", "thamgia") and len(args) >= 2 and args[1].isdigit():
        code = args[1]
        target_gkey = games.get("_codes", {}).get(code)
        if not target_gkey or target_gkey not in games:
            self.sendError("Mã phòng không tồn tại hoặc phòng đã đóng.", threadId, type, data)
            return
        tg_game = games[target_gkey]
        if tg_game["state"] != "lobby":
            self.sendError("Phòng đã bắt đầu chơi hoặc đã kết thúc, không thể tham gia.", threadId, type, data)
            return
        if uid in tg_game["players"]:
            self.sendWarning("Bạn đã tham gia phòng này rồi.", threadId, type, data)
            return
        if len(tg_game["players"]) >= 16:
            self.sendError("Phòng đã đủ 16 người chơi, không thể tham gia thêm.", threadId, type, data)
            return
        tg_game["players"].append(uid)
        games[target_gkey] = tg_game
        save_games(games)
        _send_lobby(self, target_gkey, ThreadType.GROUP, tg_game,
                    caption=f"✅ Đã tham gia phòng {code}! Hiện có {len(tg_game['players'])} người chơi.")
        return
    if gkey not in games:
        if type == ThreadType.USER:
            self.sendError(
                "Bạn hiện không ở trong ván Ma Sói nào đang chơi (kỹ năng "
                "đêm chỉ dùng được khi ván đã bắt đầu). Nếu vừa vào phòng "
                "chờ, hãy đợi chủ phòng gõ batdau.",
                threadId, type, data)
        else:
            self.sendError("Nhóm này chưa có phòng Ma Sói nào. Dùng !taophong (hoặc tp) để tạo, "
                            "hoặc tg <mã phòng> nếu bạn có mã.", threadId, type, data)
        return
    g = games[gkey]
    if sub == "tg" or sub == "thamgia":
        if g["state"] != "lobby":
            self.sendError("Phòng đã bắt đầu chơi hoặc đã kết thúc, không thể tham gia.", threadId, type, data)
            return
        if uid in g["players"]:
            self.sendWarning("Bạn đã tham gia phòng rồi.", threadId, type, data)
            return
        if len(g["players"]) >= 16:
            self.sendError("Phòng đã đủ 16 người chơi, không thể tham gia thêm.", threadId, type, data)
            return
        g["players"].append(uid)
        games[gkey] = g
        save_games(games)
        _send_lobby(self, threadId, type, g,
                    caption=f"✅ Đã tham gia! Hiện có {len(g['players'])} người chơi.")
        return
    if sub == "list":
        _send_lobby(self, threadId, type, g)
        lines = [f"👥 Danh sách người chơi ({len(g['players'])}):"]
        for i, pid in enumerate(g["players"], 1):
            try: nm = self.userName(pid)
            except Exception: nm = pid
            lines.append(f"{i}. {nm}")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "check":
        if trigger_word == "tphong" and g["state"] == "playing":
            try:
                path, caption = _phase_board_and_caption(self, g)
                _send_temp_image(self, path, threadId, type)
                return
            except Exception as e:
                pass
        if trigger_word == "tphong" and g["state"] == "lobby":
            _send_lobby(self, threadId, type, g)
            return
        if g["state"] == "lobby":
            lines = [f"🔎 PHÒNG {g.get('code') or ''} — đang CHỜ",
                     "━━━━━━━━━━━━━━",
                     f"👥 {len(g['players'])}/16 người chơi (tối thiểu {MIN_PLAYERS})"]
            for i, pid in enumerate(g["players"], 1):
                nm = _safe_name(self, pid)
                tag = " (chủ phòng)" if pid == g["hostId"] else ""
                lines.append(f"{i}. {nm}{tag}")
        elif g["state"] == "playing":
            end_ts = g.get("phase_end_ts")
            remain = max(0, int(end_ts - time.time())) if end_ts else None
            if g["phase"] == "night":
                phase_str = f"🌙 ĐÊM {g['day']}"
            elif g.get("daySubPhase") == "vote":
                phase_str = f"☀️ NGÀY {g['day']} — đang BỎ PHIẾU"
            else:
                phase_str = f"☀️ NGÀY {g['day']} — đang THẢO LUẬN"
            lines = [f"🔎 PHÒNG {g.get('code') or ''} — ĐANG CHƠI",
                     "━━━━━━━━━━━━━━",
                     phase_str + (f" (còn ~{remain}s)" if remain is not None else "")]
            n_alive = len(g["alive"])
            n_dead = len(g["players"]) - n_alive
            lines.append(f"🟢 {n_alive} sống · 💀 {n_dead} chết")
            lines.append("━━━━━━━━━━━━━━")
            lines.append(alive_list_text(self, g))
        else:
            lines = ["🔎 Ván này đã kết thúc."]
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "xoaphong":
        if uid != g["hostId"]:
            self.sendError("Chỉ chủ phòng mới được xóa phòng.", threadId, type, data)
            return
        code = g.get("code")
        if code and games.get("_codes", {}).get(code) == gkey:
            del games["_codes"][code]
        del games[gkey]
        save_games(games)
        self.sendSuccess("🗑️ Đã xóa phòng.", threadId, type, data)
        return
    if sub == "huy":
        if uid != g["hostId"]:
            self.sendError("Chỉ chủ phòng mới được huỷ phòng.", threadId, type, data)
            return
        if g["state"] == "ended":
            self.sendWarning("Ván này đã kết thúc rồi, không cần huỷ.", threadId, type, data)
            return
        was_playing = (g["state"] == "playing")
        game_gid = g.get("gameGroupId")
        with _timer_lock:
            for key in (gkey, game_gid):
                if key:
                    t = _active_timers.pop(key, None)
                    if t:
                        t.cancel()
        code = g.get("code")
        if code and games.get("_codes", {}).get(code) == gkey:
            del games["_codes"][code]
        for key in (gkey, game_gid):
            if key and key in games:
                del games[key]
        save_games(games)
        msg = "🛑 Chủ phòng đã huỷ ván đang chơi. Toàn bộ dữ liệu ván đã bị xoá." if was_playing\
            else "🛑 Đã huỷ phòng chờ."
        self.sendSuccess(msg, threadId, type, data)
        if was_playing and game_gid and str(game_gid) != str(threadId):
            try:
                self.send(Message(text="🛑 Ván Ma Sói đã bị chủ phòng huỷ."), game_gid, ThreadType.GROUP)
            except Exception as e:
                pass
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
        amsat_uid = next((pid for pid in g["players"] if g["roles"][pid] == "keamsat"), None)
        if amsat_uid:
            candidates = [pid for pid in g["players"] if pid != amsat_uid]
            n_targets = min(3, max(2, len(candidates) // 4))
            g["amsatTargets"] = random.sample(candidates, n_targets)
        games[gkey] = g
        games[new_gid] = g
        save_games(games)
        menu_img_path = MENU_IMAGE_PATH if os.path.exists(MENU_IMAGE_PATH) else None
        try:
            lobby_img_path = render_lobby_image(self, g)
        except Exception as e:
            lobby_img_path = None
        soi_uids = [pid for pid in g["players"] if ROLES.get(g["roles"][pid], {}).get("team") == "soi"
                    and g["roles"][pid] not in ("soitrang",)]
        for pid in g["players"]:
            role = g["roles"][pid]
            info = ROLES.get(role, {"label": role, "team": "dan"})
            team_str = {"soi": "🐺 Phe Sói", "dan": "👤 Phe Dân Làng", "trunglap": "⚖️ Trung Lập"}.get(info["team"], "?")
            extra = ""
            if info["team"] == "soi" and role not in ("soimomong", "soitrang"):
                teammates = [p for p in soi_uids if p != pid]
                if teammates:
                    names = ", ".join([f"số {player_number(g, p)}" for p in teammates])
                    extra = f"\n🐾 Đồng đội Sói: {names}"
            if role == "keamsat":
                targets = g.get("amsatTargets", [])
                tnums = ", ".join([f"số {player_number(g, t)}" for t in targets])
                extra = f"\n🎯 Mục tiêu của bạn: {tnums} (bí mật, không ai biết)"
            if role == "cupid":
                extra = "\n💘 Đêm nay bạn phải ghép đôi: !ghepdoi <số1> <số2>"
            guide_text = (
                f"🎭 VAI TRÒ: {info['label']}\n"
                f"{team_str}\n"
                f"━━━━━━━━━━━━━━\n"
                f"{ROLE_GUIDE.get(role, '')}{extra}\n"
                f"━━━━━━━━━━━━━━\n"
                f"(Xem lại: !xemvai)"
            )
            if menu_img_path:
                try:
                    send_pm_image(self, pid, menu_img_path, caption="", delete_after_send=False)
                except Exception as e:
                    pass
            if lobby_img_path:
                try:
                    send_pm_image(self, pid, lobby_img_path, caption="", delete_after_send=False)
                except Exception as e:
                    pass
            try:
                card_path = render_role_card(self, g, pid)
                send_pm_image(self, pid, card_path, caption="", delete_after_send=True)
            except Exception as e:
                print(f"[MASOI ERROR] render_role_card cho {pid} thất bại: {e}")
            send_pm(self, pid, guide_text)
        if lobby_img_path:
            try:
                if os.path.exists(lobby_img_path):
                    os.remove(lobby_img_path)
            except OSError:
                pass
        self.replyMessage(
            Message(text="🌙 Đêm 1 bắt đầu! Ai có kỹ năng đã nhận hướng dẫn qua tin nhắn riêng."),
            data, new_gid, ThreadType.GROUP
        )
        try:
            path, caption = _phase_board_and_caption(self, g)
            sent = _send_temp_image(self, path, new_gid, ThreadType.GROUP)
            board_msg_id = str(getattr(sent, "msgId", None) or getattr(sent, "clientId", None) or "")
            if board_msg_id:
                g["boardMsgId"] = board_msg_id
                games[gkey] = g
                games[new_gid] = g
                save_games(games)
        except Exception as e:
            pass
        _start_phase_timer(self, new_gid)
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
            self.sendError(f"Cú pháp: {self.prefix}masoi ban <số>", threadId, type, data)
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
            self.sendError("Cú pháp: !dieutra <số>", threadId, type, data)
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
        info = ROLES.get(role, {"label": role, "team": "dan"})
        try:
            card_path = render_role_card(self, g, uid)
            send_pm_image(self, uid, card_path, caption="", delete_after_send=True)
        except Exception as e:
            print(f"[MASOI ERROR] render_role_card xemvai lỗi: {e}")
            send_pm(self, uid, f"🎭 Vai trò của bạn: {info['label']}\n{ROLE_GUIDE.get(role, '')}")
        return
    if g["state"] != "playing":
        self.sendError("Ván chơi chưa bắt đầu.", threadId, type, data)
        return
    if uid not in g["roles"]:
        self.sendError("Bạn không tham gia ván này.", threadId, type, data)
        return
    NIGHT_CMDS = ("can", "soi", "baove", "cuu", "doc",
                  "gietsoi", "soisoi", "ghepdoi", "mehoac",
                  "giet", "amsat",
                  "giettrang", "thoisao2", "tuygiet")
    if sub in NIGHT_CMDS:
        if g["phase"] != "night":
            self.sendError("Không phải ban đêm.", threadId, type, data)
            return
        if uid not in g["alive"]:
            self.sendError("Bạn đã chết.", threadId, type, data)
            return
        my_role = g["roles"][uid]
        if sub == "can":
            if ROLES.get(my_role, {}).get("team") != "soi" or my_role in ("soitrang",):
                self.sendError("Chỉ Ma Sói / Sói Đầu Đàn / Sói Nguyền dùng lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !can <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target or target not in g["alive"]:
                self.sendError("Số thứ tự không hợp lệ hoặc người đó đã chết.", threadId, type, data)
                return
            if ROLES.get(g["roles"].get(target), {}).get("team") == "soi":
                self.sendError("Không thể cắn đồng đội!", threadId, type, data)
                return
            g["night"]["kill"] = target
            send_pm(self, uid, f"🐺 Đã chọn cắn số {player_number(g, target)}.")
        elif sub == "soi":
            SOI_ROLES = ("tientri", "tientritapsu", "tientrihaoquang", "tientridacnguyet")
            if my_role not in SOI_ROLES:
                self.sendError("Chỉ Tiên Tri mới dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !soi <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
                return
            target_role = g["roles"].get(target, "dan")
            team = ROLES.get(target_role, {}).get("team", "dan")
            if target_role == "soima":
                send_pm(self, uid, f"🔮 Số {args[1]}: ❓ Không xác định được phe (mơ hồ).")
            elif target_role == "kengoc":
                send_pm(self, uid, f"🔮 Số {args[1]}: 👤 Dân Làng.")
            elif my_role == "tientritapsu" and g["day"] == 1:
                fake = "🐺 SÓI" if team == "dan" else "👤 Dân Làng"
                send_pm(self, uid, f"📖 Số {args[1]}: {fake} (kết quả chưa chính xác — đêm đầu tập sự).")
            else:
                label = "🐺 SÓI" if team == "soi" else "👤 Dân Làng"
                send_pm(self, uid, f"🔮 Số {args[1]}: {label}.")
        elif sub == "baove":
            PROTECT_ROLES = ("baove", "bacsi")
            if my_role not in PROTECT_ROLES:
                self.sendError("Chỉ Bảo Vệ / Bác Sĩ dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !baove <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
                return
            last = g.get("lastProtect")
            if last == target:
                self.sendError("Không bảo vệ cùng người 2 đêm liên tiếp.", threadId, type, data)
                return
            g["night"]["protect"] = target
            g["lastProtect"] = target
            send_pm(self, uid, f"🛡️ Đã bảo vệ số {args[1]} đêm nay.")
        elif sub == "cuu":
            if my_role == "bacsi":
                if len(args) < 2 or not args[1].isdigit():
                    self.sendError("Cú pháp: !cuu <số>", threadId, type, data)
                    return
                target = uid_by_number(g, int(args[1]))
                if not target:
                    self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
                    return
                last = g.get("lastProtect")
                if last == target:
                    self.sendError("Không cứu cùng người 2 đêm liên tiếp.", threadId, type, data)
                    return
                g["night"]["protect"] = target
                g["lastProtect"] = target
                send_pm(self, uid, f"👨‍⚕️ Đã bảo vệ số {args[1]} đêm nay.")
                games[gkey] = g
                games[g["gameGroupId"]] = g
                save_games(games)
                return
            if my_role != "phuthuy":
                self.sendError("Chỉ Phù Thủy / Bác Sĩ mới dùng được lệnh này.", threadId, type, data)
                return
            if g["witchUsed"]["heal"]:
                self.sendError("Bạn đã dùng bình cứu rồi.", threadId, type, data)
                return
            g["night"]["heal"] = True
            g["witchUsed"]["heal"] = True
            send_pm(self, uid, "🧪 Đã dùng bình cứu đêm nay.")
        elif sub == "doc":
            if my_role != "phuthuy":
                self.sendError("Chỉ Phù Thủy mới dùng được lệnh này.", threadId, type, data)
                return
            if g["witchUsed"]["poison"]:
                self.sendError("Bạn đã dùng bình độc rồi.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !doc <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
                return
            g["night"]["poison"] = target
            g["witchUsed"]["poison"] = True
            send_pm(self, uid, f"☠️ Đã đầu độc số {args[1]}.")
        elif sub in ("gietsoi", "giettrang"):
            if my_role != "soitrang":
                self.sendError("Chỉ Sói Trắng dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !gietsoi <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target or target not in g["alive"]:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            g["night"]["soitrangKill"] = target
            g["soitrangLastUse"] = g["day"]
            send_pm(self, uid, f"🤍 Đã chọn tiêu diệt số {args[1]}.")
        elif sub == "soisoi":
            if my_role != "soitientri":
                self.sendError("Chỉ Sói Tiên Tri dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !soisoi <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            team = ROLES.get(g["roles"].get(target, "dan"), {}).get("team", "dan")
            send_pm(self, uid, f"🔮 Số {args[1]}: {'🐺 SÓI' if team=='soi' else '👤 Dân Làng'}.")
        elif sub == "ghepdoi":
            if my_role != "cupid":
                self.sendError("Chỉ Cupid dùng được lệnh này.", threadId, type, data)
                return
            if g["day"] != 1 or g["lovers"]:
                self.sendError("Chỉ ghép đôi được đêm 1, và chỉ 1 lần.", threadId, type, data)
                return
            if len(args) < 3 or not args[1].isdigit() or not args[2].isdigit():
                self.sendError("Cú pháp: !ghepdoi <số1> <số2>", threadId, type, data)
                return
            t1, t2 = uid_by_number(g, int(args[1])), uid_by_number(g, int(args[2]))
            if not t1 or not t2 or t1 == t2:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            g["lovers"] = [t1, t2]
            role1_label = ROLES.get(g["roles"].get(t1), {}).get("label", "?")
            role2_label = ROLES.get(g["roles"].get(t2), {}).get("label", "?")
            send_pm(self, uid,
                    f"💘 Đã ghép đôi số {args[1]} ({role1_label}) và số {args[2]} ({role2_label}).")
            send_pm(self, t1,
                    f"💘 Bạn và số {args[2]} đã yêu nhau — họ là {role2_label}.\n"
                    f"Người kia chết thì bạn cũng chết theo. Nếu cả 2 sống sót "
                    f"đến khi chỉ còn 2 người trên bàn, cả 2 THẮNG CÙNG NHAU.")
            send_pm(self, t2,
                    f"💘 Bạn và số {args[1]} đã yêu nhau — họ là {role1_label}.\n"
                    f"Người kia chết thì bạn cũng chết theo. Nếu cả 2 sống sót "
                    f"đến khi chỉ còn 2 người trên bàn, cả 2 THẮNG CÙNG NHAU.")
        elif sub in ("mehoac", "thoisao2"):
            if my_role != "thoisao":
                self.sendError("Chỉ Người Thổi Sáo dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 3 or not args[1].isdigit() or not args[2].isdigit():
                self.sendError("Cú pháp: !mehoac <số1> <số2>", threadId, type, data)
                return
            t1, t2 = uid_by_number(g, int(args[1])), uid_by_number(g, int(args[2]))
            if not t1 or not t2:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            for t in (t1, t2):
                if t not in g["charmed"]:
                    g["charmed"].append(t)
            send_pm(self, uid, f"🎵 Đã mê hoặc số {args[1]} và số {args[2]}.")
        elif sub in ("giet", "tuygiet"):
            if my_role != "satnhanhangloa":
                self.sendError("Chỉ Sát Nhân Hàng Loạt dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !giet <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target or target not in g["alive"]:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            if target == uid:
                self.sendError("Không thể tự giết bản thân.", threadId, type, data)
                return
            g["night"]["soloKill"] = target
            send_pm(self, uid, f"🔪 Đã chọn giết số {args[1]}.")
        elif sub == "amsat":
            if my_role != "keamsat":
                self.sendError("Chỉ Kẻ Ám Sát dùng được lệnh này.", threadId, type, data)
                return
            if len(args) < 2 or not args[1].isdigit():
                self.sendError("Cú pháp: !amsat <số>", threadId, type, data)
                return
            target = uid_by_number(g, int(args[1]))
            if not target or target not in g["alive"]:
                self.sendError("Số không hợp lệ.", threadId, type, data)
                return
            missions = g.get("amsatTargets", [])
            if target in missions:
                g["night"]["amsatKill"] = target
                send_pm(self, uid, f"🎯 Đang ám sát mục tiêu số {args[1]}...")
            else:
                send_pm(self, uid, f"🎯 Số {args[1]} KHÔNG phải mục tiêu. Mất lượt đêm nay.")
                g["night"]["amsatMiss"] = True
        games[gkey] = g
        games[g["gameGroupId"]] = g
        save_games(games)
        return
    if sub == "vote":
        if g["phase"] != "day":
            self.sendError("Không phải ban ngày.", threadId, type, data)
            return
        if g.get("daySubPhase") != "vote":
            end_ts = g.get("phase_end_ts")
            remain = int(end_ts - time.time()) if end_ts else DAY_DISCUSS_DURATION
            self.sendError(f"Chưa tới giờ bỏ phiếu, còn khoảng {max(remain,0)}s thảo luận nữa.",
                           threadId, type, data)
            return
        if uid not in g["alive"]:
            self.sendError("Bạn đã chết, không thể bỏ phiếu.", threadId, type, data)
            return
        if len(args) < 2 or not args[1].isdigit():
            self.sendError("Cú pháp: !vote <số>", threadId, type, data)
            return
        target = uid_by_number(g, int(args[1]))
        if not target or target not in g["alive"]:
            self.sendError("Số thứ tự không hợp lệ hoặc người đó đã chết.", threadId, type, data)
            return
        if "vote_count" not in g:
            g["vote_count"] = {}
        old_target = g["votes"].get(uid)
        if old_target:
            g["vote_count"][old_target] = max(0, g["vote_count"].get(old_target, 1) - 1)
        g["votes"][uid] = target
        g["vote_count"][target] = g["vote_count"].get(target, 0) + 1
        games[gkey] = g
        games[g["gameGroupId"]] = g
        save_games(games)
        vote_num = args[1]
        self.sendSuccess(f"🗳️ Đã bầu số {vote_num}.", threadId, type, data)
        return
    if sub == "xemvote":
        if g["phase"] != "day":
            self.sendError("Không phải ban ngày.", threadId, type, data)
            return
        if not g["votes"]:
            self.sendSuccess("Chưa ai bỏ phiếu.", threadId, type, data)
            return
        tally = {}
        for voter, target in g["votes"].items():
            tally.setdefault(target, []).append(voter)
        lines = ["🗳️ TÌNH HÌNH BỎ PHIẾU", "━━━━━━━━━━━━━━"]
        for target, voters in sorted(tally.items(), key=lambda x: -len(x[1])):
            tnum = player_number(g, target)
            vnames = ", ".join(f"số {player_number(g, v)}" for v in voters)
            lines.append(f"➡️ số {tnum}  ⟵  {vnames} ({len(voters)} phiếu)")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "xemvotall":
        if g["phase"] != "day":
            self.sendError("Không phải ban ngày.", threadId, type, data)
            return
        if not g.get("votes"):
            self.sendError("Chưa ai bỏ phiếu.", threadId, type, data)
            return
        try:
            vote_img_path = render_vote_tally_image(self, g)
            _send_temp_image(self, vote_img_path, threadId, type)
        except Exception as e:
            pass
            self.sendError(f"Lỗi render ảnh: {e}", threadId, type, data)
        return
    if sub == "trogiup":
        text_help = """🐺 MA SÓI — HƯỚNG DẪN LỆNH
📍 CÁCH CHƠI:
- Tạo phòng: !tp / !taophong
- Tham gia: !tg / !thamgia <mã> (hoặc thả tim ❤️👍🔥😍💕🥰 vào tin sảnh chờ)
- Xem danh sách phòng: !list
- Chủ phòng bắt đầu: !batdau
- Xem phòng (ảnh): !check / !tphong
- Ban đêm: bot khoá chat nhóm, người có kỹ năng nhắn riêng bot theo hướng dẫn
- Ban ngày: thảo luận rồi bỏ phiếu bằng !vote <số>
📍 ĐIỀU KIỆN THẮNG:
- Phe Dân Làng thắng khi loại hết Sói
- Phe Sói thắng khi số Sói ≥ số Dân còn sống
- Sói Trắng thắng riêng nếu là Sói duy nhất còn sống
- Người Thổi Sáo thắng khi mê hoặc được cả làng
- Sát Nhân Hàng Loạt thắng khi là người cuối cùng còn sống
- Cặp Tình Nhân (Cupid ghép) thắng nếu là 2 người sống sót cuối cùng
- Kẻ Ám Sát thắng khi hoàn thành mục tiêu ám sát
- Hề thắng khi bị dân làng treo cổ; Chán Đời thắng khi bị Sói cắn chết
📍 VAI TRÒ:
- Tổng 54 vai — 🐺 Phe Sói (10) · 👤 Phe Dân Làng (39) · 🎭 Trung Lập (5)
- Xem đúng vai của mình: !xemvai / !showrole
- Hành động đêm gõ thẳng theo vai, VD: !soi <số> · !cuu <số> · !baove <số> · !can <số>
📍 KHÁC:
- Xem chi tiết phiếu bầu: !xemvote (text) / !xemvotall (ảnh)
- Rời phòng: !roiphong / !roi
- Huỷ phòng (chủ phòng): !huy
- Gửi menu ảnh: !ms
- Xem lại hướng dẫn này: !trogiup"""
        self.replyMessage(_bold_message(text_help), data, threadId, type)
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
    if sub == "tinhtao":
        if g["state"] != "playing":
            self.sendError("Không có ván nào đang chơi để đánh thức.", threadId, type, data)
            return
        end_ts = g.get("phase_end_ts")
        if not end_ts:
            self.sendError("Ván này chưa có mốc thời gian pha (có thể chưa từng khởi động timer).",
                           threadId, type, data)
            return
        now = time.time()
        if now < end_ts:
            remain = int(end_ts - now)
            self.sendError(f"Pha hiện tại chưa hết hạn (còn khoảng {remain} giây), "
                           f"chưa thể đánh thức.", threadId, type, data)
            return
        with _timer_lock:
            still_running = gkey in _active_timers and _active_timers[gkey].is_alive()
        if still_running:
            self.sendError("Timer vẫn đang hoạt động bình thường, không cần đánh thức.",
                           threadId, type, data)
            return
        self.sendSuccess("⏰ Phát hiện pha đã hết hạn và không còn timer hoạt động "
                         "(có thể do bot vừa khởi động lại) — đang chốt kết quả và "
                         "khởi động lại chu kỳ tự động…", threadId, type, data)
        _resolve_and_advance(self, gkey)
        return
    if sub == "showrole":
        lines = ["🎭 DANH SÁCH VAI TRÒ (54)\n━━━━━━━━━━━━━━"]
        for team_key, team_name in [("soi", "🐺 PHE SÓI"), ("dan", "👤 PHE DÂN LÀNG"), ("trunglap", "⚖️ TRUNG LẬP")]:
            team_roles = [(k, v) for k, v in ROLES.items() if v["team"] == team_key]
            lines.append(f"\n{team_name} ({len(team_roles)})")
            for k, v in team_roles:
                lines.append(f"  {v['label']}")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    self.replyMessageStyle(
        "Lệnh không hợp lệ. Gõ tp/tg để vào sảnh, hoặc gõ trống để xem menu.",
        data, threadId, type, color="yl", title="MA SÓI", userId=userId
    )
def ensure_dir(path):
    try:
        os.makedirs(path, exist_ok=True)
    except Exception:
        pass
TMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders")
ensure_dir(TMP_DIR)
BG_OBSIDIAN       = (7, 8, 13)
BG_DARK_CHARCOAL  = (13, 15, 23)
BG_PANEL_GLASS    = (14, 16, 25, 215)
BG_PANEL_SOLID    = (16, 18, 28, 245)
BG_CARD_SOLID     = (18, 21, 32, 245)
BG_CARD_EMPTY     = (11, 13, 20, 160)
GOLD_CHAMPAGNE    = (232, 195, 115)
GOLD_ROYAL        = (248, 212, 105)
GOLD_AMBER        = (245, 160, 20)
SILVER_TITANIUM   = (203, 213, 225)
SILVER_PLATINUM   = (241, 245, 249)
CYAN_CELESTIAL    = (56, 189, 248)
CYAN_MIST         = (125, 211, 252)
PURPLE_AMETHYST   = (168, 85, 247)
PURPLE_DEEP       = (63, 19, 94)
RED_BLOOD         = (220, 38, 38)
RED_CRIMSON       = (239, 68, 68)
RED_DEEP_RUBY     = (153, 27, 27)
EMERALD_ALIVE     = (34, 197, 94)
TEXT_WHITE        = (248, 250, 252)
TEXT_GOLD         = (254, 240, 138)
TEXT_SILVER       = (226, 232, 240)
TEXT_MUTED        = (148, 163, 184)
TEXT_SUBTLE       = (100, 116, 139)
TEXT_CRIMSON      = (254, 202, 202)
TEXT_EMERALD      = (187, 247, 208)
TEXT_CYAN         = (186, 230, 253)
TEAM_COLOR = {
    "soi":      RED_CRIMSON,
    "dan":      CYAN_CELESTIAL,
    "trunglap": GOLD_ROYAL,
}
ROLES = {
    "soi":            {"label": "🐺 Ma Sói",           "team": "soi"},
    "soiDauDan":      {"label": "👑 Sói Đầu Đàn",      "team": "soi"},
    "soitrang":       {"label": "🤍 Sói Trắng",        "team": "soi"},
    "soitientri":     {"label": "🔮 Sói Tiên Tri",     "team": "soi"},
    "dan":            {"label": "👤 Dân Làng",          "team": "dan"},
    "tientri":        {"label": "🔮 Tiên Tri",          "team": "dan"},
    "phuthuy":        {"label": "🧪 Phù Thủy",          "team": "dan"},
    "baove":          {"label": "🛡️ Bảo Vệ",            "team": "dan"},
    "thosan":         {"label": "🏹 Thợ Săn",           "team": "dan"},
    "gialang":        {"label": "👴 Già Làng",          "team": "dan"},
    "cupid":          {"label": "💘 Cupid",             "team": "dan"},
    "he":             {"label": "🎭 Hề",                "team": "trunglap"},
    "satnhanhangloa": {"label": "🔪 Sát Nhân Hàng Loạt","team": "trunglap"},
}
ROLE_GUIDE = {
    "soi":              "Mỗi đêm nhắn riêng: !can <số> để cắn 1 người. Cả bầy Sói thống nhất mục tiêu qua bàn bạc.",
    "soiDauDan":        "Quyết định mục tiêu cắn cuối cùng khi bầy Sói bất đồng. Dùng: !can <số>. Có 2 phiếu vote ban ngày.",
    "dan":              "Không có kỹ năng đặc biệt. Hãy quan sát, suy luận và bỏ phiếu ban ngày để tìm ra bầy Sói.",
    "tientri":          "Mỗi đêm nhắn riêng: !soi <số> để biết phe (Sói/Dân) của 1 người bất kỳ.",
    "phuthuy":          "Mỗi đêm: !cuu để cứu người bị cắn (1 lần/game). !doc <số> để đầu độc (1 lần/game).",
    "baove":            "Mỗi đêm nhắn riêng: !baove <số> để bảo vệ 1 người. Không bảo vệ cùng người 2 đêm liên tiếp.",
}
_FONT_BOLD_CANDIDATES = [
    "assets/font/Opensans/static/Opensans/OpenSans-Bold.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-ExtraBold.ttf",
    "assets/font/Sarabun/Sarabun-Bold.ttf",
    "assets/font/Goldman/Goldman-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/system/fonts/Roboto-Bold.ttf",
]
_FONT_REGULAR_CANDIDATES = [
    "assets/font/Opensans/static/Opensans/OpenSans-Regular.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Medium.ttf",
    "assets/font/Sarabun/Sarabun-Regular.ttf",
    "assets/font/Goldman/Goldman-Regular.ttf",
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/system/fonts/Roboto-Regular.ttf",
]
_font_cache = {}
def get_font(size, bold=False):
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]
    candidates = _FONT_BOLD_CANDIDATES if bold else _FONT_REGULAR_CANDIDATES
    font = None
    for p in candidates:
        if os.path.exists(p):
            try:
                font = ImageFont.truetype(p, size)
                break
            except Exception:
                pass
    if font is None:
        try:
            font = ImageFont.load_default(size=size)
        except Exception:
            font = ImageFont.load_default()
    _font_cache[key] = font
    return font
def _i(val):
    if isinstance(val, (int, float)):
        return int(round(val))
    return int(val)
def _ibox(box):
    return tuple(_i(v) for v in box)
def _ipt(pt):
    return (_i(pt[0]), _i(pt[1]))
def _fit_font(draw, text, max_width, start_size, min_size=10, bold=True):
    size = _i(start_size)
    min_size = _i(min_size)
    max_width = _i(max_width)
    while size > min_size:
        f = get_font(size, bold=bold)
        if draw.textlength(text, font=f) <= max_width:
            return f
        size -= 1
    return get_font(min_size, bold=bold)
def _fit_text_width(draw, text, max_width, font):
    max_width = _i(max_width)
    if draw.textlength(text, font=font) <= max_width:
        return text
    s = text
    while len(s) > 1 and draw.textlength(s + "…", font=font) > max_width:
        s = s[:-1]
    return s.rstrip() + "…"
def _wrap_lines(draw, text, font, max_width, max_lines=6):
    max_width = _i(max_width)
    words = text.split()
    if not words:
        return []
    lines = []
    curr = []
    for w in words:
        cand = " ".join(curr + [w])
        if draw.textlength(cand, font=font) <= max_width:
            curr.append(w)
        else:
            if curr:
                lines.append(" ".join(curr))
                curr = [w]
            else:
                lines.append(_fit_text_width(draw, w, max_width, font))
                curr = []
            if len(lines) >= max_lines:
                break
    if curr and len(lines) < max_lines:
        lines.append(" ".join(curr))
    if len(lines) == max_lines and words:
        lines[-1] = _fit_text_width(draw, lines[-1], max_width, font)
    return lines
def _strip_emoji(s):
    if not s:
        return ""
    pattern = re.compile(
        "[\U00010000-\U0010ffff\u2600-\u27bf\u2300-\u23ff\ufe0f\u200d\u2b50\u2b06\u2190-\u21ff]+",
        flags=re.UNICODE
    )
    return pattern.sub("", s).strip()
def _screen(base, layer):
    base_rgb = base.convert("RGB")
    layer_rgb = Image.new("RGB", base.size, (0, 0, 0))
    if len(layer.split()) == 4:
        layer_rgb.paste(layer.convert("RGB"), (0, 0), layer.split()[3])
    else:
        layer_rgb = layer.convert("RGB")
    out = ImageChops.screen(base_rgb, layer_rgb)
    return out.convert("RGBA")
def _add_film_grain(img, intensity=0.024, seed=42):
    w, h = img.size
    rng = random.Random(seed)
    grain = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grain)
    for x in range(0, w, 3):
        for y in range(0, h, 3):
            val = rng.randint(-25, 25)
            if val != 0:
                alpha = _i(abs(val) * intensity * 255 / 25)
                col = (255, 255, 255, alpha) if val > 0 else (0, 0, 0, alpha)
                gdraw.point((x, y), fill=col)
                if rng.random() > 0.65:
                    gdraw.point((x + 1, y), fill=col)
    img.paste(grain, (0, 0), mask=grain)
def _add_stars_and_embers(img, count=90, seed=42, color_theme="night"):
    rng = random.Random(seed)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    if color_theme == "night":
        palette = [(244, 63, 94), (192, 132, 252), (226, 232, 240), (139, 92, 246)]
    elif color_theme == "day":
        palette = [(251, 191, 36), (245, 158, 11), (254, 240, 138), (226, 232, 240)]
    else:
        palette = [(212, 163, 89), (168, 85, 247), (56, 189, 248), (226, 232, 240)]
    for _ in range(count):
        px = rng.randint(0, w - 1)
        py = rng.randint(0, h - 1)
        pr = rng.choice([1, 1, 1, 2, 2])
        col = rng.choice(palette)
        alpha = rng.randint(15, 110)
        if pr > 1:
            odraw.ellipse([px - pr * 2, py - pr * 2, px + pr * 2, py + pr * 2], fill=col + (max(4, alpha // 3),))
        odraw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=col + (alpha,))
    img.paste(overlay, (0, 0), mask=overlay)
def _add_radial_glow(img, center, radius, color=(139, 92, 246), max_alpha=60):
    cx, cy = _i(center[0]), _i(center[1])
    w, h = img.size
    radius = _i(radius)
    if radius <= 0:
        return
    x0 = max(0, cx - radius)
    y0 = max(0, cy - radius)
    x1 = min(w, cx + radius)
    y1 = min(h, cy + radius)
    gw = x1 - x0
    gh = y1 - y0
    if gw <= 0 or gh <= 0:
        return
    glow_img = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_img)
    steps = 16
    for i in range(steps, 0, -1):
        r_step = radius * (i / steps)
        t = i / steps
        alpha = _i(max_alpha * ((1.0 - t) ** 1.4))
        bx0 = _i((cx - x0) - r_step)
        by0 = _i((cy - y0) - r_step)
        bx1 = _i((cx - x0) + r_step)
        by1 = _i((cy - y0) + r_step)
        gdraw.ellipse([bx0, by0, bx1, by1], fill=color + (alpha,))
    img.paste(glow_img, (x0, y0), mask=glow_img)
def _add_vignette(img, intensity=0.72):
    w, h = img.size
    vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vdraw = ImageDraw.Draw(vignette)
    margin = _i(min(w, h) * 0.30)
    steps = 14
    for i in range(steps):
        t = i / steps
        alpha = _i(220 * intensity * (1.0 - t))
        inset = _i(margin * t)
        vdraw.rectangle([inset, inset, w - inset, h - inset], outline=(4, 5, 10, alpha), width=_i(margin / steps + 2))
    img.paste(vignette, (0, 0), mask=vignette)
def _draw_shadow(img, box, radius=16, offset=(0, 8), blur=14, color=(0, 0, 0, 160)):
    x0, y0, x1, y1 = _ibox(box)
    ox, oy = _ipt(offset)
    radius = _i(radius)
    blur = _i(blur)
    sw = _i(x1 - x0 + blur * 4)
    sh = _i(y1 - y0 + blur * 4)
    if sw <= 0 or sh <= 0:
        return
    s_layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(s_layer)
    sdraw.rounded_rectangle([blur * 2, blur * 2, blur * 2 + (x1 - x0), blur * 2 + (y1 - y0)], radius=radius, fill=color)
    s_blur = s_layer.filter(ImageFilter.GaussianBlur(radius=blur))
    px = _i(x0 + ox - blur * 2)
    py = _i(y0 + oy - blur * 2)
    img.paste(s_blur, (px, py), mask=s_blur)
def _draw_forest_silhouette(draw, w, h, base_y, seed=42, color=(8, 7, 14, 220)):
    rng = random.Random(seed)
    base_y = _i(base_y)
    x = 0
    points = [(0, h), (0, base_y)]
    while x < w:
        step_w = rng.randint(18, 40)
        tree_h = rng.randint(28, 75)
        points.append((_i(x + step_w / 2), _i(base_y - tree_h)))
        points.append((_i(x + step_w), _i(base_y)))
        x += step_w
    points.append((w, base_y))
    points.append((w, h))
    draw.polygon(points, fill=color)
def _draw_luxury_panel(img, box, radius=18, fill=BG_PANEL_SOLID, outline=(212, 163, 89, 140), width=1, specular_shine=True, shadow=True, corner_decor=True):
    x0, y0, x1, y1 = _ibox(box)
    radius = _i(radius)
    width = _i(width)
    pw = _i(x1 - x0)
    ph = _i(y1 - y0)
    if pw <= 0 or ph <= 0:
        return
    if shadow:
        _draw_shadow(img, (x0, y0, x1, y1), radius=radius, offset=(0, 6), blur=12, color=(0, 0, 0, 160))
    panel = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(panel)
    pdraw.rounded_rectangle([0, 0, pw, ph], radius=radius, fill=fill, outline=outline, width=width)
    if specular_shine and ph > 20 and pw > 20:
        pdraw.line([(radius, 1), (pw - radius, 1)], fill=(255, 255, 255, 38), width=1)
        pdraw.line([(1, radius), (1, ph - radius)], fill=(255, 255, 255, 20), width=1)
        pdraw.line([(radius, ph - 2), (pw - radius, ph - 2)], fill=(0, 0, 0, 110), width=1)
        pdraw.line([(pw - 2, radius), (pw - 2, ph - radius)], fill=(0, 0, 0, 90), width=1)
    img.paste(panel, (x0, y0), mask=panel)
    if corner_decor:
        cdraw = ImageDraw.Draw(img)
        cs = min(14, radius)
        c_col = outline[:3] + (_i(min(255, outline[3] + 40)),) if len(outline) == 4 else outline + (200,)
        cdraw.line([(x0 + 6, y0 + 6), (x0 + 6 + cs, y0 + 6)], fill=c_col, width=1)
        cdraw.line([(x0 + 6, y0 + 6), (x0 + 6, y0 + 6 + cs)], fill=c_col, width=1)
        cdraw.line([(x1 - 6, y0 + 6), (x1 - 6 - cs, y0 + 6)], fill=c_col, width=1)
        cdraw.line([(x1 - 6, y0 + 6), (x1 - 6, y0 + 6 + cs)], fill=c_col, width=1)
        cdraw.line([(x1 - 6, y1 - 6), (x1 - 6 - cs, y1 - 6)], fill=c_col, width=1)
        cdraw.line([(x1 - 6, y1 - 6), (x1 - 6, y1 - 6 - cs)], fill=c_col, width=1)
        cdraw.line([(x0 + 6, y1 - 6), (x0 + 6 + cs, y1 - 6)], fill=c_col, width=1)
        cdraw.line([(x0 + 6, y1 - 6), (x0 + 6, y1 - 6 - cs)], fill=c_col, width=1)
def _draw_glowing_text(base_img, xy, text, font, fill=TEXT_WHITE, glow_color=GOLD_CHAMPAGNE, radius=6, alpha=140, shadow=True):
    x, y = _ipt(xy)
    radius = _i(radius)
    alpha = _i(alpha)
    w, h = base_img.size
    if shadow:
        sdraw = ImageDraw.Draw(base_img)
        sdraw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, 220))
        sdraw.text((x + 1, y + 1), text, font=font, fill=(4, 5, 10, 180))
    if glow_color and radius > 0:
        glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(glow_layer)
        g_col = glow_color + (alpha,) if len(glow_color) == 3 else glow_color
        gdraw.text((x, y), text, font=font, fill=g_col)
        glow_blur = glow_layer.filter(ImageFilter.GaussianBlur(radius=radius))
        base_img.paste(glow_blur, (0, 0), mask=glow_blur)
    tdraw = ImageDraw.Draw(base_img)
    tdraw.text((x, y), text, font=font, fill=fill)
def _draw_badge(draw, box, text, font, bg_color, text_color=TEXT_WHITE, radius=10, outline=None, width=1):
    box = _ibox(box)
    radius = _i(radius)
    width = _i(width)
    if bg_color and len(bg_color) == 4 and bg_color[3] == 0:
        pass
    else:
        draw.rounded_rectangle(box, radius=radius, fill=bg_color, outline=outline, width=width)
    x0, y0, x1, y1 = box
    tw = draw.textlength(text, font=font)
    th = font.size if hasattr(font, "size") else 16
    tx = _i(x0 + (x1 - x0 - tw) / 2)
    ty = _i(y0 + (y1 - y0 - th) / 2 - 1)
    draw.text((tx, ty), text, font=font, fill=text_color)
def _create_cinematic_background(w, h, seed=42, theme="night", glow_points=None):
    w, h = _i(w), _i(h)
    img = Image.new("RGBA", (w, h), BG_OBSIDIAN + (255,))
    base = Image.new("RGB", (w, h))
    bdraw = ImageDraw.Draw(base)
    if theme == "night":
        top_col = (5, 6, 12)
        mid_col = (26, 10, 20)
        bot_col = (9, 8, 14)
    elif theme == "day":
        top_col = (12, 10, 20)
        mid_col = (46, 26, 18)
        bot_col = (16, 13, 18)
    elif theme == "victory":
        top_col = (18, 14, 10)
        mid_col = (44, 30, 16)
        bot_col = (12, 10, 14)
    else:
        top_col = (8, 9, 16)
        mid_col = (24, 15, 34)
        bot_col = (10, 10, 16)
    h_mid = _i(h * 0.45)
    for y in range(h):
        if y < h_mid:
            t = y / h_mid
            r = int(top_col[0] + (mid_col[0] - top_col[0]) * t)
            g = int(top_col[1] + (mid_col[1] - top_col[1]) * t)
            b = int(top_col[2] + (mid_col[2] - top_col[2]) * t)
        else:
            t = (y - h_mid) / (h - h_mid)
            r = int(mid_col[0] + (bot_col[0] - mid_col[0]) * t)
            g = int(mid_col[1] + (bot_col[1] - mid_col[1]) * t)
            b = int(mid_col[2] + (bot_col[2] - mid_col[2]) * t)
        bdraw.line([(0, y), (w, y)], fill=(r, g, b))
    img.paste(base.convert("RGBA"), (0, 0))
    if theme == "night":
        mcx, mcy = _i(w * 0.50), _i(h * 0.16)
        _add_radial_glow(img, (mcx, mcy), 540, (185, 28, 28), max_alpha=40)
        _add_radial_glow(img, (mcx, mcy), 320, (220, 38, 38), max_alpha=65)
        _add_radial_glow(img, (mcx, mcy), 180, (244, 63, 94), max_alpha=95)
        _add_radial_glow(img, (mcx, mcy), 85, (254, 205, 211), max_alpha=130)
        m_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        mdraw = ImageDraw.Draw(m_overlay)
        mr = 44
        mdraw.ellipse([mcx - mr, mcy - mr, mcx + mr, mcy + mr], fill=(225, 29, 72, 250))
        mdraw.ellipse([mcx - mr + 5, mcy - mr + 3, mcx + mr - 5, mcy + mr - 3], fill=(190, 18, 60, 250))
        mdraw.ellipse([mcx - mr + 12, mcy - mr + 6, mcx + mr - 4, mcy + mr - 8], fill=(244, 63, 94, 190))
        mdraw.ellipse([mcx - mr + 22, mcy - mr + 12, mcx + mr - 10, mcy + mr - 16], fill=(254, 226, 226, 170))
        img.paste(m_overlay, (0, 0), mask=m_overlay)
        f_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fdraw = ImageDraw.Draw(f_overlay)
        _draw_forest_silhouette(fdraw, w, h, base_y=h * 0.52, seed=seed, color=(14, 8, 18, 140))
        _draw_forest_silhouette(fdraw, w, h, base_y=h * 0.56, seed=seed + 9, color=(8, 6, 12, 220))
        img.paste(f_overlay, (0, 0), mask=f_overlay)
        _add_radial_glow(img, (_i(w * 0.16), _i(h * 0.70)), 380, (127, 29, 29), max_alpha=30)
        _add_radial_glow(img, (_i(w * 0.84), _i(h * 0.70)), 380, (76, 29, 149), max_alpha=35)
    elif theme == "day":
        scx, scy = _i(w * 0.50), _i(h * 0.16)
        _add_radial_glow(img, (scx, scy), 560, (217, 119, 6), max_alpha=40)
        _add_radial_glow(img, (scx, scy), 340, (245, 158, 11), max_alpha=65)
        _add_radial_glow(img, (scx, scy), 200, (251, 191, 36), max_alpha=95)
        _add_radial_glow(img, (scx, scy), 85, (254, 240, 138), max_alpha=130)
        s_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(s_overlay)
        sr = 42
        sdraw.ellipse([scx - sr, scy - sr, scx + sr, scy + sr], fill=(254, 240, 138, 255))
        sdraw.ellipse([scx - sr + 5, scy - sr + 5, scx + sr - 5, scy + sr - 5], fill=(253, 224, 71, 255))
        sdraw.ellipse([scx - sr + 12, scy - sr + 12, scx + sr - 12, scy + sr - 12], fill=(255, 255, 255, 240))
        img.paste(s_overlay, (0, 0), mask=s_overlay)
        f_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fdraw = ImageDraw.Draw(f_overlay)
        _draw_forest_silhouette(fdraw, w, h, base_y=h * 0.52, seed=seed, color=(28, 18, 16, 140))
        _draw_forest_silhouette(fdraw, w, h, base_y=h * 0.56, seed=seed + 9, color=(12, 9, 14, 225))
        img.paste(f_overlay, (0, 0), mask=f_overlay)
        _add_radial_glow(img, (_i(w * 0.16), _i(h * 0.70)), 380, (146, 64, 14), max_alpha=28)
        _add_radial_glow(img, (_i(w * 0.84), _i(h * 0.70)), 380, (76, 29, 149), max_alpha=32)
    elif theme == "lobby":
        _add_radial_glow(img, (_i(w * 0.5), _i(h * 0.20)), _i(w * 0.48), PURPLE_AMETHYST, max_alpha=48)
        _add_radial_glow(img, (_i(w * 0.16), _i(h * 0.70)), _i(w * 0.32), CYAN_CELESTIAL, max_alpha=25)
        _add_radial_glow(img, (_i(w * 0.84), _i(h * 0.70)), _i(w * 0.32), PURPLE_DEEP, max_alpha=35)
        f_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fdraw = ImageDraw.Draw(f_overlay)
        _draw_forest_silhouette(fdraw, w, h, base_y=h * 0.54, seed=seed, color=(8, 7, 14, 200))
        img.paste(f_overlay, (0, 0), mask=f_overlay)
    elif theme == "victory":
        _add_radial_glow(img, (_i(w * 0.5), _i(h * 0.22)), _i(w * 0.50), GOLD_ROYAL, max_alpha=60)
        _add_radial_glow(img, (_i(w * 0.5), _i(h * 0.22)), _i(w * 0.30), GOLD_AMBER, max_alpha=75)
    if glow_points:
        for pt, rad, col, alpha in glow_points:
            _add_radial_glow(img, pt, rad, col, alpha)
    _add_stars_and_embers(img, count=85, seed=seed, color_theme="day" if theme == "day" else "night")
    _add_film_grain(img, intensity=0.026, seed=seed)
    _add_vignette(img, intensity=0.72)
    return img
def _generate_fallback_avatar(name, size, seed_num=0):
    size = _i(size)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    palettes = [
        ((46, 20, 78), (147, 51, 234)),
        ((18, 44, 88), (37, 99, 235)),
        ((78, 20, 28), (220, 38, 38)),
        ((10, 58, 44), (16, 185, 129)),
        ((78, 44, 15), (217, 119, 6)),
        ((24, 30, 42), (100, 116, 139)),
    ]
    h_val = abs(hash(name or str(seed_num))) % len(palettes)
    c_dark, c_light = palettes[h_val]
    draw.ellipse([0, 0, size, size], fill=c_dark)
    draw.ellipse([_i(size * 0.06), _i(size * 0.06), _i(size * 0.94), _i(size * 0.94)], fill=c_light)
    draw.ellipse([_i(size * 0.14), _i(size * 0.14), _i(size * 0.86), _i(size * 0.86)], fill=(15, 17, 26))
    initial = (name.strip()[0].upper() if name and name.strip() else "?")
    font = get_font(_i(size * 0.44), bold=True)
    tw = draw.textlength(initial, font=font)
    th = font.size if hasattr(font, "size") else _i(size * 0.44)
    tx = _i((size - tw) / 2)
    ty = _i((size - th) / 2 - 2)
    draw.text((tx + 2, ty + 2), initial, font=font, fill=(0, 0, 0, 190))
    draw.text((tx, ty), initial, font=font, fill=TEXT_GOLD)
    return img
def _get_player_name(self_obj, pid, game=None):
    if game and isinstance(game, dict) and "_mock_names" in game:
        if pid in game["_mock_names"]:
            return game["_mock_names"][pid]
    try:
        name = self_obj.userName(pid)
        if name and str(name).strip() and str(name) != str(pid):
            return str(name)
    except Exception:
        pass
    if game and isinstance(game, dict) and "_mock_names" in game:
        return game["_mock_names"].get(pid, f"Người chơi {pid}")
    return f"Người chơi {str(pid)[-4:] if len(str(pid)) > 4 else pid}"
def _draw_player_seat(img, draw, cx, cy, cell_w, cell_h, i, pid, is_alive, is_host, v_count, role_label, role_color, self_obj, game, is_lobby=False):
    cx, cy = _i(cx), _i(cy)
    card_w = _i(cell_w - 14)
    card_h = _i(cell_h - 12)
    x0 = _i(cx - card_w / 2)
    y0 = _i(cy - card_h / 2)
    x1 = _i(cx + card_w / 2)
    y1 = _i(cy + card_h / 2)
    av_r = 46
    if pid is not None:
        pname = _get_player_name(self_obj, pid, game)
        if is_host:
            border_col = (245, 208, 97, 180)
            card_fill = (22, 20, 32, 245)
            ring_glow = GOLD_ROYAL
        elif is_alive or is_lobby:
            border_col = (70, 190, 240, 120)
            card_fill = (16, 19, 28, 240)
            ring_glow = CYAN_CELESTIAL
        else:
            border_col = (185, 28, 28, 140)
            card_fill = (20, 14, 18, 245)
            ring_glow = RED_BLOOD
        _draw_luxury_panel(img, (x0, y0, x1, y1), radius=16, fill=card_fill, outline=border_col, width=1, specular_shine=True, shadow=True, corner_decor=False)
        _add_radial_glow(img, (cx, y0 + 72), _i(av_r * 1.3), ring_glow, max_alpha=35)
        _draw_shadow(img, (cx - av_r, y0 + 72 - av_r, cx + av_r, y0 + 72 + av_r), radius=av_r, offset=(0, 4), blur=8, color=(0, 0, 0, 160))
        avatar = _generate_fallback_avatar(pname, av_r * 2, seed_num=i)
        if not is_alive and not is_lobby:
            r, g, b, a = avatar.split()
            gray = ImageOps.grayscale(avatar)
            dead_avatar = Image.merge("RGBA", (gray, ImageOps.colorize(gray, (20, 8, 12), (180, 50, 60)).split()[1], ImageOps.colorize(gray, (10, 5, 8), (140, 40, 50)).split()[2], a))
            avatar = dead_avatar
        img.paste(avatar, (cx - av_r, y0 + 72 - av_r), mask=avatar)
        draw.ellipse([cx - av_r - 2, y0 + 72 - av_r - 2, cx + av_r + 2, y0 + 72 + av_r + 2], outline=ring_glow + (220,), width=2)
        draw.arc([cx - av_r - 2, y0 + 72 - av_r - 2, cx + av_r + 2, y0 + 72 + av_r + 2], start=200, end=320, fill=(255, 255, 255, 170), width=2)
        seat_num_str = f"#{i+1:02d}"
        _draw_badge(draw, (x0 + 8, y0 + 8, x0 + 44, y0 + 30), seat_num_str, get_font(13, bold=True), (12, 14, 22, 240), TEXT_SILVER, radius=6, outline=(255, 255, 255, 30))
        if is_host:
            _draw_badge(draw, (x1 - 54, y0 + 8, x1 - 8, y0 + 30), "★ HOST", get_font(11, bold=True), (38, 24, 48, 245), GOLD_ROYAL, radius=6, outline=GOLD_ROYAL)
        elif not is_lobby and v_count > 0:
            _draw_badge(draw, (x1 - 58, y0 + 8, x1 - 8, y0 + 30), f"🗳️{v_count}", get_font(13, bold=True), (153, 27, 27, 245), TEXT_WHITE, radius=6, outline=(239, 68, 68, 230))
        name_font = _fit_font(draw, pname, _i(card_w - 20), 16, min_size=11, bold=True)
        display_name = _fit_text_width(draw, pname, _i(card_w - 20), name_font)
        nw = draw.textlength(display_name, font=name_font)
        pw = max(_i(nw + 18), 84)
        name_bg = (32, 20, 44, 230) if is_host else (12, 14, 22, 220)
        name_border = GOLD_ROYAL if is_host else (255, 255, 255, 35)
        _draw_badge(draw, (cx - pw // 2, y0 + 130, cx + pw // 2, y0 + 154), display_name, name_font, name_bg, TEXT_GOLD if is_host else TEXT_WHITE, radius=8, outline=name_border, width=1)
        st_font = get_font(12, bold=True)
        if is_lobby:
            _draw_badge(draw, (cx - 44, y1 - 32, cx + 44, y1 - 10), "✦ SẴN SÀNG", get_font(11, bold=True), (24, 18, 38, 230), PURPLE_AMETHYST, radius=6, outline=(168, 85, 247, 120))
        elif is_alive:
            _draw_badge(draw, (cx - 38, y1 - 32, cx + 38, y1 - 10), "● SỐNG", st_font, (6, 58, 44, 235), TEXT_EMERALD, radius=6, outline=(34, 197, 94, 180))
        else:
            r_txt = "✖ TỬ NẠN" if not role_label else f"💀 {role_label[:8]}"
            _draw_badge(draw, (cx - 44, y1 - 32, cx + 44, y1 - 10), r_txt, st_font, (90, 20, 24, 235), TEXT_CRIMSON, radius=6, outline=(239, 68, 68, 180))
    else:
        _draw_luxury_panel(img, (x0, y0, x1, y1), radius=16, fill=BG_CARD_EMPTY, outline=(255, 255, 255, 18), width=1, specular_shine=False, shadow=False, corner_decor=False)
        draw.ellipse([cx - av_r, y0 + 72 - av_r, cx + av_r, y0 + 72 + av_r], outline=(255, 255, 255, 22), width=1)
        draw.ellipse([cx - av_r + 10, y0 + 72 - av_r + 10, cx + av_r - 10, y0 + 72 + av_r - 10], outline=(255, 255, 255, 14), width=1)
        efont = get_font(20, bold=True)
        draw.text((cx - 16, y0 + 72 - 20), f"#{i+1:02d}", font=efont, fill=(148, 163, 184, 80))
        tfont = get_font(13, bold=False)
        draw.text((cx - 20, y0 + 72 + 6), "TRỐNG", font=tfont, fill=(148, 163, 184, 60))
        _draw_badge(draw, (cx - 36, y1 - 32, cx + 36, y1 - 10), "✦ Trống", get_font(11, bold=False), (10, 12, 18, 180), (148, 163, 184, 75), radius=6)
def render_lobby_image(self, game):
    w, h = 1640, 900
    code = game.get("code") or "0000"
    img = _create_cinematic_background(w, h, seed=abs(hash(code)) % 1000, theme="lobby")
    draw = ImageDraw.Draw(img)
    _draw_luxury_panel(img, (22, 20, w - 22, h - 20), radius=24, fill=BG_PANEL_GLASS, outline=(230, 190, 100, 160), width=1)
    title = "🐺 SẢNH CHỜ MA SÓI"
    _draw_glowing_text(img, (58, 44), title, get_font(44, bold=True), fill=TEXT_WHITE, glow_color=GOLD_CHAMPAGNE, radius=8, alpha=160)
    sub = "✦ PHÒNG CHỜ THAM GIA TRÒ CHƠI · STEALTH LUXURY EDITION ✦"
    draw.text((60, 100), sub, font=get_font(18, bold=False), fill=TEXT_MUTED)
    n_players = len(game.get("players", []))
    b_font = get_font(20, bold=True)
    _draw_badge(draw, (w - 290, 48, w - 58, 96), f"🔑 PHÒNG: {code}", b_font, (34, 20, 48, 245), GOLD_CHAMPAGNE, radius=12, outline=GOLD_CHAMPAGNE, width=1)
    _draw_badge(draw, (w - 550, 48, w - 306, 96), f"👥 {n_players}/16 NGƯỜI", b_font, (14, 24, 42, 245), CYAN_CELESTIAL, radius=12, outline=CYAN_CELESTIAL, width=1)
    draw.line([(58, 134), (w - 58, 134)], fill=(230, 190, 100, 75), width=1)
    cols, rows = 8, 2
    grid_x0 = 48
    grid_y0 = 152
    grid_w = w - 96
    grid_h = h - grid_y0 - 90
    cell_w = grid_w / cols
    cell_h = grid_h / rows
    players = game.get("players", [])
    host_id = game.get("hostId")
    for i in range(16):
        r = i // cols
        c = i % cols
        cx = grid_x0 + c * cell_w + cell_w / 2
        cy = grid_y0 + r * cell_h + cell_h / 2
        pid = players[i] if i < len(players) else None
        is_host = (pid is not None and pid == host_id)
        _draw_player_seat(img, draw, cx, cy, cell_w, cell_h, i, pid,
                          is_alive=True, is_host=is_host, v_count=0,
                          role_label="", role_color=None,
                          self_obj=self, game=game, is_lobby=True)
    foot_y0 = h - 74
    _draw_luxury_panel(img, (58, foot_y0, w - 58, h - 26), radius=12, fill=(14, 16, 26, 245), outline=(230, 190, 100, 100), width=1, corner_decor=False, shadow=False)
    guide_text = "👉 Gõ \"tg\" để vào phòng · \"tg <mã>\" từ nhóm khác · Thả tim ❤️ vào ảnh sảnh  |  👑 Chủ phòng gõ \"batdau\" để bắt đầu"
    fdraw = ImageDraw.Draw(img)
    tw = fdraw.textlength(guide_text, font=get_font(17, bold=False))
    fdraw.text((_i((w - tw) / 2), foot_y0 + 14), guide_text, font=get_font(17, bold=False), fill=TEXT_SILVER)
    out = os.path.join(TMP_DIR, f"lobby_{game.get('code', '0000')}_{int(time.time()*1000)}.png")
    img.save(out, "PNG", optimize=True)
    return out
def _render_phase_board(self, game, phase, round_no, duration_seconds=None):
    w, h = 1640, 900
    theme = "night" if phase == "night" else "day"
    seed_val = round_no * 23 + (1 if phase == "night" else 2)
    img = _create_cinematic_background(w, h, seed=seed_val, theme=theme)
    draw = ImageDraw.Draw(img)
    frame_col = (220, 38, 38, 170) if phase == "night" else (245, 158, 11, 160)
    _draw_luxury_panel(img, (22, 20, w - 22, h - 20), radius=24, fill=BG_PANEL_GLASS, outline=frame_col, width=1)
    if phase == "night":
        title = f"🌙 ĐÊM THỨ {round_no} — HUYẾT NGUYỆT"
        title_glow = RED_BLOOD
        sub = "✦ MÀN ĐÊM BUÔNG XUỐNG · CÁC VAI TRÒ ĐÊM HÃY NHẮN RIÊNG CHO BOT ✦"
    else:
        sub_phase = game.get("daySubPhase")
        if sub_phase == "vote":
            title = f"☀️ NGÀY THỨ {round_no} — BỎ PHIẾU TREO CỔ"
            title_glow = GOLD_AMBER
            sub = "✦ HÃY CÂN NHẮC KỸ LƯỠNG VÀ GÕ !VOTE <SỐ> ĐỂ TRỪNG PHẠT ✦"
        else:
            title = f"☀️ NGÀY THỨ {round_no} — BÌNH MINH"
            title_glow = GOLD_ROYAL
            sub = "✦ DÂN LÀNG THẢO LUẬN TÌM RA CHÂN TƯỚNG BẦY SÓI ✦"
    _draw_glowing_text(img, (58, 42), title, get_font(44, bold=True), fill=TEXT_WHITE, glow_color=title_glow, radius=8, alpha=160)
    draw.text((60, 96), sub, font=get_font(18, bold=False), fill=TEXT_MUTED)
    dur = duration_seconds or (120 if phase == "night" else 90)
    timer_col = GOLD_AMBER if phase == "day" else RED_CRIMSON
    b_font = get_font(20, bold=True)
    _draw_badge(draw, (w - 280, 46, w - 58, 94), f"⏳ {dur} GIÂY", b_font, (34, 16, 26, 245), timer_col, radius=12, outline=timer_col, width=1)
    n_alive = len(game.get("alive", []))
    n_total = len(game.get("players", []))
    _draw_badge(draw, (w - 540, 46, w - 296, 94), f"👥 {n_alive}/{n_total} SỐNG", b_font, (12, 26, 38, 245), CYAN_CELESTIAL, radius=12, outline=CYAN_CELESTIAL, width=1)
    divider_y = 130
    if phase == "day":
        recent_deaths = [u for u, rd in game.get("deathRound", {}).items() if rd == round_no]
        if recent_deaths:
            d_names = []
            for u in recent_deaths:
                unm = _get_player_name(self, u, game)
                r_key = game.get("revealed", {}).get(u) or game.get("roles", {}).get(u, "dan")
                r_label = ROLES.get(r_key, {}).get("label", "Dân Làng")
                d_names.append(f"{unm} ({_strip_emoji(r_label)})")
            alert_text = f"💀 NẠN NHÂN ĐÊM QUA: {', '.join(d_names)}"
            _draw_badge(draw, (58, 132, w - 58, 174), alert_text, get_font(18, bold=True), (40, 14, 20, 240), TEXT_CRIMSON, radius=10, outline=(239, 68, 68, 180), width=1)
            divider_y = 184
        else:
            alert_text = "✨ Bình minh an lành: Không ai thiệt mạng trong đêm qua!"
            _draw_badge(draw, (58, 132, w - 58, 174), alert_text, get_font(18, bold=True), (10, 32, 24, 240), TEXT_EMERALD, radius=10, outline=(34, 197, 94, 180), width=1)
            divider_y = 184
    draw.line([(58, divider_y), (w - 58, divider_y)], fill=frame_col[:3] + (75,), width=1)
    cols, rows = 8, 2
    grid_x0 = 48
    grid_y0 = divider_y + 10
    grid_w = w - 96
    grid_h = h - grid_y0 - 86
    cell_w = grid_w / cols
    cell_h = grid_h / rows
    players = game.get("players", [])
    alive_set = set(game.get("alive", []))
    vote_counts = game.get("vote_count", {})
    revealed_map = game.get("revealed", {})
    host_id = game.get("hostId")
    for i in range(16):
        r = i // cols
        c = i % cols
        cx = grid_x0 + c * cell_w + cell_w / 2
        cy = grid_y0 + r * cell_h + cell_h / 2
        pid = players[i] if i < len(players) else None
        is_alive = (pid is not None and pid in alive_set)
        is_host = (pid is not None and pid == host_id)
        v_count = vote_counts.get(pid, 0) if (game.get("daySubPhase") == "vote") else 0
        r_label = ""
        if pid is not None and not is_alive:
            rev_role = revealed_map.get(pid) or game.get("roles", {}).get(pid)
            if rev_role:
                r_label = _strip_emoji(ROLES.get(rev_role, {}).get("label", "Dân"))
        _draw_player_seat(img, draw, cx, cy, cell_w, cell_h, i, pid,
                          is_alive=is_alive, is_host=is_host, v_count=v_count,
                          role_label=r_label, role_color=None,
                          self_obj=self, game=game, is_lobby=False)
    foot_y0 = h - 70
    _draw_luxury_panel(img, (58, foot_y0, w - 58, h - 26), radius=12, fill=(14, 16, 26, 245), outline=frame_col[:3] + (100,), width=1, corner_decor=False, shadow=False)
    guide_font = get_font(16, bold=False)
    if phase == "night":
        f_text = "!xemvai để xem thẻ bài · Người có chức năng hãy nhắn riêng cho Bot · !trogiup hướng dẫn"
    else:
        f_text = "!vote <số> để bỏ phiếu · !vote skip để bỏ qua · !xemvote xem danh sách phiếu · !xemvai xem thẻ bài"
    fdraw = ImageDraw.Draw(img)
    tw = fdraw.textlength(f_text, font=guide_font)
    fdraw.text((_i((w - tw) / 2), foot_y0 + 14), f_text, font=guide_font, fill=TEXT_SILVER)
    out = os.path.join(TMP_DIR, f"board_{phase}_r{round_no}_{int(time.time()*1000)}.png")
    img.save(out, "PNG", optimize=True)
    return out
def render_role_card(self, game, uid):
    w, h = 1440, 800
    role_key = game.get("roles", {}).get(uid, "dan")
    info = ROLES.get(role_key, {"label": "👤 Dân Làng", "team": "dan"})
    t_color = TEAM_COLOR.get(info["team"], PURPLE_AMETHYST)
    team_label = {"soi": "🐺 Phe Ma Sói", "dan": "🛡️ Phe Dân Làng", "trunglap": "⚖️ Phe Trung Lập"}.get(info["team"], "Phe Khác")
    img = _create_cinematic_background(w, h, seed=abs(hash(uid)) % 1000, theme="night" if info["team"] == "soi" else "lobby", glow_points=[((w * 0.5, h * 0.32), 360, t_color, 45)])
    draw = ImageDraw.Draw(img)
    _draw_luxury_panel(img, (22, 20, w - 22, h - 20), radius=24, fill=BG_PANEL_SOLID, outline=t_color + (180,), width=1)
    draw.text((58, 38), "✦ THẺ BÀI VAI TRÒ MA SÓI — SACRED ARCANA RELIC ✦", font=get_font(18, bold=True), fill=t_color)
    role_name = info["label"]
    _draw_glowing_text(img, (56, 66), role_name, get_font(48, bold=True), fill=TEXT_WHITE, glow_color=t_color, radius=10, alpha=170)
    _draw_badge(draw, (w - 280, 44, w - 58, 96), team_label, get_font(20, bold=True), (20, 14, 30, 245), t_color, radius=12, outline=t_color + (190,), width=1)
    draw.line([(58, 136), (w - 58, 136)], fill=t_color + (75,), width=1)
    panel_y0 = 154
    panel_h = 484
    emblem_w = 340
    _draw_luxury_panel(img, (58, panel_y0, 58 + emblem_w, panel_y0 + panel_h), radius=18, fill=(16, 14, 24, 245), outline=t_color + (140,), width=1)
    e_clean = _strip_emoji(role_name)
    e_init = e_clean[0].upper() if e_clean else "?"
    ecx, ecy = 58 + emblem_w // 2, panel_y0 + panel_h // 2 - 30
    _add_radial_glow(img, (ecx, ecy), 110, t_color, max_alpha=50)
    draw.ellipse([ecx - 90, ecy - 90, ecx + 90, ecy + 90], outline=t_color + (60,), width=1)
    draw.ellipse([ecx - 76, ecy - 76, ecx + 76, ecy + 76], outline=t_color + (140,), width=2)
    draw.ellipse([ecx - 62, ecy - 62, ecx + 62, ecy + 62], outline=t_color + (40,), width=1)
    _draw_glowing_text(img, (ecx - 36, ecy - 56), e_init, get_font(96, bold=True), fill=t_color, glow_color=t_color, radius=12, alpha=180)
    sub_role_badge = f"✦ {e_clean} ✦"
    _draw_badge(draw, (58 + 24, panel_y0 + panel_h - 64, 58 + emblem_w - 24, panel_y0 + panel_h - 22), sub_role_badge, get_font(18, bold=True), (22, 16, 32, 245), TEXT_GOLD, radius=10, outline=t_color)
    desc_x0 = 58 + emblem_w + 24
    desc_w = w - 58 - desc_x0
    _draw_luxury_panel(img, (desc_x0, panel_y0, desc_x0 + desc_w, panel_y0 + panel_h), radius=18, fill=(16, 18, 28, 240), outline=(212, 163, 89, 130), width=1)
    ddraw = ImageDraw.Draw(img)
    ddraw.text((desc_x0 + 32, panel_y0 + 24), "📜 CHI TIẾT KỸ NĂNG & NHIỆM VỤ", font=get_font(22, bold=True), fill=GOLD_CHAMPAGNE)
    ddraw.line([(desc_x0 + 32, panel_y0 + 58), (desc_x0 + desc_w - 32, panel_y0 + 58)], fill=(212, 163, 89, 60), width=1)
    guide_text = ROLE_GUIDE.get(role_key, "Không có hướng dẫn chi tiết.")
    lines = _wrap_lines(ddraw, guide_text, get_font(22, bold=False), desc_w - 64, max_lines=7)
    ly = panel_y0 + 78
    for ln in lines:
        ddraw.text((desc_x0 + 32, ly), ln, font=get_font(22, bold=False), fill=TEXT_WHITE)
        ly += 36
    ddraw.text((desc_x0 + 32, panel_y0 + panel_h - 48), "💡 Mẹo: Nhắn tin riêng cho Bot để thực hiện hành động vào ban đêm.", font=get_font(17, bold=False), fill=TEXT_MUTED)
    foot_y0 = h - 124
    _draw_luxury_panel(img, (58, foot_y0, w - 58, h - 28), radius=14, fill=(12, 14, 22, 250), outline=t_color + (140,), width=1, corner_decor=False, shadow=False)
    pname = _get_player_name(self, uid, game)
    fav = _generate_fallback_avatar(pname, 64, seed_num=1)
    img.paste(fav, (76, foot_y0 + 16), mask=fav)
    fdraw = ImageDraw.Draw(img)
    fdraw.ellipse([74, foot_y0 + 14, 142, foot_y0 + 82], outline=t_color + (220,), width=2)
    fdraw.text((158, foot_y0 + 18), pname, font=get_font(24, bold=True), fill=TEXT_WHITE)
    fdraw.text((160, foot_y0 + 52), f"Ghế số #{game.get('players', []).index(uid)+1 if uid in game.get('players',[]) else 1:02d}  ·  Mã phòng: {game.get('code', '0000')}  ·  🔒 Giữ bí mật vai trò của bạn!", font=get_font(17, bold=False), fill=TEXT_MUTED)
    out = os.path.join(TMP_DIR, f"role_card_{uid}_{int(time.time()*1000)}.png")
    img.save(out, "PNG", optimize=True)
    return out
def render_vote_tally_image(self, game):
    w, h = 1640, 900
    img = _create_cinematic_background(w, h, seed=99, theme="day")
    draw = ImageDraw.Draw(img)
    _draw_luxury_panel(img, (22, 20, w - 22, h - 20), radius=24, fill=BG_PANEL_GLASS, outline=(230, 190, 100, 160), width=1)
    _draw_glowing_text(img, (58, 44), "🗳️ BẢNG TỔNG KẾT PHIẾU BẦU", get_font(44, bold=True), fill=TEXT_WHITE, glow_color=GOLD_CHAMPAGNE, radius=8, alpha=160)
    draw.text((60, 100), f"✦ KẾT QUẢ BỎ PHIẾU NGÀY THỨ {game.get('day', 1)} — DÂN LÀNG ĐÃ LÊN TIẾNG ✦", font=get_font(18, bold=False), fill=TEXT_MUTED)
    draw.line([(58, 138), (w - 58, 138)], fill=(230, 190, 100, 75), width=1)
    tally = {}
    for v, t in game.get("votes", {}).items():
        tally.setdefault(t, []).append(v)
    sorted_t = sorted(tally.items(), key=lambda x: -len(x[1]))
    y = 160
    rank = 1
    rank_colors = [GOLD_ROYAL, SILVER_PLATINUM, (205, 127, 50), PURPLE_AMETHYST, TEXT_MUTED]
    total_votes = sum(len(v) for v in tally.values()) or 1
    if not sorted_t:
        _draw_badge(draw, (58, 260, w - 58, 360), "Chưa có phiếu bầu nào được ghi nhận!", get_font(24, bold=True), (20, 14, 30, 230), TEXT_MUTED, radius=16)
    else:
        for target, voters in sorted_t[:5]:
            card_h = 116
            r_col = rank_colors[min(rank - 1, len(rank_colors) - 1)]
            card_outline = (239, 68, 68, 190) if rank == 1 else (212, 163, 89, 130)
            _draw_luxury_panel(img, (58, y, w - 58, y + card_h), radius=16, fill=(18, 20, 30, 240), outline=card_outline, width=1, shadow=True)
            cdraw = ImageDraw.Draw(img)
            _draw_badge(cdraw, (76, y + 26, 140, y + 90), f"#{rank}", get_font(26, bold=True), (32, 18, 48, 245), r_col, radius=12, outline=r_col, width=1)
            tname = _get_player_name(self, target, game)
            fav = _generate_fallback_avatar(tname, 64, seed_num=rank)
            img.paste(fav, (156, y + 26), mask=fav)
            cdraw.ellipse([154, y + 24, 222, y + 92], outline=card_outline, width=1)
            t_num = game.get("players", []).index(target) + 1 if target in game.get("players", []) else 1
            cdraw.text((236, y + 24), f"{tname} (Ghế #{t_num:02d})", font=get_font(24, bold=True), fill=TEXT_WHITE)
            bar_x0 = 236
            bar_y0 = y + 58
            bar_w = w - 58 - 280 - bar_x0
            bar_h = 14
            cdraw.rounded_rectangle([bar_x0, bar_y0, bar_x0 + bar_w, bar_y0 + bar_h], radius=6, fill=(10, 12, 18, 230), outline=(255, 255, 255, 25), width=1)
            fill_w = max(10, int(bar_w * (len(voters) / total_votes)))
            bar_color = RED_CRIMSON if rank == 1 else GOLD_AMBER
            cdraw.rounded_rectangle([bar_x0, bar_y0, bar_x0 + fill_w, bar_y0 + bar_h], radius=6, fill=bar_color)
            v_list = ", ".join(f"#{game.get('players',[]).index(v)+1:02d}" if v in game.get('players',[]) else str(v) for v in voters)
            cdraw.text((236, y + 80), f"Bị bầu bởi: {v_list}", font=get_font(17, bold=False), fill=TEXT_MUTED)
            p_badge_col = (153, 27, 27, 245) if rank == 1 else (32, 18, 48, 245)
            p_border = (239, 68, 68, 220) if rank == 1 else GOLD_CHAMPAGNE
            _draw_badge(cdraw, (w - 260, y + 32, w - 78, y + 84), f"🗳️ {len(voters)} Phiếu", get_font(22, bold=True), p_badge_col, TEXT_WHITE, radius=12, outline=p_border, width=1)
            y += card_h + 16
            rank += 1
        foot_y0 = h - 70
        _draw_luxury_panel(img, (58, foot_y0, w - 58, h - 26), radius=12, fill=(14, 16, 26, 245), outline=(230, 190, 100, 100), width=1, corner_decor=False, shadow=False)
        t_info = f"⚖️ Tổng số phiếu đã bầu: {total_votes}  ·  Người nhận nhiều phiếu nhất sẽ bị xử tử khi kết thúc ngày"
        fdraw = ImageDraw.Draw(img)
        tw = fdraw.textlength(t_info, font=get_font(16, bold=False))
        fdraw.text((_i((w - tw) / 2), foot_y0 + 14), t_info, font=get_font(16, bold=False), fill=TEXT_SILVER)
    out = os.path.join(TMP_DIR, f"vote_tally_r{game.get('day', 1)}_{int(time.time()*1000)}.png")
    img.save(out, "PNG", optimize=True)
    return out
def render_final_result(self, game, winner_team):
    w, h = 1640, 900
    w_color = TEAM_COLOR.get(winner_team, GOLD_ROYAL)
    img = _create_cinematic_background(w, h, seed=777, theme="victory", glow_points=[((w * 0.5, h * 0.28), 440, w_color, 65)])
    draw = ImageDraw.Draw(img)
    _draw_luxury_panel(img, (22, 20, w - 22, h - 20), radius=24, fill=BG_PANEL_GLASS, outline=w_color + (190,), width=1)
    _draw_glowing_text(img, (58, 44), "🏆 KẾT THÚC VÁN ĐẤU — TỔNG KẾT", get_font(46, bold=True), fill=TEXT_WHITE, glow_color=w_color, radius=10, alpha=180)
    team_names = {"soi": "PHE MA SÓI", "dan": "PHE DÂN LÀNG", "trunglap": "PHE TRUNG LẬP"}
    w_msg = f"✦ CHIẾN THẮNG HUY HOÀNG THUỘC VỀ {team_names.get(winner_team, winner_team.upper())} ✦"
    draw.text((60, 104), w_msg, font=get_font(22, bold=True), fill=w_color)
    draw.line([(58, 146), (w - 58, 146)], fill=w_color + (80,), width=1)
    cols, rows = 8, 2
    grid_x0 = 48
    grid_y0 = 162
    grid_w = w - 96
    grid_h = h - grid_y0 - 70
    cell_w = grid_w / cols
    cell_h = grid_h / rows
    players = game.get("players", [])
    alive_set = set(game.get("alive", []))
    roles_map = game.get("roles", {})
    host_id = game.get("hostId")
    for i in range(16):
        r = i // cols
        c = i % cols
        cx = grid_x0 + c * cell_w + cell_w / 2
        cy = grid_y0 + r * cell_h + cell_h / 2
        pid = players[i] if i < len(players) else None
        is_alive = (pid is not None and pid in alive_set)
        is_host = (pid is not None and pid == host_id)
        r_label = ""
        r_col = None
        if pid is not None:
            r_key = roles_map.get(pid, "dan")
            r_info = ROLES.get(r_key, {"label": "Dân Làng", "team": "dan"})
            r_label = _strip_emoji(r_info["label"])
            r_col = TEAM_COLOR.get(r_info["team"], CYAN_CELESTIAL)
        _draw_player_seat(img, draw, cx, cy, cell_w, cell_h, i, pid,
                          is_alive=is_alive, is_host=is_host, v_count=0,
                          role_label=r_label, role_color=r_col,
                          self_obj=self, game=game, is_lobby=False)
    out = os.path.join(TMP_DIR, f"final_result_{int(time.time()*1000)}.png")
    img.save(out, "PNG", optimize=True)
    return out
def render_leaderboard(self, stats):
    w, h = 1640, 900
    img = _create_cinematic_background(w, h, seed=888, theme="victory", glow_points=[((w * 0.5, h * 0.25), 450, GOLD_ROYAL, 55)])
    draw = ImageDraw.Draw(img)
    _draw_luxury_panel(img, (22, 20, w - 22, h - 20), radius=24, fill=BG_PANEL_GLASS, outline=GOLD_ROYAL + (190,), width=1)
    _draw_glowing_text(img, (58, 44), "🏆 BẢNG VINH DANH MA SÓI", get_font(46, bold=True), fill=TEXT_WHITE, glow_color=GOLD_ROYAL, radius=10, alpha=180)
    draw.text((60, 104), "✦ TOP CAO THỦ MA SÓI CHIẾN TÍCH LẪY LỪNG ✦", font=get_font(20, bold=False), fill=TEXT_MUTED)
    draw.line([(58, 144), (w - 58, 144)], fill=GOLD_ROYAL + (80,), width=1)
    rank_colors = [GOLD_ROYAL, SILVER_PLATINUM, (205, 127, 50), PURPLE_AMETHYST, TEXT_MUTED]
    y = 166
    if not stats or not isinstance(stats, list):
        _draw_badge(draw, (58, 260, w - 58, 340), "Chưa có dữ liệu bảng xếp hạng!", get_font(24, bold=True), (20, 14, 32, 230), TEXT_MUTED, radius=14)
    else:
        for idx, row in enumerate(stats[:5], 1):
            card_h = 108
            r_col = rank_colors[min(idx - 1, len(rank_colors) - 1)]
            _draw_luxury_panel(img, (58, y, w - 58, y + card_h), radius=16, fill=(18, 20, 30, 240), outline=r_col + (140,), width=1, shadow=True)
            cdraw = ImageDraw.Draw(img)
            _draw_badge(cdraw, (76, y + 26, 140, y + 82), f"#{idx}", get_font(26, bold=True), (36, 18, 54, 245), r_col, radius=12, outline=r_col, width=1)
            name = row.get("name", f"Người chơi {idx}")
            wins = row.get("wins", 0)
            total = row.get("total", 0)
            winrate = (wins / total * 100) if total > 0 else 0
            cdraw.text((160, y + 24), name, font=get_font(26, bold=True), fill=TEXT_WHITE)
            cdraw.text((162, y + 64), f"Thắng: {wins}/{total} trận ({winrate:.1f}%)", font=get_font(19, bold=False), fill=TEXT_MUTED)
            _draw_badge(cdraw, (w - 260, y + 26, w - 76, y + 82), f"⭐ {wins} Win", get_font(22, bold=True), (36, 18, 54, 245), GOLD_ROYAL, radius=12, outline=GOLD_ROYAL, width=1)
            y += card_h + 16
    out = os.path.join(TMP_DIR, f"leaderboard_{int(time.time()*1000)}.png")
    img.save(out, "PNG", optimize=True)
    return out
def render_night_board(self, game, round_no, duration_seconds=120):
    return _render_phase_board(self, game, "night", round_no, duration_seconds)
def render_day_board(self, game, round_no, duration_seconds=90):
    return _render_phase_board(self, game, "day", round_no, duration_seconds)
def render_result_board(self, game, phase_type, deaths=None):
    return _render_phase_board(self, game, phase_type, game.get("day", 1))
def masoiTestCommand(self, message, data, userId, threadId, type):
    try:
        self.replyMessage(Message(text="🎨 Đang khởi tạo và render toàn bộ 8 ảnh mẫu giao diện Ma Sói Dark Fantasy Cinematic Premium... Vui lòng đợi trong giây lát!"), data, threadId, type)
    except Exception:
        pass
    demo_players = []
    try:
        if type == ThreadType.GROUP and hasattr(self, "fetchGroupInfo"):
            ginfo = self.fetchGroupInfo(threadId)
            grid_members = getattr(ginfo, "grid_members", None) or getattr(ginfo, "members", None)
            if isinstance(grid_members, list) and grid_members:
                for m in grid_members:
                    mid = str(m.get("id") or m.get("userId") or m.get("uid") or "")
                    if mid and mid not in demo_players:
                        demo_players.append(mid)
    except Exception:
        pass
    mock_names = [
        "Hoàng Long", "Bảo Trâm", "Quốc Bảo", "Khánh Linh",
        "Gia Huy", "Minh Anh", "Thanh Trúc", "Đức Anh",
        "Thu Hà", "Tuấn Kiệt", "Mai Anh", "Hải Đăng",
        "Hương Giang", "Việt Dũng", "Ngọc Diệp", "Quang Minh"
    ]
    mock_name_map = {}
    while len(demo_players) < 16:
        idx = len(demo_players)
        fake_id = f"demo_user_{idx+1}"
        demo_players.append(fake_id)
        mock_name_map[fake_id] = mock_names[idx % len(mock_names)]
    demo_players = demo_players[:16]
    for i, pid in enumerate(demo_players):
        if pid not in mock_name_map:
            try:
                nm = self.userName(pid)
                if nm and str(nm) != str(pid):
                    mock_name_map[pid] = str(nm)
                else:
                    mock_name_map[pid] = mock_names[i]
            except Exception:
                mock_name_map[pid] = mock_names[i]
    sample_roles = {
        demo_players[0]: "soiDauDan",
        demo_players[1]: "tientri",
        demo_players[2]: "baove",
        demo_players[3]: "phuthuy",
        demo_players[4]: "soi",
        demo_players[5]: "thosan",
        demo_players[6]: "gialang",
        demo_players[7]: "cupid",
        demo_players[8]: "he",
        demo_players[9]: "soilua",
        demo_players[10]: "thoisao",
        demo_players[11]: "dan",
        demo_players[12]: "dan",
        demo_players[13]: "satnhanhangloa",
        demo_players[14]: "soitientri",
        demo_players[15]: "dan",
    }
    g_lobby = {
        "state": "lobby",
        "hostId": demo_players[0],
        "code": "8899",
        "players": demo_players[:11],
        "_mock_names": mock_name_map,
    }
    try:
        p1 = render_lobby_image(self, g_lobby)
        _send_temp_image(self, p1, threadId, type, text="[TEST 1/8] 🐺 SẢNH CHỜ MA SÓI (Lobby Screen)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 1 (Lobby) error: {e}")
    g_night = {
        "state": "playing",
        "hostId": demo_players[0],
        "code": "8899",
        "players": demo_players,
        "roles": sample_roles,
        "alive": [demo_players[i] for i in range(16) if i not in (3, 7, 10, 13)],
        "phase": "night",
        "day": 1,
        "deathRound": {demo_players[3]: 1, demo_players[7]: 1, demo_players[10]: 1, demo_players[13]: 1},
        "revealed": {demo_players[3]: "phuthuy", demo_players[7]: "cupid", demo_players[10]: "thoisao", demo_players[13]: "satnhanhangloa"},
        "_mock_names": mock_name_map,
    }
    try:
        p2 = render_night_board(self, g_night, 1, 120)
        _send_temp_image(self, p2, threadId, type, text="[TEST 2/8] 🌙 BẢNG PHA ĐÊM — HUYẾT NGUYỆT (Night Phase Board)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 2 (Night Board) error: {e}")
    g_day_discuss = {
        "state": "playing",
        "hostId": demo_players[0],
        "code": "8899",
        "players": demo_players,
        "roles": sample_roles,
        "alive": [demo_players[i] for i in range(16) if i not in (3, 7, 10, 13)],
        "phase": "day",
        "daySubPhase": "discuss",
        "day": 2,
        "deathRound": {demo_players[3]: 2, demo_players[7]: 2, demo_players[10]: 1, demo_players[13]: 1},
        "revealed": {demo_players[3]: "phuthuy", demo_players[7]: "cupid", demo_players[10]: "thoisao", demo_players[13]: "satnhanhangloa"},
        "_mock_names": mock_name_map,
    }
    try:
        p3 = render_day_board(self, g_day_discuss, 2, 90)
        _send_temp_image(self, p3, threadId, type, text="[TEST 3/8] ☀️ BẢNG PHA NGÀY — BÌNH MINH & THẢO LUẬN (Day Discuss Board)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 3 (Day Discuss) error: {e}")
    g_day_vote = {
        "state": "playing",
        "hostId": demo_players[0],
        "code": "8899",
        "players": demo_players,
        "roles": sample_roles,
        "alive": [demo_players[i] for i in range(16) if i not in (3, 7, 10, 13)],
        "phase": "day",
        "daySubPhase": "vote",
        "day": 2,
        "vote_count": {demo_players[4]: 5, demo_players[0]: 3, demo_players[14]: 2, demo_players[8]: 1},
        "_mock_names": mock_name_map,
    }
    try:
        p4 = render_day_board(self, g_day_vote, 2, 60)
        _send_temp_image(self, p4, threadId, type, text="[TEST 4/8] 🗳️ BẢNG PHA NGÀY — BỎ PHIẾU TREO CỔ (Day Vote Board)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 4 (Day Vote) error: {e}")
    try:
        p5 = render_role_card(self, g_night, demo_players[0])
        _send_temp_image(self, p5, threadId, type, text="[TEST 5/8] 🎴 THẺ BÀI VAI TRÒ — PHE MA SÓI (Role Card: Sói Đầu Đàn)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 5 (Role Card Wolf) error: {e}")
    try:
        p6 = render_role_card(self, g_night, demo_players[1])
        _send_temp_image(self, p6, threadId, type, text="[TEST 6/8] 🎴 THẺ BÀI VAI TRÒ — PHE DÂN LÀNG (Role Card: Tiên Tri)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 6 (Role Card Villager) error: {e}")
    g_vote_tally = {
        "state": "playing",
        "players": demo_players,
        "day": 2,
        "votes": {
            demo_players[1]: demo_players[4],
            demo_players[2]: demo_players[4],
            demo_players[5]: demo_players[4],
            demo_players[6]: demo_players[4],
            demo_players[11]: demo_players[4],
            demo_players[4]: demo_players[0],
            demo_players[14]: demo_players[0],
            demo_players[15]: demo_players[0],
            demo_players[0]: demo_players[14],
            demo_players[9]: demo_players[14],
            demo_players[12]: demo_players[8],
        },
        "_mock_names": mock_name_map,
    }
    try:
        p7 = render_vote_tally_image(self, g_vote_tally)
        _send_temp_image(self, p7, threadId, type, text="[TEST 7/8] 📊 BẢNG TỔNG KẾT PHIẾU BẦU (Vote Tally Hierarchy)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 7 (Vote Tally) error: {e}")
    g_final = {
        "state": "ended",
        "hostId": demo_players[0],
        "players": demo_players,
        "roles": sample_roles,
        "alive": [demo_players[1], demo_players[2], demo_players[5], demo_players[6], demo_players[11], demo_players[12], demo_players[15]],
        "revealed": sample_roles,
        "day": 4,
        "_mock_names": mock_name_map,
    }
    try:
        p8 = render_final_result(self, g_final, "dan")
        _send_temp_image(self, p8, threadId, type, text="[TEST 8/8] 🏆 BẢNG TỔNG KẾT VÁN ĐẤU & CHIẾN THẮNG (Final Cinematic Victory Screen)")
    except Exception as e:
        print(f"[MASOI ERROR] Test 8 (Final Result) error: {e}")
MASOI_REACT_ICONS = {
    "/-heart", "❤️", "😍", "👍", "/-strong",
    "/-like",  "🔥", "😆", "💕", "🥰",
}
def masoi_react_join(self, data, userId, threadId, type):
    if type != ThreadType.GROUP:
        return
    content = getattr(data, "content", None)
    if not isinstance(content, dict):
        content = {}
    rIcon = content.get("rIcon") or getattr(data, "rIcon", "") or ""
    rMsg  = content.get("rMsg") or getattr(data, "rMsg", None) or []
    if rIcon not in MASOI_REACT_ICONS:
        return
    if not rMsg:
        return
    msg_obj  = rMsg[0] if isinstance(rMsg, list) else rMsg
    if not isinstance(msg_obj, dict):
        msg_obj = getattr(msg_obj, "__dict__", {})
    react_to_msg_id = str(msg_obj.get("msgId") or msg_obj.get("cliMsgId") or "")
    if not react_to_msg_id:
        return
    try:
        games = load_games()
        gkey  = str(threadId)
        g     = games.get(gkey)
        if not g or g.get("state") != "lobby":
            return
        valid_ids = set(g.get("lobbyMsgIds") or [])
        legacy_id = str(g.get("lobbyMsgId") or "")
        if legacy_id:
            valid_ids.add(legacy_id)
        if not valid_ids or react_to_msg_id not in valid_ids:
            return
        uid = str(userId)
        if uid in g["players"]:
            return
        if len(g["players"]) >= 16:
            return
        g["players"].append(uid)
        save_games(games)
        try:
            _send_lobby(self, threadId, type, g)
        except Exception:
            pass
        try:
            self.sendReaction(data, "✅", threadId, type, 100000000)
        except Exception:
            pass
    except Exception:
        pass
MENU_AUTO_DELETE_SECONDS = 60
def _build_role_guide_text():
    order   = ["soi", "dan", "trunglap"]
    headers = {
        "soi":      "PHE SÓI",
        "dan":      "PHE DÂN LÀNG",
        "trunglap": "TRUNG LẬP",
    }
    lines = []
    for team in order:
        keys = [k for k, v in ROLES.items() if v["team"] == team]
        lines.append(f"{headers[team]} ({len(keys)}):")
        for k in keys:
            label = _strip_emoji(ROLES[k]["label"])
            guide = ROLE_GUIDE.get(k, "")
            lines.append(f"- {label}: {guide}" if guide else f"- {label}")
        lines.append("")
    return "\n".join(lines).rstrip()
def _split_in_two(text, target_ratio=0.5):
    target = int(len(text) * target_ratio)
    nl_positions = [i for i, c in enumerate(text) if c == "\n"]
    if not nl_positions:
        return text, ""
    split_at = min(nl_positions, key=lambda i: abs(i - target))
    return text[:split_at].rstrip("\n"), text[split_at:].lstrip("\n")
def masoiMenu(self, message, data, userId, threadId, type):
    full_text = (
        "MA SÓI — HƯỚNG DẪN ĐẦY ĐỦ\n"
        "\n"
        "CÁCH CHƠI:\n"
        "- Tạo phòng: !tp / !taophong\n"
        "- Tham gia: !tg <mã> / !thamgia <mã> (hoặc thả tim vào tin sảnh chờ)\n"
        "- Xem danh sách phòng đang mở: !list\n"
        "- Chủ phòng bắt đầu ván: !batdau\n"
        "- Xem lại phòng (ảnh): !check / !tphong\n"
        "- Ban đêm: bot khoá chat nhóm, ai có kỹ năng nhắn riêng cho bot theo đúng\n"
        "  hướng dẫn vai của mình (xem mục Chức Năng Từng Vai bên dưới)\n"
        "- Ban ngày: thảo luận rồi bỏ phiếu bằng !vote <số>, hoặc !vote skip\n"
        "- Người chết bị mute, không thảo luận/vote tiếp được nữa\n"
        "\n"
        "ĐIỀU KIỆN THẮNG:\n"
        "- Phe Dân Làng thắng khi loại hết toàn bộ Phe Sói\n"
        "- Phe Sói thắng khi số Sói ≥ số Dân còn sống\n"
        "- Trung Lập: MỖI vai có điều kiện thắng RIÊNG, không theo phe\n"
        "  (chi tiết từng vai bên dưới)\n"
        "\n"
        "LỆNH KHÁC:\n"
        "- Xem đúng vai của mình: !xemvai / !showrole\n"
        "- Xem chi tiết phiếu bầu: !xemvote (text) / !xemvotall (ảnh)\n"
        "- Rời phòng: !roiphong / !roi\n"
        "- Huỷ phòng (chủ phòng): !huy\n"
        "- Xem lại hướng dẫn này: !ms\n"
        "\n"
        "CHỨC NĂNG TỪNG VAI:\n"
        "\n"
        + _build_role_guide_text()
    )
    chunk1, chunk2 = _split_in_two(full_text)
    for txt in (chunk1, chunk2):
        if not txt:
            continue
        sent = self.replyMessage(_bold_message(txt), data, threadId, type)
        try:
            msg_id = str(getattr(sent, "msgId", None) or getattr(sent, "clientId", None) or "")
            if msg_id:
                _schedule_delete_message(self, threadId, type, msg_id, MENU_AUTO_DELETE_SECONDS)
        except Exception:
            pass
dependencies = {
    "name": "masoi",
    "permission": PermissionLevel.USER.value,
    "cooldown": 0,
    "description": "Game Ma Sói: tạo phòng riêng, chia vai qua tin nhắn riêng, chu kỳ ngày/đêm, bỏ phiếu",
    "alias": [
        "ms", "crt", "masoi",
        "tp", "taophong", "tg", "thamgia", "list", "xoaphong", "batdau",
        "duyet", "roiphong", "roi", "tinhtao", "showrole", "xemvai",
        "cuu", "soi", "giet", "baove", "ghepdoi", "can", "doc",
        "gietsoi", "giettrang", "soisoi", "mehoac", "thoisao2",
        "tuygiet", "amsat", "vote", "dieutra", "xemvote", "xemvotall",
        "check", "tphong", "trogiup", "huy", "test",
    ],
    "main": masoiCommand,
}