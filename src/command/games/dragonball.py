from app.core.index import *
import os
import json
import time
import random
import re
import threading
import tempfile
DATA_DIR = "data/dragonball"
DIV = "· · ·"
PREFIX_ALIASES = ("db", "dragonball")
def _cc(self):
    try:
        return self.getPrefix() if hasattr(self, "getPrefix") else "db"
    except Exception:
        return "db"
COL_GOLD = "f7b503"
COL_ZENI = "6be675"
COL_CYAN = "3fe0ff"
COL_RED = "ff4d4d"
COL_GREEN = "2ecc71"
COL_PURPLE = "b06cff"
COL_ORANGE = "ff8c3f"
COL_GREY = "9aa0ae"
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def _rich_style_tag(style):
    if not style:
        return None
    if style == "b":
        return "b,f_12"
    if style.endswith(",b"):
        return f"{style[:-2]},b,f_12"
    return f"{style},f_12"
_MARKUP_RE = re.compile(r'\*\*(.+?)\*\*|\[\[c:([0-9a-fA-F]{6})(,b)?\]\](.*?)\[\[/\]\]', re.DOTALL)
def _parse_markup(text):
    parts, pos = [], 0
    for m in _MARKUP_RE.finditer(text):
        if m.start() > pos:
            parts.append((text[pos:m.start()], None))
        if m.group(1) is not None:
            parts.append((m.group(1), "b"))
        else:
            color = m.group(2)
            bold = bool(m.group(3))
            parts.append((m.group(4), f"{color},b" if bold else color))
        pos = m.end()
    if pos < len(text):
        parts.append((text[pos:], None))
    return parts
def _reply_rich(self, data, userId, threadId, type, parts):
    cursor, styles, out = 0, [], []
    for text, style in parts:
        tag = _rich_style_tag(style)
        if tag:
            styles.append({"start": cursor, "len": _dem_utf16(text), "st": tag})
        out.append(text)
        cursor += _dem_utf16(text)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.replyMessage(msg, data, threadId, type)
def _send(self, data, userId, threadId, type, emoji, title, body_markup, userId2=None):
    full_markup = f"**{emoji} {title}**\n{DIV}\n{body_markup}\n{DIV}"
    _reply_rich(self, data, userId, threadId, type, _parse_markup(full_markup))
def _msg_box(title_emoji, title, body):
    return f"{title_emoji} {title}\n{DIV}\n{body}\n{DIV}"
_PLAYER_LOCKS = {}
_PLAYER_LOCKS_GUARD = threading.Lock()
def _player_lock(uid):
    with _PLAYER_LOCKS_GUARD:
        lock = _PLAYER_LOCKS.get(uid)
        if lock is None:
            lock = threading.Lock()
            _PLAYER_LOCKS[uid] = lock
        return lock
def _path_player(uid):
    return os.path.join(DATA_DIR, "players", f"{uid}.json")
def _load_player(uid):
    lock = _player_lock(uid)
    with lock:
        path = _path_player(uid)
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return None
        except Exception:
            bak_path = path + ".bak"
            try:
                with open(bak_path, "r", encoding="utf-8") as f:
                    recovered = json.load(f)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(recovered, f, ensure_ascii=False, indent=2)
                return recovered
            except Exception:
                return None
def _save_player(uid, data):
    lock = _player_lock(uid)
    with lock:
        path = _path_player(uid)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if os.path.exists(path):
            try:
                bak_path = path + ".bak"
                with open(path, "r", encoding="utf-8") as f_old:
                    old_raw = f_old.read()
                with open(bak_path, "w", encoding="utf-8") as f_bak:
                    f_bak.write(old_raw)
            except Exception:
                pass
        dir_name = os.path.dirname(path) or "."
        fd, tmp_path = tempfile.mkstemp(prefix=".db_player_", suffix=".tmp", dir=dir_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, path)
        except Exception:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            raise
_NUM_SUFFIXES = [
    (1_000_000_000_000_000, "Q"),
    (1_000_000_000_000, "T"),
    (1_000_000_000, "B"),
    (1_000_000, "M"),
    (1_000, "K"),
]
def _format_num(n):
    try:
        n = float(n)
    except Exception:
        return str(n)
    neg = n < 0
    n = abs(n)
    for threshold, suffix in _NUM_SUFFIXES:
        if n >= threshold:
            val = n / threshold
            s = f"{val:.2f}".rstrip("0").rstrip(".")
            return f"{'-' if neg else ''}{s}{suffix}"
    if n == int(n):
        return f"{'-' if neg else ''}{int(n)}"
    return f"{'-' if neg else ''}{n:.1f}"
RACES = {
    "saiyan": {
        "name": "Saiyan",
        "emoji": "🔥",
        "desc": "Sức mạnh tăng vọt sau mỗi trận cận tử (Zenkai Boost), sở hữu nhiều bậc Super Saiyan.",
        "base_mult": 1.15,
        "growth": 12,
        "zenkai": True,
        "forms": [
            {"key": "kaioken_s",    "name": "Kaioken",                    "unlock_power": 2_000,              "mult": 4},
            {"key": "ssj",          "name": "Super Saiyan",               "unlock_power": 5_000,              "mult": 10},
            {"key": "mssj",         "name": "Full Power Super Saiyan",    "unlock_power": 20_000,             "mult": 15},
            {"key": "ssj2",         "name": "Super Saiyan 2",             "unlock_power": 50_000,             "mult": 25},
            {"key": "ssj3",         "name": "Super Saiyan 3",             "unlock_power": 500_000,            "mult": 50},
            {"key": "ssg",          "name": "Super Saiyan God",           "unlock_power": 5_000_000,          "mult": 100},
            {"key": "golden_ape",   "name": "Golden Great Ape",           "unlock_power": 15_000_000,         "mult": 150},
            {"key": "ssj4",         "name": "Super Saiyan 4",             "unlock_power": 30_000_000,         "mult": 200},
            {"key": "fpssj4",       "name": "Full Power Super Saiyan 4",  "unlock_power": 45_000_000,         "mult": 230},
            {"key": "ssb",          "name": "Super Saiyan Blue",          "unlock_power": 50_000_000,         "mult": 250},
            {"key": "blue_kaioken", "name": "Blue Kaioken",               "unlock_power": 300_000_000,        "mult": 400},
            {"key": "ui_sign",      "name": "Ultra Instinct Sign",        "unlock_power": 2_000_000_000,      "mult": 700},
            {"key": "mui",          "name": "Mastered Ultra Instinct",    "unlock_power": 20_000_000_000,     "mult": 1000},
            {"key": "tui",          "name": "True Ultra Instinct",        "unlock_power": 200_000_000_000,    "mult": 2000},
        ],
    },
    "human": {
        "name": "Human",
        "emoji": "🥋",
        "desc": "Kiểm soát KI cực tốt, tốc độ cao, học kỹ năng nhanh hơn các chủng tộc khác.",
        "base_mult": 0.9,
        "growth": 8,
        "zenkai": False,
        "forms": [
            {"key": "kaioken_h", "name": "Kaioken", "unlock_power": 20_000, "mult": 6},
            {"key": "god_ki",    "name": "Thần Khí Giác Ngộ", "unlock_power": 8_000_000, "mult": 60},
        ],
        "skills_bonus": ["Kamehameha", "Taiyoken", "Kienzan", "After Image"],
    },
    "namekian": {
        "name": "Namekian",
        "emoji": "🌱",
        "desc": "Hồi phục vượt trội, có thể tái sinh chi thể, phòng thủ rất cao.",
        "base_mult": 1.0,
        "growth": 10,
        "zenkai": False,
        "regen": True,
        "forms": [
            {"key": "giant",  "name": "Namekian Khổng Lồ", "unlock_power": 15_000, "mult": 8},
            {"key": "orange", "name": "Orange Namekian",   "unlock_power": 10_000_000, "mult": 80},
            {"key": "giant_orange", "name": "Giant Orange Namekian", "unlock_power": 40_000_000, "mult": 160},
        ],
        "fusion": ["Nail Fusion", "Piccolo Fusion", "Orange Namekian"],
    },
    "frieza_race": {
        "name": "Frieza Race",
        "emoji": "☠️",
        "desc": "Ẩn giấu sức mạnh thật sau nhiều lớp biến hình, càng lột xác càng mạnh.",
        "base_mult": 1.2,
        "growth": 11,
        "zenkai": False,
        "forms": [
            {"key": "form1",  "name": "Form 1",       "unlock_power": 3_000,       "mult": 4},
            {"key": "form2",  "name": "Form 2",       "unlock_power": 15_000,      "mult": 9},
            {"key": "form3",  "name": "Form 3",       "unlock_power": 80_000,      "mult": 18},
            {"key": "final",  "name": "Final Form",   "unlock_power": 400_000,     "mult": 35},
            {"key": "full",   "name": "100% Power",   "unlock_power": 3_000_000,   "mult": 90},
            {"key": "golden", "name": "Golden Form",  "unlock_power": 60_000_000,  "mult": 300},
            {"key": "true_golden", "name": "True Golden Frieza", "unlock_power": 200_000_000, "mult": 450},
            {"key": "black",  "name": "Black Form",   "unlock_power": 1_000_000_000, "mult": 600},
        ],
    },
    "android": {
        "name": "Android",
        "emoji": "🤖",
        "desc": "Nguồn năng lượng nhân tạo gần như vô hạn, không hao KI khi dùng chiêu.",
        "base_mult": 1.1,
        "growth": 13,
        "zenkai": False,
        "infinite_ki": True,
        "forms": [
            {"key": "absorb", "name": "Hấp Thụ Năng Lượng", "unlock_power": 200_000, "mult": 20},
            {"key": "perfect", "name": "Trạng Thái Hoàn Hảo", "unlock_power": 20_000_000, "mult": 150},
        ],
    },
    "majin": {
        "name": "Majin",
        "emoji": "🍬",
        "desc": "Tái tạo cơ thể gần như bất tử, có thể hấp thụ đối thủ để mạnh lên.",
        "base_mult": 1.05,
        "growth": 10,
        "zenkai": False,
        "regen": True,
        "forms": [
            {"key": "fat",  "name": "Majin Béo",     "unlock_power": 10_000,     "mult": 7},
            {"key": "evil", "name": "Majin Ác",      "unlock_power": 300_000,    "mult": 40},
            {"key": "super_buu", "name": "Super Buu", "unlock_power": 3_000_000, "mult": 90},
            {"key": "kid",  "name": "Majin Nguyên Thuỷ", "unlock_power": 15_000_000, "mult": 180},
        ],
        "skills_bonus": ["Regeneration", "Absorption", "Candy Beam"],
    },
    "kaioshin": {
        "name": "Kaioshin",
        "emoji": "⚡",
        "desc": "Huyết mạch thần thánh, thao túng thời gian và không gian ở cấp cao nhất.",
        "base_mult": 1.3,
        "growth": 15,
        "zenkai": False,
        "forms": [
            {"key": "awaken", "name": "Thần Thức Giác Ngộ", "unlock_power": 1_000_000, "mult": 70},
            {"key": "divine", "name": "Thần Lực Tối Thượng", "unlock_power": 100_000_000, "mult": 400},
        ],
        "skills_bonus": ["Kai Kai", "Divine Power", "Time Control"],
    },
}
for _k in RACES:
    RACES[_k]["tier"] = "legendary"
_FLAVOR_DATA = [
    ("yardrat", "Yardrat", "🌌", "Bộ tộc ẩn dật giỏi khoa học phi thân, sư tổ của Dịch Chuyển Tức Thời.", 0.95, 9, "rare", None),
    ("metamoran", "Metamoran", "🤝", "Chủng tộc ôn hoà sống hoà bình, tổ sư của thuật Hợp Thể huyền thoại.", 0.85, 8, "common", None),
    ("konatsian", "Konatsu", "🍃", "Cư dân ngôi làng thanh bình, tiềm ẩn sức mạnh chiến binh không ngờ tới.", 0.85, 7, "common", None),
    ("arlian", "Arlia", "🏜️", "Giống loài sa mạc kiên cường, thích nghi cực hạn trong môi trường khắc nghiệt.", 0.9, 8, "common", None),
    ("tuffle", "Tuffle", "🏛️", "Hậu duệ nền văn minh cổ từng thống trị hành tinh Plant trước cả người Saiyan.", 1.05, 10, "rare", None),
    ("sadala_primal", "Sadala Nguyên Thuỷ", "🌋", "Saiyan viễn cổ từ hành tinh Sadala, hoang dã và bản năng chiến đấu thuần khiết.", 1.1, 11, "rare", None),
    ("universe6_saiyan", "Saiyan Vũ Trụ 6", "💫", "Nhánh Saiyan hoà bình ở vũ trụ song song, không hiếu chiến nhưng tiềm lực không kém.", 1.05, 10, "rare", None),
    ("machine_mutant", "Machine Mutant", "🦠", "Sinh vật cơ khí ký sinh, có thể chiếm quyền điều khiển cơ thể khác.", 1.0, 10, "rare", None),
    ("bio_android", "Bio-Android", "🧬", "Sinh thể nhân tạo lai ghép gen của nhiều chiến binh ưu tú.", 1.1, 11, "rare", {"forms": [
        {"key": "imperfect", "name": "Imperfect Cell",       "unlock_power": 50_000,      "mult": 6},
        {"key": "semi_perfect", "name": "Semi-Perfect Cell", "unlock_power": 400_000,     "mult": 20},
        {"key": "perfect_cell", "name": "Perfect Cell",      "unlock_power": 4_000_000,   "mult": 55},
        {"key": "super_perfect", "name": "Super Perfect Cell", "unlock_power": 40_000_000, "mult": 140},
        {"key": "cell_max", "name": "Cell Max",              "unlock_power": 500_000_000, "mult": 350},
    ]}),
    ("cyborg", "Cyborg", "🦾", "Nửa người nửa máy, cải tạo cơ thể để vượt giới hạn thể chất.", 1.0, 9, "common", None),
    ("kanassan", "Kanassan", "🔮", "Chủng tộc có năng lực tiên tri, nhìn trước được đòn đánh của đối thủ.", 0.95, 9, "rare", None),
    ("beast_kin", "Tộc Thú Nhân", "🐺", "Chiến binh dã thú vùng hoang dã, cơ thể biến đổi theo bản năng hung tợn.", 1.0, 9, "common", None),
    ("wolf_pride", "Sói Lang Chiến Tộc", "🐺", "Bộ tộc sói chiến đấu theo bầy đàn, phối hợp tấn công cực kỳ ăn ý.", 0.95, 9, "common", None),
    ("lone_warrior", "Chiến Tộc Cô Độc", "🗿", "Sinh ra trong thế giới khắc nghiệt, tự rèn luyện một mình để sinh tồn.", 1.15, 12, "rare", None),
    ("love_warrior", "Chiến Binh Ái Tình", "💕", "Sức mạnh bộc phát theo cảm xúc, càng đam mê chiến đấu càng mạnh.", 0.9, 8, "common", None),
    ("sphere_being", "Tinh Cầu Chi Linh", "🔵", "Linh hồn cổ xưa cư ngụ trong thân xác hành tinh sống.", 1.0, 9, "rare", None),
    ("photonian", "Quang Tộc", "✨", "Sinh vật cấu thành từ ánh sáng thuần khiết, di chuyển nhanh như chớp.", 0.95, 9, "common", None),
    ("cat_villager", "Miêu Tộc Làng Micchie", "🐱", "Cư dân làng mèo hiền hoà, nhanh nhẹn và khéo léo hơn người thường.", 0.85, 7, "common", None),
    ("fish_villager", "Ngư Tộc Làng Igo", "🐟", "Ngư dân sống hoà mình với biển cả, sức bền đáng kinh ngạc.", 0.85, 7, "common", None),
    ("demon_clan", "Ma Tộc Địa Ngục", "😈", "Hậu duệ Ma Giới, sức mạnh hắc ám bẩm sinh từ khi sinh ra.", 1.1, 11, "rare", None),
    ("angel", "Thiên Sứ Hộ Thần", "😇", "Tuỳ tùng của Thần Huỷ Diệt, sức mạnh vượt xa khái niệm phàm trần.", 1.35, 16, "mythic", {"infinite_ki": True}),
    ("destroyer_blood", "Hậu Duệ Thần Huỷ Diệt", "💜", "Mang trong mình dòng máu Thần Huỷ Diệt loãng, uy áp bẩm sinh.", 1.2, 13, "mythic", None),
    ("patroller_hybrid", "Tuần Tra Viên Thời Gian", "⏳", "Chiến binh được huấn luyện đặc biệt để bảo vệ dòng thời gian.", 1.0, 10, "rare", None),
    ("namek_warrior", "Namekian Chiến Tộc", "🗡️", "Nhánh Namekian hiếu chiến, không tập trung tu luyện mà rèn giũa võ lực.", 1.05, 10, "rare", None),
    ("hybrid_fusion", "Huyết Duệ Lai Hợp", "🌗", "Kết hợp huyết thống của hai chủng tộc chiến binh, tiềm năng khó đoán.", 1.05, 10, "rare", None),
    ("frost_demon_minor", "Tộc Ma Sương Hạ Đẳng", "🧊", "Nhánh xa của giống loài Frieza, không có Form biến hình nhưng máu lạnh mưu mô.", 1.0, 10, "common", None),
    ("sigma_soldier", "Lính Đánh Thuê Sigma", "🎯", "Chiến binh đánh thuê không gian, thiện chiến và tàn nhẫn.", 0.95, 9, "common", None),
    ("space_pirate", "Hải Tặc Vũ Trụ", "☠️", "Cướp bóc khắp các hành tinh, sinh tồn bằng nắm đấm và mưu mẹo.", 0.9, 8, "common", None),
    ("patrol_officer", "Cảnh Vệ Ngân Hà", "🚓", "Sĩ quan Tuần Tra Ngân Hà, kỷ luật thép và lý tưởng công lý.", 0.9, 8, "common", None),
    ("edf_elite", "Đặc Nhiệm Phòng Vệ Trái Đất", "🎖️", "Con người ưu tú nhất được huấn luyện chống lại xâm lược ngoài hành tinh.", 0.9, 8, "common", None),
    ("royal_guard", "Cấm Vệ Quân Hoàng Gia Lạnh Tộc", "🛡️", "Vệ binh trung thành của hoàng tộc Ma Sương, được huấn luyện khắc nghiệt.", 1.05, 10, "rare", None),
    ("arcosian_noble", "Quý Tộc Arcosian", "👑", "Dòng dõi quý tộc của giống loài thống trị nhiều thiên hà.", 1.1, 11, "rare", None),
    ("nucleareptile", "Tộc Bò Sát Khổng Lồ", "🦎", "Sinh vật bò sát cổ đại, thân hình to lớn và sức mạnh cơ bắp áp đảo.", 1.0, 10, "common", None),
    ("mutant_beast", "Dã Thú Đột Biến", "👹", "Cơ thể đột biến bất thường, sức mạnh hoang dã khó kiểm soát.", 1.15, 12, "rare", None),
    ("crystal_being", "Tộc Pha Lê Sống", "💎", "Cơ thể cấu tạo từ tinh thể cứng rắn, phòng ngự tự nhiên vượt trội.", 1.0, 9, "common", None),
    ("shadow_dragon_spawn", "Hậu Duệ Long Ma Bóng Tối", "🐉", "Sinh ra từ năng lượng ước nguyện tha hoá, mang sức mạnh hắc long.", 1.15, 12, "mythic", None),
    ("dark_mage_clan", "Ma Pháp Tộc Babidi", "🪄", "Tộc pháp sư hắc ám phục vụ các thế lực tà ác, giỏi thuật khống chế.", 1.0, 9, "common", None),
    ("elder_kai_descendant", "Hậu Duệ Đại Lão Kai", "📿", "Mang một phần huyết mạch của các vị Đại Lão Kai viễn cổ.", 1.15, 12, "mythic", None),
    ("ghost_warrior", "Chiến Binh U Hồn", "👻", "Linh hồn chiến binh xưa chưa siêu thoát, tiếp tục chiến đấu ở cõi trung gian.", 0.95, 9, "common", None),
    ("clone_warrior", "Chiến Binh Nhân Bản", "🧪", "Được nhân bản từ gen chiến binh mạnh, thiếu cảm xúc nhưng chiến đấu hiệu quả.", 0.95, 9, "common", None),
    ("meta_empire_soldier", "Binh Đoàn Đế Chế Meta", "🔱", "Quân đội cơ khí hoá của một đế chế xâm lược ngoài thiên hà.", 1.0, 10, "common", None),
    ("earthling_martial", "Võ Giả Trái Đất", "🥋", "Con người bình thường khổ luyện võ thuật đến cảnh giới phi phàm.", 0.85, 8, "common", None),
    ("earthling_scholar", "Học Giả Chiến Đấu", "📘", "Kết hợp trí tuệ và võ thuật, chiến đấu bằng chiến thuật tinh vi.", 0.8, 7, "common", None),
]
FLAVOR_RACES = {}
for _key, _name, _emoji, _desc, _mult, _growth, _tier, _extra in _FLAVOR_DATA:
    entry = {
        "name": _name, "emoji": _emoji, "desc": _desc,
        "base_mult": _mult, "growth": _growth, "zenkai": False,
        "forms": [], "tier": _tier,
    }
    if _extra:
        entry.update(_extra)
    FLAVOR_RACES[_key] = entry
RACES.update(FLAVOR_RACES)
RACE_TIER_WEIGHT = {"common": 12, "rare": 5, "legendary": 2, "mythic": 1}
RACE_TIER_LABEL = {"common": "Phổ Thông", "rare": "Hiếm", "legendary": "Huyền Thoại", "mythic": "Thần Thoại"}
RACE_TIER_COLOR = {"common": COL_GREY, "rare": COL_CYAN, "legendary": COL_ORANGE, "mythic": COL_PURPLE}
def _roll_random_race():
    keys = list(RACES.keys())
    weights = [RACE_TIER_WEIGHT[RACES[k]["tier"]] for k in keys]
    return random.choices(keys, weights=weights, k=1)[0]
TRAIN_COOLDOWN = 25
TRAIN_EXP_MIN, TRAIN_EXP_MAX = 8, 20
EXP_PER_LEVEL_BASE = 100
EXP_PER_LEVEL_POWER = 1.55
def _exp_needed(level):
    return int(EXP_PER_LEVEL_BASE * (max(1, level) ** EXP_PER_LEVEL_POWER))
SKILLS = {
    "kamehameha":  {"name": "Kamehameha",  "dmg": 500,  "ki": 15, "type": "damage", "master": "roshi"},
    "after_image": {"name": "After Image", "dmg": 0,    "ki": 10, "type": "dodge_buff", "dodge_pct": 35, "master": "roshi"},
    "galick_gun":  {"name": "Galick Gun",  "dmg": 800,  "ki": 20, "type": "damage", "unlock_power": 2_000},
    "masenko":     {"name": "Masenko",     "dmg": 1000, "ki": 25, "type": "damage", "unlock_power": 5_000},
    "tri_beam":    {"name": "Tri Beam",    "dmg": 2000, "ki": 50, "type": "damage", "unlock_power": 10_000, "recoil_pct": 8},
    "destructo_disc": {"name": "Destructo Disc", "dmg": 2500, "ki": 35, "type": "pierce", "unlock_power": 15_000},
    "special_beam_cannon": {"name": "Special Beam Cannon", "dmg": 3000, "ki": 45, "type": "pierce", "unlock_power": 20_000},
    "final_flash": {"name": "Final Flash", "dmg": 5000, "ki": 60, "type": "damage", "unlock_power": 50_000},
    "kaioken":     {"name": "Kaioken",     "dmg": 0, "ki": 30, "type": "buff", "mult_min": 2, "mult_max": 20, "master": "king_kai"},
    "spirit_bomb": {"name": "Spirit Bomb", "dmg": 0, "ki": 80, "type": "damage_mult", "mult": 100, "master": "king_kai"},
    "instant_transmission": {"name": "Instant Transmission", "dmg": 0, "ki": 20, "type": "dodge_full", "unlock_power": 300_000},
    "god_bind":    {"name": "God Bind",    "dmg": 0, "ki": 50, "type": "control", "stun_chance": 45, "unlock_power": 150_000_000},
    "dragon_fist": {"name": "Dragon Fist", "dmg": 8000, "ki": 70, "type": "damage", "unlock_power": 80_000_000},
    "ultra_instinct": {"name": "Ultra Instinct", "dmg": 0, "ki": 100, "type": "dodge_full_turns", "turns": 3, "master": "whis"},
    "hakai":       {"name": "Hakai",       "dmg": 0, "ki": 90, "type": "execute", "chance_pct": 15, "hp_threshold_pct": 25, "master": "beerus"},
}
MASTERS = {
    "roshi": {
        "name": "Quy Lão Kame", "condition": {"level": 5},
        "teaches": ["kamehameha", "after_image"],
        "quote": "Muốn trở nên mạnh hơn?\nTrước tiên phải rèn luyện tinh thần.",
    },
    "king_kai": {
        "name": "King Kai", "condition": {"power": 10_000},
        "teaches": ["kaioken", "spirit_bomb"],
        "quote": "Trái tim bình tĩnh mới tạo nên sức mạnh thật sự.",
    },
    "whis": {
        "name": "Whis", "condition": {"power": 1_000_000},
        "teaches": ["ultra_instinct"],
        "quote": "Sức mạnh không đến từ cơ bắp...\nMà đến từ sự hoàn hảo.",
    },
    "beerus": {
        "name": "Beerus", "condition": {"power": 10_000_000},
        "teaches": ["hakai"],
        "quote": None,
    },
}
MASTER_ALIASES = {"roshi": "roshi", "quylao": "roshi", "kame": "roshi",
                   "kingkai": "king_kai", "king_kai": "king_kai",
                   "whis": "whis",
                   "beerus": "beerus"}
SKILL_MAX_LEVEL = 20
SKILL_UPGRADE_EXP_BASE = 60
BOSSES = {
    "raditz": {
        "name": "Raditz", "base_power": 1_500, "unlock_power": 700,
        "skills": [], "zeni_reward": 200,
        "drops": [("Giáp Saiyan Nứt", 40), ("Đuôi Saiyan", 10)],
        "phases": [
            {"hp_pct": 100, "name": "Khinh địch", "mult": 1.0,
             "quote": "Power level của ngươi chỉ có vậy thôi sao?"},
            {"hp_pct": 45, "name": "Dồn toàn lực", "mult": 1.4,
             "quote": "Không thể nào... một kẻ tầm thường như ngươi!"},
        ],
    },
    "nappa": {
        "name": "Nappa", "base_power": 4_000, "unlock_power": 2_000,
        "skills": [], "zeni_reward": 350,
        "drops": [("Giáp Saiyan Elite", 35), ("Máy Đo Sức Chiến Đấu Vỡ", 15)],
        "phases": [
            {"hp_pct": 100, "name": "Càn quét", "mult": 1.0,
             "quote": "Đám kiến các ngươi dám cản đường ta?!"},
            {"hp_pct": 50, "name": "Điên cuồng", "mult": 1.5,
             "quote": "Ta sẽ nghiền nát cả hành tinh này!"},
        ],
    },
    "vegeta": {
        "name": "Vegeta", "base_power": 18_000, "unlock_power": 9_000,
        "skills": ["galick_gun"], "zeni_reward": 800,
        "drops": [("Giáp Hoàng Gia Saiyan", 30), ("Ngọc Trai Saiyan", 8)],
        "phases": [
            {"hp_pct": 100, "name": "Hoàng tử Saiyan", "mult": 1.0,
             "quote": "Ta là hoàng tử của giống loài chiến binh — quỳ xuống đi!"},
            {"hp_pct": 55, "name": "Đại Náo", "mult": 1.6,
             "quote": "Đây mới là sức mạnh thật sự của Saiyan!", "bonus_skill": "galick_gun"},
            {"hp_pct": 20, "name": "Cùng đường", "mult": 2.1,
             "quote": "Ta sẽ không gục ngã ở nơi này!"},
        ],
    },
    "zarbon": {
        "name": "Zarbon", "base_power": 25_000, "unlock_power": 12_000,
        "skills": [], "zeni_reward": 900,
        "drops": [("Ngọc Bích Zarbon", 25)],
        "phases": [
            {"hp_pct": 100, "name": "Vẻ ngoài mỹ miều", "mult": 1.0,
             "quote": "Thật tiếc khi phải làm bẩn tay vì ngươi."},
            {"hp_pct": 50, "name": "Biến hình dị dạng", "mult": 1.8,
             "quote": "Giờ thì ngươi thấy bộ mặt thật của ta rồi đấy!"},
        ],
    },
    "dodoria": {
        "name": "Dodoria", "base_power": 22_000, "unlock_power": 11_000,
        "skills": [], "zeni_reward": 850,
        "drops": [("Mảnh Giáp Hồng Quân", 25)],
        "phases": [
            {"hp_pct": 100, "name": "Tra tấn", "mult": 1.0,
             "quote": "Nói cho ta biết chỗ giấu Ngọc Rồng, có lẽ ta sẽ giết ngươi nhẹ nhàng hơn."},
            {"hp_pct": 40, "name": "Tàn bạo", "mult": 1.5,
             "quote": "Ngươi dám chống lại quân đội của Frieza?!"},
        ],
    },
    "ginyu_force": {
        "name": "Ginyu Force", "base_power": 120_000, "unlock_power": 60_000,
        "skills": [], "zeni_reward": 2_000,
        "drops": [("Đồng Phục Biệt Đội Ginyu", 20), ("Máy Đổi Thân Xác", 5)],
        "phases": [
            {"hp_pct": 100, "name": "Tạo dáng đội hình", "mult": 1.0,
             "quote": "Ginyu... Force!"},
            {"hp_pct": 60, "name": "Đội trưởng ra tay", "mult": 1.5,
             "quote": "Để ta cho ngươi thấy sức mạnh của một đội trưởng đặc nhiệm!"},
            {"hp_pct": 25, "name": "Đổi thân xác", "mult": 1.9,
             "quote": "Cơ thể này... quá hoàn hảo!"},
        ],
    },
    "frieza": {
        "name": "Frieza", "base_power": 530_000, "unlock_power": 260_000,
        "skills": ["destructo_disc"], "zeni_reward": 6_000,
        "drops": [("Giáp Chiến Đội Frieza", 20), ("Bình Chứa Hồi Phục", 10)],
        "phases": [
            {"hp_pct": 100, "name": "Form 1", "mult": 1.0,
             "quote": "Ta là kẻ mạnh nhất vũ trụ này."},
            {"hp_pct": 65, "name": "Final Form", "mult": 1.8,
             "quote": "Ngươi đã ép ta phải lộ diện hình dạng thật."},
            {"hp_pct": 25, "name": "100% Toàn Lực", "mult": 2.6,
             "quote": "Đây là 100% sức mạnh thật sự của ta!", "bonus_skill": "destructo_disc"},
        ],
    },
    "android_17": {
        "name": "Android 17", "base_power": 2_000_000, "unlock_power": 1_000_000,
        "skills": [], "zeni_reward": 15_000,
        "drops": [("Lõi Năng Lượng Vĩnh Cửu", 15)],
        "phases": [
            {"hp_pct": 100, "name": "Ung dung", "mult": 1.0,
             "quote": "Ta không bao giờ biết mệt, còn ngươi thì sao?"},
            {"hp_pct": 45, "name": "Dốc sức", "mult": 1.6,
             "quote": "Thú vị đấy, hãy cho ta xem thêm sức mạnh của ngươi!"},
        ],
    },
    "android_18": {
        "name": "Android 18", "base_power": 2_000_000, "unlock_power": 1_000_000,
        "skills": [], "zeni_reward": 15_000,
        "drops": [("Lõi Năng Lượng Vĩnh Cửu", 15)],
        "phases": [
            {"hp_pct": 100, "name": "Lạnh lùng", "mult": 1.0,
             "quote": "Đừng đánh giá thấp ta chỉ vì vẻ ngoài."},
            {"hp_pct": 45, "name": "Quyết liệt", "mult": 1.6,
             "quote": "Được thôi, ta sẽ nghiêm túc hơn!"},
        ],
    },
    "cell": {
        "name": "Cell", "base_power": 15_000_000, "unlock_power": 7_000_000,
        "skills": ["special_beam_cannon"], "zeni_reward": 80_000,
        "drops": [("Tế Bào Cell Hoàn Hảo", 12), ("Đuôi Hút Năng Lượng", 6)],
        "phases": [
            {"hp_pct": 100, "name": "Hình Thái Ấu Trùng", "mult": 1.0,
             "quote": "Ta được tạo ra từ gen của những chiến binh vĩ đại nhất."},
            {"hp_pct": 70, "name": "Hình Thái Hoàn Hảo", "mult": 1.9,
             "quote": "Cuối cùng... sự hoàn hảo tuyệt đối!", "bonus_skill": "special_beam_cannon"},
            {"hp_pct": 30, "name": "Cell Jr. Bùng Nổ", "mult": 2.7,
             "quote": "Ta sẽ tự huỷ và mang cả các ngươi theo!"},
        ],
    },
    "majin_buu": {
        "name": "Majin Buu", "base_power": 80_000_000, "unlock_power": 40_000_000,
        "skills": [], "zeni_reward": 400_000,
        "drops": [("Kẹo Biến Hình", 15), ("Bụi Hồi Sinh Ma Thuật", 5)],
        "phases": [
            {"hp_pct": 100, "name": "Buu Béo", "mult": 1.0,
             "quote": "Buu chỉ muốn chơi thôi mà!"},
            {"hp_pct": 55, "name": "Buu Ác", "mult": 2.0,
             "quote": "Buu sẽ biến ngươi thành kẹo!"},
            {"hp_pct": 20, "name": "Buu Nguyên Thuỷ", "mult": 3.0,
             "quote": "Buu... là kẻ mạnh nhất vũ trụ!"},
        ],
    },
    "beerus": {
        "name": "Beerus", "base_power": 900_000_000, "unlock_power": 450_000_000,
        "skills": [], "zeni_reward": 2_000_000,
        "drops": [("Trái Cây Thần Giới", 8)],
        "phases": [
            {"hp_pct": 100, "name": "Ngái ngủ", "mult": 1.0,
             "quote": "Ta chỉ mới ăn sáng xong, đừng làm phiền ta."},
            {"hp_pct": 60, "name": "Nổi giận", "mult": 1.7,
             "quote": "Ngươi vừa làm đổ món tráng miệng của ta đấy à?"},
            {"hp_pct": 25, "name": "Thần Huỷ Diệt", "mult": 2.4,
             "quote": "Hakai... không, ngươi xứng đáng nhận trọn vẹn sức mạnh của ta."},
        ],
    },
    "golden_frieza": {
        "name": "Golden Frieza", "base_power": 2_500_000_000, "unlock_power": 1_200_000_000,
        "skills": ["destructo_disc"], "zeni_reward": 6_000_000,
        "drops": [("Vảy Vàng Golden Frieza", 6)],
        "phases": [
            {"hp_pct": 100, "name": "Sắc Vàng Rực Rỡ", "mult": 1.0,
             "quote": "4 tháng luyện tập đổi lấy sức mạnh này, xứng đáng lắm chứ?"},
            {"hp_pct": 50, "name": "Toàn Lực Golden", "mult": 2.1,
             "quote": "Lần này ta sẽ không để sơ hở nào cả!"},
        ],
    },
    "broly": {
        "name": "Broly", "base_power": 5_000_000_000, "unlock_power": 2_500_000_000,
        "skills": [], "zeni_reward": 12_000_000,
        "drops": [("Giáp Broly Rách", 6), ("Tinh Thể Cuồng Nộ", 4)],
        "phases": [
            {"hp_pct": 100, "name": "Cuồng Nộ Bẩm Sinh", "mult": 1.0,
             "quote": "KAKAROOOT!!!"},
            {"hp_pct": 55, "name": "Super Saiyan Huyền Thoại", "mult": 2.3,
             "quote": "Sức mạnh này... không gì có thể ngăn cản ta!"},
            {"hp_pct": 15, "name": "Cuồng Bạo Tối Đa", "mult": 3.2,
             "quote": "GRAAAAAAAHHH!!!"},
        ],
    },
    "jiren": {
        "name": "Jiren", "base_power": 40_000_000_000, "unlock_power": 20_000_000_000,
        "skills": [], "zeni_reward": 90_000_000,
        "drops": [("Dây Đai Kẻ Mạnh Nhất", 4)],
        "phases": [
            {"hp_pct": 100, "name": "Tĩnh Lặng", "mult": 1.0,
             "quote": "Sức mạnh chân chính không cần dựa vào ai khác."},
            {"hp_pct": 50, "name": "Toàn Lực", "mult": 2.2,
             "quote": "Ngươi vẫn còn đứng được sao? Thú vị."},
            {"hp_pct": 15, "name": "Giới Hạn Bị Phá Vỡ", "mult": 3.0,
             "quote": "Đây là toàn bộ sức mạnh ta từng kìm nén!"},
        ],
    },
    "moro": {
        "name": "Moro", "base_power": 300_000_000_000, "unlock_power": 150_000_000_000,
        "skills": [], "zeni_reward": 700_000_000,
        "drops": [("Ma Lực Hút Hành Tinh", 3)],
        "phases": [
            {"hp_pct": 100, "name": "Ma Pháp Sư Cổ Đại", "mult": 1.0,
             "quote": "Ta đã hấp thụ vô số sức mạnh khắp vũ trụ."},
            {"hp_pct": 55, "name": "Hấp Thụ Chiến Binh", "mult": 2.4,
             "quote": "Sức mạnh của ngươi giờ là của ta!"},
            {"hp_pct": 15, "name": "Ma Lực Toàn Vũ Trụ", "mult": 3.3,
             "quote": "Ta là hiện thân của mọi sức mạnh bị đánh cắp!"},
        ],
    },
    "gas": {
        "name": "Gas", "base_power": 2_000_000_000_000, "unlock_power": 1_000_000_000_000,
        "skills": [], "zeni_reward": 5_000_000_000,
        "drops": [("Tinh Thể Heeter", 2)],
        "phases": [
            {"hp_pct": 100, "name": "Kế Thừa Ý Chí", "mult": 1.0,
             "quote": "Ta sẽ là kẻ mạnh nhất vũ trụ, thay cho gia tộc Heeter."},
            {"hp_pct": 55, "name": "Cường Hoá Tế Bào", "mult": 2.5,
             "quote": "Cơ thể ta vẫn còn đang tiến hoá không ngừng!"},
            {"hp_pct": 15, "name": "Đỉnh Phong Tiến Hoá", "mult": 3.5,
             "quote": "Đây là hình thái hoàn thiện nhất của ta!"},
        ],
    },
}
BOSS_ALIASES = {
    "raditz": "raditz", "nappa": "nappa", "vegeta": "vegeta",
    "zarbon": "zarbon", "dodoria": "dodoria",
    "ginyu": "ginyu_force", "ginyuforce": "ginyu_force", "biet_doi_ginyu": "ginyu_force",
    "frieza": "frieza",
    "android17": "android_17", "17": "android_17",
    "android18": "android_18", "18": "android_18",
    "cell": "cell", "majinbuu": "majin_buu", "buu": "majin_buu",
    "beerus": "beerus", "goldenfrieza": "golden_frieza", "gold_frieza": "golden_frieza",
    "broly": "broly", "jiren": "jiren", "moro": "moro", "gas": "gas",
}
BOSS_ORDER = ["raditz", "nappa", "vegeta", "zarbon", "dodoria", "ginyu_force",
              "frieza", "android_17", "android_18", "cell", "majin_buu",
              "beerus", "golden_frieza", "broly", "jiren", "moro", "gas"]
BOSS_COOLDOWN = 300
SHOP_ITEMS = {
    "gi_kame": {"name": "Gi Rùa Kame Sennin", "emoji": "👘", "cat": "clothes", "price": 500, "power_pct": 2,
                "desc": "Võ phục truyền thống phái Rùa, nhẹ nhàng linh hoạt."},
    "gi_orin": {"name": "Gi Đạo Quán Orin", "emoji": "🥋", "cat": "clothes", "price": 400, "power_pct": 1.5,
                "desc": "Đồng phục học viện võ thuật, dành cho người mới bắt đầu."},
    "saiyan_armor": {"name": "Giáp Chiến Đấu Saiyan", "emoji": "🛡️", "cat": "clothes", "price": 3_000, "power_pct": 4,
                      "desc": "Giáp vai đặc trưng của chiến binh Saiyan, bền bỉ qua nhiều trận chiến."},
    "namek_garb": {"name": "Trang Phục Namekian", "emoji": "🧥", "cat": "clothes", "price": 2_500, "power_pct": 3.5,
                    "desc": "Áo choàng rộng rãi giúp Namekian vận khí dễ dàng hơn."},
    "gravity_suit": {"name": "Bộ Đồ Phòng Trọng Lực 100x", "emoji": "🏋️", "cat": "clothes", "price": 8_000, "power_pct": 6,
                      "desc": "Được thiết kế để luyện tập dưới trọng lực gấp trăm lần bình thường."},
    "vegeta_armor": {"name": "Giáp Hoàng Gia Vegeta", "emoji": "👑", "cat": "clothes", "price": 15_000, "power_pct": 8,
                      "desc": "Bộ giáp mang huy hiệu hoàng tộc Saiyan, chỉ chiến binh ưu tú mới xứng mặc."},
    "frieza_armor": {"name": "Giáp Chiến Đội Frieza", "emoji": "🎽", "cat": "clothes", "price": 12_000, "power_pct": 7,
                      "desc": "Lớp giáp công nghệ cao của Quân Đội Frieza, nhẹ nhưng cực bền."},
    "whis_gi": {"name": "Gi Tuỳ Tùng Thần Giới", "emoji": "🎐", "cat": "clothes", "price": 60_000, "power_pct": 12,
                "desc": "Trang phục được ban tặng bởi một Thiên Sứ, ẩn chứa linh khí thần thánh."},
    "ui_cloak": {"name": "Áo Choàng Bản Năng Vô Cực", "emoji": "🌀", "cat": "clothes", "price": 300_000, "power_pct": 18,
                 "desc": "Truyền thuyết kể rằng chỉ ai chạm tới cảnh giới tối cao mới điều khiển được nó."},
    "god_robe": {"name": "Chiến Bào Thần Huỷ Diệt", "emoji": "💜", "cat": "clothes", "price": 900_000, "power_pct": 25,
                 "desc": "Chiến bào mang uy áp thần thánh, chỉ kẻ có huyết mạch đặc biệt mới trụ nổi sức nặng của nó."},
    "scouter": {"name": "Kính Scouter", "emoji": "🥽", "cat": "head", "price": 600, "power_pct": 1.5,
                "desc": "Thiết bị đo Power Level đeo trên tai, dân quân đội Frieza ai cũng có."},
    "saiyan_helm": {"name": "Mũ Giáp Chiến Binh Saiyan", "emoji": "⛑️", "cat": "head", "price": 3_500, "power_pct": 3.5,
                     "desc": "Mũ giáp bảo vệ đầu của chiến binh Saiyan, chạm khắc huy hiệu bộ tộc."},
    "kai_crown": {"name": "Vương Miện Giới Vương Thần", "emoji": "👑", "cat": "head", "price": 40_000, "power_pct": 7,
                   "desc": "Vương miện cổ xưa lưu giữ một phần linh khí của các vị Giới Vương Thần."},
    "namek_headwrap": {"name": "Khăn Trùm Đầu Namekian", "emoji": "🧣", "cat": "head", "price": 2_800, "power_pct": 3,
                        "desc": "Khăn vấn đầu truyền thống, giúp Namekian tập trung linh khí."},
    "destroyer_horn": {"name": "Sừng Thần Huỷ Diệt", "emoji": "😈", "cat": "head", "price": 700_000, "power_pct": 20,
                        "desc": "Cặp sừng mang sức mạnh huỷ diệt nguyên thuỷ, chỉ kẻ được chọn mới đội nổi."},
    "senzu": {"name": "Đậu Thần Senzu", "emoji": "🫘", "cat": "food", "price": 800, "effect": "full_ki",
              "desc": "Thần dược của Karin Tower — hồi đầy 100% KI chỉ trong một miếng cắn."},
    "ramen_roshi": {"name": "Mì Udon Quy Lão", "emoji": "🍜", "cat": "food", "price": 40, "effect": "ki", "value": 15,
                     "desc": "Tô mì nóng hổi quen thuộc của Quy Lão Kame, hồi một ít KI."},
    "paozu_meat": {"name": "Thịt Nướng Núi Paozu", "emoji": "🍖", "cat": "food", "price": 90, "effect": "ki", "value": 35,
                    "desc": "Đặc sản núi rừng nơi Songoku lớn lên, bổ dưỡng và chắc bụng."},
    "chun_bun": {"name": "Bánh Bao Chun", "emoji": "🥟", "cat": "food", "price": 60, "effect": "ki", "value": 25,
                  "desc": "Món bánh bao nổi tiếng trong các chuyến du hành tìm Ngọc Rồng."},
    "karin_water": {"name": "Nước Suối Karin", "emoji": "💧", "cat": "food", "price": 150, "effect": "ki_exp", "value": 40,
                     "desc": "Nước suối linh thiêng trên Tháp Karin, hồi KI và khai mở thêm chút ngộ tính."},
    "dragon_soup": {"name": "Canh Rồng Thiêng", "emoji": "🍲", "cat": "food", "price": 300, "effect": "ki", "value": 80,
                     "desc": "Món canh bí truyền được đồn là nấu từ nước mắt hoá rồng, hồi KI rất mạnh."},
    "whis_tea": {"name": "Trà Thần Giới", "emoji": "🍵", "cat": "food", "price": 2_000, "effect": "exp", "value": 500,
                  "desc": "Trà do chính tay một Thiên Sứ pha, nhấp một ngụm như ngộ ra cả kiếp tu luyện."},
    "battle_scouter": {"name": "Máy Đo Sức Chiến Đấu", "emoji": "🥽", "cat": "misc", "price": 250, "sell_only": True,
                        "desc": "Thiết bị đo Power Level, mỗi khi vỡ lại có người mới nhặt được."},
    "dragon_radar": {"name": "Rada Dò Ngọc Rồng (nhái)", "emoji": "📡", "cat": "misc", "price": 5_000,
                      "desc": "Bản sao không chính thức của Rada Bulma chế tạo, độ chính xác... tạm ổn."},
}
SHOP_CAT_LABEL = {"clothes": "Quần Áo / Giáp", "head": "Mũ / Giáp Đầu", "food": "Đồ Ăn", "misc": "Vật Phẩm"}
EQUIP_SLOTS = ("clothes", "head")
EQUIP_SLOT_LABEL = {"clothes": "Giáp", "head": "Mũ"}
SELL_RATE_PCT = 40
def _find_item_key(query):
    query = query.lower().strip()
    if query in SHOP_ITEMS:
        return query
    for key, it in SHOP_ITEMS.items():
        if query == it["name"].lower():
            return key
    for key, it in SHOP_ITEMS.items():
        if query in it["name"].lower():
            return key
    return None
def _skill_master_ok(p, skill_key):
    sk = SKILLS[skill_key]
    master = sk.get("master")
    return (master is None) or (master in p.get("masters", []))
def _skill_power_ok(p, skill_key):
    sk = SKILLS[skill_key]
    thresh = sk.get("unlock_power")
    return (thresh is None) or (_base_power(p) >= thresh)
def _skill_unlocked(p, skill_key):
    return _skill_master_ok(p, skill_key) and _skill_power_ok(p, skill_key)
def _race(p):
    return RACES.get(p.get("race"), RACES["human"])
def _unlocked_forms(p):
    race = _race(p)
    power = _base_power(p)
    return [f for f in race["forms"] if power >= f["unlock_power"]]
def _base_power(p):
    race = _race(p)
    level = p.get("level", 1)
    power = (100 + level * race["growth"]) * race["base_mult"]
    power *= (1 + p.get("zenkai_bonus", 0) / 100.0)
    return power
def _active_form(p):
    key = p.get("active_form")
    if not key:
        return None
    race = _race(p)
    return next((f for f in race["forms"] if f["key"] == key), None)
def _total_power(p):
    base = _base_power(p)
    form = _active_form(p)
    power = base * form["mult"] if (form and base >= form["unlock_power"]) else base
    equipped = p.get("equipped") or {}
    if not isinstance(equipped, dict):
        equipped = {"clothes": equipped}
    total_pct = 0
    for slot_key in equipped.values():
        if slot_key and slot_key in SHOP_ITEMS:
            total_pct += SHOP_ITEMS[slot_key].get("power_pct", 0)
    power *= (1 + total_pct / 100.0)
    return power
def _new_player(name, uid):
    return {
        "uid": uid,
        "name": name[:24],
        "race": None,
        "level": 1,
        "exp": 0,
        "ki": 100,
        "ki_max": 100,
        "zenkai_bonus": 0,
        "active_form": None,
        "last_train": 0,
        "created_at": int(time.time()),
        "masters": [],
        "skills_learned": [],
        "skill_levels": {},
        "arena_floor": 1,
        "inventory": {},
        "zeni": 0,
        "boss_cooldowns": {},
        "bosses_defeated": [],
        "equipped": {"clothes": None, "head": None},
        "heroes": {},
        "team": [],
    }
def _ensure_fields(p):
    p.setdefault("masters", [])
    p.setdefault("skills_learned", [])
    p.setdefault("skill_levels", {})
    p.setdefault("arena_floor", 1)
    p.setdefault("inventory", {})
    p.setdefault("zeni", 0)
    p.setdefault("boss_cooldowns", {})
    p.setdefault("bosses_defeated", [])
    old_equipped = p.get("equipped")
    if not isinstance(old_equipped, dict):
        p["equipped"] = {"clothes": old_equipped, "head": None}
    else:
        p["equipped"].setdefault("clothes", None)
        p["equipped"].setdefault("head", None)
    p.setdefault("heroes", {})
    p.setdefault("team", [])
    if not p.get("race"):
        p["race"] = _roll_random_race()
    return p
def _cmd_dangky(self, data, userId, threadId, type, name_parts):
    uid = str(userId)
    if _load_player(uid):
        _send(self, data, userId, threadId, type, "⚠️", "ĐÃ ĐĂNG KÝ", "  Ngươi đã là một chiến binh trong vũ trụ này rồi!")
        return
    name = " ".join(name_parts).strip()
    if not name:
        _send(self, data, userId, threadId, type, "❓", "THIẾU TÊN", f"  Dùng: **{_cc(self)} dangky <tên chiến binh>**")
        return
    p = _new_player(name, uid)
    race_key = _roll_random_race()
    p["race"] = race_key
    _save_player(uid, p)
    race = RACES[race_key]
    tier = race["tier"]
    tier_label = RACE_TIER_LABEL[tier]
    tier_color = RACE_TIER_COLOR[tier]
    fanfare = "🌟🌟🌟" if tier == "mythic" else ("🌟🌟" if tier == "legendary" else ("🌟" if tier == "rare" else ""))
    body = (
        f"Một chiến binh mới đã xuất hiện trong vũ trụ!\n\n"
        f"Tên chiến binh: **{name}**\n\n"
        f"Vũ trụ đã lựa chọn dòng máu cho ngươi...\n"
        f"{DIV}\n"
        f"{fanfare}[[c:{tier_color},b]]{tier_label}[[/]]{fanfare}\n"
        f"{race['emoji']} [[c:{tier_color},b]]{race['name']}[[/]]\n"
        f"{race['desc']}\n"
        f"{DIV}\n\n"
        f"Power khởi đầu: [[c:{COL_GOLD}]]{_format_num(_total_power(p))}[[/]]\n"
        f"Dùng **{_cc(self)} train** để bắt đầu luyện tập, hoặc **{_cc(self)} race** để xem chi tiết huyết thống."
    )
    _send(self, data, userId, threadId, type, "🐉", "HỆ THỐNG DRAGON BALL", body)
def _cmd_race(self, data, userId, threadId, type, p, args):
    if args and args[0].lower() in ("list", "ds", "danhsach"):
        by_tier = {}
        for k, v in RACES.items():
            by_tier.setdefault(v["tier"], []).append(v["name"])
        order = ["mythic", "legendary", "rare", "common"]
        blocks = []
        for t in order:
            names = by_tier.get(t, [])
            if not names:
                continue
            col = RACE_TIER_COLOR[t]
            blocks.append(f"[[c:{col},b]]{RACE_TIER_LABEL[t]} ({len(names)})[[/]]\n" + ", ".join(names))
        body = "\n\n".join(blocks) + f"\n\nTổng cộng **{len(RACES)} chủng tộc** — được chọn ngẫu nhiên lúc **{_cc(self)} dangky**, không thể đổi tay."
        _send(self, data, userId, threadId, type, "🧬", "TOÀN BỘ 50 CHỦNG TỘC", body)
        return
    race = _race(p)
    tier = race["tier"]
    tier_color = RACE_TIER_COLOR[tier]
    forms_txt = "\n".join(
        f"  {'✅' if power_ok else '🔒'} {f['name']} (mở ở Power {_format_num(f['unlock_power'])}, x{f['mult']})"
        for f in race["forms"]
        for power_ok in [_base_power(p) >= f["unlock_power"]]
    ) or "  (chủng tộc này không có bậc biến hình riêng)"
    body = (
        f"Chủng tộc: {race['emoji']} [[c:{tier_color},b]]{race['name']}[[/]] "
        f"([[c:{tier_color}]]{RACE_TIER_LABEL[tier]}[[/]])\n"
        f"{race['desc']}\n\n"
        f"**Các bậc biến hình:**\n{forms_txt}\n\n"
        f"Dùng **{_cc(self)} race list** để xem toàn bộ 50 chủng tộc."
    )
    _send(self, data, userId, threadId, type, "🧬", "CHỦNG TỘC CỦA NGƯƠI", body)
def _cmd_train(self, data, userId, threadId, type, p):
    uid = str(userId)
    if not p.get("race"):
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA CHỌN CHỦNG TỘC", f"  Dùng {_cc(self)} race để chọn chủng tộc trước.")
        return
    now = int(time.time())
    remain = p.get("last_train", 0) + TRAIN_COOLDOWN - now
    if remain > 0:
        _send(self, data, userId, threadId, type, "⏳", "ĐANG HỒI SỨC", f"  Còn {remain}s nữa mới có thể luyện tập tiếp.")
        return
    gained = random.randint(TRAIN_EXP_MIN, TRAIN_EXP_MAX)
    p["exp"] = p.get("exp", 0) + gained
    p["last_train"] = now
    leveled_up = False
    while p["exp"] >= _exp_needed(p["level"]):
        p["exp"] -= _exp_needed(p["level"])
        p["level"] += 1
        leveled_up = True
        if _race(p).get("zenkai") and random.random() < 0.25:
            p["zenkai_bonus"] = p.get("zenkai_bonus", 0) + random.randint(1, 3)
    _save_player(uid, p)
    body = f"  Luyện tập xong! +[[c:{COL_GOLD}]]{gained} EXP[[/]]\n  Power hiện tại: [[c:{COL_GOLD},b]]{_format_num(_total_power(p))}[[/]]"
    if leveled_up:
        body += f"\n\n  🎉 [[c:{COL_GREEN},b]]THĂNG CẤP! Level {p['level']}[[/]]"
        if _race(p).get("zenkai") and p.get("zenkai_bonus", 0) > 0:
            body += f"\n  ⚡ Zenkai Boost cộng dồn: [[c:{COL_ORANGE},b]]+{p['zenkai_bonus']}%[[/]]"
    _send(self, data, userId, threadId, type, "💪", "LUYỆN TẬP", body)
def _cmd_form(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    race = _race(p)
    if not race["forms"]:
        _send(self, data, userId, threadId, type, "⚠️", "KHÔNG CÓ BIẾN HÌNH", "  Chủng tộc này chưa có bậc biến hình nào.")
        return
    if not args:
        if p.get("active_form"):
            form = _active_form(p)
            body = f"  Đang kích hoạt: [[c:{COL_PURPLE},b]]{form['name']}[[/]] (x{form['mult']})\n  Dùng **{_cc(self)} form tat** để trở lại trạng thái thường."
        else:
            body = "  Chưa kích hoạt biến hình nào."
        unlocked = _unlocked_forms(p)
        if unlocked:
            body += "\n\n  **Đã mở khoá:**\n" + "\n".join(f"  - {f['name']}" for f in unlocked)
        _send(self, data, userId, threadId, type, "✨", "BIẾN HÌNH", body)
        return
    if args[0].lower() in ("tat", "off", "huy"):
        p["active_form"] = None
        _save_player(uid, p)
        _send(self, data, userId, threadId, type, "✨", "BIẾN HÌNH", "  Đã trở lại trạng thái thường.")
        return
    query = " ".join(args).lower()
    unlocked = _unlocked_forms(p)
    match = next((f for f in unlocked if query in f["name"].lower() or query == f["key"]), None)
    if not match:
        locked = next((f for f in race["forms"] if query in f["name"].lower() or query == f["key"]), None)
        if locked:
            _send(self, data, userId, threadId, type, "🔒", "CHƯA MỞ KHOÁ", f"  {locked['name']} cần Power >= [[c:{COL_GOLD}]]{_format_num(locked['unlock_power'])}[[/]] (hiện tại: {_format_num(_base_power(p))})")
        else:
            _send(self, data, userId, threadId, type, "❌", "KHÔNG TÌM THẤY", f"  Dùng **{_cc(self)} form** để xem các bậc đã mở khoá.")
        return
    p["active_form"] = match["key"]
    _save_player(uid, p)
    body = f"  🔥 Kích hoạt **{match['name']}**!\n  Power: [[c:{COL_GOLD},b]]{_format_num(_total_power(p))}[[/]] (x{match['mult']})"
    _send(self, data, userId, threadId, type, "✨", "BIẾN HÌNH", body)
def _master_condition_text(cond):
    if "level" in cond:
        return f"Level >= {cond['level']}"
    if "power" in cond:
        return f"Power >= {_format_num(cond['power'])}"
    return "?"
def _master_condition_ok(p, cond):
    if "level" in cond:
        return p.get("level", 1) >= cond["level"]
    if "power" in cond:
        return _base_power(p) >= cond["power"]
    return False
def _cmd_sup(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        lines = []
        for key, m in MASTERS.items():
            if key in p.get("masters", []):
                status = f"[[c:{COL_GREEN}]]✅ Đã bái sư[[/]]"
            elif _master_condition_ok(p, m["condition"]):
                status = f"[[c:{COL_GOLD}]]🟡 Đủ điều kiện — dùng `sup {key}`[[/]]"
            else:
                status = f"[[c:{COL_GREY}]]🔒 Cần {_master_condition_text(m['condition'])}[[/]]"
            teaches = ", ".join(SKILLS[s]["name"] for s in m["teaches"])
            lines.append(f"  **{m['name']}** ({status})\n    Dạy: {teaches}")
        body = "\n\n".join(lines)
        _send(self, data, userId, threadId, type, "🧙", "HỆ THỐNG BÁI SƯ", body)
        return
    key = MASTER_ALIASES.get(args[0].lower())
    if not key:
        _send(self, data, userId, threadId, type, "❌", "KHÔNG TÌM THẤY", f"  Dùng **{_cc(self)} sup** để xem danh sách sư phụ.")
        return
    m = MASTERS[key]
    if key in p.get("masters", []):
        _send(self, data, userId, threadId, type, "⚠️", "ĐÃ BÁI SƯ", f"  Ngươi đã là đệ tử của **{m['name']}** rồi.")
        return
    if not _master_condition_ok(p, m["condition"]):
        _send(self, data, userId, threadId, type, "🔒", "CHƯA ĐỦ ĐIỀU KIỆN", f"  Cần {_master_condition_text(m['condition'])} để bái **{m['name']}** làm sư.")
        return
    p["masters"].append(key)
    _save_player(uid, p)
    teaches = ", ".join(SKILLS[s]["name"] for s in m["teaches"])
    body = f"  Ngươi đã trở thành đệ tử của **{m['name']}**!\n  Có thể học: [[c:{COL_CYAN}]]{teaches}[[/]]\n  Dùng **{_cc(self)} skill learn <tên chiêu>**"
    if m["quote"]:
        body += f"\n\n  **{m['name']}**:\n  [[c:{COL_GREY}]]\"{m['quote']}\"[[/]]"
    _send(self, data, userId, threadId, type, "🧙", "BÁI SƯ THÀNH CÔNG", body)
def _find_skill_key(query):
    query = query.lower().strip()
    if query in SKILLS:
        return query
    for key, sk in SKILLS.items():
        if query == sk["name"].lower():
            return key
    return None
def _cmd_skill(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        learned = p.get("skills_learned", [])
        learned_lines = [f"  ✅ **{SKILLS[k]['name']}** (Lv{p.get('skill_levels', {}).get(k, 1)})" for k in learned] or ["  (chưa học chiêu nào)"]
        learnable = [k for k in SKILLS if k not in learned and _skill_unlocked(p, k)]
        learnable_lines = [f"  🟡 {SKILLS[k]['name']}" for k in learnable]
        locked = [k for k in SKILLS if k not in learned and not _skill_unlocked(p, k)]
        locked_lines = []
        for k in locked:
            sk = SKILLS[k]
            if sk.get("master") and sk["master"] not in p.get("masters", []):
                cond = f"bái sư {MASTERS[sk['master']]['name']}"
            else:
                cond = f"Power >= {_format_num(sk.get('unlock_power', 0))}"
            locked_lines.append(f"  🔒 {sk['name']} (cần {cond})")
        body = f"[[c:{COL_GREEN},b]]Đã học:[[/]]\n" + "\n".join(learned_lines)
        if learnable_lines:
            body += f"\n\n[[c:{COL_GOLD},b]]Có thể học ngay:[[/]]\n" + "\n".join(learnable_lines)
        if locked_lines:
            body += f"\n\n[[c:{COL_GREY},b]]Chưa mở khoá:[[/]]\n" + "\n".join(locked_lines)
        body += f"\n\nDùng: **{_cc(self)} skill learn <tên>** | **{_cc(self)} skill upgrade <tên>**"
        _send(self, data, userId, threadId, type, "📖", "KỸ NĂNG", body)
        return
    action = args[0].lower()
    if action in ("learn", "hoc", "học") and len(args) > 1:
        key = _find_skill_key(" ".join(args[1:]))
        if not key:
            _send(self, data, userId, threadId, type, "❌", "KHÔNG TÌM THẤY", "  Không có chiêu thức này.")
            return
        if key in p.get("skills_learned", []):
            _send(self, data, userId, threadId, type, "⚠️", "ĐÃ HỌC", f"  Ngươi đã học **{SKILLS[key]['name']}** rồi.")
            return
        if not _skill_unlocked(p, key):
            sk = SKILLS[key]
            if sk.get("master") and sk["master"] not in p.get("masters", []):
                reason = f"phải bái sư {MASTERS[sk['master']]['name']} trước (`{_cc(self)} sup`)"
            else:
                reason = f"cần Power >= {_format_num(sk.get('unlock_power', 0))}"
            _send(self, data, userId, threadId, type, "🔒", "CHƯA ĐỦ ĐIỀU KIỆN", f"  {reason}")
            return
        p.setdefault("skills_learned", []).append(key)
        p.setdefault("skill_levels", {})[key] = 1
        _save_player(uid, p)
        _send(self, data, userId, threadId, type, "📖", "HỌC CHIÊU THÀNH CÔNG", f"  Đã học **{SKILLS[key]['name']}**!")
        return
    if action in ("upgrade", "nangcap", "nc") and len(args) > 1:
        key = _find_skill_key(" ".join(args[1:]))
        if not key or key not in p.get("skills_learned", []):
            _send(self, data, userId, threadId, type, "❌", "CHƯA HỌC", "  Ngươi cần học chiêu này trước khi nâng cấp.")
            return
        cur_lv = p.get("skill_levels", {}).get(key, 1)
        if cur_lv >= SKILL_MAX_LEVEL:
            _send(self, data, userId, threadId, type, "⚠️", "ĐÃ TỐI ĐA", f"  {SKILLS[key]['name']} đã đạt cấp tối đa ({SKILL_MAX_LEVEL}).")
            return
        cost = SKILL_UPGRADE_EXP_BASE * cur_lv
        if p.get("exp", 0) < cost:
            _send(self, data, userId, threadId, type, "❌", "THIẾU EXP", f"  Cần [[c:{COL_GOLD}]]{cost} EXP[[/]] (hiện có {p.get('exp', 0)}). Dùng `{_cc(self)} train` để kiếm thêm.")
            return
        p["exp"] -= cost
        p["skill_levels"][key] = cur_lv + 1
        _save_player(uid, p)
        _send(self, data, userId, threadId, type, "📖", "NÂNG CẤP THÀNH CÔNG", f"  **{SKILLS[key]['name']}** lên cấp [[c:{COL_GOLD},b]]{cur_lv + 1}[[/]]! (-{cost} EXP)")
        return
    _send(self, data, userId, threadId, type, "❓", "CÚ PHÁP", f"  **{_cc(self)} skill** | **skill learn <tên>** | **skill upgrade <tên>**")
def _cmd_info_text_fallback(self, data, userId, threadId, type, p):
    form = _active_form(p)
    exp_need = _exp_needed(p["level"])
    race = _race(p)
    tier_color = RACE_TIER_COLOR[race["tier"]]
    race_line = f"{race['emoji']} [[c:{tier_color},b]]{race['name']}[[/]]" if p.get("race") else "(chưa có)"
    body = (
        f"  Tên: **{p['name']}**\n"
        f"  Chủng tộc: {race_line}\n"
        f"  Level: [[c:{COL_GOLD}]]{p['level']}[[/]]  (EXP {p['exp']}/{exp_need})\n"
        f"  Power: [[c:{COL_GOLD},b]]{_format_num(_total_power(p)) if p.get('race') else '—'}[[/]]"
    )
    if form:
        body += f"  ([[c:{COL_PURPLE}]]{form['name']} x{form['mult']}[[/]])"
    body += f"\n  KI: [[c:{COL_CYAN}]]{p.get('ki', 0)}/{p.get('ki_max', 100)}[[/]]"
    body += f"\n  Zeni: [[c:{COL_ZENI}]]{_format_num(p.get('zeni', 0))}[[/]]"
    if p.get("race") and race.get("zenkai") and p.get("zenkai_bonus", 0) > 0:
        body += f"\n  Zenkai Boost: [[c:{COL_ORANGE}]]+{p['zenkai_bonus']}%[[/]]"
    _send(self, data, userId, threadId, type, "🐉", "HỒ SƠ CHIẾN BINH", body)
def _cmd_info(self, data, userId, threadId, type, p):
    if not p.get("race"):
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA CHỌN CHỦNG TỘC", f"  Dùng {_cc(self)} dangky <tên> để tạo chiến binh trước.")
        return
    uid = str(userId)
    try:
        from src.services.pillow.dragonballInfoCard import build_info_card
        race = _race(p)
        form = _active_form(p)
        power = _total_power(p)
        exp_need = _exp_needed(p["level"])
        tier_color = RACE_TIER_COLOR[race["tier"]]
        equipped = p.get("equipped") or {}
        if not isinstance(equipped, dict):
            equipped = {"clothes": equipped}
        giap_key = equipped.get("clothes")
        mu_key = equipped.get("head")
        giap_name = SHOP_ITEMS[giap_key]["name"] if giap_key and giap_key in SHOP_ITEMS else None
        mu_name = SHOP_ITEMS[mu_key]["name"] if mu_key and mu_key in SHOP_ITEMS else None
        out_path = f"assets/cache/dragonball_info_{uid}.png"
        w, h = build_info_card(
            out_path=out_path,
            uid=uid,
            race_key=p.get("race"),
            form_key=form["key"] if form else None,
            name=p["name"],
            race_name=race["name"],
            race_tier_label=RACE_TIER_LABEL[race["tier"]],
            accent_hex=tier_color,
            form_name=form["name"] if form else None,
            form_mult=form["mult"] if form else 1,
            power=_format_num(power),
            power_raw=power,
            level=p["level"],
            exp=p["exp"],
            exp_need=exp_need,
            ki=p.get("ki", 0),
            ki_max=p.get("ki_max", 100),
            zeni=_format_num(p.get("zeni", 0)),
            zenkai_pct=p.get("zenkai_bonus", 0) if race.get("zenkai") else 0,
            masters_count=len(p.get("masters", [])),
            arena_floor=p.get("arena_floor", 1),
            bosses_defeated=len(p.get("bosses_defeated", [])),
            equip_giap=giap_name,
            equip_mu=mu_name,
        )
        self.sendLocalImage(out_path, threadId, type, message=Message(text=f"🐉 Hồ sơ chiến binh — {p['name']}"))
    except Exception:
        _cmd_info_text_fallback(self, data, userId, threadId, type, p)
def _cmd_char_stats(self, data, userId, threadId, type, p):
    if not p.get("race"):
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA CHỌN CHỦNG TỘC", f"  Dùng {_cc(self)} dangky <tên> để tạo chiến binh trước.")
        return
    race = _race(p)
    form = _active_form(p)
    power = _total_power(p)
    hp_max = int(power * 6)
    exp_need = _exp_needed(p["level"])
    tier_color = RACE_TIER_COLOR[race["tier"]]
    form_line = f"[[c:{COL_RED},b]]{form['name']} (x{form['mult']})[[/]]" if form else f"[[c:{COL_RED},b]]Chưa biến hình[[/]]"
    equipped = p.get("equipped") or {}
    if not isinstance(equipped, dict):
        equipped = {"clothes": equipped}
    equip_lines = []
    for slot in EQUIP_SLOTS:
        key = equipped.get(slot)
        label = EQUIP_SLOT_LABEL[slot]
        if key and key in SHOP_ITEMS:
            it = SHOP_ITEMS[key]
            equip_lines.append(f"  {label}: {it['emoji']} **{it['name']}** (+{it['power_pct']}% Power)")
        else:
            equip_lines.append(f"  {label}: [[c:{COL_GREY}]](trống)[[/]]")
    body = (
        f"  Tên: **{p['name']}**\n"
        f"  Chủng tộc: {race['emoji']} [[c:{tier_color},b]]{race['name']}[[/]]\n"
        f"  Form: {form_line}\n"
        f"  Power Level: [[c:{COL_GOLD},b]]{_format_num(power)}[[/]]\n"
        f"  HP: [[c:{COL_GREEN},b]]{_format_num(hp_max)}[[/]]\n"
        f"  KI: [[c:{COL_CYAN}]]{p.get('ki', 0)}/{p.get('ki_max', 100)}[[/]]\n"
        f"  Level: [[c:{COL_GOLD}]]{p['level']}[[/]]  (EXP {p['exp']}/{exp_need})\n\n"
        f"[[c:{COL_GOLD},b]]TRANG BỊ[[/]]\n" + "\n".join(equip_lines) + "\n\n"
        f"  Zeni: [[c:{COL_ZENI}]]{_format_num(p.get('zeni', 0))}[[/]]"
    )
    _send(self, data, userId, threadId, type, "📊", "CHỈ SỐ NHÂN VẬT", body)
def _cmd_power(self, data, userId, threadId, type, p):
    if not p.get("race"):
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA CHỌN CHỦNG TỘC", f"  Dùng {_cc(self)} race để chọn chủng tộc trước.")
        return
    form = _active_form(p)
    base = _base_power(p)
    body = f"  Power nền: [[c:{COL_GOLD}]]{_format_num(base)}[[/]]"
    if form:
        body += f"\n  Đang biến hình: [[c:{COL_PURPLE},b]]{form['name']}[[/]] (x{form['mult']})\n  Power thực chiến: [[c:{COL_GOLD},b]]{_format_num(_total_power(p))}[[/]]"
    else:
        body += f"\n  Power thực chiến: [[c:{COL_GOLD},b]]{_format_num(_total_power(p))}[[/]]"
    _send(self, data, userId, threadId, type, "💥", "SỨC MẠNH", body)
def _cmd_level(self, data, userId, threadId, type, p):
    exp_need = _exp_needed(p["level"])
    pct = int(min(100, p["exp"] * 100 / exp_need))
    bar_len = 20
    filled = int(bar_len * pct / 100)
    bar = "█" * filled + "░" * (bar_len - filled)
    body = f"  Level [[c:{COL_GOLD},b]]{p['level']}[[/]]\n  [[c:{COL_GREEN}]][{bar}][[/]] {pct}%\n  EXP: {p['exp']}/{exp_need}"
    _send(self, data, userId, threadId, type, "📈", "CẤP ĐỘ", body)
def _cmd_ki(self, data, userId, threadId, type, p):
    if not p.get("race"):
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA CHỌN CHỦNG TỘC", f"  Dùng {_cc(self)} race để chọn chủng tộc trước.")
        return
    race = _race(p)
    if race.get("infinite_ki"):
        body = f"  ⚡ KI: [[c:{COL_CYAN},b]]VÔ HẠN[[/]] (đặc quyền {race['name']})"
    else:
        body = f"  KI: [[c:{COL_CYAN}]]{p.get('ki', 0)}/{p.get('ki_max', 100)}[[/]]"
    _send(self, data, userId, threadId, type, "⚡", "NĂNG LƯỢNG KI", body)
CRIT_BASE_PCT = 10
CRIT_MULT = 1.6
DODGE_BASE_PCT = 8
COUNTER_CHANCE_PCT = 25
COMBO_CHANCE_PCT = 15
COMBO_DMG_PCT_OF_MAIN = 45
KI_REGEN_PCT = 12
MAX_FIGHT_TURNS = 16
MID_FIGHT_TRANSFORM_HP_PCT = 30
def _skill_dmg_pct(fighter, skill_key):
    sk = SKILLS[skill_key]
    lvl = fighter["skill_levels"].get(skill_key, 1)
    return sk["dmg"] * (1 + 0.05 * (lvl - 1))
def _build_fighter_from_player(p):
    race = _race(p)
    power = _total_power(p)
    return {
        "name": p["name"],
        "is_player": True,
        "power": power,
        "start_power": power,
        "hp_max": power * 6,
        "hp": power * 6,
        "ki": p.get("ki", 100) if not race.get("infinite_ki") else 10 ** 9,
        "ki_max": p.get("ki_max", 100) if not race.get("infinite_ki") else 10 ** 9,
        "infinite_ki": bool(race.get("infinite_ki")),
        "skills": list(p.get("skills_learned", [])),
        "skill_levels": dict(p.get("skill_levels", {})),
        "dodge_next_pct": 0,
        "dodge_full_turns": 0,
        "buffed": False,
        "used_defensive": False,
        "transformed_in_fight": False,
        "stunned": False,
        "race": race,
        "available_forms": [f for f in race["forms"] if _base_power(p) >= f["unlock_power"] and f["key"] != p.get("active_form")],
    }
_NPC_NAMES = ["Chiến Binh Hoang Dã", "Sát Thủ Vũ Trụ", "Ma Nhân Lang Thang",
              "Chiến Binh Đấu Trường", "Kẻ Săn Sức Mạnh", "Võ Sĩ Vô Danh",
              "Quái Vật Không Gian", "Kẻ Thách Đấu Bí Ẩn"]
def _npc_for_floor(floor):
    power = 120 * (1.32 ** (floor - 1))
    name = _NPC_NAMES[(floor - 1) % len(_NPC_NAMES)]
    return {
        "name": f"{name} (Tầng {floor})",
        "is_player": False,
        "power": power,
        "start_power": power,
        "hp_max": power * 6,
        "hp": power * 6,
        "ki": 10 ** 9, "ki_max": 10 ** 9, "infinite_ki": True,
        "skills": [], "skill_levels": {},
        "dodge_next_pct": 0, "dodge_full_turns": 0,
        "buffed": False, "used_defensive": False, "transformed_in_fight": False,
        "stunned": False, "race": None, "available_forms": [],
    }
def _pick_action(fighter, defender):
    if not fighter["skills"]:
        return None
    hp_pct = fighter["hp"] / max(1, fighter["hp_max"]) * 100
    ki = fighter["ki"]
    affordable = [k for k in fighter["skills"] if ki >= SKILLS[k]["ki"]]
    if not affordable:
        return None
    defensive = [k for k in affordable if SKILLS[k]["type"] in ("dodge_buff", "dodge_full", "dodge_full_turns")]
    if hp_pct < 35 and defensive and not fighter["used_defensive"]:
        return random.choice(defensive)
    execute = [k for k in affordable if SKILLS[k]["type"] == "execute"]
    for k in execute:
        d_pct = defender["hp"] / max(1, defender["hp_max"]) * 100
        if d_pct <= SKILLS[k]["hp_threshold_pct"]:
            return k
    buffs = [k for k in affordable if SKILLS[k]["type"] == "buff"]
    if buffs and not fighter["buffed"]:
        return random.choice(buffs)
    damage_skills = [k for k in affordable if SKILLS[k]["type"] in ("damage", "pierce", "damage_mult")]
    if damage_skills:
        damage_skills.sort(key=lambda k: SKILLS[k].get("dmg", 0), reverse=True)
        if random.random() < 0.7:
            return damage_skills[0]
        return random.choice(damage_skills)
    control = [k for k in affordable if SKILLS[k]["type"] == "control"]
    if control:
        return random.choice(control)
    return None
def _apply_action(log, attacker, defender, skill_key):
    sk = SKILLS[skill_key] if skill_key else None
    name = sk["name"] if sk else "đấm thường"
    if defender["dodge_full_turns"] > 0:
        defender["dodge_full_turns"] -= 1
        log.append(f"  💨 [[c:{COL_CYAN}]]{defender['name']} dùng thân pháp né trọn vẹn đòn **{name}** của {attacker['name']}![[/]]")
        return False
    if not sk:
        pass
    else:
        attacker["ki"] -= sk["ki"]
        if sk["type"] == "buff":
            mult = random.uniform(sk["mult_min"], sk["mult_max"])
            attacker["power"] = attacker["start_power"] * (1 + mult / 10.0)
            attacker["buffed"] = True
            log.append(f"  🔥 {attacker['name']} kích hoạt **{name}**! Power tăng vọt lên [[c:{COL_GOLD},b]]{_format_num(attacker['power'])}[[/]]!")
            return False
        if sk["type"] == "dodge_buff":
            attacker["dodge_next_pct"] += sk["dodge_pct"]
            attacker["used_defensive"] = True
            log.append(f"  💨 {attacker['name']} dùng **{name}**, tăng né tránh cho lượt tới.")
            return False
        if sk["type"] == "dodge_full":
            attacker["dodge_full_turns"] += 1
            attacker["used_defensive"] = True
            log.append(f"  💨 {attacker['name']} dùng **{name}**, chắc chắn né đòn tiếp theo!")
            return False
        if sk["type"] == "dodge_full_turns":
            attacker["dodge_full_turns"] += sk["turns"]
            attacker["used_defensive"] = True
            log.append(f"  ✨ [[c:{COL_PURPLE},b]]{attacker['name']} thức tỉnh {name}![[/]] Né chắc chắn {sk['turns']} lượt liên tiếp!")
            return False
        if sk["type"] == "control":
            if random.randint(1, 100) <= sk["stun_chance"]:
                defender["stunned"] = True
                log.append(f"  ⛓️ {attacker['name']} dùng **{name}**, khống chế {defender['name']} — [[c:{COL_RED},b]]mất lượt kế tiếp[[/]]!")
            else:
                log.append(f"  ⛓️ {attacker['name']} dùng **{name}** nhưng {defender['name']} chống lại được!")
            return False
        if sk["type"] == "execute":
            if random.randint(1, 100) <= sk["chance_pct"]:
                log.append(f"  ☠️ {attacker['name']} dùng **{name}** — [[c:{COL_RED},b]]KẾT LIỄU {defender['name']} NGAY LẬP TỨC[[/]]!")
                defender["hp"] = 0
                return True
            log.append(f"  ☠️ {attacker['name']} tung **{name}** nhưng {defender['name']} thoát được trong gang tấc!")
            return False
    dodge_pct = DODGE_BASE_PCT + defender.get("dodge_next_pct", 0)
    defender["dodge_next_pct"] = 0
    if random.randint(1, 100) <= dodge_pct:
        log.append(f"  💨 [[c:{COL_CYAN}]]{defender['name']} né được {name} của {attacker['name']}![[/]]")
        if random.randint(1, 100) <= COUNTER_CHANCE_PCT:
            counter_dmg = _calc_damage(defender["power"], attacker["power"], 60, pierce=False)
            attacker["hp"] -= counter_dmg
            log.append(f"  ↩️ **{defender['name']} PHẢN ĐÒN!** Gây [[c:{COL_RED},b]]{_format_num(counter_dmg)}[[/]] sát thương!")
            if attacker["hp"] <= 0:
                return True
        return False
    if sk and sk["type"] == "damage_mult":
        raw = attacker["power"] * (sk["mult"] / 10.0)
        dmg = raw
    else:
        dmg_pct = _skill_dmg_pct(attacker, skill_key) if sk else 100
        pierce = bool(sk and sk["type"] == "pierce")
        dmg = _calc_damage(attacker["power"], defender["power"], dmg_pct, pierce=pierce)
    crit = random.randint(1, 100) <= CRIT_BASE_PCT
    if crit:
        dmg *= CRIT_MULT
    defender["hp"] -= dmg
    crit_txt = f" [[c:{COL_GOLD},b]]💥CHÍ MẠNG![[/]]" if crit else ""
    log.append(f"  ⚔️ {attacker['name']} tung **{name}** — [[c:{COL_RED}]]{_format_num(dmg)}[[/]] sát thương!{crit_txt}")
    if sk and sk.get("recoil_pct"):
        recoil = dmg * sk["recoil_pct"] / 100.0
        attacker["hp"] -= recoil
        log.append(f"  🔻 {name} giật lại [[c:{COL_RED}]]{_format_num(recoil)}[[/]] sát thương lên chính {attacker['name']}!")
    if defender["hp"] <= 0:
        return True
    if random.randint(1, 100) <= COMBO_CHANCE_PCT:
        combo_dmg = dmg * COMBO_DMG_PCT_OF_MAIN / 100.0
        defender["hp"] -= combo_dmg
        log.append(f"  🌀 **{attacker['name']} COMBO liên hoàn!** +[[c:{COL_RED}]]{_format_num(combo_dmg)}[[/]] sát thương!")
        if defender["hp"] <= 0:
            return True
    return False
def _calc_damage(attacker_power, defender_power, dmg_pct, pierce=False):
    raw = attacker_power * (dmg_pct / 100.0)
    if pierce or defender_power <= 0:
        return raw
    mitigation = attacker_power / (attacker_power + defender_power * 0.5)
    return raw * mitigation
def _maybe_mid_fight_transform(log, fighter):
    if not fighter["is_player"] or fighter["transformed_in_fight"]:
        return
    hp_pct = fighter["hp"] / max(1, fighter["hp_max"]) * 100
    if hp_pct > MID_FIGHT_TRANSFORM_HP_PCT or not fighter["available_forms"]:
        return
    form = max(fighter["available_forms"], key=lambda f: f["mult"])
    fighter["power"] = fighter["start_power"] * form["mult"]
    fighter["transformed_in_fight"] = True
    log.append(f"  🌟 Dồn hết ý chí, {fighter['name']} [[c:{COL_PURPLE},b]]BIẾN HÌNH {form['name']}[[/]] giữa trận! Power vọt lên [[c:{COL_GOLD},b]]{_format_num(fighter['power'])}[[/]]!")
def _simulate_fight(a, b):
    log = []
    first, second = (a, b) if a["power"] >= b["power"] else (b, a)
    log.append(f"  🔥 **{a['name']}** (Power [[c:{COL_GOLD}]]{_format_num(a['power'])}[[/]]) đối đầu **{b['name']}** (Power [[c:{COL_GOLD}]]{_format_num(b['power'])}[[/]])!")
    for turn in range(1, MAX_FIGHT_TURNS + 1):
        for attacker, defender in ((first, second), (second, first)):
            if attacker["hp"] <= 0 or defender["hp"] <= 0:
                continue
            if attacker["stunned"]:
                attacker["stunned"] = False
                log.append(f"  ⛓️ {attacker['name']} bị khống chế, mất lượt!")
                continue
            skill_key = _pick_action(attacker, defender)
            dead = _apply_action(log, attacker, defender, skill_key)
            if not attacker.get("infinite_ki"):
                attacker["ki"] = min(attacker["ki_max"], attacker["ki"] + attacker["ki_max"] * KI_REGEN_PCT / 100.0)
            if dead:
                break
        for fighter in (first, second):
            if fighter["hp"] > 0:
                _maybe_mid_fight_transform(log, fighter)
        if first["hp"] <= 0 or second["hp"] <= 0:
            break
    if first["hp"] <= 0 and second["hp"] <= 0:
        winner = "draw"
    elif first["hp"] <= 0:
        winner = "b" if first is a else "a"
    elif second["hp"] <= 0:
        winner = "b" if second is a else "a"
    else:
        a_pct = a["hp"] / max(1, a["hp_max"])
        b_pct = b["hp"] / max(1, b["hp_max"])
        if abs(a_pct - b_pct) < 0.03:
            winner = "draw"
        else:
            winner = "a" if a_pct > b_pct else "b"
        log.append(f"  ⏱️ Hết thời gian giao chiến — phân định theo % sinh lực còn lại.")
    return log, winner
ARENA_WIN_EXP_BASE = 25
ARENA_MAX_LOG_LINES = 14
def _cmd_arena(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not p.get("race"):
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA CHỌN CHỦNG TỘC", f"  Dùng {_cc(self)} race để chọn chủng tộc trước.")
        return
    floor = p.get("arena_floor", 1)
    if args and args[0].isdigit():
        req = int(args[0])
        if req > floor:
            _send(self, data, userId, threadId, type, "🔒", "CHƯA MỞ", f"  Ngươi mới qua tới Tầng {floor}, chưa thể nhảy cóc lên Tầng {req}.")
            return
        floor = max(1, req)
    fighter = _build_fighter_from_player(p)
    npc = _npc_for_floor(floor)
    log, winner = _simulate_fight(fighter, npc)
    shown = log[:3] + (["  [...]"] if len(log) > ARENA_MAX_LOG_LINES else []) + log[3:ARENA_MAX_LOG_LINES]
    body = "\n".join(shown[:ARENA_MAX_LOG_LINES])
    if winner == "a":
        exp_gain = int(ARENA_WIN_EXP_BASE * (1.15 ** (floor - 1)))
        p["exp"] = p.get("exp", 0) + exp_gain
        advanced = False
        if floor >= p.get("arena_floor", 1):
            p["arena_floor"] = floor + 1
            advanced = True
        _save_player(uid, p)
        body += f"\n\n  🏆 [[c:{COL_GREEN},b]]CHIẾN THẮNG![[/]] +[[c:{COL_GOLD}]]{exp_gain} EXP[[/]]"
        if advanced:
            body += f"\n  🔓 Mở khoá **Tầng {floor + 1}**!"
    elif winner == "draw":
        body += f"\n\n  🤝 [[c:{COL_GREY},b]]BẤT PHÂN THẮNG BẠI.[[/]]"
    else:
        body += f"\n\n  💀 [[c:{COL_RED},b]]THẤT BẠI![[/]] Hãy luyện tập thêm rồi quay lại."
    _send(self, data, userId, threadId, type, "🏟️", f"ĐẤU TRƯỜNG — TẦNG {floor}", body)
def _build_boss_fighter(boss_def):
    power = boss_def["base_power"]
    return {
        "name": boss_def["name"],
        "is_player": False,
        "power": power,
        "start_power": power,
        "hp_max": power * 9,
        "hp": power * 9,
        "ki": 10 ** 12, "ki_max": 10 ** 12, "infinite_ki": True,
        "skills": list(boss_def["skills"]),
        "skill_levels": {},
        "dodge_next_pct": 0, "dodge_full_turns": 0,
        "buffed": False, "used_defensive": False, "transformed_in_fight": False,
        "stunned": False, "race": None, "available_forms": [],
        "_phase_idx": 0,
    }
def _check_boss_phase(log, boss, boss_def):
    hp_pct = boss["hp"] / max(1, boss["hp_max"]) * 100
    phases = boss_def["phases"]
    idx = boss["_phase_idx"]
    while idx + 1 < len(phases) and hp_pct <= phases[idx + 1]["hp_pct"]:
        idx += 1
        phase = phases[idx]
        boss["power"] = boss["start_power"] * phase["mult"]
        bonus = phase.get("bonus_skill")
        if bonus and bonus not in boss["skills"]:
            boss["skills"].append(bonus)
        log.append(f"\n  🌑 [[c:{COL_RED},b]]{boss['name']} chuyển sang \"{phase['name']}\"![[/]] Power vọt lên [[c:{COL_GOLD},b]]{_format_num(boss['power'])}[[/]]!")
        log.append(f"  💬 **{boss['name']}**: \"{phase['quote']}\"")
    boss["_phase_idx"] = idx
def _simulate_boss_fight(player_fighter, boss_def):
    boss = _build_boss_fighter(boss_def)
    a, b = player_fighter, boss
    log = [f"  🔥 **{a['name']}** (Power [[c:{COL_GOLD}]]{_format_num(a['power'])}[[/]]) thách đấu **{b['name']}** (Power [[c:{COL_GOLD}]]{_format_num(b['power'])}[[/]])!",
           f"  💬 **{b['name']}**: \"{boss_def['phases'][0]['quote']}\""]
    first, second = (a, b) if a["power"] >= b["power"] else (b, a)
    for turn in range(1, MAX_FIGHT_TURNS + 1):
        for attacker, defender in ((first, second), (second, first)):
            if attacker["hp"] <= 0 or defender["hp"] <= 0:
                continue
            if attacker["stunned"]:
                attacker["stunned"] = False
                log.append(f"  ⛓️ {attacker['name']} bị khống chế, mất lượt!")
                continue
            skill_key = _pick_action(attacker, defender)
            dead = _apply_action(log, attacker, defender, skill_key)
            if not attacker.get("infinite_ki"):
                attacker["ki"] = min(attacker["ki_max"], attacker["ki"] + attacker["ki_max"] * KI_REGEN_PCT / 100.0)
            if not boss_def is None and defender is boss:
                _check_boss_phase(log, boss, boss_def)
            if dead:
                break
        for fighter in (first, second):
            if fighter["hp"] > 0 and fighter is player_fighter:
                _maybe_mid_fight_transform(log, fighter)
        if first["hp"] <= 0 or second["hp"] <= 0:
            break
    if a["hp"] <= 0 and b["hp"] <= 0:
        winner = "draw"
    elif a["hp"] <= 0:
        winner = "boss"
    elif b["hp"] <= 0:
        winner = "player"
    else:
        a_pct = a["hp"] / max(1, a["hp_max"])
        b_pct = b["hp"] / max(1, b["hp_max"])
        winner = "draw" if abs(a_pct - b_pct) < 0.03 else ("player" if a_pct > b_pct else "boss")
        log.append("  ⏱️ Hết thời gian giao chiến — phân định theo % sinh lực còn lại.")
    return log, winner
BOSS_LOG_MAX_LINES = 16
def _cmd_boss(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not p.get("race"):
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA CHỌN CHỦNG TỘC", f"  Dùng {_cc(self)} race để chọn chủng tộc trước.")
        return
    if not args:
        lines = []
        for key in BOSS_ORDER:
            b = BOSSES[key]
            beaten = f"[[c:{COL_GREEN}]]✅[[/]]" if key in p.get("bosses_defeated", []) else "  "
            lines.append(f"  {beaten} **{b['name']}** — Power gợi ý >= [[c:{COL_GOLD}]]{_format_num(b['unlock_power'])}[[/]]")
        body = "\n".join(lines) + f"\n\n  Dùng: **{_cc(self)} boss <tên>**"
        _send(self, data, userId, threadId, type, "👹", "BOSS PHIM", body)
        return
    key = BOSS_ALIASES.get("".join(args).lower().replace(" ", ""))
    if not key:
        _send(self, data, userId, threadId, type, "❌", "KHÔNG TÌM THẤY", f"  Dùng **{_cc(self)} boss** để xem danh sách boss.")
        return
    boss_def = BOSSES[key]
    now = int(time.time())
    cd_until = p.get("boss_cooldowns", {}).get(key, 0)
    if now < cd_until:
        _send(self, data, userId, threadId, type, "⏳", "BOSS ĐANG HỒI", f"  Còn {cd_until - now}s nữa mới thách đấu lại **{boss_def['name']}** được.")
        return
    fighter = _build_fighter_from_player(p)
    log, winner = _simulate_boss_fight(fighter, boss_def)
    shown = log[:4] + (["  [...]"] if len(log) > BOSS_LOG_MAX_LINES else []) + log[4:BOSS_LOG_MAX_LINES]
    body = "\n".join(shown[:BOSS_LOG_MAX_LINES])
    p.setdefault("boss_cooldowns", {})[key] = now + BOSS_COOLDOWN
    if winner == "player":
        exp_gain = max(50, int(boss_def["zeni_reward"] / 20))
        p["exp"] = p.get("exp", 0) + exp_gain
        p["zeni"] = p.get("zeni", 0) + boss_def["zeni_reward"]
        drop_lines = []
        for item_name, chance in boss_def["drops"]:
            if random.randint(1, 100) <= chance:
                p.setdefault("inventory", {})[item_name] = p.get("inventory", {}).get(item_name, 0) + 1
                drop_lines.append(item_name)
        if key not in p.get("bosses_defeated", []):
            p.setdefault("bosses_defeated", []).append(key)
        _save_player(uid, p)
        body += f"\n\n  🏆 [[c:{COL_GREEN},b]]HẠ GỤC {boss_def['name']}![[/]] +[[c:{COL_GOLD}]]{exp_gain} EXP[[/]], +[[c:{COL_ZENI}]]{_format_num(boss_def['zeni_reward'])} Zeni[[/]]"
        if drop_lines:
            body += f"\n  🎁 Rơi: [[c:{COL_PURPLE}]]{', '.join(drop_lines)}[[/]]"
    elif winner == "draw":
        _save_player(uid, p)
        body += f"\n\n  🤝 [[c:{COL_GREY},b]]BẤT PHÂN THẮNG BẠI.[[/]]"
    else:
        _save_player(uid, p)
        body += f"\n\n  💀 [[c:{COL_RED},b]]{boss_def['name']} quá mạnh![[/]] Hãy luyện tập thêm rồi quay lại."
    _send(self, data, userId, threadId, type, "👹", f"BOSS — {boss_def['name'].upper()}", body)
def _cmd_shop(self, data, userId, threadId, type, p, args):
    cat_filter = None
    if args:
        a = args[0].lower()
        if a in ("clothes", "aoquan", "quanao", "giap"):
            cat_filter = "clothes"
        elif a in ("head", "mu", "non"):
            cat_filter = "head"
        elif a in ("food", "doan"):
            cat_filter = "food"
        elif a in ("misc", "vatpham"):
            cat_filter = "misc"
    by_cat = {}
    for key, it in SHOP_ITEMS.items():
        if it.get("sell_only"):
            continue
        by_cat.setdefault(it["cat"], []).append((key, it))
    blocks = []
    for cat in ("clothes", "head", "food", "misc"):
        if cat_filter and cat != cat_filter:
            continue
        items = by_cat.get(cat, [])
        if not items:
            continue
        lines = []
        for key, it in items:
            extra = f" (+{it['power_pct']}% Power)" if it.get("power_pct") else ""
            lines.append(f"  {it['emoji']} **{it['name']}** — [[c:{COL_ZENI}]]{_format_num(it['price'])} Zeni[[/]]{extra}")
        blocks.append(f"[[c:{COL_GOLD},b]]{SHOP_CAT_LABEL[cat]}[[/]]\n" + "\n".join(lines))
    body = "\n\n".join(blocks)
    body += (
        f"\n\nZeni của ngươi: [[c:{COL_ZENI},b]]{_format_num(p.get('zeni', 0))}[[/]]\n"
        f"Dùng: **{_cc(self)} buy <tên>** | **{_cc(self)} shop clothes/food/misc**"
    )
    _send(self, data, userId, threadId, type, "🛒", "CỬA HÀNG", body)
def _cmd_buy(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        _send(self, data, userId, threadId, type, "❓", "CÚ PHÁP", f"  Dùng: **{_cc(self)} buy <tên vật phẩm> [số lượng]**")
        return
    qty = 1
    if args[-1].isdigit():
        qty = max(1, int(args[-1]))
        args = args[:-1]
    key = _find_item_key(" ".join(args))
    if not key or SHOP_ITEMS[key].get("sell_only"):
        _send(self, data, userId, threadId, type, "❌", "KHÔNG TÌM THẤY", f"  Không có vật phẩm này trong shop. Dùng **{_cc(self)} shop** để xem danh sách.")
        return
    it = SHOP_ITEMS[key]
    total = it["price"] * qty
    if p.get("zeni", 0) < total:
        _send(self, data, userId, threadId, type, "❌", "THIẾU ZENI", f"  Cần [[c:{COL_ZENI}]]{_format_num(total)} Zeni[[/]] (hiện có {_format_num(p.get('zeni', 0))}).")
        return
    p["zeni"] -= total
    p.setdefault("inventory", {})[key] = p.get("inventory", {}).get(key, 0) + qty
    _save_player(uid, p)
    body = f"  Đã mua {it['emoji']} **{it['name']}** x{qty} — -[[c:{COL_ZENI}]]{_format_num(total)} Zeni[[/]]"
    _send(self, data, userId, threadId, type, "🛒", "MUA THÀNH CÔNG", body)
def _cmd_sell(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        _send(self, data, userId, threadId, type, "❓", "CÚ PHÁP", f"  Dùng: **{_cc(self)} sell <tên vật phẩm> [số lượng]**")
        return
    qty = 1
    if args[-1].isdigit():
        qty = max(1, int(args[-1]))
        args = args[:-1]
    key = _find_item_key(" ".join(args))
    inv = p.get("inventory", {})
    if not key or inv.get(key, 0) <= 0:
        _send(self, data, userId, threadId, type, "❌", "KHÔNG CÓ VẬT PHẨM", "  Ngươi không có vật phẩm này trong túi đồ.")
        return
    qty = min(qty, inv[key])
    it = SHOP_ITEMS[key]
    gain = int(it["price"] * qty * SELL_RATE_PCT / 100)
    inv[key] -= qty
    if inv[key] <= 0:
        del inv[key]
    p["zeni"] = p.get("zeni", 0) + gain
    _save_player(uid, p)
    body = f"  Đã bán {it['emoji']} **{it['name']}** x{qty} — +[[c:{COL_ZENI}]]{_format_num(gain)} Zeni[[/]]"
    _send(self, data, userId, threadId, type, "🛒", "BÁN THÀNH CÔNG", body)
def _cmd_use(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        _send(self, data, userId, threadId, type, "❓", "CÚ PHÁP", f"  Dùng: **{_cc(self)} use <tên đồ ăn>**")
        return
    key = _find_item_key(" ".join(args))
    inv = p.get("inventory", {})
    if not key or inv.get(key, 0) <= 0:
        _send(self, data, userId, threadId, type, "❌", "KHÔNG CÓ VẬT PHẨM", "  Ngươi không có vật phẩm này trong túi đồ.")
        return
    it = SHOP_ITEMS[key]
    if it["cat"] != "food":
        _send(self, data, userId, threadId, type, "⚠️", "KHÔNG THỂ DÙNG", f"  {it['name']} không phải đồ ăn — quần áo dùng **{_cc(self)} equip**.")
        return
    effect = it.get("effect")
    result = ""
    if effect == "full_ki":
        p["ki"] = p.get("ki_max", 100)
        result = f"Hồi đầy KI ({p['ki']}/{p.get('ki_max', 100)})!"
    elif effect == "ki":
        p["ki"] = min(p.get("ki_max", 100), p.get("ki", 0) + it["value"])
        result = f"+{it['value']} KI (hiện {p['ki']}/{p.get('ki_max', 100)})"
    elif effect == "ki_exp":
        p["ki"] = min(p.get("ki_max", 100), p.get("ki", 0) + it["value"])
        p["exp"] = p.get("exp", 0) + int(it["value"] / 2)
        result = f"+{it['value']} KI, +{int(it['value']/2)} EXP"
    elif effect == "exp":
        p["exp"] = p.get("exp", 0) + it["value"]
        result = f"+{it['value']} EXP"
    inv[key] -= 1
    if inv[key] <= 0:
        del inv[key]
    _save_player(uid, p)
    body = f"  Dùng {it['emoji']} **{it['name']}**: [[c:{COL_GREEN}]]{result}[[/]]"
    _send(self, data, userId, threadId, type, "🍽️", "SỬ DỤNG VẬT PHẨM", body)
_UNEQUIP_SLOT_ALIASES = {"giap": "clothes", "ao": "clothes", "clothes": "clothes",
                          "mu": "head", "non": "head", "head": "head"}
def _cmd_equip(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    equipped = p.get("equipped") or {}
    if not args:
        lines = []
        for slot in EQUIP_SLOTS:
            cur = equipped.get(slot)
            label = EQUIP_SLOT_LABEL[slot]
            if cur and cur in SHOP_ITEMS:
                it = SHOP_ITEMS[cur]
                lines.append(f"  {label}: {it['emoji']} **{it['name']}** (+{it['power_pct']}% Power)")
            else:
                lines.append(f"  {label}: [[c:{COL_GREY}]](trống)[[/]]")
        body = "\n".join(lines) + f"\n\n  Dùng **{_cc(self)} equip <tên>** để trang bị, **{_cc(self)} equip tat giap/mu** để tháo."
        _send(self, data, userId, threadId, type, "👕", "TRANG BỊ", body)
        return
    if args[0].lower() in ("tat", "off", "thao"):
        slot = _UNEQUIP_SLOT_ALIASES.get(args[1].lower()) if len(args) > 1 else None
        if slot:
            equipped[slot] = None
            body = f"  Đã tháo {EQUIP_SLOT_LABEL[slot]}."
        else:
            equipped["clothes"], equipped["head"] = None, None
            body = "  Đã tháo toàn bộ trang bị."
        p["equipped"] = equipped
        _save_player(uid, p)
        _send(self, data, userId, threadId, type, "👕", "TRANG BỊ", body)
        return
    key = _find_item_key(" ".join(args))
    inv = p.get("inventory", {})
    if not key or SHOP_ITEMS[key]["cat"] not in EQUIP_SLOTS or inv.get(key, 0) <= 0:
        _send(self, data, userId, threadId, type, "❌", "KHÔNG THỂ TRANG BỊ", "  Ngươi cần sở hữu món giáp/mũ này trước (mua ở shop).")
        return
    it = SHOP_ITEMS[key]
    slot = it["cat"]
    equipped[slot] = key
    p["equipped"] = equipped
    _save_player(uid, p)
    body = f"  Đã trang bị {it['emoji']} **{it['name']}**! (+{it['power_pct']}% Power)\n  Power hiện tại: [[c:{COL_GOLD}]]{_format_num(_total_power(p))}[[/]]"
    _send(self, data, userId, threadId, type, "👕", "TRANG BỊ THÀNH CÔNG", body)
def _cmd_inventory(self, data, userId, threadId, type, p):
    inv = p.get("inventory", {})
    if not inv:
        _send(self, data, userId, threadId, type, "🎒", "TÚI ĐỒ", f"  Túi đồ trống. Dùng **{_cc(self)} shop** để mua sắm.")
        return
    equipped = p.get("equipped") or {}
    if not isinstance(equipped, dict):
        equipped = {"clothes": equipped}
    shop_lines, collectible_lines = [], []
    for key, qty in inv.items():
        if key in SHOP_ITEMS:
            it = SHOP_ITEMS[key]
            tag = " [[c:" + COL_CYAN + "]](đang mặc)[[/]]" if key in equipped.values() else ""
            shop_lines.append(f"  {it['emoji']} **{it['name']}** x{qty}{tag}")
        else:
            collectible_lines.append(f"  🎁 {key} x{qty}")
    body = f"Zeni: [[c:{COL_ZENI},b]]{_format_num(p.get('zeni', 0))}[[/]]\n\n"
    if shop_lines:
        body += "**Vật phẩm mua từ Shop:**\n" + "\n".join(shop_lines) + "\n\n"
    if collectible_lines:
        body += "**Chiến lợi phẩm từ Boss:**\n" + "\n".join(collectible_lines)
    _send(self, data, userId, threadId, type, "🎒", "TÚI ĐỒ", body.strip())
_COMING_SOON = {
    "breaklimit": "Phá Giới Hạn (Break Limit)",
    "transform": "Biến Hình nâng cao (đã có bản cơ bản ở `form`)",
    "bang": "Bang Hội / Clan", "clan": "Bang Hội / Clan",
    "quest": "Nhiệm Vụ", "mission": "Nhiệm Vụ",
    "daily": "Điểm Danh Hàng Ngày",
    "pvp": "Đấu Trường PvP (so tài với người chơi khác)",
    "worldboss": "Boss Thế Giới (đại chiến nhiều người)",
    "dragonball": "Thu Thập Ngọc Rồng", "shenron": "Triệu Hồi Shenron",
    "tournament": "Giải Đấu Võ Thuật",
    "top": "Bảng Xếp Hạng", "rank": "Bảng Xếp Hạng",
    "gift": "Quà Tặng", "event": "Sự Kiện",
}
def _cmd_coming_soon(self, data, userId, threadId, type, label):
    body = f"  Hệ thống **{label}** thuộc các lớp xây dựng tiếp theo, hiện chưa mở.\n  Sẽ có trong bản cập nhật sau."
    _send(self, data, userId, threadId, type, "🚧", "SẮP RA MẮT", body)
def _cmd_help(self, data, userId, threadId, type):
    cc = _cc(self)
    body = (
        f"[[c:{COL_GOLD},b]]NHÂN VẬT[[/]]\n"
        f"  **{cc} dangky <tên>** — tạo chiến binh, roll ngẫu nhiên 1 trong 50 chủng tộc\n"
        f"  **{cc} race [list]** — xem chủng tộc của ngươi / toàn bộ 50 chủng tộc\n"
        f"  **{cc} info / profile** — xem hồ sơ\n"
        f"  **{cc} i** — xem bảng chỉ số nhân vật (HP, form, trang bị...)\n"
        f"  **{cc} power** — xem sức mạnh\n"
        f"  **{cc} level** — xem cấp độ/EXP\n"
        f"  **{cc} ki** — xem năng lượng KI\n\n"
        f"[[c:{COL_ORANGE},b]]LUYỆN TẬP[[/]]\n"
        f"  **{cc} train** — luyện tập tăng EXP\n"
        f"  **{cc} form [tên]** — kích hoạt biến hình đã mở khoá\n"
        f"  **{cc} sup [tên sư phụ]** — bái sư để mở chiêu đặc biệt\n"
        f"  **{cc} skill [learn/upgrade] <tên>** — xem/học/nâng cấp chiêu\n\n"
        f"[[c:{COL_RED},b]]CHIẾN ĐẤU[[/]]\n"
        f"  **{cc} arena [tầng]** — đấu trường PvE, thắng nhận EXP + mở tầng mới\n"
        f"  **{cc} boss [tên]** — đấu 17 boss theo phim, nhiều phase, rơi đồ\n\n"
        f"[[c:{COL_ZENI},b]]MUA SẮM[[/]]\n"
        f"  **{cc} shop [clothes/food/misc]** — xem cửa hàng\n"
        f"  **{cc} buy / sell <tên>** — mua / bán vật phẩm\n"
        f"  **{cc} use <tên>** — dùng đồ ăn\n"
        f"  **{cc} equip <tên>** — trang bị giáp/mũ (2 slot riêng)\n"
        f"  **{cc} equip tat [giap/mu]** — tháo trang bị\n"
        f"  **{cc} inventory** — xem túi đồ\n\n"
        f"[[c:{COL_GREY}]]🚧 Còn lại: pvp/bang/quest/ngọc rồng/rank — lớp sau.[[/]]"
    )
    _send(self, data, userId, threadId, type, "🐉", "DRAGON BALL LEGEND — HƯỚNG DẪN", body)
def dragonBallCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:] if len(parts) > 1 else []
    sub = args[0].lower() if args else ""
    rest = args[1:]
    if sub in ("", "help", "?", "h", "huongdan"):
        _cmd_help(self, data, userId, threadId, type)
        return
    if sub in ("dangky", "register", "dk"):
        _cmd_dangky(self, data, userId, threadId, type, rest)
        return
    p = _load_player(uid)
    if not p:
        _send(self, data, userId, threadId, type, "⚠️", "CHƯA ĐĂNG KÝ", f"  Dùng **{_cc(self)} dangky <tên>** để tạo chiến binh trước.")
        return
    p = _ensure_fields(p)
    if sub == "race":
        _cmd_race(self, data, userId, threadId, type, p, rest)
    elif sub in ("info", "profile", "hoso"):
        _cmd_info(self, data, userId, threadId, type, p)
    elif sub == "i":
        _cmd_char_stats(self, data, userId, threadId, type, p)
    elif sub == "power":
        _cmd_power(self, data, userId, threadId, type, p)
    elif sub == "level":
        _cmd_level(self, data, userId, threadId, type, p)
    elif sub == "ki":
        _cmd_ki(self, data, userId, threadId, type, p)
    elif sub == "train":
        _cmd_train(self, data, userId, threadId, type, p)
    elif sub == "form":
        _cmd_form(self, data, userId, threadId, type, p, rest)
    elif sub == "sup":
        _cmd_sup(self, data, userId, threadId, type, p, rest)
    elif sub == "skill":
        _cmd_skill(self, data, userId, threadId, type, p, rest)
    elif sub == "arena":
        _cmd_arena(self, data, userId, threadId, type, p, rest)
    elif sub == "boss":
        _cmd_boss(self, data, userId, threadId, type, p, rest)
    elif sub == "shop":
        _cmd_shop(self, data, userId, threadId, type, p, rest)
    elif sub == "buy":
        _cmd_buy(self, data, userId, threadId, type, p, rest)
    elif sub == "sell":
        _cmd_sell(self, data, userId, threadId, type, p, rest)
    elif sub == "use":
        _cmd_use(self, data, userId, threadId, type, p, rest)
    elif sub == "equip":
        _cmd_equip(self, data, userId, threadId, type, p, rest)
    elif sub in ("inventory", "tuido", "kho"):
        _cmd_inventory(self, data, userId, threadId, type, p)
    elif sub in _COMING_SOON:
        _cmd_coming_soon(self, data, userId, threadId, type, _COMING_SOON[sub])
    else:
        body = f"  Lệnh '{sub}' không tồn tại!\n\n  Dùng **{_cc(self)} help** để xem hướng dẫn."
        _send(self, data, userId, threadId, type, "❓", "LỆNH KHÔNG HỢP LỆ", body)
dependencies = {
    "name": "dragonball",
    "permission": 0,
    "cooldown": 0,
    "description": "Dragon Ball Legend: Huyền Thoại Chiến Binh",
    "alias": list(PREFIX_ALIASES),
    "main": dragonBallCommand,
}