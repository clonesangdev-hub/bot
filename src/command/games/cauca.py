from app.core.index import *
import os
import sys as _sys
import json
import time
import datetime
import random
import tempfile
import threading
des = {
    'version': "6.0.0",
    'credits': "taipham",
    'description': "CÂU CÁ VẠN GIỚI - mini-game câu cá, bán cá lấy FishCoin",
    'category': "Game",
}
_CAUCA_DIR = os.path.dirname(os.path.abspath(__file__))
if _CAUCA_DIR not in _sys.path:
    _sys.path.insert(0, _CAUCA_DIR)
try:
    from cauca_cards import render_action_card as _cc_draw_action_card
    from cauca_cards import render_tank_card as _cc_draw_tank_card
    from cauca_cards import render_legendary_card as _cc_draw_legendary_card
    from cauca_cards import render_top_card as _cc_draw_top_card
    from cauca_cards import render_boss_card as _cc_draw_boss_card
    _CC_CARDS_IMPORT_ERROR = None
except Exception as _e:
    _CC_CARDS_IMPORT_ERROR = f"{type(_e).__name__}: {_e}"
    _cc_draw_action_card = None
    _cc_draw_tank_card = None
    _cc_draw_legendary_card = None
    _cc_draw_top_card = None
    _cc_draw_boss_card = None
try:
    import cadaichien as _cc_cadc
    _CC_CADC_IMPORT_ERROR = None
except Exception as _e:
    _CC_CADC_IMPORT_ERROR = f"{type(_e).__name__}: {_e}"
    _cc_cadc = None
DATA_DIR = "data/cauca"
COLOR_RED    = "c_db342e"
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_ORANGE = "c_f27806"
DIV = "· · ·"
def _cc(self):
    px = None
    for attr in ("prefix", "PREFIX", "botPrefix", "commandPrefix"):
        val = getattr(self, attr, None)
        if val:
            px = val
            break
    if px is None:
        getter = getattr(self, "getPrefix", None)
        if callable(getter):
            try:
                px = getter()
            except Exception:
                px = None
    if not px:
        px = ","
    return f"{px}cc"
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def _cc_msg_box(title_emoji, title, body):
    return f"{title_emoji} {title}\n{DIV}\n{body}\n{DIV}"
def _cc_rich_style_tag(style):
    if not style:
        return None
    if style == "b":
        return "b,f_12"
    if style.endswith("+b"):
        return f"{style[:-2]},b,f_12"
    return f"{style},f_12"
def _cc_reply_rich(self, data, userId, threadId, type, parts):
    cursor, styles, out = 0, [], []
    for text, style in parts:
        tag = _cc_rich_style_tag(style)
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
def _cc_format_vn(n):
    n = int(n)
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    groups = []
    while len(s) > 3:
        groups.insert(0, s[-3:])
        s = s[:-3]
    groups.insert(0, s)
    return sign + ".".join(groups)
def _cc_format_en(n):
    return f"{int(n):,}"
def _cc_fmt_kg(kg):
    return f"{kg:.1f}".rstrip("0").rstrip(".") if "." in f"{kg:.1f}" else f"{kg:.1f}"
def _cc_roll_kg(fish):
    lo, hi = fish["kg"]
    return round(random.triangular(lo, hi, hi), 1)
_cc_locks = {}
_cc_locks_guard = threading.Lock()
def _cc_player_lock(uid):
    with _cc_locks_guard:
        if uid not in _cc_locks:
            _cc_locks[uid] = threading.Lock()
        return _cc_locks[uid]
def _cc_path_player(uid):
    return os.path.join(DATA_DIR, f"{uid}.json")
def _cc_load_raw(uid):
    lock = _cc_player_lock(uid)
    with lock:
        path = _cc_path_player(uid)
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
def _cc_save(uid, data):
    lock = _cc_player_lock(uid)
    with lock:
        path = _cc_path_player(uid)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
def _cc_new_player(name):
    return {
        "name": name,
        "fishcoin": 0,
        "tuvi": 0,
        "hai_tran": 0,
        "rod_id": "rod_tre",
        "owned_rods": ["rod_tre"],
        "dapcan_level": 0,
        "boat_id": "boat1",
        "owned_boats": ["boat1"],
        "bait_id": None,
        "map_id": "ho_nuoc_ngot",
        "session": None,
        "bag": {},
        "items": {},
        "ngu_pha": [],
        "pity": 0,
        "exp": 0,
        "skills": {"allure": 0, "strength": 0, "midas": 0, "insight": 0, "spirit": 0},
        "quests": {"date": None, "list": []},
        "daily": {"streak": 0, "last_date": None},
        "island_npc": None,
        "island_last_claim": 0,
        "tank": {"creatures": [], "last_claim": 0},
        "stats": {"total_catches": 0, "total_kg": 0.0, "total_earned": 0, "biggest_fish": None, "biggest_kg": 0.0, "total_sessions": 0, "ever_hai_tran": False, "cuchiem_plus_catches": 0},
        "explored_maps": [],
        "achievements_claimed": [],
        "tournament": {"week": None, "score": 0, "joined": False, "last_result": None},
        "clan_id": None,
        "adventure_progress": {"vuc_tham_casts": 0},
        "adventure_claimed": [],
        "created_at": int(time.time()),
        "pending_confirm": None,
        "boat_broken": False,
        "nguthanh": False,
        "autofill": False,
        "active_luck_buff_pct": 0,
        "vip_until": 0,
        "vip_ever": False,
        "vip_last_claim": None,
        "long_cung_unlocked": False,
    }
def _cc_pick_avatar_url(d):
    if not isinstance(d, dict):
        return None
    for k in ("avatar", "avt", "avatarUrl", "avatar_url", "avatar_lg", "avatar_25", "avatar_120"):
        v = d.get(k)
        if v and isinstance(v, str) and v.startswith("http"):
            return v
    return None
def _cc_fetch_avatar_local(self, uid):
    try:
        avatar_url = None
        fn = getattr(self, "fetchUserInfo", None)
        if callable(fn):
            try:
                info = fn(str(uid))
            except Exception as e:
                info = None
            if isinstance(info, dict):
                profiles = info.get("changed_profiles") or info.get("profiles") or {}
                if isinstance(profiles, dict):
                    prof = profiles.get(str(uid))
                    if prof is None and len(profiles) == 1:
                        prof = next(iter(profiles.values()))
                    avatar_url = _cc_pick_avatar_url(prof)
                if not avatar_url:
                    avatar_url = _cc_pick_avatar_url(info)
        if not avatar_url:
            for meth in ("userAvatar", "getAvatar", "getUserAvatar", "avatarUser", "getUserInfo"):
                fn2 = getattr(self, meth, None)
                if not callable(fn2):
                    continue
                try:
                    r = fn2(str(uid))
                except Exception:
                    r = None
                if isinstance(r, str) and r.startswith("http"):
                    avatar_url = r
                    break
                if isinstance(r, dict):
                    avatar_url = _cc_pick_avatar_url(r)
                    if not avatar_url:
                        profiles = r.get("changed_profiles") or {}
                        if isinstance(profiles, dict):
                            avatar_url = _cc_pick_avatar_url(profiles.get(str(uid)))
                    if avatar_url:
                        break
        if not avatar_url or not str(avatar_url).startswith("http"):
            return None
        import urllib.request
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
        os.close(tmp_fd)
        req = urllib.request.Request(str(avatar_url), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp, open(tmp_path, "wb") as f_out:
            f_out.write(resp.read())
        return tmp_path
    except Exception as e:
        return None
def _cc_get_player(self, userId):
    uid = str(userId)
    p = _cc_load_raw(uid)
    if p is None:
        try:
            name = self.userName(uid) or "Đạo hữu"
        except Exception:
            name = "Đạo hữu"
        p = _cc_new_player(name)
        _cc_save(uid, p)
    base = _cc_new_player(p.get("name", "Đạo hữu"))
    for k, v in base.items():
        if k not in p:
            p[k] = v
    for sk_id in base.get("skills", {}):
        p.setdefault("skills", {}).setdefault(sk_id, 0)
    _cc_clean_bag(p, uid)
    _cc_tank_ensure_clock(p, uid)
    return p
def _cc_clean_bag(p, uid=None):
    bag = p.get("bag")
    if not isinstance(bag, dict):
        p["bag"] = {}
        return
    changed = False
    for fid in list(bag.keys()):
        if _cc_fish_by_id(fid) is None:
            del bag[fid]
            changed = True
    if changed and uid:
        _cc_save(uid, p)
MAPS = [
    {"id": "ho_nuoc_ngot",   "name": "Hồ Nước Ngọt",     "emoji": "🏞️", "biome": "song"},
    {"id": "bien_ngoc_than", "name": "Biển Ngọc Thần",   "emoji": "🌊", "biome": "bien"},
    {"id": "bang_tuyet",     "name": "Biển Băng Tuyết",  "emoji": "❄️", "biome": "bang_tuyet"},
    {"id": "vuc_tham",       "name": "Vực Thẳm",         "emoji": "🕳️", "biome": "vuc"},
    {"id": "long_cung",      "name": "Long Cung (Biển Vàng)", "emoji": "🐉", "biome": "long_cung", "vip_only": True},
]
def _cc_map_by_id(map_id):
    return next((m for m in MAPS if m["id"] == map_id), MAPS[0])
ROD_SHOP = [
    {"id": "rod_tre",   "name": "Cần Tre Thường",         "emoji": "🎋", "price": 0,           "price_ht": 0, "catch_bonus": 0,  "rare_bonus": 0,  "sell_bonus": 0,  "exp_bonus": 0,  "desc": "Cần mặc định, ai cũng có sẵn."},
    {"id": "rod_truc",  "name": "Cần Trúc Tinh Luyện",    "emoji": "🎣", "price": 200_000,     "price_ht": 0, "catch_bonus": 5,  "rare_bonus": 0,  "sell_bonus": 0,  "exp_bonus": 0,  "desc": "+5% tỉ lệ dính cá."},
    {"id": "rod_thep",  "name": "Cần Thép Cường Hóa",     "emoji": "🔩", "price": 1_500_000,   "price_ht": 0, "catch_bonus": 10, "rare_bonus": 0,  "sell_bonus": 3,  "exp_bonus": 3,  "desc": "+10% tỉ lệ dính cá, +3% giá bán, +3% EXP."},
    {"id": "rod_than",  "name": "Cần Thần Long",          "emoji": "🐉", "price": 12_000_000,  "price_ht": 0, "catch_bonus": 20, "rare_bonus": 5,  "sell_bonus": 6,  "exp_bonus": 6,  "desc": "+20% tỉ lệ dính cá, +5% cá hiếm, +6% giá bán, +6% EXP."},
    {"id": "rod_vang",  "name": "Cần Vàng Ròng",          "emoji": "🟡", "price": 50_000_000,  "price_ht": 0, "catch_bonus": 30, "rare_bonus": 8,  "sell_bonus": 10, "exp_bonus": 10, "desc": "+30% tỉ lệ dính cá, +8% cá hiếm, +10% giá bán, +10% EXP."},
    {"id": "rod_kim_cuong","name": "Cần Kim Cương Hắc Ám","emoji": "💎", "price": 300_000_000, "price_ht": 1, "catch_bonus": 45, "rare_bonus": 15, "sell_bonus": 15, "exp_bonus": 15, "desc": "+45% tỉ lệ dính cá, +15% cá hiếm, +15% giá bán, +15% EXP."},
    {"id": "rod_thien_menh","name": "Cần Thiên Mệnh Chi Chủ","emoji": "👑","price": 2_000_000_000,"price_ht": 3,"catch_bonus": 70,"rare_bonus": 25, "sell_bonus": 20, "exp_bonus": 20, "desc": "+70% tỉ lệ dính cá, +25% cá hiếm, +20% giá bán, +20% EXP."},
    {"id": "rod_hong_hoang","name": "Cần Hồng Hoang",     "emoji": "🌑", "price": 6_000_000_000,  "price_ht": 6,  "catch_bonus": 80, "rare_bonus": 30, "sell_bonus": 24, "exp_bonus": 24, "desc": "+80% tỉ lệ dính cá, +30% cá hiếm, +24% giá bán, +24% EXP."},
    {"id": "rod_hon_don","name": "Cần Hỗn Độn",           "emoji": "🌀", "price": 20_000_000_000, "price_ht": 12, "catch_bonus": 88, "rare_bonus": 35, "sell_bonus": 30, "exp_bonus": 30, "desc": "+88% tỉ lệ dính cá, +35% cá hiếm, +30% giá bán, +30% EXP."},
    {"id": "rod_thai_cuc","name": "Cần Thái Cực",         "emoji": "☯️", "price": 60_000_000_000, "price_ht": 25, "catch_bonus": 95, "rare_bonus": 40, "sell_bonus": 38, "exp_bonus": 38, "desc": "+95% tỉ lệ dính cá, +40% cá hiếm, +38% giá bán, +38% EXP — cần tối thượng."},
    {"id": "rod_ngu_ton",   "name": "Cần Ngư Tôn",            "emoji": "🌟", "price": 0, "price_ht": 0, "catch_bonus": 40, "rare_bonus": 12, "sell_bonus": 12, "exp_bonus": 12, "desc": "+40% tỉ lệ dính cá, +12% cá hiếm, +12% giá bán, +12% EXP — quà tặng độc quyền VIP.", "hidden": True},
]
def _cc_rod_by_id(rod_id):
    return next((r for r in ROD_SHOP if r["id"] == rod_id), ROD_SHOP[0])
BOAT_SHOP = [
    {"id": "boat1",  "name": "Thúng Câu Nhỏ",        "emoji": "🛶", "price": 0,                 "price_ht": 0,  "capacity_ton": 0.1,     "desc": "Thuyền mặc định, ai cũng có sẵn."},
    {"id": "boat2",  "name": "Thuyền Gỗ Trống",      "emoji": "⛵", "price": 100_000,           "price_ht": 0,  "capacity_ton": 0.5,     "desc": "Sức chứa 0.5 Tấn."},
    {"id": "boat3",  "name": "Thuyền Động Cơ Nhỏ",   "emoji": "🚤", "price": 1_000_000,         "price_ht": 0,  "capacity_ton": 1.5,     "desc": "Sức chứa 1.5 Tấn."},
    {"id": "boat4",  "name": "Thuyền Máy Lớn",       "emoji": "🚢", "price": 5_000_000,         "price_ht": 0,  "capacity_ton": 5,       "desc": "Sức chứa 5 Tấn."},
    {"id": "boat5",  "name": "Tàu Ráp Lưới",         "emoji": "🎣", "price": 20_000_000,        "price_ht": 0,  "capacity_ton": 15,      "desc": "Sức chứa 15 Tấn."},
    {"id": "boat6",  "name": "Tàu Viễn Dương",       "emoji": "⛴️", "price": 100_000_000,       "price_ht": 0,  "capacity_ton": 50,      "desc": "Sức chứa 50 Tấn."},
    {"id": "boat7",  "name": "Tàu Đánh Cá Siêu Cấp", "emoji": "🛥️", "price": 500_000_000,       "price_ht": 0,  "capacity_ton": 250,     "desc": "Sức chứa 250 Tấn."},
    {"id": "boat8",  "name": "Du Thuyền Siêu Tốc",   "emoji": "🚀", "price": 2_000_000_000,     "price_ht": 1,  "capacity_ton": 1_000,   "desc": "Sức chứa 1,000 Tấn."},
    {"id": "boat9",  "name": "Siêu Tàu Vũ Trụ",      "emoji": "🛸", "price": 10_000_000_000,    "price_ht": 2,  "capacity_ton": 5_000,   "desc": "Sức chứa 5,000 Tấn."},
    {"id": "boat10", "name": "Chiến Hạm Đại Dương",  "emoji": "⚓", "price": 30_000_000_000,    "price_ht": 5,  "capacity_ton": 25_000,  "desc": "Sức chứa 25,000 Tấn."},
    {"id": "boat11", "name": "Pháo Đài Biển Sâu",    "emoji": "🏰", "price": 100_000_000_000,   "price_ht": 10, "capacity_ton": 100_000, "desc": "Sức chứa 100,000 Tấn."},
]
for _b in BOAT_SHOP:
    _b["capacity_kg"] = int(_b["capacity_ton"] * 1000)
def _cc_boat_by_id(boat_id):
    return next((b for b in BOAT_SHOP if b["id"] == boat_id), BOAT_SHOP[0])
def _cc_bag_total_kg(p):
    return sum(s["kg"] for s in p["bag"].values())
def _cc_repair_cost(boat):
    return max(5_000, int(boat["price"] * 0.05))
RANK_TIERS = [
    {"name": "Ngư Dân Tập Sự",     "min_exp": 0,        "catch_bonus": 0},
    {"name": "Ngư Thủ Sơ Cấp",     "min_exp": 1_000,    "catch_bonus": 1},
    {"name": "Ngư Thủ Trung Cấp",  "min_exp": 5_000,    "catch_bonus": 2},
    {"name": "Ngư Thủ Cao Cấp",    "min_exp": 20_000,   "catch_bonus": 3},
    {"name": "Ngư Thủ Tinh Anh",   "min_exp": 50_000,   "catch_bonus": 4},
    {"name": "Đại Ngư Sư",         "min_exp": 150_000,  "catch_bonus": 5},
    {"name": "Ngư Vương",          "min_exp": 400_000,  "catch_bonus": 7},
    {"name": "Ngư Thủ Huyền Thoại","min_exp": 1_000_000,"catch_bonus": 10},
]
def _cc_rank_by_exp(exp):
    current = RANK_TIERS[0]
    nxt = None
    for i, r in enumerate(RANK_TIERS):
        if exp >= r["min_exp"]:
            current = r
            nxt = RANK_TIERS[i + 1] if i + 1 < len(RANK_TIERS) else None
        else:
            break
    return current, nxt
BAIT_SHOP = [
    {"id": "bait_bot",      "name": "Mồi Bột",              "emoji": "🐛", "price": 100,      "biome_boost": None,         "rare_pct": 0,  "big_pct": 0,  "catch_pct": 5,  "vinh_vien": False, "desc": "Tăng 5% cơ hội dính cá."},
    {"id": "bait_trung",    "name": "Mồi Trùng Huyết",      "emoji": "🩸", "price": 500,      "biome_boost": None,         "rare_pct": 5,  "big_pct": 0,  "catch_pct": 10, "vinh_vien": False, "desc": "Tăng 10% dính cá, 5% may mắn."},
    {"id": "bait_tom",      "name": "Mồi Tôm Tươi",         "emoji": "🦐", "price": 2_000,    "biome_boost": None,         "rare_pct": 0,  "big_pct": 20, "catch_pct": 0,  "vinh_vien": False, "desc": "Tăng 20% tỉ lệ gặp cá lớn (Big/Giant)."},
    {"id": "bait_gia",      "name": "Mồi Giả Chuyên Nghiệp","emoji": "🎣", "price": 50_000,   "biome_boost": None,         "rare_pct": 2,  "big_pct": 5,  "catch_pct": 3,  "vinh_vien": True,  "desc": "Mồi nhựa, dùng vĩnh viễn."},
    {"id": "bait_bi_truyen","name": "Thính Bí Truyền",      "emoji": "✨", "price": 10_000,   "biome_boost": None,         "rare_pct": 10, "big_pct": 0,  "catch_pct": 0,  "vinh_vien": False, "desc": "Thu hút cá hiếm cực mạnh."},
    {"id": "bait_bang",     "name": "Phấn Băng Hà",         "emoji": "❄️", "price": 25_000,   "biome_boost": "bang_tuyet", "rare_pct": 5,  "big_pct": 0,  "catch_pct": 0,  "vinh_vien": False, "desc": "Hiệu quả đặc biệt ở Biển Băng Tuyết."},
    {"id": "bait_lam_ngoc", "name": "Lam Ngọc Tinh",        "emoji": "💠", "price": 50_000,   "biome_boost": "bien",       "rare_pct": 6,  "big_pct": 0,  "catch_pct": 0,  "vinh_vien": False, "desc": "Thu hút cá vùng Biển Ngọc Thần."},
    {"id": "bait_nham",     "name": "Hỏa Nham Mồi",         "emoji": "🌋", "price": 30_000,   "biome_boost": "vuc",        "rare_pct": 6,  "big_pct": 0,  "catch_pct": 0,  "vinh_vien": False, "desc": "Kích thích cá lửa trồi lên cắn câu."},
    {"id": "bait_than",     "name": "Ngọc Thánh Hương",     "emoji": "⛩️", "price": 500_000,  "biome_boost": None,         "rare_pct": 15, "big_pct": 0,  "catch_pct": 0,  "vinh_vien": False, "desc": "Hương thơm thánh khiết, thu hút cá thần."},
    {"id": "bait_thien_la", "name": "Thiên La Địa Võng",    "emoji": "🕸️", "price": 1_000_000,"biome_boost": None,         "rare_pct": 25, "big_pct": 10, "catch_pct": 10, "vinh_vien": False, "desc": "Bủa vây cả vùng, tỉ lệ câu tăng vọt."},
]
def _cc_bait_by_id(bait_id):
    return next((b for b in BAIT_SHOP if b["id"] == bait_id), None)
RARITY_META = {
    "thuong":     {"label": "Thường",      "emoji": "⚪", "color": None,         "weight": 55},
    "dacbiet":    {"label": "Đặc Biệt",    "emoji": "🟢", "color": COLOR_GREEN,  "weight": 25},
    "hiem":       {"label": "Hiếm",        "emoji": "🔵", "color": "c_2e86db",   "weight": 12},
    "cuchiem":    {"label": "Cực Hiếm",    "emoji": "🟣", "color": "c_9b30d9",   "weight": 6},
    "huyenthoai": {"label": "Huyền Thoại", "emoji": "🟡", "color": COLOR_YELLOW, "weight": 1},
}
RARITY_ORDER = ["thuong", "dacbiet", "hiem", "cuchiem", "huyenthoai"]
EXP_BY_RARITY = {"thuong": 5, "dacbiet": 15, "hiem": 40, "cuchiem": 90, "huyenthoai": 200}
FISH_DB = [
    {"id": "ca_me_hoa",      "name": "Cá Mè Hoa",         "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.5, 3.0),  "price": 30},
    {"id": "ca_diec_vang",   "name": "Cá Diếc Vàng",      "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.2, 1.0),  "price": 25},
    {"id": "ca_ro_dong",     "name": "Cá Rô Đồng",        "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.1, 0.5),  "price": 20},
    {"id": "ca_chep_ta",     "name": "Cá Chép Ta",        "emoji": "🐠", "rarity": "thuong",  "biome": "song", "kg": (0.5, 4.0),  "price": 35},
    {"id": "ca_loc",         "name": "Cá Lóc",            "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.3, 2.0),  "price": 40},
    {"id": "ca_tram_co",     "name": "Cá Trắm Cỏ",        "emoji": "🐠", "rarity": "thuong",  "biome": "song", "kg": (1.0, 5.0),  "price": 45},
    {"id": "ca_bong",        "name": "Cá Bống",           "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.05, 0.3), "price": 15},
    {"id": "ca_linh",        "name": "Cá Linh",           "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.05, 0.2), "price": 18},
    {"id": "ca_troi_trang",  "name": "Cá Trôi Trắng",     "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.3, 2.5),  "price": 22},
    {"id": "ca_troi_den",    "name": "Cá Trôi Đen",       "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.3, 2.5),  "price": 20},
    {"id": "ca_me_hoa_bac",  "name": "Cá Mè Hoa Bạc",     "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.4, 2.0),  "price": 28},
    {"id": "ca_ro_phi",      "name": "Cá Rô Phi",         "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.2, 1.5),  "price": 24},
    {"id": "ca_chach_bun",   "name": "Cá Chạch Bùn",      "emoji": "🐟", "rarity": "thuong",  "biome": "song", "kg": (0.05, 0.3), "price": 16},
    {"id": "ca_com_bien",    "name": "Cá Cơm Biển",       "emoji": "🐟", "rarity": "thuong",  "biome": "bien", "kg": (0.02, 0.1), "price": 12},
    {"id": "ca_nuc_bien",    "name": "Cá Nục",            "emoji": "🐟", "rarity": "thuong",  "biome": "bien", "kg": (0.1, 0.4),  "price": 20},
    {"id": "muc_bien_nho",   "name": "Mực Biển Nhỏ",      "emoji": "🦑", "rarity": "thuong",  "biome": "bien", "kg": (0.1, 0.6),  "price": 35},
    {"id": "tom_bien_nho",   "name": "Tôm Biển Nhỏ",      "emoji": "🦐", "rarity": "thuong",  "biome": "bien", "kg": (0.05, 0.2), "price": 22},
    {"id": "ca_meo_vuc",     "name": "Cá Mèo Vực",        "emoji": "🐟", "rarity": "thuong",  "biome": "vuc",  "kg": (0.2, 1.0),  "price": 25},
    {"id": "san_ho_vuc_nho", "name": "San Hô Vực Nhỏ",    "emoji": "🪸", "rarity": "thuong",  "biome": "vuc",  "kg": (0.1, 0.4),  "price": 28},
    {"id": "ca_bang_nho",    "name": "Cá Băng Nhỏ",       "emoji": "🐟", "rarity": "thuong",  "biome": "bang_tuyet", "kg": (0.2, 1.0), "price": 30},
    {"id": "trai_ngoc_vang", "name": "Trai Ngọc Biển Vàng","emoji": "🦪", "rarity": "thuong",  "biome": "long_cung", "kg": (0.1, 0.5),  "price": 60},
    {"id": "ca_ho_trang",    "name": "Cá Hổ Trắng",       "emoji": "🐡", "rarity": "dacbiet", "biome": "song", "kg": (1.0, 6.0),  "price": 856},
    {"id": "ca_tre_vang",    "name": "Cá Trê Vàng Lớn",   "emoji": "🐡", "rarity": "dacbiet", "biome": "song", "kg": (1.0, 8.0),  "price": 343},
    {"id": "ca_chinh_bac",   "name": "Cá Chình Bạc",      "emoji": "🐍", "rarity": "dacbiet", "biome": "bien", "kg": (1.0, 4.0),  "price": 230},
    {"id": "ca_hong_ngoc",   "name": "Cá Hồng Ngọc",      "emoji": "🐠", "rarity": "dacbiet", "biome": "bien", "kg": (0.5, 3.0),  "price": 368},
    {"id": "ca_thu_xanh",    "name": "Cá Thu Xanh",       "emoji": "🐟", "rarity": "dacbiet", "biome": "bien", "kg": (1.0, 5.0),  "price": 207},
    {"id": "ca_du_vang",     "name": "Cá Đù Vàng",        "emoji": "🐟", "rarity": "dacbiet", "biome": "bien", "kg": (0.5, 2.0),  "price": 173},
    {"id": "ca_loc_bong_lon","name": "Cá Lóc Bông Lớn",   "emoji": "🐠", "rarity": "dacbiet", "biome": "song", "kg": (2.0, 7.0),  "price": 299},
    {"id": "phan_bang_ha",   "name": "Phàn Băng Hà",      "emoji": "❄️", "rarity": "dacbiet", "biome": "bang_tuyet", "kg": (1.0, 5.0), "price": 460},
    {"id": "ca_vuc_xam",     "name": "Cá Vực Xám",        "emoji": "🐡", "rarity": "dacbiet", "biome": "vuc",  "kg": (1.5, 6.0),  "price": 403},
    {"id": "tom_hoang_kim",  "name": "Tôm Hoàng Kim",     "emoji": "🦐", "rarity": "dacbiet", "biome": "long_cung", "kg": (0.3, 2.0), "price": 575},
    {"id": "ca_hoa_mai",     "name": "Cá Hoa Mai",        "emoji": "🐠", "rarity": "dacbiet", "biome": "song", "kg": (1.0, 5.0),  "price": 315},
    {"id": "muc_khong_lo",   "name": "Mực Khổng Lồ",      "emoji": "🦑", "rarity": "dacbiet", "biome": "bien", "kg": (2.0, 8.0),  "price": 420},
    {"id": "soi_bang_nho",   "name": "Sói Biển Băng",     "emoji": "🐺", "rarity": "dacbiet", "biome": "bang_tuyet", "kg": (2.0, 6.0), "price": 470},
    {"id": "rua_vang_nho",   "name": "Rùa Vàng Nhỏ",      "emoji": "🐢", "rarity": "dacbiet", "biome": "long_cung", "kg": (0.5, 2.0), "price": 550},
    {"id": "ca_am_ngu",      "name": "Cá Âm Ngư",         "emoji": "🦈", "rarity": "hiem",    "biome": "vuc",       "kg": (1.0, 4.0),  "price": 345},
    {"id": "ca_huyet_ngu",   "name": "Cá Huyết Ngư",      "emoji": "🦈", "rarity": "hiem",    "biome": "vuc",       "kg": (1.0, 5.0),  "price": 1328},
    {"id": "hai_cau_ca",     "name": "Hải Cẩu Cá",        "emoji": "🦭", "rarity": "hiem",    "biome": "bang_tuyet","kg": (5.0, 20.0), "price": 500},
    {"id": "ca_rong_bien",   "name": "Cá Rồng Biển",      "emoji": "🐉", "rarity": "hiem",    "biome": "bien",      "kg": (3.0, 10.0), "price": 690},
    {"id": "ca_map_nho",     "name": "Cá Mập Nhỏ",        "emoji": "🦈", "rarity": "hiem",    "biome": "bien",      "kg": (5.0, 15.0), "price": 575},
    {"id": "gau_ca_bang",    "name": "Gấu Cá Băng",       "emoji": "🐻", "rarity": "hiem",    "biome": "bang_tuyet","kg": (8.0, 25.0), "price": 805},
    {"id": "ca_ngu_long",    "name": "Cá Ngư Long",       "emoji": "🐊", "rarity": "hiem",    "biome": "song",      "kg": (3.0, 12.0), "price": 633},
    {"id": "ca_kim_long",    "name": "Cá Kim Long",       "emoji": "🐉", "rarity": "hiem",    "biome": "long_cung", "kg": (5.0, 15.0), "price": 1035},
    {"id": "ca_map_bua",     "name": "Cá Mập Búa",        "emoji": "🦈", "rarity": "hiem",    "biome": "bien",      "kg": (6.0, 18.0), "price": 780},
    {"id": "rong_bang_nho",  "name": "Rồng Băng Nhỏ",     "emoji": "🐉", "rarity": "hiem",    "biome": "bang_tuyet","kg": (6.0, 20.0), "price": 850},
    {"id": "ca_dien_quang",  "name": "Cá Điện Quang",     "emoji": "⚡", "rarity": "hiem",    "biome": "vuc",       "kg": (2.0, 8.0),  "price": 960},
    {"id": "giao_long_vang", "name": "Giao Long Vàng",    "emoji": "🐊", "rarity": "hiem",    "biome": "long_cung", "kg": (6.0, 18.0), "price": 1100},
    {"id": "ca_than_long_tu","name": "Cá Thần Long Tử",   "emoji": "🐲", "rarity": "cuchiem", "biome": "vuc", "kg": (10.0, 30.0), "price": 2200},
    {"id": "ca_phuong_hoang","name": "Cá Phượng Hoàng Biển","emoji": "🔥","rarity": "cuchiem", "biome": "bien","kg": (5.0, 15.0), "price": 2750},
    {"id": "ca_ma_vuc",      "name": "Cá Ma Vực Thẳm",    "emoji": "👻", "rarity": "cuchiem", "biome": "vuc", "kg": (8.0, 25.0),  "price": 2420},
    {"id": "bang_giao_long", "name": "Băng Giao Long",    "emoji": "🐊", "rarity": "cuchiem", "biome": "bang_tuyet", "kg": (10.0, 28.0), "price": 2640},
    {"id": "ca_sam_co",      "name": "Cá Sấm Cổ",         "emoji": "⚡", "rarity": "cuchiem", "biome": "song", "kg": (12.0, 30.0), "price": 2310},
    {"id": "ca_long_nu",     "name": "Cá Long Nữ",        "emoji": "🐡", "rarity": "cuchiem", "biome": "long_cung", "kg": (10.0, 25.0), "price": 3300},
    {"id": "ca_hac_long",    "name": "Cá Hắc Long",       "emoji": "🐉", "rarity": "cuchiem", "biome": "vuc", "kg": (12.0, 32.0), "price": 2600},
    {"id": "phuong_hoang_bang","name": "Phượng Hoàng Băng","emoji": "🔥", "rarity": "cuchiem", "biome": "bang_tuyet", "kg": (8.0, 22.0), "price": 2800},
    {"id": "ca_thanh_long",  "name": "Cá Thánh Long",     "emoji": "🐲", "rarity": "cuchiem", "biome": "long_cung", "kg": (12.0, 28.0), "price": 3400},
    {"id": "ca_beo",          "name": "Cá Béo",               "emoji": "🐡", "rarity": "huyenthoai", "biome": "vuc", "kg": (15.0, 50.0), "price": 5775},
    {"id": "ca_cuu_vi",      "name": "Cá Thần Thoại Cửu Vĩ", "emoji": "✨", "rarity": "huyenthoai", "biome": "vuc", "kg": (20.0, 50.0), "price": 5250},
    {"id": "ma_ngu",         "name": "Ma Ngư",               "emoji": "🌑", "rarity": "huyenthoai", "biome": "vuc", "kg": (15.0, 40.0), "price": 6090},
    {"id": "ca_chep_om_dua",  "name": "Cá Chép Om Dưa",       "emoji": "🐟", "rarity": "huyenthoai", "biome": "bien", "kg": (30.0, 80.0), "price": 6300},
    {"id": "huyen_bang_ta_quy","name": "Huyền Băng Tà Quy",   "emoji": "🐢", "rarity": "huyenthoai", "biome": "bang_tuyet", "kg": (25.0, 60.0), "price": 5775},
    {"id": "ca_thien_long",  "name": "Cá Thiên Long",        "emoji": "🐲", "rarity": "huyenthoai", "biome": "bien", "kg": (25.0, 70.0), "price": 6500},
    {"id": "than_qui_bang",  "name": "Thần Quy Băng",        "emoji": "🐢", "rarity": "huyenthoai", "biome": "bang_tuyet", "kg": (30.0, 70.0), "price": 7200},
    {"id": "long_vuong_ngu", "name": "Long Vương Ngư",       "emoji": "👑", "rarity": "huyenthoai", "biome": "long_cung", "kg": (35.0, 90.0), "price": 9000},
    {"id": "cu_giap_ma_ngu", "name": "Cự Giáp Ma Ngư",       "emoji": "🐊", "rarity": "huyenthoai", "biome": "song", "kg": (40.0, 100.0), "price": 8400, "min_dapcan": 12,
     "desc": "Con cá quỷ sở hữu lớp vảy giáp khổng lồ, cứng cáp. Phải đủ mạnh mới câu được."},
]
def _cc_fish_by_id(fish_id):
    return next((f for f in FISH_DB if f["id"] == fish_id), None)
FISH_ALIAS = {_f["id"]: f"c{_i}" for _i, _f in enumerate(FISH_DB, start=1)}
FISH_ALIAS_REVERSE = {v: k for k, v in FISH_ALIAS.items()}
def _cc_fish_short_id(fish_id):
    return FISH_ALIAS.get(fish_id, fish_id)
def _cc_resolve_fish_token(token):
    if not token:
        return None
    token = token.lower().strip()
    real_id = FISH_ALIAS_REVERSE.get(token)
    if real_id:
        return _cc_fish_by_id(real_id)
    fish = _cc_fish_by_id(token)
    if fish:
        return fish
    return next((f for f in FISH_DB if token in f["name"].lower().replace(" ", "")), None)
def _cc_fish_pool(biome, rarity, dapcan_level=0):
    def _ok(f):
        return f.get("min_dapcan", 0) <= dapcan_level
    pool = [f for f in FISH_DB if f["rarity"] == rarity and f["biome"] == biome and _ok(f)]
    if not pool:
        pool = [f for f in FISH_DB if f["rarity"] == rarity and f["biome"] == biome]
    if not pool:
        pool = [f for f in FISH_DB if f["rarity"] == rarity and _ok(f)]
    if not pool:
        pool = [f for f in FISH_DB if f["rarity"] == rarity]
    return pool
WEATHER_STATES = [
    {"id": "nang_nhe",  "name": "Nắng Nhẹ",  "emoji": "🌤️", "effect": "Tăng 5% tốc độ câu.",       "speed_pct": 5,  "rare_pct": 0},
    {"id": "nang_gat",  "name": "Nắng Gắt",  "emoji": "☀️",  "effect": "Tăng 10% tốc độ câu.",      "speed_pct": 10, "rare_pct": 0},
    {"id": "mua_phun",  "name": "Mưa Phùn",  "emoji": "🌦️", "effect": "Tăng 8% tỉ lệ cá Hiếm trở lên.", "speed_pct": 0, "rare_pct": 8},
    {"id": "giong_bao", "name": "Giông Bão", "emoji": "⛈️", "effect": "Giảm 10% tốc độ câu, nhưng +15% tỉ lệ cá Hiếm trở lên.", "speed_pct": -10, "rare_pct": 15},
    {"id": "suong_mu",  "name": "Sương Mù",  "emoji": "🌫️", "effect": "Không thay đổi gì đáng kể.", "speed_pct": 0, "rare_pct": 0},
]
def _cc_current_weather():
    slot = int(time.time() // (4 * 3600)) % len(WEATHER_STATES)
    return WEATHER_STATES[slot]
EVENTS = [
    {"id": "le_hoi_ca_xuan",  "months": [1, 2, 3],   "emoji": "🌸", "name": "Lễ Hội Cá Xuân",
     "effect": "+20% tỉ lệ cá Đặc Biệt trở lên, giảm 50% giá Mồi Bột & Mồi Trùng Huyết.", "rare_pct": 20},
    {"id": "dai_on_kiep",     "months": [4, 5, 6],   "emoji": "🌧️", "name": "Đại Ôn Kiếp",
     "effect": "Cá dữ xuất hiện nhiều hơn, +25% EXP nhưng tăng nhẹ tỉ lệ hụt câu.", "rare_pct": 10},
    {"id": "ma_ngu_xuat_hien","months": [7, 8, 9],   "emoji": "👻", "name": "Ma Ngư Xuất Hiện",
     "effect": "Cá Ma hiếm xuất hiện, +15% FishCoin khi bán cá trong lúc sự kiện chạy.", "rare_pct": 15},
    {"id": "dai_ngu_tong_ket","months": [10, 11, 12],"emoji": "🎆", "name": "Đại Ngư Tổng Kết",
     "effect": "Nhân đôi phần thưởng Nhiệm Vụ Hàng Ngày & Điểm Danh.", "rare_pct": 12},
]
def _cc_event_by_month(month):
    return next((e for e in EVENTS if month in e["months"]), None)
def _cc_active_event():
    now = time.localtime()
    ev = _cc_event_by_month(now.tm_mon)
    if not ev:
        return None
    rnd = random.Random(f"cc_event:{now.tm_year}-{now.tm_mon}-{now.tm_mday}")
    return ev if rnd.random() < 0.25 else None
def _cc_cmd_event(self, data, userId, threadId, type, p, args):
    now = time.localtime()
    active = _cc_active_event()
    lines = "\n".join(
        f"{e['emoji']} {e['name']}: Tháng {', '.join(str(m) for m in e['months'])}" for e in EVENTS
    )
    if active:
        status = (
            f"✅ ĐANG DIỄN RA: {active['emoji']} {active['name']}\n"
            f"  ℹ️ {active['effect']}"
        )
    else:
        status = "⏸️ Hiện không có sự kiện đặc biệt nào đang chạy."
    body = (
        f"📅 Tháng hiện tại: {now.tm_mon}\n\n"
        f"{status}\n"
        f"{DIV}\n"
        f"📅 Lịch sự kiện:\n{lines}"
    )
    self.replyMessageStyle(_cc_msg_box("🎆", "SỰ KIỆN THEO MÙA", body), data, threadId, type, color="or", title="", userId=userId)
TOURNAMENT_JOIN_COST = 5_000_000
TOURNAMENT_REWARDS = {
    1: {"fc": 50_000_000, "ht": 5, "label": "Top 1: 50M FishCoin + 5 HT + Huy Hiệu 👑"},
    2: {"fc": 20_000_000, "ht": 2, "label": "Top 2: 20M FishCoin + 2 HT 🥈"},
    3: {"fc": 10_000_000, "ht": 1, "label": "Top 3: 10M FishCoin + 1 HT 🥉"},
}
def _cc_current_iso_week():
    y, w, _ = datetime.date.today().isocalendar()
    return f"{y}-W{w:02d}"
def _cc_tournament_leaderboard(week):
    rows = []
    try:
        if os.path.isdir(DATA_DIR):
            for fname in os.listdir(DATA_DIR):
                if not fname.endswith(".json"):
                    continue
                uid = fname[:-5]
                raw = _cc_load_raw(uid)
                if not raw:
                    continue
                t = raw.get("tournament", {})
                if t.get("week") == week and t.get("joined"):
                    rows.append((uid, raw.get("name", "???"), t.get("score", 0)))
    except Exception:
        pass
    rows.sort(key=lambda r: r[2], reverse=True)
    return rows
def _cc_ensure_tournament(p, uid=None):
    cur_week = _cc_current_iso_week()
    t = p.setdefault("tournament", {"week": None, "score": 0, "joined": False, "last_result": None})
    if t.get("week") != cur_week:
        if t.get("joined") and t.get("week") and uid:
            board = _cc_tournament_leaderboard(t["week"])
            rank = next((i + 1 for i, r in enumerate(board[:3]) if r[0] == uid), None)
            if rank:
                reward = TOURNAMENT_REWARDS[rank]
                p["fishcoin"] = p.get("fishcoin", 0) + reward["fc"]
                p["hai_tran"] = p.get("hai_tran", 0) + reward["ht"]
                t["last_result"] = {"week": t["week"], "rank": rank, "fc": reward["fc"], "ht": reward["ht"]}
            else:
                t["last_result"] = None
        t["week"] = cur_week
        t["score"] = 0
        t["joined"] = False
    return t
def _cc_cmd_tournament(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    t = _cc_ensure_tournament(p, uid)
    if sub == "join":
        if t["joined"]:
            body = "  Đạo hữu đã đăng ký giải đấu tuần này rồi!"
            self.replyMessageStyle(_cc_msg_box("💫", "GIẢI ĐẤU NGƯ VƯƠNG", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if p["fishcoin"] < TOURNAMENT_JOIN_COST:
            body = f"  Không đủ FishCoin! Cần {_cc_format_vn(TOURNAMENT_JOIN_COST)} để đăng ký."
            self.replyMessageStyle(_cc_msg_box("💰", "GIẢI ĐẤU NGƯ VƯƠNG", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] -= TOURNAMENT_JOIN_COST
        t["joined"] = True
        t["score"] = 0
        _cc_save(uid, p)
        body = f"  🎉 Đăng ký thành công! Câu cá để tích điểm — mỗi kg cá = 1 điểm.\n  👉 Xem hạng: {_cc(self)} tournament top"
        self.replyMessageStyle(_cc_msg_box("🏆", "GIẢI ĐẤU NGƯ VƯƠNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub == "top":
        board = _cc_tournament_leaderboard(t["week"])
        parts = [(f"🏆 BXH GIẢI ĐẤU NGƯ VƯƠNG · Tuần {t['week']} 🏆\n", "b"), (f"{DIV}\n\n", None)]
        medals = ["🥇", "🥈", "🥉"]
        if not board:
            parts.append(("(Chưa có ai đăng ký tuần này)", None))
        for i, (ruid, name, score) in enumerate(board[:10]):
            rank_txt = medals[i] if i < 3 else f"{i + 1}."
            parts.append((f"{rank_txt} {name}: {score}đ\n", COLOR_YELLOW if i < 3 else None))
        _cc_reply_rich(self, data, userId, threadId, type, parts)
        return
    _cc_save(uid, p)
    status_txt = "✅ Đã đăng ký" if t["joined"] else "❌ Chưa đăng ký"
    body = (
        f"📅 Tuần: {t['week']}\n"
        f"Trạng thái: {status_txt}" + (f" · Điểm: {round(t['score'], 1)}đ" if t["joined"] else "") + "\n\n"
        f"🥇 QUY ĐỊNH:\n"
        f"• Mỗi kg cá câu được = 1 điểm\n"
        f"• {TOURNAMENT_REWARDS[1]['label']}\n"
        f"• {TOURNAMENT_REWARDS[2]['label']}\n"
        f"• {TOURNAMENT_REWARDS[3]['label']}\n\n"
        f"👉 {_cc(self)} tournament join (5M phí đăng ký)\n"
        f"👉 {_cc(self)} tournament top (xem bảng xếp hạng tuần)"
    )
    if t.get("last_result"):
        r = t["last_result"]
        body = f"🎉 Kết quả tuần {r['week']}: Hạng {r['rank']} — +{_cc_format_vn(r['fc'])} FishCoin, +{r['ht']} 🐚 Hải Trân!\n{DIV}\n" + body
        t["last_result"] = None
        _cc_save(uid, p)
    self.replyMessageStyle(_cc_msg_box("🥊", "GIẢI ĐẤU NGƯ VƯƠNG", body), data, threadId, type, color="or", title="", userId=userId)
CLAN_CREATE_COST = 2_000_000
CLANS_FILE = os.path.join(DATA_DIR, "_clans.json")
_cc_clans_lock = threading.Lock()
def _cc_load_clans():
    with _cc_clans_lock:
        try:
            with open(CLANS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
def _cc_save_clans(clans):
    with _cc_clans_lock:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = CLANS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(clans, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CLANS_FILE)
def _cc_clan_find_by_name(clans, name):
    key = name.strip().lower()
    for cid, c in clans.items():
        if c["name"].strip().lower() == key:
            return cid, c
    return None, None
def _cc_cmd_clan(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    clans = _cc_load_clans()
    if sub == "create":
        name = " ".join(args[1:]).strip()
        if not name:
            body = f"  Cú pháp: {_cc(self)} clan create <tên tộc>\n  VD: {_cc(self)} clan create Ngư Long Bang"
            self.replyMessageStyle(_cc_msg_box("⚠️", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if p.get("clan_id") and clans.get(p["clan_id"]):
            body = f"  Đạo hữu đang thuộc tộc [{clans[p['clan_id']]['name']}] rồi! Rời tộc trước: {_cc(self)} clan leave"
            self.replyMessageStyle(_cc_msg_box("⚠️", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if _cc_clan_find_by_name(clans, name)[0]:
            body = f"  Tên tộc [{name}] đã có người dùng, hãy chọn tên khác!"
            self.replyMessageStyle(_cc_msg_box("❌", "TỘC NGƯ DÂN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if p["fishcoin"] < CLAN_CREATE_COST:
            body = f"  Không đủ FishCoin! Cần {_cc_format_vn(CLAN_CREATE_COST)} để lập tộc."
            self.replyMessageStyle(_cc_msg_box("💰", "TỘC NGƯ DÂN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] -= CLAN_CREATE_COST
        clan_id = f"clan_{int(time.time())}_{uid[-4:]}"
        clans[clan_id] = {"id": clan_id, "name": name, "leader": uid, "members": [uid], "fund": 0, "created_at": int(time.time())}
        p["clan_id"] = clan_id
        _cc_save_clans(clans)
        _cc_save(uid, p)
        body = f"  🏰 Lập tộc [{name}] thành công! Đạo hữu là Tộc Trưởng.\n  💸 -{_cc_format_vn(CLAN_CREATE_COST)} FishCoin\n  👉 Mời bạn bè: {_cc(self)} clan join {name}"
        self.replyMessageStyle(_cc_msg_box("🎉", "LẬP TỘC THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub == "join":
        name = " ".join(args[1:]).strip()
        if not name:
            body = f"  Cú pháp: {_cc(self)} clan join <tên tộc>"
            self.replyMessageStyle(_cc_msg_box("⚠️", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if p.get("clan_id") and clans.get(p["clan_id"]):
            body = f"  Đạo hữu đang thuộc tộc [{clans[p['clan_id']]['name']}] rồi! Rời tộc trước: {_cc(self)} clan leave"
            self.replyMessageStyle(_cc_msg_box("⚠️", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        cid, c = _cc_clan_find_by_name(clans, name)
        if not c:
            body = f"  Không tìm thấy tộc [{name}]!\n  👉 Xem danh sách: {_cc(self)} clan list"
            self.replyMessageStyle(_cc_msg_box("❌", "TỘC NGƯ DÂN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        c["members"].append(uid)
        p["clan_id"] = cid
        _cc_save_clans(clans)
        _cc_save(uid, p)
        body = f"  🏰 Đã gia nhập tộc [{c['name']}]! Hiện có {len(c['members'])} thành viên."
        self.replyMessageStyle(_cc_msg_box("🎉", "GIA NHẬP THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub == "leave":
        cid = p.get("clan_id")
        c = clans.get(cid) if cid else None
        if not c:
            body = "  Đạo hữu chưa thuộc tộc nào!"
            self.replyMessageStyle(_cc_msg_box("⚠️", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if uid in c["members"]:
            c["members"].remove(uid)
        if c["leader"] == uid:
            if c["members"]:
                c["leader"] = c["members"][0]
            else:
                del clans[cid]
        p["clan_id"] = None
        _cc_save_clans(clans)
        _cc_save(uid, p)
        body = f"  Đạo hữu đã rời tộc [{c['name']}]."
        self.replyMessageStyle(_cc_msg_box("👋", "TỘC NGƯ DÂN", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub == "donate":
        amount = int(args[1]) if len(args) > 1 and args[1].isdigit() else 0
        cid = p.get("clan_id")
        c = clans.get(cid) if cid else None
        if not c:
            body = f"  Đạo hữu chưa thuộc tộc nào.\n  Dùng {_cc(self)} clan create <tên> để lập tộc."
            self.replyMessageStyle(_cc_msg_box("⚠️", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if amount <= 0:
            body = f"  Cú pháp: {_cc(self)} clan donate <số FishCoin>"
            self.replyMessageStyle(_cc_msg_box("⚠️", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if p["fishcoin"] < amount:
            body = f"  Không đủ FishCoin! Hiện có {_cc_format_vn(p['fishcoin'])}."
            self.replyMessageStyle(_cc_msg_box("💰", "TỘC NGƯ DÂN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] -= amount
        c["fund"] = c.get("fund", 0) + amount
        _cc_save_clans(clans)
        _cc_save(uid, p)
        body = f"  Đã đóng góp {_cc_format_vn(amount)} FishCoin cho tộc [{c['name']}]!\n  💰 Quỹ tộc hiện tại: {_cc_format_vn(c['fund'])}"
        self.replyMessageStyle(_cc_msg_box("🎁", "ĐÓNG GÓP THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub in ("top", "list"):
        rows = sorted(clans.values(), key=lambda c: c.get("fund", 0), reverse=True)
        parts = [("🏰 BẢNG XẾP HẠNG TỘC NGƯ DÂN 🏰\n", "b"), (f"{DIV}\n\n", None)]
        medals = ["🥇", "🥈", "🥉"]
        if not rows:
            parts.append(("(Chưa có tộc nào được lập)", None))
        for i, c in enumerate(rows[:10]):
            rank = medals[i] if i < 3 else f"{i + 1}."
            parts.append((f"{rank} {c['name']} — {len(c['members'])} thành viên\n", COLOR_YELLOW if i < 3 else None))
            parts.append((f"  💰 Quỹ tộc: {_cc_format_vn(c.get('fund', 0))}\n", None))
        _cc_reply_rich(self, data, userId, threadId, type, parts)
        return
    cid = p.get("clan_id")
    c = clans.get(cid) if cid else None
    if not c:
        body = f"⚠️ Bạn chưa thuộc tộc nào.\nDùng `{_cc(self)} clan create <tên>` để lập tộc."
        self.replyMessageStyle(_cc_msg_box("🏰", "TỘC NGƯ DÂN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    try:
        leader_name = self.userName(c["leader"]) or "???"
    except Exception:
        leader_name = "???"
    body = (
        f"  Tên tộc: {c['name']}\n"
        f"  Tộc trưởng: {leader_name}\n"
        f"  Thành viên: {len(c['members'])}\n"
        f"  💰 Quỹ tộc: {_cc_format_vn(c.get('fund', 0))}\n\n"
        f"  👉 {_cc(self)} clan donate <số> — đóng góp quỹ tộc\n"
        f"  👉 {_cc(self)} clan leave — rời tộc"
    )
    self.replyMessageStyle(_cc_msg_box("🏰", "TỘC NGƯ DÂN", body), data, threadId, type, color="or", title="", userId=userId)
SKILL_TREE = [
    {"id": "allure",   "name": "Hấp Dẫn",   "max": 10, "pct_per_lv": 2,  "base_cost": 1_000_000,  "desc": "Tăng tỷ lệ dính cá (+2%/cấp)."},
    {"id": "strength",  "name": "Sức Mạnh",  "max": 10, "pct_per_lv": 5,  "base_cost": 2_000_000,  "desc": "Tăng khả năng khống chế cá Huyền Thoại & sức chịu đựng thuyền (+5%/cấp)."},
    {"id": "midas",     "name": "Bàn Tay Vàng", "max": 5, "pct_per_lv": 10, "base_cost": 10_000_000, "desc": "Tăng giá bán cá (+10%/cấp)."},
    {"id": "insight",   "name": "Ngộ Tính",  "max": 10, "pct_per_lv": 3,  "base_cost": 5_000_000,  "desc": "Tăng Tiên Lộ (EXP) nhận được mỗi buổi câu (+3%/cấp)."},
    {"id": "spirit",    "name": "Cảm Linh",  "max": 1,  "pct_per_lv": 0,  "base_cost": 500_000_000,"desc": "Mở khóa khả năng nhận diện cá trước khi thu cần."},
]
def _cc_skill_by_id(skill_id):
    return next((s for s in SKILL_TREE if s["id"] == skill_id), None)
def _cc_skill_cost(skill, level):
    return int(skill["base_cost"] * (level + 1))
DAILY_STREAK_REWARDS = [
    {"day": 1, "fishcoin": 500_000,   "extra": None},
    {"day": 2, "fishcoin": 1_000_000, "extra": "5x bait_trung"},
    {"day": 3, "fishcoin": 2_000_000, "extra": None},
    {"day": 4, "fishcoin": 3_000_000, "extra": None},
    {"day": 5, "fishcoin": 5_000_000, "extra": None},
    {"day": 6, "fishcoin": 8_000_000, "extra": None},
    {"day": 7, "fishcoin": 15_000_000,"extra": "+1 Hải Đồ"},
]
ISLAND_NPCS = [
    {"id": "npc_newbie",  "name": "Ngư Dân Tập Sự",   "price": 5_000_000,   "rate_per_hour": 500_000,    "desc": "Câu cá nhỏ ven bờ."},
    {"id": "npc_veteran", "name": "Lão Ngư Lành Nghề", "price": 20_000_000,  "rate_per_hour": 4_000_000,  "desc": "Câu cá lớn ngoài khơi."},
    {"id": "npc_master",  "name": "Thánh Ngư Huyền Cổ","price": 100_000_000, "rate_per_hour": 22_250_000, "desc": "Chuyên săn lùng thủy quái."},
]
def _cc_island_npc_by_id(npc_id):
    return next((n for n in ISLAND_NPCS if n["id"] == npc_id), None)
QUEST_POOL = [
    {"id": "ngu_thu_can_man", "name": "Ngư Thủ Cần Mẫn", "type": "kg",      "target": 50,     "reward_item": "bait_trung",  "reward_qty": 20, "desc": "Câu được {target}kg cá tổng cộng."},
    {"id": "dai_gia_pho_bien","name": "Đại Gia Phố Biển", "type": "earn",    "target": 100_000,"reward_item": "forge_charm", "reward_qty": 1,  "desc": "Kiếm được {target} FishCoin từ bán cá."},
    {"id": "tho_san_hiem",    "name": "Thợ Săn Hàng Hiếm","type": "rare_catch","target": 3,    "reward_item": "bait_lam_ngoc","reward_qty": 5,  "desc": "Câu được {target} con cá Hiếm trở lên."},
    {"id": "cau_thu_sieng_nang","name": "Cần Thủ Siêng Năng","type":"casts","target": 10,      "reward_item": "bait_bot", "reward_qty": 15, "desc": "Thực hiện {target} lượt câu (start+stop)."},
]
def _cc_today_str():
    return time.strftime("%Y-%m-%d")
def _cc_roll_daily_quests(date_str):
    rnd = random.Random(date_str)
    picks = rnd.sample(QUEST_POOL, k=2)
    out = []
    for q in picks:
        out.append({"id": q["id"], "progress": 0, "target": q["target"], "claimed": False})
    return out
def _cc_ensure_quests(p):
    today = _cc_today_str()
    if p["quests"].get("date") != today:
        p["quests"] = {"date": today, "list": _cc_roll_daily_quests(today)}
    return p["quests"]["list"]
def _cc_quest_progress(p, qtype, amount):
    lst = _cc_ensure_quests(p)
    for q in lst:
        tpl = next((t for t in QUEST_POOL if t["id"] == q["id"]), None)
        if not tpl or tpl["type"] != qtype or q["claimed"]:
            continue
        q["progress"] = min(q["target"], q["progress"] + amount)
def _cc_market_price(fish, date_str=None):
    date_str = date_str or _cc_today_str()
    rnd = random.Random(f"{date_str}:{fish['id']}")
    pct = rnd.uniform(-25, 45)
    price = max(1, int(fish["price"] * (1 + pct / 100)))
    return price, round(pct, 1)
def _cc_item_add(p, item_id, qty=1):
    p["items"][item_id] = p["items"].get(item_id, 0) + qty
def _cc_item_take(p, item_id, qty=1):
    have = p["items"].get(item_id, 0)
    if have < qty:
        return False
    p["items"][item_id] = have - qty
    if p["items"][item_id] <= 0:
        del p["items"][item_id]
    return True
def _cc_bag_add(p, fish, kg):
    slot = p["bag"].setdefault(fish["id"], {"qty": 0, "kg": 0.0})
    slot["qty"] += 1
    slot["kg"] = round(slot["kg"] + kg, 2)
    is_new = fish["id"] not in p["ngu_pha"]
    if is_new:
        p["ngu_pha"].append(fish["id"])
    return is_new
TANK_CAPACITY = 10
TANK_RATE_BY_RARITY = {
    "hiem":       (2_000, 1),
    "cuchiem":    (8_000, 3),
    "huyenthoai": (30_000, 10),
}
def _cc_tank_rates(p):
    fc, tv = 0, 0
    for fish_id in p["tank"]["creatures"]:
        fish = _cc_fish_by_id(fish_id)
        if not fish:
            continue
        r = TANK_RATE_BY_RARITY.get(fish["rarity"])
        if r:
            fc += r[0]
            tv += r[1]
    return fc, tv
def _cc_tank_afk_accrued(p):
    fc_rate, tv_rate = _cc_tank_rates(p)
    last = p["tank"].get("last_claim") or int(time.time())
    hours = min(24, max(0, (int(time.time()) - last) / 3600))
    return int(fc_rate * hours), int(tv_rate * hours), fc_rate, tv_rate
def _cc_tank_ensure_clock(p, uid=None):
    tank = p.get("tank")
    if not isinstance(tank, dict):
        p["tank"] = {"creatures": [], "last_claim": int(time.time())}
        if uid:
            _cc_save(uid, p)
        return
    if tank.get("creatures") and not tank.get("last_claim"):
        tank["last_claim"] = int(time.time())
        if uid:
            _cc_save(uid, p)
def _cc_cmd_start(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if p.get("session"):
        sess = p["session"]
        sess_map = _cc_map_by_id(sess.get("map_id", p.get("map_id", "ho_nuoc_ngot")))
        rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
        elapsed = max(0, int((int(time.time()) - sess.get("started_at", int(time.time()))) / 60))
        body = (
            f"🔊 Cần câu: {rod['name']}\n"
            f"⏰ Đã câu: {elapsed} phút\n\n"
            f"📌 Dùng {_cc(self)} stop để thu cần."
        )
        title = f"BẠN ĐANG CÂU CÁ ({sess_map['emoji']} {sess_map['name']})"
        self.replyMessageStyle(_cc_msg_box("⏳", title, body), data, threadId, type, color="yl", title="", userId=userId)
        return
    boat = _cc_boat_by_id(p.get("boat_id", "boat1"))
    if p.get("boat_broken"):
        repair_cost = _cc_repair_cost(boat)
        body = (f"  🛠️ Thuyền của bạn đang hư sau trận vật lộn với Huyền Thoại!\n"
                f"  Phải sửa thuyền trước khi câu tiếp.\n"
                f"  💰 Chi phí sửa: {_cc_format_vn(repair_cost)} FishCoin\n"
                f"  👉 Gõ {_cc(self)} sua để sửa ngay.")
        self.replyMessageStyle(_cc_msg_box("🚫", "THUYỀN ĐANG HƯ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bag_kg = _cc_bag_total_kg(p)
    if bag_kg >= boat["capacity_kg"]:
        body = (f"  🚫 Thuyền của bạn đã đầy cá ({_cc_fmt_kg(bag_kg)}kg / {boat['capacity_kg']}kg).\n"
                f"  Vui lòng bán bớt cá ({_cc(self)} sell all) hoặc nâng cấp thuyền ({_cc(self)} shop thuyen)!")
        self.replyMessageStyle(_cc_msg_box("🚫", "BẮT ĐẦU CÂU CÁ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    map_kw = (args[0].lower() if args else "").strip()
    map_obj = None
    if map_kw:
        map_obj = next((m for m in MAPS if m["id"] == map_kw or map_kw in m["name"].lower().replace(" ", "")), None)
    if not map_obj:
        map_obj = _cc_map_by_id(p.get("map_id", "ho_nuoc_ngot"))
    if map_obj.get("vip_only") and not p.get("long_cung_unlocked"):
        body = (
            f"  🔒 {map_obj['emoji']} {map_obj['name']} chưa được mở khóa!\n"
            f"  Đây là khu vực độc quyền — nơi DUY NHẤT Boss Thế Giới xuất hiện.\n\n"
            f"  👉 Mua thẻ VIP Tài Lộc để mở khóa vĩnh viễn: {_cc(self)} vip buy"
        )
        self.replyMessageStyle(_cc_msg_box("🔒", "BẮT ĐẦU CÂU CÁ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["map_id"] = map_obj["id"]
    if map_obj["id"] not in p.get("explored_maps", []):
        p.setdefault("explored_maps", []).append(map_obj["id"])
    bait_kw = (args[1].lower() if len(args) > 1 else "").strip()
    bait_obj = None
    bait_name = "Không dùng mồi"
    if bait_kw and bait_kw not in ("khong", "none", "no"):
        bait_obj = next((b for b in BAIT_SHOP if b["id"] == bait_kw or bait_kw in b["name"].lower().replace(" ", "")), None)
        if bait_obj:
            if not _cc_item_take(p, bait_obj["id"], 1):
                body = f"  Đạo hữu không có {bait_obj['emoji']} {bait_obj['name']} trong túi!\n  Mua tại: {_cc(self)} shop"
                self.replyMessageStyle(_cc_msg_box("❌", "BẮT ĐẦU CÂU CÁ", body), data, threadId, type, color="r", title="", userId=userId)
                return
            bait_name = f"{bait_obj['emoji']} {bait_obj['name']}"
    if not bait_obj and p.get("nguthanh") and p.get("autofill"):
        cheap_bait = BAIT_SHOP[0]
        if p["items"].get(cheap_bait["id"], 0) <= 0 and p["fishcoin"] >= cheap_bait["price"]:
            p["fishcoin"] -= cheap_bait["price"]
            _cc_item_add(p, cheap_bait["id"], 1)
        if p["items"].get(cheap_bait["id"], 0) > 0 and _cc_item_take(p, cheap_bait["id"], 1):
            bait_obj = cheap_bait
            bait_name = f"{cheap_bait['emoji']} {cheap_bait['name']} (Autofill)"
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    p["session"] = {"started_at": int(time.time()), "map_id": map_obj["id"], "bait_id": bait_obj["id"] if bait_obj else None}
    _cc_save(uid, p)
    uname = None
    try:
        uname = self.userName(uid)
    except Exception:
        pass
    uname = uname or p.get("name", "Đạo hữu")
    caption_parts = [
        ("🔊 BẮT ĐẦU CÂU CÁ\n", "b"),
        (f"{DIV}\n\n", None),
        ("📍 Khu vực: ", None), (f"{map_obj['emoji']} {map_obj['name']}\n", COLOR_GREEN),
        ("🎣 Cần câu: ", None), (f"{rod['name']}\n", COLOR_YELLOW),
        ("🪱 Mồi: ", None), (f"{bait_name}\n\n", COLOR_ORANGE if bait_obj else None),
        ("🍀 Chúc bạn bội thu!", COLOR_GREEN),
    ]
    if _cc_send_image_card(self, data, userId, threadId, type,
                            draw_fn=_cc_draw_action_card, draw_data={"kind": "start", "map_id": map_obj["id"]},
                            caption_parts=caption_parts):
        return
    if _CC_LAST_IMG_ERROR:
        caption_parts = caption_parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
    _cc_reply_rich(self, data, userId, threadId, type, caption_parts)
_CC_LAST_IMG_ERROR = None
def _cc_send_image_card(self, data, userId, threadId, type, draw_fn, draw_data, caption_parts):
    global _CC_LAST_IMG_ERROR
    if draw_fn is None:
        _CC_LAST_IMG_ERROR = f"import cauca_cards.py thất bại: {_CC_CARDS_IMPORT_ERROR}"
        return False
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".png")
    os.close(tmp_fd)
    try:
        w, h = draw_fn(draw_data, tmp_path)
        res = self._uploadImage(tmp_path, threadId, type)
        img_url = None
        if isinstance(res, dict):
            img_url = res.get("normalUrl") or res.get("hdUrl")
        elif isinstance(res, str) and res.startswith("http"):
            img_url = res
        if not img_url:
            _CC_LAST_IMG_ERROR = f"_uploadImage không trả về URL hợp lệ (res={res!r})"
            return False
        cursor, styles, out = 0, [], []
        for text, style in caption_parts:
            tag = _cc_rich_style_tag(style)
            if tag:
                styles.append({"start": cursor, "len": _dem_utf16(text), "st": tag})
            out.append(text)
            cursor += _dem_utf16(text)
        cap_msg = Message(text="".join(out))
        style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
        if style_json:
            cap_msg.style = style_json
        self.sendRemoteImage(img_url, threadId, type, width=w or 800, height=h or 800, message=cap_msg)
        return True
    except Exception as e:
        _CC_LAST_IMG_ERROR = f"{type(e).__name__}: {e}"
        return False
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
def _cc_announce_legendary(self, data, userId, threadId, type, p, grouped):
    legends = [g for g in grouped.values() if g["fish"]["rarity"] == "huyenthoai"]
    if not legends:
        return
    best = max(legends, key=lambda g: g["kg"])
    fish = best["fish"]
    uid = str(userId)
    uname = None
    try:
        uname = self.userName(uid)
    except Exception:
        pass
    uname = uname or p.get("name", "Đạo hữu")
    rarity_label = RARITY_META["huyenthoai"]["label"]
    caption_parts = [
        ("🌟 HUYỀN THOẠI XUẤT HIỆN! 🌟\n", "b"),
        (f"{DIV}\n\n", None),
        (f"{uname} vừa câu được ", None), (f"{fish['emoji']} {fish['name']}", COLOR_YELLOW),
        (f" nặng {_cc_fmt_kg(best['kg'])}kg!\n\n", None),
        ("🏆 Quá mạnh, xứng danh cao thủ Ngư Giới!", COLOR_ORANGE),
    ]
    if _cc_send_image_card(self, data, userId, threadId, type,
                            draw_fn=_cc_draw_legendary_card,
                            draw_data={"fish_id": fish["id"], "fish_name": fish["name"],
                                       "kg": best["kg"], "rarity_label": rarity_label, "owner_name": uname},
                            caption_parts=caption_parts):
        return
    if _CC_LAST_IMG_ERROR:
        caption_parts = caption_parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
    _cc_reply_rich(self, data, userId, threadId, type, caption_parts)
def _cc_legendary_land_chance(p):
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    boat_idx = next((i for i, b in enumerate(BOAT_SHOP) if b["id"] == p.get("boat_id", "boat1")), 0)
    strength_lv = p.get("skills", {}).get("strength", 0)
    dapcan = p.get("dapcan_level", 0)
    chance = 8 + rod.get("catch_bonus", 0) * 0.4 + boat_idx * 2.5 + strength_lv * 3.5 + dapcan * 1.3
    return max(3, min(85, chance))
def _cc_player_power(p):
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    boat_idx = next((i for i, b in enumerate(BOAT_SHOP) if b["id"] == p.get("boat_id", "boat1")), 0)
    strength_lv = p.get("skills", {}).get("strength", 0)
    dapcan = p.get("dapcan_level", 0)
    power = rod.get("catch_bonus", 0) * 4 + boat_idx * 12 + strength_lv * 35 + dapcan * 22
    if p.get("nguthanh"):
        power += 60
    if _cc_vip_active(p):
        power += 40
    return int(power)
def _cc_cmd_stop(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sess = p.get("session")
    if not sess:
        body = f"  Đạo hữu hiện không câu cá!\n  Dùng {_cc(self)} start để bắt đầu."
        self.replyMessageStyle(_cc_msg_box("❌", "CÂU CÁ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    uname = None
    try:
        uname = self.userName(uid)
    except Exception:
        pass
    uname = uname or p.get("name", "Đạo hữu")
    now = int(time.time())
    real_elapsed_min = max(0.0, (now - sess.get("started_at", now)) / 60.0)
    CC_SESSION_CAP_MIN = 60
    elapsed_min = min(real_elapsed_min, CC_SESSION_CAP_MIN)
    was_capped_by_offline = real_elapsed_min > CC_SESSION_CAP_MIN + 1
    map_obj = _cc_map_by_id(sess.get("map_id", p.get("map_id")))
    bait_obj = _cc_bait_by_id(sess.get("bait_id")) if sess.get("bait_id") else None
    weather = _cc_current_weather()
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    if real_elapsed_min < 1.0:
        p["session"] = None
        _cc_save(uid, p)
        body = f"  ⏱️ Mới thả cần chưa đầy 1 phút, cá chưa kịp cắn câu!\n  👉 Thả cần lại: {_cc(self)} start"
        self.replyMessageStyle(_cc_msg_box("🚫", "KÉO CẦN QUÁ SỚM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    time_scale = (1 / 0.7) if p.get("nguthanh") else 1.0
    attempts = int(round(elapsed_min * time_scale))
    rank, _next_rank = _cc_rank_by_exp(p.get("exp", 0))
    bait_catch_pct = bait_obj.get("catch_pct", 0) if bait_obj else 0
    catch_chance = min(0.97, 0.75 + rod.get("catch_bonus", 0) / 100 + bait_catch_pct / 100
                        + p["skills"].get("allure", 0) * 0.02 + rank["catch_bonus"] / 100)
    active_event = _cc_active_event()
    event_rare_pct = active_event["rare_pct"] if active_event else 0
    rare_pct_bonus = (bait_obj["rare_pct"] if bait_obj else 0) + weather["rare_pct"] + rod.get("rare_bonus", 0) + event_rare_pct
    if bait_obj and bait_obj.get("biome_boost") == map_obj["biome"]:
        rare_pct_bonus += 8
    luck_buff_pct = p.get("active_luck_buff_pct", 0)
    if luck_buff_pct:
        rare_pct_bonus *= (1 + luck_buff_pct / 100)
        p["active_luck_buff_pct"] = 0
    results = []
    hai_tran_gained = 0
    legendary_fail = False
    legendary_fail_fish = None
    for _ in range(attempts):
        if random.random() >= catch_chance:
            continue
        if p["pity"] >= 100:
            rarity = random.choices(["hiem", "cuchiem", "huyenthoai"], weights=[75, 23, 2], k=1)[0]
            p["pity"] = 0
        else:
            weights = []
            for rk in RARITY_ORDER:
                w = RARITY_META[rk]["weight"]
                if rk in ("hiem", "cuchiem", "huyenthoai"):
                    w += rare_pct_bonus / 3
                weights.append(max(0.1, w))
            rarity = random.choices(RARITY_ORDER, weights=weights, k=1)[0]
            if rarity in ("hiem", "cuchiem", "huyenthoai"):
                p["pity"] = 0
            else:
                p["pity"] += 1
        if rarity == "huyenthoai" and random.random() * 100 >= _cc_legendary_land_chance(p):
            legendary_fail = True
            esc_pool = _cc_fish_pool(map_obj["biome"], "huyenthoai", p.get("dapcan_level", 0))
            legendary_fail_fish = random.choice(esc_pool) if esc_pool else None
            break
        pool = _cc_fish_pool(map_obj["biome"], rarity, p.get("dapcan_level", 0))
        fish = random.choice(pool)
        kg = _cc_roll_kg(fish)
        is_new = _cc_bag_add(p, fish, kg)
        results.append((fish, kg, is_new))
        p["stats"]["total_catches"] += 1
        p["stats"]["total_kg"] = round(p["stats"]["total_kg"] + kg, 2)
        if kg > p["stats"].get("biggest_kg", 0):
            p["stats"]["biggest_kg"] = kg
            p["stats"]["biggest_fish"] = fish["id"]
        _cc_quest_progress(p, "kg", kg)
        if rarity in ("hiem", "cuchiem", "huyenthoai"):
            _cc_quest_progress(p, "rare_catch", 1)
        if rarity in ("cuchiem", "huyenthoai"):
            p["stats"]["cuchiem_plus_catches"] = p["stats"].get("cuchiem_plus_catches", 0) + 1
        if random.random() < 0.02:
            _cc_item_add(p, "sea_map", 1)
        HAI_TRAN_LUCK_PCT = {"thuong": 0, "dacbiet": 0.5, "hiem": 2, "cuchiem": 6, "huyenthoai": 20}
        if random.random() * 100 < HAI_TRAN_LUCK_PCT.get(rarity, 0):
            p["hai_tran"] = p.get("hai_tran", 0) + 1
            p["stats"]["ever_hai_tran"] = True
            hai_tran_gained += 1
    dropped_count, dropped_kg = 0, 0.0
    charm_used = False
    if legendary_fail and _cc_item_take(p, "forge_charm", 1):
        legendary_fail = False
        charm_used = True
    if legendary_fail:
        p["boat_broken"] = True
        kept_results = []
        for fish, kg, is_new in results:
            if random.random() < 0.5:
                slot = p["bag"].get(fish["id"])
                if slot:
                    slot["qty"] -= 1
                    slot["kg"] = round(slot["kg"] - kg, 2)
                    if slot["qty"] <= 0:
                        del p["bag"][fish["id"]]
                p["stats"]["total_catches"] = max(0, p["stats"]["total_catches"] - 1)
                p["stats"]["total_kg"] = round(max(0.0, p["stats"]["total_kg"] - kg), 2)
                dropped_count += 1
                dropped_kg = round(dropped_kg + kg, 2)
            else:
                kept_results.append((fish, kg, is_new))
        results = kept_results
    _cc_quest_progress(p, "casts", 1)
    session_kg = sum(kg for _fish, kg, _is_new in results)
    species_exp = sum(EXP_BY_RARITY.get(fish["rarity"], 0) for fish, _kg, _is_new in results)
    new_species_bonus = sum(15 for _fish, _kg, is_new in results if is_new)
    exp_gain = int(session_kg * 8) + species_exp + new_species_bonus
    exp_mult = 1 + rod.get("exp_bonus", 0) / 100 + p["skills"].get("insight", 0) * 0.03
    exp_gain = int(round(exp_gain * exp_mult))
    old_rank, _ = _cc_rank_by_exp(p.get("exp", 0))
    p["exp"] = p.get("exp", 0) + exp_gain
    p["stats"]["total_sessions"] = p["stats"].get("total_sessions", 0) + 1
    new_rank, _ = _cc_rank_by_exp(p["exp"])
    rank_up = new_rank["name"] if new_rank["name"] != old_rank["name"] else None
    _cc_ensure_tournament(p, uid)
    if p["tournament"].get("joined"):
        p["tournament"]["score"] = round(p["tournament"].get("score", 0) + session_kg, 2)
    if map_obj["id"] == "vuc_tham" and results:
        p["adventure_progress"] = p.get("adventure_progress", {})
        p["adventure_progress"]["vuc_tham_casts"] = p["adventure_progress"].get("vuc_tham_casts", 0) + 1
    p["session"] = None
    _cc_save(uid, p)
    elapsed_txt = f"{int(round(elapsed_min))}"
    if not results:
        parts = [
            (f"🔊 KẾT QUẢ BUỔI CÂU ({weather['name']})\n", "b"),
            (f"{DIV}\n\n", None),
            (f"⏱️ Thời gian: {elapsed_txt} phút\n\n", None),
        ]
        if was_capped_by_offline:
            parts.append((f"⏰ Bạn để cần ngoài nước khá lâu ({int(round(real_elapsed_min))} phút) — chỉ tính tối đa {CC_SESSION_CAP_MIN} phút/lần thả cần.\n\n", COLOR_ORANGE))
        if legendary_fail:
            fish_txt = ""
            if legendary_fail_fish:
                _est_kg = round(random.uniform(*legendary_fail_fish["kg"]), 1)
                fish_txt = f" ({legendary_fail_fish['emoji']} {legendary_fail_fish['name']} ước chừng {_cc_fmt_kg(_est_kg)}kg)"
            if charm_used:
                parts += [
                    (f"🍀 CHẠM TRÁN HUYỀN THOẠI{fish_txt} NHƯNG SUÝT SỔNG MẤT! 🍀\n", COLOR_GREEN),
                    ("May thay Bùa Đập Cần tự kích hoạt, cứu được thuyền và toàn bộ cá!\n", COLOR_GREEN),
                ]
            else:
                parts += [
                    (f"💥 HUYỀN THOẠI VUỘT MẤT{fish_txt}! 💥\n", COLOR_RED),
                    ("Trang bị chưa đủ mạnh để khống chế — đứt dây, hư thuyền!\n", COLOR_RED),
                    (f"🛠️ Sửa thuyền để câu tiếp: {_cc(self)} sua\n", COLOR_ORANGE),
                ]
        else:
            parts += [
                ("🌊 Móm rồi! Không dính con nào cả.\n", COLOR_RED),
                ("🍀 Chúc bạn may mắn lần sau.", None),
            ]
        sent_fail_card = False
        if not legendary_fail_fish:
            sent_fail_card = _cc_send_image_card(self, data, userId, threadId, type,
                                                  draw_fn=_cc_draw_action_card, draw_data={"kind": "stop", "map_id": map_obj["id"]},
                                                  caption_parts=parts)
        if not sent_fail_card:
            if not legendary_fail_fish and _CC_LAST_IMG_ERROR:
                parts = parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
            _cc_reply_rich(self, data, userId, threadId, type, parts)
        return
    grouped = {}
    for fish, kg, is_new in results:
        g = grouped.setdefault(fish["id"], {"fish": fish, "qty": 0, "kg": 0.0, "new": False})
        g["qty"] += 1
        g["kg"] = round(g["kg"] + kg, 2)
        g["new"] = g["new"] or is_new
    parts = [
        (f"🔊 KẾT QUẢ BUỔI CÂU ({weather['name']})\n", "b"),
        (f"{DIV}\n\n", None),
        (f"⏱️ Thời gian: {elapsed_txt} phút\n\n", None),
    ]
    if was_capped_by_offline:
        parts.append((f"⏰ Bạn để cần ngoài nước khá lâu ({int(round(real_elapsed_min))} phút) — chỉ tính tối đa {CC_SESSION_CAP_MIN} phút/lần thả cần.\n\n", COLOR_ORANGE))
    parts.append(("📦 THÀNH QUẢ CHIẾN LỢI PHẨM:\n", COLOR_ORANGE))
    today = _cc_today_str()
    for g in grouped.values():
        fish = g["fish"]
        line = f"{fish['emoji']} {fish['name']} x{g['qty']} ({_cc_fmt_kg(g['kg'])}kg)"
        if g["new"]:
            line += " ✨[MỚI]"
        color = RARITY_META[fish["rarity"]]["color"]
        parts.append((line + "\n", color))
    parts += [
        (f"\n{DIV}\n", None),
        ("📊 Tổng: ", None), (f"{len(grouped)} loại cá\n", COLOR_GREEN),
        ("📈 Kinh nghiệm: ", None), (f"+{exp_gain} EXP (Đã cộng vào Tiên Lộ)\n", COLOR_GREEN),
    ]
    if hai_tran_gained:
        parts.append((f"🐚 May mắn! Nhặt được {hai_tran_gained} Hải Trân!\n", COLOR_ORANGE))
    if rank_up:
        parts.append((f"🎉 THĂNG CẤP! Đạo hữu giờ là {rank_up}!\n", COLOR_ORANGE))
    if charm_used:
        parts.append((f"🍀 Huyền Thoại quá mạnh nhưng Bùa Đập Cần đã tự kích hoạt, cứu thuyền và toàn bộ cá!\n", COLOR_GREEN))
    if legendary_fail:
        fish_txt = ""
        if legendary_fail_fish:
            _est_kg = round(random.uniform(*legendary_fail_fish["kg"]), 1)
            fish_txt = f" ({legendary_fail_fish['emoji']} {legendary_fail_fish['name']} ước chừng {_cc_fmt_kg(_est_kg)}kg)"
        parts.append((f"\n{DIV}\n", None))
        if charm_used:
            parts.append((f"🍀 CHẠM TRÁN HUYỀN THOẠI{fish_txt} NHƯNG SUÝT SỔNG MẤT! Bùa Đập Cần tự kích hoạt, cứu thuyền và toàn bộ cá!\n", COLOR_GREEN))
        else:
            parts.append((f"💥 HUYỀN THOẠI VUỘT MẤT{fish_txt}! Trang bị chưa đủ mạnh để khống chế — đứt dây, hư thuyền!\n", COLOR_RED))
            if dropped_count:
                parts.append((f"🌊 Sóng lớn đánh rơi mất {dropped_count} con cá ({_cc_fmt_kg(dropped_kg)}kg) xuống biển!\n", COLOR_RED))
            parts.append((f"🛠️ Sửa thuyền để câu tiếp: {_cc(self)} sua\n", COLOR_ORANGE))
    parts.append((f"👉 Bán cá: {_cc(self)} sell <số|id> hoặc sell all", None))
    sent_stop_card = _cc_send_image_card(self, data, userId, threadId, type,
                                          draw_fn=_cc_draw_action_card, draw_data={"kind": "stop", "map_id": map_obj["id"]},
                                          caption_parts=parts)
    if not sent_stop_card:
        if _CC_LAST_IMG_ERROR:
            parts = parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
        _cc_reply_rich(self, data, userId, threadId, type, parts)
    _cc_announce_legendary(self, data, userId, threadId, type, p, grouped)
def _cc_cmd_sua(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not p.get("boat_broken"):
        body = "  Thuyền của bạn vẫn ổn, chưa cần sửa!"
        self.replyMessageStyle(_cc_msg_box("✅", "SỬA THUYỀN", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    boat = _cc_boat_by_id(p.get("boat_id", "boat1"))
    repair_cost = _cc_repair_cost(boat)
    if p["fishcoin"] < repair_cost:
        body = (f"  Không đủ FishCoin để sửa thuyền!\n"
                 f"  Cần: {_cc_format_vn(repair_cost)} FishCoin (đang có {_cc_format_vn(p['fishcoin'])}).")
        self.replyMessageStyle(_cc_msg_box("❌", "SỬA THUYỀN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["fishcoin"] -= repair_cost
    p["boat_broken"] = False
    _cc_save(uid, p)
    body = f"  🛠️ Đã sửa xong thuyền! -{_cc_format_vn(repair_cost)} FishCoin.\n  Giờ có thể câu cá tiếp rồi!"
    self.replyMessageStyle(_cc_msg_box("✅", "SỬA THUYỀN THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
_CC_CONFIRM_TIMEOUT_SEC = 120
def _cc_cmd_sell(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not p["bag"]:
        body = f"  Kho cá đang trống, chưa có gì để bán!\n  Dùng {_cc(self)} start để đi câu."
        self.replyMessageStyle(_cc_msg_box("❌", "BÁN CÁ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    midas_mult = 1 + p["skills"].get("midas", 0) * 0.10 + rod.get("sell_bonus", 0) / 100
    raw_target = ",".join(args).lower().strip() if args else "all"
    if raw_target in ("", "all", "het", "tatca"):
        fish_ids = list(p["bag"].keys())
        is_all = True
    else:
        bag_order = list(p["bag"].keys())
        tokens = [t.strip() for t in raw_target.split(",") if t.strip()]
        fish_ids = []
        invalid_tokens = []
        for tok in tokens:
            fish = None
            if tok.isdigit():
                idx = int(tok) - 1
                if 0 <= idx < len(bag_order):
                    fish = _cc_fish_by_id(bag_order[idx])
            if not fish:
                fish = _cc_resolve_fish_token(tok)
            if not fish or fish["id"] not in p["bag"]:
                invalid_tokens.append(tok)
                continue
            if fish["id"] not in fish_ids:
                fish_ids.append(fish["id"])
        if invalid_tokens:
            body = (f"  Không tìm thấy '{', '.join(invalid_tokens)}' trong kho!\n"
                     f"  Xem kho (kèm số thứ tự): {_cc(self)} bag")
            self.replyMessageStyle(_cc_msg_box("❌", "BÁN CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if not fish_ids:
            body = f"  Đạo hữu không có cá '{raw_target}' trong kho!\n  Xem kho: {_cc(self)} bag"
            self.replyMessageStyle(_cc_msg_box("❌", "BÁN CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        is_all = False
    total_earn = 0
    preview_lines = []
    for fid in fish_ids:
        slot = p["bag"].get(fid)
        if not slot or slot["qty"] <= 0:
            continue
        fish = _cc_fish_by_id(fid)
        if not fish:
            del p["bag"][fid]
            continue
        price, _pct = _cc_market_price(fish)
        earn = int(price * slot["kg"] * midas_mult)
        total_earn += earn
        preview_lines.append(f"  {fish['emoji']} {fish['name']} ({_cc_fmt_kg(slot['kg'])}kg): +{_cc_format_vn(earn)}\n")
    if not preview_lines:
        body = f"  Không có cá hợp lệ để bán!\n  Xem kho: {_cc(self)} bag"
        self.replyMessageStyle(_cc_msg_box("❌", "BÁN CÁ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["pending_confirm"] = {
        "action": "sell",
        "fish_ids": fish_ids,
        "created": int(time.time()),
    }
    _cc_save(uid, p)
    warn = "BẠN CÓ CHẮC MUỐN BÁN HẾT CÁ?" if is_all else "BẠN CÓ CHẮC MUỐN BÁN SỐ CÁ NÀY?"
    body = (
        f"{warn} Hành động này không thể hoàn tác.\n\n"
        + "".join(preview_lines)
        + f"\nTổng dự kiến nhận: +{_cc_format_vn(total_earn)} FishCoin\n\n"
        f"👉 Gõ {_cc(self)} co (hoặc yes) để xác nhận.\n"
        f"👉 Gõ {_cc(self)} khong (hoặc no) để hủy."
    )
    self.replyMessageStyle(_cc_msg_box("⚠️", "XÁC NHẬN BÁN CÁ", body), data, threadId, type, color="yl", title="", userId=userId)
def _cc_execute_sell(self, data, userId, threadId, type, p, pending):
    uid = str(userId)
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    midas_mult = 1 + p["skills"].get("midas", 0) * 0.10 + rod.get("sell_bonus", 0) / 100
    fish_ids = pending.get("fish_ids", [])
    total_earn = 0
    lines = []
    for fid in fish_ids:
        slot = p["bag"].get(fid)
        if not slot or slot["qty"] <= 0:
            continue
        fish = _cc_fish_by_id(fid)
        if not fish:
            del p["bag"][fid]
            continue
        price, _pct = _cc_market_price(fish)
        earn = int(price * slot["kg"] * midas_mult)
        total_earn += earn
        lines.append((f"{fish['emoji']} {fish['name']} ({_cc_fmt_kg(slot['kg'])}kg): +{_cc_format_vn(earn)}\n", None))
        del p["bag"][fid]
    p["fishcoin"] += total_earn
    p["stats"]["total_earned"] += total_earn
    _cc_quest_progress(p, "earn", total_earn)
    p["pending_confirm"] = None
    _cc_save(uid, p)
    if not lines:
        body = "  Cá đã không còn trong kho (có thể đã bán/dùng trước đó)."
        self.replyMessageStyle(_cc_msg_box("❌", "BÁN CÁ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    parts = [("💰 BÁN CÁ THÀNH CÔNG 💰\n", "b"), (f"{DIV}\n\n", None)]
    parts += lines
    parts += [(f"\n{DIV}\n", None), ("Tổng nhận: ", None), (f"+{_cc_format_vn(total_earn)} FishCoin\n", COLOR_ORANGE),
              ("Số dư: ", None), (f"{_cc_format_vn(p['fishcoin'])} FishCoin", COLOR_GREEN)]
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_cmd_confirm_yes(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    pending = p.get("pending_confirm")
    if not pending:
        body = "  Không có yêu cầu nào đang chờ xác nhận."
        self.replyMessageStyle(_cc_msg_box("❌", "XÁC NHẬN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if int(time.time()) - pending.get("created", 0) > _CC_CONFIRM_TIMEOUT_SEC:
        p["pending_confirm"] = None
        _cc_save(uid, p)
        body = "  Yêu cầu đã hết hạn (quá 2 phút), vui lòng thao tác lại từ đầu."
        self.replyMessageStyle(_cc_msg_box("⌛", "ĐÃ HẾT HẠN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    action = pending.get("action")
    if action == "sell":
        _cc_execute_sell(self, data, userId, threadId, type, p, pending)
        return
    p["pending_confirm"] = None
    _cc_save(uid, p)
    body = "  Không xác định được yêu cầu, đã hủy."
    self.replyMessageStyle(_cc_msg_box("❌", "XÁC NHẬN", body), data, threadId, type, color="r", title="", userId=userId)
def _cc_cmd_confirm_no(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    pending = p.get("pending_confirm")
    if not pending:
        body = "  Không có yêu cầu nào đang chờ xác nhận."
        self.replyMessageStyle(_cc_msg_box("❌", "XÁC NHẬN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["pending_confirm"] = None
    _cc_save(uid, p)
    body = "  Đã hủy thao tác."
    self.replyMessageStyle(_cc_msg_box("🚫", "ĐÃ HỦY", body), data, threadId, type, color="gr", title="", userId=userId)
def _cc_cmd_info(self, data, userId, threadId, type, p, args):
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    map_obj = _cc_map_by_id(p.get("map_id", "ho_nuoc_ngot"))
    sess = p.get("session")
    if sess:
        elapsed = int((int(time.time()) - sess.get("started_at", 0)) / 60)
        status = f"🎣 Đang câu tại {map_obj['emoji']} {map_obj['name']} ({elapsed} phút)"
        status_color = COLOR_GREEN
    else:
        status = "⚓ Đang nghỉ ngơi (không câu)"
        status_color = None
    total_kg = sum(s["kg"] for s in p["bag"].values())
    boat = _cc_boat_by_id(p.get("boat_id", "boat1"))
    rank, next_rank = _cc_rank_by_exp(p.get("exp", 0))
    if next_rank:
        rank_txt = f"{rank['name']} (Tiên Lộ {_cc_format_vn(p.get('exp',0))} → cần {_cc_format_vn(next_rank['min_exp'])} để lên {next_rank['name']})\n"
    else:
        rank_txt = f"{rank['name']} (Cấp bậc tối đa!)\n"
    parts = [
        (f"🎣 HỒ SƠ CẦN THỦ — {p.get('name','Đạo hữu')} 🎣\n", "b"),
        (f"{DIV}\n\n", None),
        ("Trạng thái: ", None), (f"{status}\n", status_color),
        ("🏅 Cấp bậc: ", None), (rank_txt, COLOR_YELLOW),
        ("💰 FishCoin: ", None), (f"{_cc_format_vn(p['fishcoin'])}\n", COLOR_ORANGE),
        ("💫 TuVi: ", None), (f"{_cc_format_vn(p['tuvi'])}\n", COLOR_YELLOW),
        ("🐚 Hải Trân: ", None), (f"{_cc_format_vn(p.get('hai_tran', 0))}\n", COLOR_ORANGE),
        ("🎣 Cần câu: ", None), (f"{rod['emoji']} {rod['name']} (+{p.get('dapcan_level',0)})\n", COLOR_YELLOW),
        ("🚤 Thuyền: ", None), (f"{boat['emoji']} {boat['name']} [{boat['id']}]\n", COLOR_YELLOW),
        ("📍 Khu vực gần nhất: ", None), (f"{map_obj['emoji']} {map_obj['name']}\n", None),
        ("🐟 Kho cá: ", None), (f"{len(p['bag'])} loại · {_cc_fmt_kg(total_kg)}/{boat['capacity_kg']}kg\n", COLOR_GREEN),
        ("📖 Ngư Phả: ", None), (f"{len(p['ngu_pha'])}/{len(FISH_DB)} loài\n", COLOR_GREEN),
        (f"\n👉 Xem kho: {_cc(self)} bag · Bán cá: {_cc(self)} sell all", None),
    ]
    _cc_reply_rich(self, data, userId, threadId, type, parts)
BAG_PAGE_SIZE = 10
def _cc_cmd_bag(self, data, userId, threadId, type, p, args):
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    boat = _cc_boat_by_id(p.get("boat_id", "boat1"))
    total_kg = _cc_bag_total_kg(p)
    page = 1
    if args and args[0].isdigit():
        page = max(1, int(args[0]))
    bag_entries = [(fid, slot) for fid, slot in p["bag"].items() if _cc_fish_by_id(fid)]
    total_pages = max(1, -(-len(bag_entries) // BAG_PAGE_SIZE))
    page = min(page, total_pages)
    start_i = (page - 1) * BAG_PAGE_SIZE
    page_entries = bag_entries[start_i:start_i + BAG_PAGE_SIZE]
    parts = [
        ("🎒 KHO CÁ & VẬT PHẨM 🎒\n", "b"),
        (f"{DIV}\n\n", None),
        ("💰 Số dư: ", None), (f"{_cc_format_vn(p['fishcoin'])} FishCoin\n", COLOR_ORANGE),
        ("🎣 Cần câu: ", None), (f"{rod['emoji']} {rod['name']}\n", COLOR_YELLOW),
        ("🚤 Thuyền: ", None), (f"{boat['emoji']} {boat['name']} [{boat['id']}]\n", COLOR_YELLOW),
        ("⚖️ Tải trọng: ", None), (f"{_cc_fmt_kg(total_kg)}/{boat['capacity_kg']}kg\n", COLOR_GREEN if total_kg < boat["capacity_kg"] else COLOR_RED),
        (f"\n{DIV}\n", None),
    ]
    if not bag_entries:
        parts.append(("(Kho cá trống)\n", None))
    else:
        parts.append((f"🐟 CÁ (trang {page}/{total_pages}):\n", COLOR_GREEN))
        for idx, (fid, slot) in enumerate(page_entries, start=start_i + 1):
            fish = _cc_fish_by_id(fid)
            color = RARITY_META[fish["rarity"]]["color"]
            parts.append((f"  {idx}. ", None))
            parts.append((f"[{_cc_fish_short_id(fish['id'])}] ", None))
            parts.append((f"{fish['emoji']} {fish['name']} x{slot['qty']} ({_cc_fmt_kg(slot['kg'])}kg)\n", color))
        if total_pages > 1:
            parts.append((f"👉 Xem trang khác: {_cc(self)} bag <số trang> (1-{total_pages})\n", None))
        parts.append((f"👉 Bán theo số/id, cách nhau dấu phẩy: {_cc(self)} sell 1,3,{_cc_fish_short_id(bag_entries[0][0])}\n", None))
        parts.append((f"👉 Thả cá Hiếm+ vào bể: {_cc(self)} tank add <id>\n", None))
    if total_kg >= boat["capacity_kg"]:
        parts.append((f"⚠️ Thuyền đầy! Bán bớt cá hoặc đổi thuyền lớn hơn: {_cc(self)} use <id thuyền>\n", COLOR_RED))
    if page == 1 and p["items"]:
        parts.append(("\n🎁 VẬT PHẨM:\n", COLOR_YELLOW))
        for iid, qty in p["items"].items():
            label = _cc_item_label(iid)
            parts.append((f"  [{iid}] {label} x{qty}\n", None))
    parts.append((f"\n🛒 Dùng {_cc(self)} start để đi câu ngay!", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_item_label(item_id):
    bait = _cc_bait_by_id(item_id)
    if bait:
        return f"{bait['emoji']} {bait['name']}"
    labels = {
        "sea_map": "🗺️ Hải Đồ Bí Ẩn",
        "forge_charm": "🍀 Bùa Đập Cần (Hộ Mệnh)",
        "luck_potion": "🍾 Bình May Mắn",
        "ca_che_bien": "🍱 Cá Chế Biến",
    }
    return labels.get(item_id, item_id)
def _cc_price_ht_suffix(item):
    ht = item.get("price_ht", 0)
    return f" + 🐚 {ht}" if ht else ""
def _cc_cmd_shop(self, data, userId, threadId, type, p, args):
    cat = args[0].lower() if args else ""
    if not cat:
        parts = [
            ("🏪 CỬA HÀNG CÂU CÁ VẠN GIỚI 🏪\n", "b"), (f"{DIV}\n\n", None),
            ("Chọn 1 nhóm để xem chi tiết:\n\n", None),
            (f"🚢 {_cc(self)} shop thuyen", COLOR_YELLOW), (f" — {len(BOAT_SHOP)} loại thuyền\n", None),
            (f"🐛 {_cc(self)} shop moi", COLOR_YELLOW), (f" — {len(BAIT_SHOP)} loại mồi\n", None),
            (f"🎣 {_cc(self)} shop can", COLOR_YELLOW), (f" — {len(ROD_SHOP)} loại cần\n\n", None),
            (f"👉 Mua: {_cc(self)} buy <id> [số lượng]", None),
        ]
        _cc_reply_rich(self, data, userId, threadId, type, parts)
        return
    parts = [("🏪 CỬA HÀNG CÂU CÁ VẠN GIỚI 🏪\n", "b"), (f"{DIV}\n\n", None)]
    if cat in ("thuyền", "thuyen", "boat", "tau"):
        parts.append(("🚢 --- THUYỀN CÂU ---\n", COLOR_GREEN))
        for b in BOAT_SHOP:
            price_txt = "Miễn phí" if b["price"] == 0 else f"💰 {_cc_format_vn(b['price'])}"
            cap_txt = f"{b['capacity_kg']}kg" if b["capacity_ton"] < 1 else f"{_cc_format_en(b['capacity_ton'])} Tấn"
            parts.append((f"[{b['id']}] {b['name']} - {price_txt}{_cc_price_ht_suffix(b)}\n", COLOR_YELLOW))
            parts.append((f"  📦 {cap_txt}\n", None))
    elif cat in ("mồi", "moi", "bait"):
        parts.append(("🐛 --- MỒI CÂU ---\n", COLOR_GREEN))
        for b in BAIT_SHOP:
            parts.append((f"[{b['id']}] {b['emoji']} {b['name']} - 💰 {_cc_format_vn(b['price'])}\n", COLOR_YELLOW))
            parts.append((f"  ℹ️ {b['desc']}\n", None))
    elif cat in ("cần", "can", "rod"):
        parts.append(("🎣 --- CẦN CÂU ---\n", COLOR_GREEN))
        for r in ROD_SHOP:
            if r.get("hidden"):
                continue
            price_txt = "Miễn phí" if r["price"] == 0 else f"💰 {_cc_format_vn(r['price'])}"
            parts.append((f"[{r['id']}] {r['emoji']} {r['name']} - {price_txt}{_cc_price_ht_suffix(r)}\n", COLOR_YELLOW))
            parts.append((f"  ℹ️ {r['desc']}\n", None))
        parts.append((f"  🌟 Cần Ngư Tôn: quà tặng độc quyền khi đăng ký VIP lần đầu — {_cc(self)} vip buy\n", None))
    else:
        body = f"  Không rõ nhóm '{cat}'!\n  👉 Dùng: {_cc(self)} shop thuyen / {_cc(self)} shop moi / {_cc(self)} shop can"
        self.replyMessageStyle(_cc_msg_box("❌", "CỬA HÀNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    parts.append((f"\n👉 Mua: {_cc(self)} buy <id> [số lượng]", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_cmd_buy(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = f"  Cú pháp: {_cc(self)} buy <id> [số lượng]\n  VD: {_cc(self)} buy bait_lam_ngoc 3\n  👉 Xem giá: {_cc(self)} shop"
        self.replyMessageStyle(_cc_msg_box("💰", "MUA VẬT PHẨM", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    item_id = args[0].lower()
    qty = 1
    if len(args) > 1 and args[1].isdigit():
        qty = max(1, int(args[1]))
    bait = _cc_bait_by_id(item_id)
    rod = next((r for r in ROD_SHOP if r["id"] == item_id), None)
    boat = next((b for b in BOAT_SHOP if b["id"] == item_id), None)
    if bait:
        cost = bait["price"] * qty
        if p["fishcoin"] < cost:
            body = f"  Không đủ FishCoin! Cần {_cc_format_vn(cost)}, hiện có {_cc_format_vn(p['fishcoin'])}."
            self.replyMessageStyle(_cc_msg_box("💰", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] -= cost
        _cc_item_add(p, bait["id"], qty)
        _cc_save(uid, p)
        body = f"  Đạo hữu đã mua {bait['emoji']} {bait['name']} x{qty}!\n  💸 -{_cc_format_vn(cost)} FishCoin"
        self.replyMessageStyle(_cc_msg_box("🛒", "MUA VẬT PHẨM THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if rod and rod.get("hidden"):
        body = f"  🌟 {rod['emoji']} {rod['name']} không bán trong shop!\n  👉 Chỉ nhận miễn phí khi đăng ký VIP Tài Lộc lần đầu: {_cc(self)} vip buy"
        self.replyMessageStyle(_cc_msg_box("🔒", "MUA VẬT PHẨM", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if rod:
        if p.get("rod_id") == rod["id"]:
            body = f"  Đạo hữu đang dùng {rod['emoji']} {rod['name']} rồi!"
            self.replyMessageStyle(_cc_msg_box("💫", "MUA VẬT PHẨM", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        need_ht = rod.get("price_ht", 0)
        if p["fishcoin"] < rod["price"] or p.get("hai_tran", 0) < need_ht:
            body = f"  Không đủ tiền! Cần {_cc_format_vn(rod['price'])} FishCoin" + (f" + 🐚{need_ht} Hải Trân" if need_ht else "") + f".\n  Hiện có {_cc_format_vn(p['fishcoin'])} FishCoin, 🐚{p.get('hai_tran', 0)} Hải Trân."
            self.replyMessageStyle(_cc_msg_box("💰", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] -= rod["price"]
        p["hai_tran"] = p.get("hai_tran", 0) - need_ht
        p["rod_id"] = rod["id"]
        p["dapcan_level"] = 0
        owned = p.setdefault("owned_rods", ["rod_tre"])
        if rod["id"] not in owned:
            owned.append(rod["id"])
        _cc_save(uid, p)
        body = f"  Đạo hữu đã trang bị {rod['emoji']} {rod['name']}!\n  💸 -{_cc_format_vn(rod['price'])} FishCoin" + (f" -🐚{need_ht} Hải Trân" if need_ht else "")
        self.replyMessageStyle(_cc_msg_box("🛒", "MUA VẬT PHẨM THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if boat:
        if p.get("boat_id", "boat1") == boat["id"]:
            body = f"  Đạo hữu đang dùng {boat['emoji']} {boat['name']} rồi!"
            self.replyMessageStyle(_cc_msg_box("💫", "MUA VẬT PHẨM", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        need_ht = boat.get("price_ht", 0)
        if p["fishcoin"] < boat["price"] or p.get("hai_tran", 0) < need_ht:
            body = f"  Không đủ tiền! Cần {_cc_format_vn(boat['price'])} FishCoin" + (f" + 🐚{need_ht} Hải Trân" if need_ht else "") + f".\n  Hiện có {_cc_format_vn(p['fishcoin'])} FishCoin, 🐚{p.get('hai_tran', 0)} Hải Trân."
            self.replyMessageStyle(_cc_msg_box("💰", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] -= boat["price"]
        p["hai_tran"] = p.get("hai_tran", 0) - need_ht
        p["boat_id"] = boat["id"]
        owned_boats = p.setdefault("owned_boats", ["boat1"])
        if boat["id"] not in owned_boats:
            owned_boats.append(boat["id"])
        _cc_save(uid, p)
        cap_txt = f"{boat['capacity_kg']}kg" if boat["capacity_ton"] < 1 else f"{_cc_format_en(boat['capacity_ton'])} Tấn"
        body = f"  Đạo hữu đã sắm {boat['emoji']} {boat['name']} (sức chứa {cap_txt})!\n  💸 -{_cc_format_vn(boat['price'])} FishCoin" + (f" -🐚{need_ht} Hải Trân" if need_ht else "")
        self.replyMessageStyle(_cc_msg_box("🛒", "MUA VẬT PHẨM THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    body = f"  Không tìm thấy vật phẩm '{item_id}'!\n  👉 Xem giá: {_cc(self)} shop"
    self.replyMessageStyle(_cc_msg_box("❌", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
def _cc_cmd_thoitiet(self, data, userId, threadId, type, p, args):
    w = _cc_current_weather()
    slot_len = 4 * 3600
    remain_sec = slot_len - (int(time.time()) % slot_len)
    remain_min = max(1, remain_sec // 60)
    body = (
        f"  Trạng thái: {w['name']}\n"
        f"  Hiệu quả: {w['effect']}\n\n"
        f"  ⏳ Còn {remain_min} phút nữa đổi thời tiết.\n"
        f"  💡 Thời tiết thay đổi mỗi 4 tiếng. Hãy chọn thời điểm thích hợp để buông cần!"
    )
    self.replyMessageStyle(_cc_msg_box(w["emoji"], "DỰ BÁO THỜI TIẾT", body), data, threadId, type, color="yl", title="", userId=userId)
def _cc_cmd_daily(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    today = _cc_today_str()
    daily = p["daily"]
    if daily.get("last_date") == today:
        body = f"  Đạo hữu đã điểm danh hôm nay rồi!\n  🔥 Streak hiện tại: {daily['streak']}/7 ngày\n  👉 Quay lại vào ngày mai nhé."
        self.replyMessageStyle(_cc_msg_box("📅", "ĐIỂM DANH", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    yesterday = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
    if daily.get("last_date") == yesterday:
        daily["streak"] = min(7, daily["streak"] + 1)
        msg_line = f"🔥 Streak: {daily['streak']}/7 ngày"
    else:
        daily["streak"] = 1
        msg_line = "💬 Ngày đầu trở lại!"
    daily["last_date"] = today
    reward = DAILY_STREAK_REWARDS[daily["streak"] - 1]
    p["fishcoin"] += reward["fishcoin"]
    if reward["extra"] == "+1 Hải Đồ":
        _cc_item_add(p, "sea_map", 1)
    elif reward["extra"] and "bait_trung" in reward["extra"]:
        qty = int(reward["extra"].split("x")[0])
        _cc_item_add(p, "bait_trung", qty)
    _cc_save(uid, p)
    next_day_idx = daily["streak"] % 7
    next_reward = DAILY_STREAK_REWARDS[next_day_idx]
    lines = "\n".join(
        f"  {'🔶' if r['day'] <= daily['streak'] else '▫️'} Ngày {r['day']}: {_cc_format_vn(r['fishcoin'])}" + (f" {r['extra']}" if r["extra"] else "")
        for r in DAILY_STREAK_REWARDS
    )
    body = (
        f"  {msg_line}\n\n"
        f"  🎁 PHẦN THƯỞNG HÔM NAY:\n"
        f"  💰 +{_cc_format_vn(reward['fishcoin'])} FishCoin" + (f" + {reward['extra']}" if reward["extra"] else "") + "\n\n"
        f"  📅 Ngày mai (Ngày {next_reward['day']}): {_cc_format_vn(next_reward['fishcoin'])}" + (f" + {next_reward['extra']}" if next_reward["extra"] else "") + "\n\n"
        f"  📅 LỊCH STREAK:\n{lines}"
    )
    self.replyMessageStyle(_cc_msg_box("📅", "ĐIỂM DANH THÀNH CÔNG!", body), data, threadId, type, color="gr", title="", userId=userId)
def _cc_cmd_quest(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    lst = _cc_ensure_quests(p)
    if args and args[0].lower() in ("claim", "nhan"):
        claimed_any = False
        for q in lst:
            tpl = next((t for t in QUEST_POOL if t["id"] == q["id"]), None)
            if not tpl or q["claimed"] or q["progress"] < q["target"]:
                continue
            _cc_item_add(p, tpl["reward_item"], tpl["reward_qty"])
            q["claimed"] = True
            claimed_any = True
        _cc_save(uid, p)
        if not claimed_any:
            body = "  Chưa có nhiệm vụ nào hoàn thành để nhận thưởng!"
            self.replyMessageStyle(_cc_msg_box("❌", "NHIỆM VỤ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        body = "  Đã nhận toàn bộ phần thưởng nhiệm vụ hoàn thành hôm nay!"
        self.replyMessageStyle(_cc_msg_box("🎁", "NHẬN THƯỞNG THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    parts = [(f"📅 NHIỆM VỤ HÀNG NGÀY ({_cc_today_str()}) 📅\n", "b"), (f"{DIV}\n\n", None)]
    for q in lst:
        tpl = next((t for t in QUEST_POOL if t["id"] == q["id"]), None)
        if not tpl:
            continue
        done = q["progress"] >= q["target"]
        status = " ✅" if q["claimed"] else (" 🎁(sẵn sàng nhận)" if done else "")
        parts.append((f"◆ {tpl['name']}{status} [{q['progress']}/{q['target']}]\n", COLOR_GREEN if done else None))
        parts.append((f"  - {tpl['desc'].format(target=tpl['target'])}\n", None))
        reward_label = _cc_item_label(tpl["reward_item"])
        parts.append((f"  - Thưởng: {tpl['reward_qty']}x {reward_label}\n", COLOR_YELLOW))
    parts.append((f"\n💡 Nhiệm vụ tự động reset mỗi ngày. Dùng {_cc(self)} quest claim để nhận quà!", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_cmd_market(self, data, userId, threadId, type, p, args):
    today = _cc_today_str()
    sample = random.Random(today).sample(FISH_DB, k=min(5, len(FISH_DB)))
    parts = [("📈 THỊ TRƯỜNG CÁ HÔM NAY 📈\n", "b"), (f"{DIV}\n\n", None), ("Giá biến động hàng ngày. Câu đúng loài để lời to!\n\n", None)]
    for fish in sample:
        price, pct = _cc_market_price(fish, today)
        arrow = "📈" if pct >= 0 else "📉"
        color = COLOR_GREEN if pct >= 0 else COLOR_RED
        parts.append((f"{arrow} {fish['name']}: {price} VNĐ/kg ({'+' if pct >= 0 else ''}{pct}%)\n", color))
        parts.append((f"   Biome: {fish['biome']}\n\n", None))
    parts.append((f"{DIV}\n", None))
    parts.append(("💡 Hãy nhắm vào cá đang tăng giá để tối đa hoá lợi nhuận!", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_cmd_skill(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if args and args[0].lower() == "up":
        if len(args) < 2:
            body = f"  Cú pháp: {_cc(self)} skill up <id_skill>\n  VD: {_cc(self)} skill up allure"
            self.replyMessageStyle(_cc_msg_box("✨", "NÂNG CẤP KỸ NĂNG", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        skill = _cc_skill_by_id(args[1].lower())
        if not skill:
            body = f"  Không tìm thấy kỹ năng '{args[1]}'!\n  👉 Xem danh sách: {_cc(self)} skill"
            self.replyMessageStyle(_cc_msg_box("❌", "NÂNG CẤP KỸ NĂNG", body), data, threadId, type, color="r", title="", userId=userId)
            return
        level = p["skills"].get(skill["id"], 0)
        if level >= skill["max"]:
            body = f"  {skill['name']} đã đạt cấp tối đa ({skill['max']})!"
            self.replyMessageStyle(_cc_msg_box("👑", "NÂNG CẤP KỸ NĂNG", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        cost = _cc_skill_cost(skill, level)
        if p.get("nguthanh"):
            cost = int(cost * 0.5)
        if p["fishcoin"] < cost:
            body = f"  Không đủ FishCoin! Cần {_cc_format_vn(cost)}, hiện có {_cc_format_vn(p['fishcoin'])}."
            self.replyMessageStyle(_cc_msg_box("💰", "NÂNG CẤP KỸ NĂNG", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] -= cost
        p["skills"][skill["id"]] = level + 1
        _cc_save(uid, p)
        body = f"  {skill['name']} đã lên cấp {level + 1}/{skill['max']}!\n  💸 -{_cc_format_vn(cost)} FishCoin"
        self.replyMessageStyle(_cc_msg_box("🎉", "NÂNG CẤP THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    parts = [("📜 KỸ NĂNG CẦN THỦ 📜\n", "b"), (f"{DIV}\n\n", None)]
    for skill in SKILL_TREE:
        level = p["skills"].get(skill["id"], 0)
        parts.append((f"◆ {skill['name']} [ID: {skill['id']}] [Lv.{level}/{skill['max']}]\n", COLOR_YELLOW))
        parts.append((f"  - {skill['desc']}\n", None))
        if level < skill["max"]:
            cost = _cc_skill_cost(skill, level)
            if p.get("nguthanh"):
                cost = int(cost * 0.5)
            parts.append((f"  - Phí nâng cấp: {_cc_format_vn(cost)} Xu" + (" (đã giảm 50% Ngư Thánh)" if p.get("nguthanh") else "") + "\n", COLOR_ORANGE))
        else:
            parts.append(("  - Đã đạt tối đa!\n", COLOR_GREEN))
    parts.append((f"\n💡 Cú pháp: {_cc(self)} skill up <id_skill> để nâng cấp.", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_cmd_peek(self, data, userId, threadId, type, p, args):
    sess = p.get("session")
    if not sess:
        body = f"  Đạo hữu hiện không câu cá!\n  Dùng {_cc(self)} start để bắt đầu."
        self.replyMessageStyle(_cc_msg_box("❌", "NHẬN DIỆN CÁ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("skills", {}).get("spirit", 0) < 1:
        body = (f"  🔒 Chưa mở khóa kỹ năng Cảm Linh!\n"
                f"  👉 Mở khóa tại: {_cc(self)} skill up spirit")
        self.replyMessageStyle(_cc_msg_box("🔒", "NHẬN DIỆN CÁ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    map_obj = _cc_map_by_id(sess.get("map_id", p.get("map_id", "ho_nuoc_ngot")))
    bait_obj = _cc_bait_by_id(sess.get("bait_id")) if sess.get("bait_id") else None
    weather = _cc_current_weather()
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    rank, _next_rank = _cc_rank_by_exp(p.get("exp", 0))
    bait_catch_pct = bait_obj.get("catch_pct", 0) if bait_obj else 0
    catch_chance = min(0.97, 0.75 + rod.get("catch_bonus", 0) / 100 + bait_catch_pct / 100
                        + p["skills"].get("allure", 0) * 0.02 + rank["catch_bonus"] / 100)
    active_event = _cc_active_event()
    event_rare_pct = active_event["rare_pct"] if active_event else 0
    rare_pct_bonus = (bait_obj["rare_pct"] if bait_obj else 0) + weather["rare_pct"] + rod.get("rare_bonus", 0) + event_rare_pct
    if bait_obj and bait_obj.get("biome_boost") == map_obj["biome"]:
        rare_pct_bonus += 8
    weights = []
    for rk in RARITY_ORDER:
        w = RARITY_META[rk]["weight"]
        if rk in ("hiem", "cuchiem", "huyenthoai"):
            w += rare_pct_bonus / 3
        weights.append(max(0.1, w))
    total_w = sum(weights)
    parts = [
        ("🔮 CẢM LINH — NHẬN DIỆN TRƯỚC KHI THU CẦN 🔮\n", "b"), (f"{DIV}\n\n", None),
        ("📍 Khu vực: ", None), (f"{map_obj['emoji']} {map_obj['name']} ({weather['name']})\n", COLOR_GREEN),
        ("🎯 Tỉ lệ dính cá mỗi lượt: ", None), (f"{round(catch_chance * 100, 1)}%\n\n", COLOR_GREEN),
        ("📊 Khả năng ra độ hiếm (nếu dính cá):\n", COLOR_YELLOW),
    ]
    for rk, w in zip(RARITY_ORDER, weights):
        meta = RARITY_META[rk]
        pct = round(w / total_w * 100, 1)
        parts.append((f"  {meta['emoji']} {meta['label']}: {pct}%\n", meta["color"]))
    caught = set(p.get("ngu_pha", []))
    possible = [
        f for f in FISH_DB
        if f["biome"] == map_obj["biome"] and f["rarity"] in ("hiem", "cuchiem", "huyenthoai")
        and f.get("min_dapcan", 0) <= p.get("dapcan_level", 0)
    ]
    if possible:
        names = [f["name"] if f["id"] in caught else "???" for f in possible]
        parts.append((f"\n🐉 Cá Hiếm+ có thể đang lượn quanh: {', '.join(names)}\n", COLOR_ORANGE))
    parts.append((f"\n👉 Thu cần ngay: {_cc(self)} stop · Câu tiếp: cứ để cần đó", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_cmd_ngu_pha(self, data, userId, threadId, type, p, args):
    caught = set(p["ngu_pha"])
    total = len(FISH_DB)
    pct = round(len(caught) / total * 100, 1) if total else 0
    parts = [("📗 NGƯ PHẢ (ENCYCLOPEDIA) 📗\n", "b"), (f"{DIV}\n\n", None),
             (f"📊 Tiến độ: {len(caught)}/{total} loài ({pct}%)\n\n", COLOR_GREEN)]
    for rk in RARITY_ORDER:
        meta = RARITY_META[rk]
        fishes = [f for f in FISH_DB if f["rarity"] == rk]
        names = [f["name"] if f["id"] in caught else "???" for f in fishes]
        parts.append((f"{meta['emoji']} {meta['label']}:\n", meta["color"]))
        parts.append((f"> {', '.join(names)}\n\n", None))
    parts.append((f"{DIV}\n", None))
    parts.append(("💡 Hãy đi câu ở các khu vực khác nhau để hoàn thành Ngư Phả!", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_cmd_island(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub in ("hire", "thue"):
        if len(args) < 2:
            body = f"  Cú pháp: {_cc(self)} island hire <id>\n  👉 Xem danh sách: {_cc(self)} island"
            self.replyMessageStyle(_cc_msg_box("🏝️", "ĐẢO CÁ", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        npc = _cc_island_npc_by_id(args[1].lower())
        if not npc:
            body = f"  Không tìm thấy NPC '{args[1]}'!\n  👉 Xem danh sách: {_cc(self)} island"
            self.replyMessageStyle(_cc_msg_box("❌", "ĐẢO CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if p["fishcoin"] < npc["price"]:
            body = f"  Không đủ FishCoin! Cần {_cc_format_vn(npc['price'])}, hiện có {_cc_format_vn(p['fishcoin'])}."
            self.replyMessageStyle(_cc_msg_box("💰", "ĐẢO CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if p.get("island_npc"):
            _cc_island_claim(p)
        p["fishcoin"] -= npc["price"]
        p["island_npc"] = npc["id"]
        p["island_last_claim"] = int(time.time())
        _cc_save(uid, p)
        body = f"  Đã thuê {npc['name']}!\n  💰 Thu nhập: {_cc_format_vn(npc['rate_per_hour'])}/giờ\n  👉 Thu hoạch: {_cc(self)} island claim"
        self.replyMessageStyle(_cc_msg_box("🏝️", "THUÊ NPC THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub in ("claim", "thu"):
        if not p.get("island_npc"):
            body = f"  Đạo hữu chưa thuê NPC nào!\n  👉 {_cc(self)} island hire <id>"
            self.replyMessageStyle(_cc_msg_box("❌", "ĐẢO CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        earned = _cc_island_claim(p)
        _cc_save(uid, p)
        body = f"  Đã thu hoạch: +{_cc_format_vn(earned)} FishCoin\n  💰 Số dư: {_cc_format_vn(p['fishcoin'])}"
        self.replyMessageStyle(_cc_msg_box("🏝️", "THU HOẠCH ĐẢO CÁ", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    parts = [("🏝️ NPC ĐẢO CÁ 🏝️\n", "b"), (f"{DIV}\n\n", None)]
    for npc in ISLAND_NPCS:
        hired_txt = " ✅(đang thuê)" if p.get("island_npc") == npc["id"] else ""
        parts.append((f"◆ {npc['name']} [{npc['id']}]{hired_txt}\n", COLOR_YELLOW))
        parts.append((f"  Giá: {_cc_format_vn(npc['price'])} | Thu nhập: {_cc_format_vn(npc['rate_per_hour'])}/giờ\n", COLOR_ORANGE))
        parts.append((f"  {npc['desc']}\n\n", None))
    parts.append((f"Lệnh: {_cc(self)} island hire <id> · {_cc(self)} island claim", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
def _cc_island_claim(p):
    npc = _cc_island_npc_by_id(p.get("island_npc"))
    if not npc:
        return 0
    last = p.get("island_last_claim", 0) or int(time.time())
    hours = min(24, max(0, (int(time.time()) - last) / 3600))
    earned = int(npc["rate_per_hour"] * hours)
    p["fishcoin"] += earned
    p["island_last_claim"] = int(time.time())
    return earned
HAIDO_TREASURE_TABLE = [
    {"kind": "fishcoin", "amount": (200_000, 2_000_000), "weight": 55, "label": "FishCoin"},
    {"kind": "item", "item_id": "bait_bi_truyen", "qty": (2, 5), "weight": 20, "label": "🌟 Thính Bí Truyền"},
    {"kind": "item", "item_id": "forge_charm", "qty": (1, 1), "weight": 15, "label": "🍀 Bùa Đập Cần"},
    {"kind": "hai_tran", "qty": (1, 1), "weight": 10, "label": "🐚 Hải Trân"},
]
def _cc_cmd_haido(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    qty = p["items"].get("sea_map", 0)
    sub = args[0].lower() if args else ""
    if sub in ("open", "mo", "kham_pha"):
        if qty <= 0:
            body = "  🗺️ Túi đồ của bạn không có Hải Đồ nào.\n  💡 Câu cá nhiều lần để may mắn nhặt được Hải Đồ!"
            self.replyMessageStyle(_cc_msg_box("🗺️", "HẢI ĐỒ BÍ ẨN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        _cc_item_take(p, "sea_map", 1)
        weights = [t["weight"] for t in HAIDO_TREASURE_TABLE]
        reward = random.choices(HAIDO_TREASURE_TABLE, weights=weights, k=1)[0]
        if reward["kind"] == "fishcoin":
            amt = random.randint(*reward["amount"])
            p["fishcoin"] += amt
            result_line = f"💰 +{_cc_format_vn(amt)} FishCoin"
        elif reward["kind"] == "hai_tran":
            n = random.randint(*reward["qty"])
            p["hai_tran"] = p.get("hai_tran", 0) + n
            p["stats"]["ever_hai_tran"] = True
            result_line = f"{reward['label']} x{n}"
        else:
            n = random.randint(*reward["qty"])
            _cc_item_add(p, reward["item_id"], n)
            result_line = f"{reward['label']} x{n}"
        _cc_save(uid, p)
        body = f"  🗺️ Đào theo Hải Đồ, đạo hữu tìm thấy:\n  {result_line}\n\n  Còn lại {qty - 1} Hải Đồ."
        self.replyMessageStyle(_cc_msg_box("💎", "KHO BÁU HIỆN RA!", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if qty <= 0:
        body = "  🗺️ Túi đồ của bạn không có Hải Đồ nào.\n  💡 Câu cá nhiều lần để may mắn nhặt được Hải Đồ!"
        self.replyMessageStyle(_cc_msg_box("🗺️", "HẢI ĐỒ BÍ ẨN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    body = f"  🗺️ Đạo hữu đang có {qty} Hải Đồ Bí Ẩn.\n  💡 Đào kho báu ngay: {_cc(self)} haido open"
    self.replyMessageStyle(_cc_msg_box("🗺️", "HẢI ĐỒ BÍ ẨN", body), data, threadId, type, color="gr", title="", userId=userId)
def _cc_cmd_stats(self, data, userId, threadId, type, p, args):
    st = p["stats"]
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    rank, next_rank = _cc_rank_by_exp(p.get("exp", 0))
    explored = len(p.get("explored_maps", []))
    total_achv = sum(1 for a in ACHIEVEMENTS if a["id"] in p.get("achievements_claimed", []))
    parts = [
        ("📊 HỒ SƠ CẦN THỦ 📊\n", "b"), (f"{DIV}\n\n", None),
        ("👤 ", None), (f"{p.get('name', 'Đạo hữu')}\n", "b"),
        ("💰 FishCoin: ", None), (f"{_cc_format_vn(p['fishcoin'])}\n", COLOR_ORANGE),
        ("🐚 Hải Trân: ", None), (f"{_cc_format_vn(p.get('hai_tran', 0))}\n", COLOR_ORANGE),
        ("🏅 Cấp bậc: ", None), (f"{rank['name']}\n\n", COLOR_YELLOW),
        ("🎣 CẦN CÂU:\n", COLOR_GREEN),
        (f"  {rod['emoji']} {rod['name']} (Cường Hóa +{p.get('dapcan_level', 0)})\n\n", None),
        ("🐟 LỊCH SỬ CÂU CÁ:\n", COLOR_GREEN),
        (f"  Tổng buổi câu: {st.get('total_sessions', 0)} lần\n", None),
        (f"  Tổng cá câu: {st['total_catches']} con\n", None),
        (f"  Tổng khối lượng: {_cc_fmt_kg(st['total_kg'])} kg\n", None),
        (f"  Vùng đã khám phá: {explored}/{len(MAPS)}\n\n", None),
        ("📚 TIẾN TRÌNH:\n", COLOR_GREEN),
        (f"  Ngư Phả: {len(p['ngu_pha'])}/{len(FISH_DB)} loài ({int(len(p['ngu_pha'])*100/len(FISH_DB))}%)\n", None),
        (f"  Thành Tựu: {total_achv}/{len(ACHIEVEMENTS)} đã mở\n\n", None),
        ("📅 HÀNG NGÀY:\n", COLOR_GREEN),
        (f"  🔥 Streak điểm danh: {p['daily']['streak']}/7 ngày\n\n", None),
        ("🎒 TÚI ĐỒ: ", None), (f"{len(p['bag'])} loại cá · ~{_cc_fmt_kg(sum(s['kg'] for s in p['bag'].values()))}kg\n", COLOR_GREEN),
    ]
    _cc_reply_rich(self, data, userId, threadId, type, parts)
CHEBIAN_RECIPE = {"input_rarity": "thuong", "input_qty": 5, "output_item": "ca_che_bien", "output_price": 200}
def _cc_cmd_chebian(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    common_fish_ids = [fid for fid, slot in p["bag"].items()
                        if _cc_fish_by_id(fid) and _cc_fish_by_id(fid)["rarity"] == "thuong" and slot["qty"] > 0]
    total_common = sum(p["bag"][fid]["qty"] for fid in common_fish_ids)
    need = CHEBIAN_RECIPE["input_qty"]
    if total_common < need:
        body = f"  Cần {need} con cá Thường để chế biến 1 mẻ (hiện có {total_common})!\n  👉 Đi câu thêm: {_cc(self)} start"
        self.replyMessageStyle(_cc_msg_box("🍱", "CHẾ BIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    remain = need
    for fid in common_fish_ids:
        if remain <= 0:
            break
        slot = p["bag"][fid]
        take = min(slot["qty"], remain)
        avg_kg = slot["kg"] / slot["qty"] if slot["qty"] else 0
        slot["qty"] -= take
        slot["kg"] = round(slot["kg"] - avg_kg * take, 2)
        remain -= take
        if slot["qty"] <= 0:
            del p["bag"][fid]
    _cc_item_add(p, CHEBIAN_RECIPE["output_item"], 1)
    _cc_save(uid, p)
    label = _cc_item_label(CHEBIAN_RECIPE["output_item"])
    body = f"  Đã chế biến {need} cá Thường thành 1x {label}!\n  💡 Bán được giá cao hơn cá sống — dùng {_cc(self)} sell {CHEBIAN_RECIPE['output_item']}."
    self.replyMessageStyle(_cc_msg_box("🍱", "CHẾ BIẾN THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
CRAFT_RECIPE = {"input_rarity": "thuong", "input_qty": 3, "output_item": "bait_bot", "output_qty": 2}
def _cc_cmd_craft(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    common_fish_ids = [fid for fid, slot in p["bag"].items()
                        if _cc_fish_by_id(fid) and _cc_fish_by_id(fid)["rarity"] == "thuong" and slot["qty"] > 0]
    total_common = sum(p["bag"][fid]["qty"] for fid in common_fish_ids)
    need = CRAFT_RECIPE["input_qty"]
    if total_common < need:
        body = f"  Cần {need} con cá Thường để chế tạo mồi (hiện có {total_common})!\n  👉 Đi câu thêm: {_cc(self)} start"
        self.replyMessageStyle(_cc_msg_box("🛠️", "CHẾ TẠO MỒI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    remain = need
    for fid in common_fish_ids:
        if remain <= 0:
            break
        slot = p["bag"][fid]
        take = min(slot["qty"], remain)
        avg_kg = slot["kg"] / slot["qty"] if slot["qty"] else 0
        slot["qty"] -= take
        slot["kg"] = round(slot["kg"] - avg_kg * take, 2)
        remain -= take
        if slot["qty"] <= 0:
            del p["bag"][fid]
    _cc_item_add(p, CRAFT_RECIPE["output_item"], CRAFT_RECIPE["output_qty"])
    _cc_save(uid, p)
    body = f"  Đã chế tạo {need} cá Thường thành {CRAFT_RECIPE['output_qty']}x 🪱 Mồi Thường!"
    self.replyMessageStyle(_cc_msg_box("🛠️", "CHẾ TẠO THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
DAPCAN_MAX_LEVEL = 15
DAPCAN_PCT_PER_LV = 1.0
def _cc_dapcan_cost(rod, level):
    base = max(5000, rod["price"] // 10 or 5000)
    return int(base * (level + 1) ** 2)
def _cc_dapcan_success_pct(level):
    return max(50, 95 - level * 3)
def _cc_cmd_dapcan(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    rod = _cc_rod_by_id(p.get("rod_id", "rod_tre"))
    level = p.get("dapcan_level", 0)
    has_charm = p.get("items", {}).get("forge_charm", 0) > 0
    if not args:
        body = (
            f"  Cần câu hiện tại: {rod['emoji']} {rod['name']} (+{level}/{DAPCAN_MAX_LEVEL})\n"
            f"  Mỗi cấp: +{DAPCAN_PCT_PER_LV}% tỉ lệ dính cá.\n"
            f"  💰 Chỉ số giá bán: +{rod.get('sell_bonus', 0)}% · 📈 Chỉ số EXP: +{rod.get('exp_bonus', 0)}%\n"
        )
        if level < DAPCAN_MAX_LEVEL:
            cost = _cc_dapcan_cost(rod, level)
            succ = _cc_dapcan_success_pct(level)
            body += (
                f"  Phí cường hóa lên +{level + 1}: {_cc_format_vn(cost)} FishCoin\n"
                f"  🎲 Tỉ lệ thành công: {succ}% (thất bại sẽ tụt 1 cấp)\n"
                f"  🍀 Bùa Đập Cần: {'Đang có (tự bảo vệ nếu thất bại)' if has_charm else 'Chưa có — mua ở premium để không tụt cấp khi thất bại'}\n"
            )
        body += f"\n  👉 Cường hóa: {_cc(self)} dapcan up"
        self.replyMessageStyle(_cc_msg_box("🔨", "CƯỜNG HÓA CẦN CÂU", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if level >= DAPCAN_MAX_LEVEL:
        body = f"  {rod['name']} đã đạt cấp cường hóa tối đa (+{DAPCAN_MAX_LEVEL})!"
        self.replyMessageStyle(_cc_msg_box("👑", "CƯỜNG HÓA CẦN CÂU", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    cost = _cc_dapcan_cost(rod, level)
    if p["fishcoin"] < cost:
        body = f"  Không đủ FishCoin! Cần {_cc_format_vn(cost)}, hiện có {_cc_format_vn(p['fishcoin'])}."
        self.replyMessageStyle(_cc_msg_box("💰", "CƯỜNG HÓA CẦN CÂU", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["fishcoin"] -= cost
    succ = _cc_dapcan_success_pct(level)
    if random.random() * 100 < succ:
        p["dapcan_level"] = level + 1
        _cc_save(uid, p)
        body = f"  {rod['emoji']} {rod['name']} đã cường hóa lên +{level + 1}!\n  💸 -{_cc_format_vn(cost)} FishCoin"
        self.replyMessageStyle(_cc_msg_box("🎉", "CƯỜNG HÓA THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if _cc_item_take(p, "forge_charm", 1):
        _cc_save(uid, p)
        body = (f"  💥 Cường hóa thất bại! Nhưng 🍀 Bùa Đập Cần đã tự kích hoạt, giữ nguyên +{level}.\n"
                f"  💸 -{_cc_format_vn(cost)} FishCoin (đã tiêu hao 1 Bùa Đập Cần)")
        self.replyMessageStyle(_cc_msg_box("🍀", "CƯỜNG HÓA THẤT BẠI (ĐÃ BẢO VỆ)", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    new_level = max(0, level - 1)
    p["dapcan_level"] = new_level
    _cc_save(uid, p)
    body = (f"  💥 Cường hóa thất bại! {rod['emoji']} {rod['name']} tụt xuống +{new_level}.\n"
            f"  💸 -{_cc_format_vn(cost)} FishCoin\n"
            f"  💡 Mua 🍀 Bùa Đập Cần ở premium để không bị tụt cấp lần sau.")
    self.replyMessageStyle(_cc_msg_box("💥", "CƯỜNG HÓA THẤT BẠI", body), data, threadId, type, color="r", title="", userId=userId)
def _cc_cmd_use(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        owned_rods = p.get("owned_rods", ["rod_tre"])
        owned_boats = p.get("owned_boats", ["boat1"])
        lines = ["🎣 Cần câu:"]
        for rid in owned_rods:
            r = _cc_rod_by_id(rid)
            tag = " ✅(đang dùng)" if p.get("rod_id", "rod_tre") == rid else ""
            lines.append(f"  {r['emoji']} {r['name']} [{r['id']}]{tag}")
        lines.append("\n🚤 Thuyền:")
        for bid in owned_boats:
            b = _cc_boat_by_id(bid)
            tag = " ✅(đang dùng)" if p.get("boat_id", "boat1") == bid else ""
            lines.append(f"  {b['emoji']} {b['name']} [{b['id']}]{tag}")
        body = "\n".join(lines)
        body += f"\n\n👉 Cú pháp: {_cc(self)} use <id cần|id thuyền>"
        self.replyMessageStyle(_cc_msg_box("🎣", "TRANG BỊ ĐANG SỞ HỮU", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    kw = args[0].lower()
    rod = next((r for r in ROD_SHOP if r["id"] == kw or kw in r["name"].lower().replace(" ", "")), None)
    boat = next((b for b in BOAT_SHOP if b["id"] == kw or kw in b["name"].lower().replace(" ", "")), None)
    if not rod and not boat:
        body = f"  Không tìm thấy cần câu/thuyền '{args[0]}'!\n  👉 Xem trang bị đã sở hữu: {_cc(self)} use"
        self.replyMessageStyle(_cc_msg_box("❌", "TRANG BỊ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if rod:
        owned = p.get("owned_rods", ["rod_tre"])
        if rod["id"] not in owned:
            body = f"  Đạo hữu chưa sở hữu {rod['emoji']} {rod['name']}!\n  👉 Mua tại: {_cc(self)} buy {rod['id']}"
            self.replyMessageStyle(_cc_msg_box("❌", "TRANG BỊ CẦN CÂU", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if p.get("rod_id", "rod_tre") == rod["id"]:
            body = f"  Đạo hữu đang dùng {rod['emoji']} {rod['name']} rồi!"
            self.replyMessageStyle(_cc_msg_box("💫", "TRANG BỊ CẦN CÂU", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        p["rod_id"] = rod["id"]
        p["dapcan_level"] = 0
        _cc_save(uid, p)
        body = f"  Đã đổi sang {rod['emoji']} {rod['name']}!\n  💡 Cường hóa (+X) reset về 0 với cần này."
        self.replyMessageStyle(_cc_msg_box("🎣", "TRANG BỊ THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    owned_boats = p.get("owned_boats", ["boat1"])
    if boat["id"] not in owned_boats:
        body = f"  Đạo hữu chưa sở hữu {boat['emoji']} {boat['name']}!\n  👉 Mua tại: {_cc(self)} buy {boat['id']}"
        self.replyMessageStyle(_cc_msg_box("❌", "TRANG BỊ THUYỀN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("boat_id", "boat1") == boat["id"]:
        body = f"  Đạo hữu đang dùng {boat['emoji']} {boat['name']} rồi!"
        self.replyMessageStyle(_cc_msg_box("💫", "TRANG BỊ THUYỀN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    total_kg = _cc_bag_total_kg(p)
    if total_kg > boat["capacity_kg"]:
        body = (f"  Không thể đổi sang {boat['emoji']} {boat['name']}!\n"
                f"  Kho cá hiện có {_cc_fmt_kg(total_kg)}kg, vượt sức chứa {boat['capacity_kg']}kg của thuyền này.\n"
                f"  👉 Bán bớt cá trước: {_cc(self)} sell all")
        self.replyMessageStyle(_cc_msg_box("❌", "TRANG BỊ THUYỀN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["boat_id"] = boat["id"]
    _cc_save(uid, p)
    cap_txt = f"{boat['capacity_kg']}kg" if boat["capacity_ton"] < 1 else f"{_cc_format_en(boat['capacity_ton'])} Tấn"
    body = f"  Đã đổi sang {boat['emoji']} {boat['name']} (sức chứa {cap_txt})!"
    self.replyMessageStyle(_cc_msg_box("🚤", "TRANG BỊ THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
BLACKMARKET_TRADES = {
    "ht":         {"input_fish": "ca_troi_den", "input_qty": 220, "output_item": "hai_tran",   "output_qty": 1, "label": "🐚 Hải Trân"},
    "rod_upgrade":{"input_fish": "ca_tre_vang",  "input_qty": 10,  "output_item": "forge_charm","output_qty": 1, "label": "🍀 Bùa Đập Cần"},
}
def _cc_cmd_blackmarket(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub == "trade":
        if len(args) < 2 or args[1].lower() not in BLACKMARKET_TRADES:
            body = (f"  Cú pháp: {_cc(self)} blackmarket trade <ht|rod_upgrade>\n"
                     f"  👉 Xem chi tiết: {_cc(self)} blackmarket")
            self.replyMessageStyle(_cc_msg_box("🕶️", "CHỢ ĐEN", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        deal = BLACKMARKET_TRADES[args[1].lower()]
        fish = _cc_fish_by_id(deal["input_fish"])
        have = p["bag"].get(fish["id"], {"qty": 0})["qty"]
        if have < deal["input_qty"]:
            body = f"  Không đủ {fish['emoji']} {fish['name']}! Cần {deal['input_qty']}, hiện có {have}."
            self.replyMessageStyle(_cc_msg_box("❌", "CHỢ ĐEN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        slot = p["bag"][fish["id"]]
        avg_kg = slot["kg"] / slot["qty"] if slot["qty"] else 0
        slot["qty"] -= deal["input_qty"]
        slot["kg"] = round(slot["kg"] - avg_kg * deal["input_qty"], 2)
        if slot["qty"] <= 0:
            del p["bag"][fish["id"]]
        if deal["output_item"] == "hai_tran":
            p["hai_tran"] = p.get("hai_tran", 0) + deal["output_qty"]
        else:
            _cc_item_add(p, deal["output_item"], deal["output_qty"])
        _cc_save(uid, p)
        body = f"  Đã đổi {deal['input_qty']}x {fish['emoji']} {fish['name']} lấy {deal['output_qty']}x {deal['label']}!"
        self.replyMessageStyle(_cc_msg_box("🕶️", "ĐỔI THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    ht_deal, rod_deal = BLACKMARKET_TRADES["ht"], BLACKMARKET_TRADES["rod_upgrade"]
    ht_fish, rod_fish = _cc_fish_by_id(ht_deal["input_fish"]), _cc_fish_by_id(rod_deal["input_fish"])
    body = (
        f"  Nơi trao đổi cá lấy những thứ quý giá.\n\n"
        f"◆ 🐚 Hải Trân\n"
        f"  - Đổi: {ht_deal['input_qty']} {ht_fish['name']} = 1 Hải Trân\n"
        f"  - Lệnh: {_cc(self)} blackmarket trade ht\n\n"
        f"◆ 🍀 Bùa Đập Cần\n"
        f"  - Đổi: {rod_deal['input_qty']} {rod_fish['name']} = 1 Bùa\n"
        f"  - Lệnh: {_cc(self)} blackmarket trade rod_upgrade\n\n"
        f"💡 Bùa Đập Cần tự kích hoạt khi câu Huyền Thoại thất bại — bảo hiểm không bị đứt dây/hư thuyền/mất cá."
    )
    self.replyMessageStyle(_cc_msg_box("🕶️", "CHỢ ĐEN (BLACK MARKET)", body), data, threadId, type, color="or", title="", userId=userId)
PREMIUM_SHOP = {
    "luck_potion": {"name": "Bình May Mắn",  "emoji": "🍾", "price_ht": 5,  "desc": "Tăng 50% Luck trong 1 buổi câu."},
    "forge_charm": {"name": "Bùa Hộ Mệnh",   "emoji": "🍀", "price_ht": 10, "desc": "Bảo hiểm đập cần (Không tụt cấp)."},
}
def _cc_cmd_premium(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub == "buy":
        if len(args) < 2 or args[1].lower() not in PREMIUM_SHOP:
            body = f"  Cú pháp: {_cc(self)} premium buy <luck_potion|forge_charm>"
            self.replyMessageStyle(_cc_msg_box("💎", "CỬA HÀNG CAO CẤP", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        iid = args[1].lower()
        item = PREMIUM_SHOP[iid]
        if p.get("hai_tran", 0) < item["price_ht"]:
            body = f"  Không đủ Hải Trân! Cần 🐚{item['price_ht']}, hiện có 🐚{p.get('hai_tran', 0)}."
            self.replyMessageStyle(_cc_msg_box("❌", "CỬA HÀNG CAO CẤP", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["hai_tran"] -= item["price_ht"]
        _cc_item_add(p, iid, 1)
        _cc_save(uid, p)
        body = f"  Đã mua {item['emoji']} {item['name']}!\n  💸 -🐚{item['price_ht']} Hải Trân"
        self.replyMessageStyle(_cc_msg_box("💎", "MUA THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub == "use":
        if len(args) < 2 or args[1].lower() != "luck_potion":
            body = f"  Cú pháp: {_cc(self)} premium use luck_potion"
            self.replyMessageStyle(_cc_msg_box("💎", "CỬA HÀNG CAO CẤP", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if not _cc_item_take(p, "luck_potion", 1):
            body = f"  Đạo hữu không có 🍾 Bình May Mắn trong túi!\n  👉 Mua tại: {_cc(self)} premium buy luck_potion"
            self.replyMessageStyle(_cc_msg_box("❌", "CỬA HÀNG CAO CẤP", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["active_luck_buff_pct"] = p.get("active_luck_buff_pct", 0) + 50
        _cc_save(uid, p)
        body = "  🍾 Đã dùng Bình May Mắn! Buổi câu tiếp theo tăng 50% Luck (cá hiếm+)."
        self.replyMessageStyle(_cc_msg_box("✨", "KÍCH HOẠT THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    body = (
        f"◆ {PREMIUM_SHOP['luck_potion']['emoji']} {PREMIUM_SHOP['luck_potion']['name']} [{PREMIUM_SHOP['luck_potion']['price_ht']} HT]\n"
        f"  - {PREMIUM_SHOP['luck_potion']['desc']}\n"
        f"  - Lệnh: {_cc(self)} premium buy luck_potion\n\n"
        f"◆ {PREMIUM_SHOP['forge_charm']['emoji']} {PREMIUM_SHOP['forge_charm']['name']} [{PREMIUM_SHOP['forge_charm']['price_ht']} HT]\n"
        f"  - {PREMIUM_SHOP['forge_charm']['desc']}\n"
        f"  - Lệnh: {_cc(self)} premium buy forge_charm\n\n"
        f"💡 Dùng {_cc(self)} premium use luck_potion để sử dụng."
    )
    self.replyMessageStyle(_cc_msg_box("💎", "CỬA HÀNG CAO CẤP", body), data, threadId, type, color="or", title="", userId=userId)
NGUTHANH_PRICE_HT = 100
def _cc_cmd_nguthanh(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub == "buy":
        if p.get("nguthanh"):
            body = "  Đạo hữu đã sở hữu Đặc Quyền Ngư Thánh rồi!"
            self.replyMessageStyle(_cc_msg_box("💫", "ĐẶC QUYỀN NGƯ THÁNH", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if p.get("hai_tran", 0) < NGUTHANH_PRICE_HT:
            body = f"  Không đủ Hải Trân! Cần 🐚{NGUTHANH_PRICE_HT}, hiện có 🐚{p.get('hai_tran', 0)}."
            self.replyMessageStyle(_cc_msg_box("❌", "ĐẶC QUYỀN NGƯ THÁNH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["hai_tran"] -= NGUTHANH_PRICE_HT
        p["nguthanh"] = True
        _cc_save(uid, p)
        body = f"  🔱 Chúc mừng! Đạo hữu đã sở hữu Đặc Quyền Ngư Thánh vĩnh viễn!\n  💸 -🐚{NGUTHANH_PRICE_HT} Hải Trân"
        self.replyMessageStyle(_cc_msg_box("🎉", "SỞ HỮU THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    owned = p.get("nguthanh", False)
    body = (
        f"  Trạng thái: {'Đã Sở Hữu ✅' if owned else 'Chưa Sở Hữu ❌'}\n\n"
        f"🎁 QUYỀN LỢI:\n"
        f"⚡ Giảm 30% thời gian câu (Cộng dồn VIP).\n"
        f"💰 Giảm 50% chi phí nâng cấp Kỹ năng.\n"
        f"⚙️ Lệnh {_cc(self)} autofill: Tự động mua mồi khi hết.\n"
        f"🌟 Khung Profile Card độc quyền.\n\n"
        f"💳 Giá: {NGUTHANH_PRICE_HT} Hải Trân (Vĩnh viễn)\n"
        f"👉 Lệnh: {_cc(self)} nguthanh buy để sở hữu."
    )
    self.replyMessageStyle(_cc_msg_box("✨", "ĐẶC QUYỀN NGƯ THÁNH ✨", body), data, threadId, type, color="or", title="", userId=userId)
VIP_PRICE_HT = 10
VIP_DURATION_SEC = 7 * 24 * 3600
VIP_DAILY_FC = 50_000_000
VIP_DAILY_HT = 1
def _cc_vip_active(p):
    return p.get("vip_until", 0) > int(time.time())
def _cc_cmd_vip(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    now = int(time.time())
    if sub in ("buy", "mua", "dangky"):
        if p.get("hai_tran", 0) < VIP_PRICE_HT:
            body = f"  Không đủ Hải Trân! Cần 🐚{VIP_PRICE_HT}, hiện có 🐚{p.get('hai_tran', 0)}."
            self.replyMessageStyle(_cc_msg_box("❌", "THẺ VIP TÀI LỘC", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["hai_tran"] -= VIP_PRICE_HT
        base = p.get("vip_until", 0)
        start = base if base > now else now
        p["vip_until"] = start + VIP_DURATION_SEC
        gift_lines = ""
        if not p.get("vip_ever"):
            p["vip_ever"] = True
            owned = p.setdefault("owned_rods", ["rod_tre"])
            if "rod_ngu_ton" not in owned:
                owned.append("rod_ngu_ton")
            gift_lines += f"\n  🎁 Tặng: 🌟 Cần Ngư Tôn — trang bị ngay: {_cc(self)} use rod_ngu_ton"
        if not p.get("long_cung_unlocked"):
            p["long_cung_unlocked"] = True
            gift_lines += f"\n  🗺️ Mở khóa vĩnh viễn: 🐉 Long Cung (Biển Vàng) — {_cc(self)} start long_cung"
        _cc_save(uid, p)
        expire_txt = time.strftime("%d/%m/%Y", time.localtime(p["vip_until"]))
        body = (
            f"  🎉 Đăng ký/gia hạn VIP Tài Lộc thành công!\n"
            f"  💸 -🐚{VIP_PRICE_HT} Hải Trân\n"
            f"  ⏳ Hiệu lực đến: {expire_txt}"
            f"{gift_lines}"
        )
        self.replyMessageStyle(_cc_msg_box("💎", "ĐĂNG KÝ THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub in ("claim", "nhan", "luong"):
        if not _cc_vip_active(p):
            body = f"  Đạo hữu chưa đăng ký VIP hoặc thẻ đã hết hạn!\n  👉 {_cc(self)} vip buy"
            self.replyMessageStyle(_cc_msg_box("❌", "LƯƠNG VIP", body), data, threadId, type, color="r", title="", userId=userId)
            return
        today = time.strftime("%Y-%m-%d")
        if p.get("vip_last_claim") == today:
            body = "  Đạo hữu đã nhận lương VIP hôm nay rồi, quay lại vào ngày mai nhé!"
            self.replyMessageStyle(_cc_msg_box("💫", "LƯƠNG VIP", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        p["vip_last_claim"] = today
        p["fishcoin"] = p.get("fishcoin", 0) + VIP_DAILY_FC
        p["hai_tran"] = p.get("hai_tran", 0) + VIP_DAILY_HT
        _cc_save(uid, p)
        body = f"  💰 +{_cc_format_vn(VIP_DAILY_FC)} FishCoin\n  🐚 +{VIP_DAILY_HT} Hải Trân"
        self.replyMessageStyle(_cc_msg_box("🎉", "NHẬN LƯƠNG VIP THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    active = _cc_vip_active(p)
    if active:
        remain_days = max(1, (p["vip_until"] - now) // 86400 + 1)
        status_txt = f"ĐÃ ĐĂNG KÝ ✅ (còn {remain_days} ngày)"
    else:
        status_txt = "CHƯA ĐĂNG KÝ ❌"
    body = (
        f"💎 THÔNG TIN THẺ VIP TÀI LỘC 💎\n"
        f"{DIV}\n\n"
        f"Trạng thái: {status_txt}\n"
        f"(Dùng '{_cc(self)} vip buy' để mua với giá {VIP_PRICE_HT} Hải Trân/Tuần)\n\n"
        f"🌟 ĐẶC QUYỀN VIP:\n"
        f"- Tặng Cần Ngư Tôn siêu xịn (Chỉ tặng lần đầu).\n"
        f"- Mở khóa Biển Vàng (Map Long Cung) — nơi duy nhất có Boss Thế Giới.\n"
        f"- Tăng lực chiến khi săn Boss.\n"
        f"- Lương mỗi ngày: {_cc_format_vn(VIP_DAILY_FC)} FishCoin + {VIP_DAILY_HT} Hải Trân.\n\n"
        f"👉 Nhận lương: {_cc(self)} vip claim"
    )
    self.replyMessageStyle(_cc_msg_box("💎", "THÔNG TIN THẺ VIP TÀI LỘC", body), data, threadId, type, color=("gr" if active else "or"), title="", userId=userId)
BOSS_STATE_PATH = os.path.join(DATA_DIR, "_boss_state.json")
_cc_boss_lock = threading.Lock()
BOSS_SLOT_SEC = 3 * 3600
BOSS_NO_SPAWN_PCT = 45
BOSS_TIERS = [
    {"id": "tk1", "name": "Hải Long Nhi",       "emoji": "🐍", "hp": 1_000_000,     "min_power": 0,    "weight": 40, "reward_fc": 30_000_000,      "reward_ht": 2},
    {"id": "tk2", "name": "Ngư Tinh Ma Ảnh",    "emoji": "🐡", "hp": 3_000_000,     "min_power": 60,   "weight": 25, "reward_fc": 80_000_000,      "reward_ht": 3},
    {"id": "tk3", "name": "Cự Ngao Vương",      "emoji": "🐢", "hp": 10_000_000,    "min_power": 150,  "weight": 15, "reward_fc": 200_000_000,     "reward_ht": 5},
    {"id": "tk4", "name": "Bạch Tuộc Chúa Uyên Vực", "emoji": "🐙", "hp": 30_000_000, "min_power": 250, "weight": 10, "reward_fc": 500_000_000,     "reward_ht": 8},
    {"id": "tk5", "name": "Long Vương Thái Cổ", "emoji": "🐉", "hp": 100_000_000,   "min_power": 400,  "weight": 6,  "reward_fc": 1_500_000_000,   "reward_ht": 15},
    {"id": "tk6", "name": "Cá Kình Hỗn Nguyên", "emoji": "🐋", "hp": 300_000_000,   "min_power": 600,  "weight": 3,  "reward_fc": 4_000_000_000,   "reward_ht": 25},
    {"id": "tk7", "name": "Thái Cổ Hồng Hoang Thần Giao", "emoji": "🐲", "hp": 1_000_000_000, "min_power": 900, "weight": 1, "reward_fc": 12_000_000_000, "reward_ht": 40},
]
def _cc_boss_tier(state):
    return next((t for t in BOSS_TIERS if t["id"] == state.get("tier_id")), BOSS_TIERS[0])
def _cc_boss_slot():
    return int(time.time() // BOSS_SLOT_SEC)
def _cc_boss_load():
    with _cc_boss_lock:
        try:
            with open(BOSS_STATE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
def _cc_boss_save(state):
    with _cc_boss_lock:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = BOSS_STATE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, BOSS_STATE_PATH)
def _cc_boss_spawn(slot):
    rnd = random.Random(f"cc_boss:{slot}")
    if rnd.random() * 100 < BOSS_NO_SPAWN_PCT:
        return {
            "slot": slot, "tier_id": None, "no_boss": True,
            "hp": 0, "hp_max": 0, "damage_by": {}, "defeated": False, "killer": None,
        }
    total_w = sum(t["weight"] for t in BOSS_TIERS)
    roll = rnd.uniform(0, total_w)
    acc = 0
    tier = BOSS_TIERS[0]
    for t in BOSS_TIERS:
        acc += t["weight"]
        if roll <= acc:
            tier = t
            break
    return {
        "slot": slot, "tier_id": tier["id"], "hp": tier["hp"], "hp_max": tier["hp"],
        "damage_by": {}, "defeated": False, "killer": None,
    }
def _cc_boss_current():
    slot = _cc_boss_slot()
    state = _cc_boss_load()
    if not state or state.get("slot") != slot:
        state = _cc_boss_spawn(slot)
        _cc_boss_save(state)
    return state
def _cc_hp_bar(hp, hp_max, length=14):
    hp = max(0, hp)
    hp_max = max(1, hp_max)
    ratio = max(0.0, min(1.0, hp / hp_max))
    filled = max(0, min(length, int(round(ratio * length))))
    pct = round(ratio * 100, 1)
    return "█" * filled + "░" * (length - filled) + f" {pct}%"
def _cc_boss_logic(self, data, userId, threadId, type, p, do_attack):
    uid = str(userId)
    uname = p.get("name", "Đạo hữu")
    on_long_cung = p.get("map_id") == "long_cung"
    if not on_long_cung:
        if p.get("long_cung_unlocked"):
            body = f"  🌊 Biển khơi đang bình yên. Không có Thủy Quái nào xuất hiện.\n  💡 Đến Long Cung để săn Boss: {_cc(self)} start long_cung"
        else:
            body = f"  🌊 Biển khơi đang bình yên. Không có Thủy Quái nào xuất hiện.\n  🔒 Mua VIP để mở khóa Long Cung: {_cc(self)} vip buy"
        self.replyMessageStyle(_cc_msg_box("🌊", "SĂN BOSS THẾ GIỚI", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    state = _cc_boss_current()
    if state.get("no_boss"):
        remain = BOSS_SLOT_SEC - (int(time.time()) % BOSS_SLOT_SEC)
        body = (f"  🌊 Đợt này Long Cung yên bình, không có Thủy Quái nào xuất hiện.\n"
                f"  ⏳ Thử vận may lại sau {max(1, remain // 60)} phút.")
        self.replyMessageStyle(_cc_msg_box("🌊", "SĂN BOSS THẾ GIỚI", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    tier = _cc_boss_tier(state)
    power = _cc_player_power(p)
    if do_attack:
        if state.get("defeated"):
            remain = BOSS_SLOT_SEC - (int(time.time()) % BOSS_SLOT_SEC)
            body = f"  💀 {tier['emoji']} {tier['name']} đã bị đánh bại đợt này!\n  ⏳ Boss mới xuất hiện sau {max(1, remain // 60)} phút."
            self.replyMessageStyle(_cc_msg_box("💀", "SĂN BOSS THẾ GIỚI", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if power < tier["min_power"]:
            body = (
                f"  ⚠️ Chưa đủ mạnh để tấn công {tier['emoji']} {tier['name']}!\n"
                f"  ⚔️ Lực chiến cần tối thiểu: {tier['min_power']}, hiện tại: {power}\n"
                f"  👉 Nâng cấp cần/thuyền/kỹ năng Sức Mạnh ({_cc(self)} skill, {_cc(self)} dapcan) để mạnh hơn!"
            )
            self.replyMessageStyle(_cc_msg_box("⚠️", "SĂN BOSS THẾ GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
            return
        dmg = int(power * random.uniform(8000, 15000))
        dmg = max(1, min(dmg, state["hp"]))
        state["hp"] -= dmg
        state["damage_by"][uid] = state["damage_by"].get(uid, 0) + dmg
        defeated_now = state["hp"] <= 0
        if defeated_now:
            state["defeated"] = True
            state["killer"] = uid
        _cc_boss_save(state)
        if defeated_now:
            total_dmg = sum(state["damage_by"].values()) or 1
            for pid, dmg_v in state["damage_by"].items():
                share = dmg_v / total_dmg
                pf = p if pid == uid else _cc_get_player(self, pid)
                pf["fishcoin"] = pf.get("fishcoin", 0) + int(tier["reward_fc"] * share)
                pf["hai_tran"] = pf.get("hai_tran", 0) + int(round(tier["reward_ht"] * share))
                _cc_save(pid, pf)
        caption_parts = [
            ("⚔️ TẤN CÔNG BOSS\n", "b"), (f"{DIV}\n\n", None),
            ("Gây ", None), (f"{_cc_format_vn(dmg)}", COLOR_ORANGE), (" sát thương lên ", None),
            (f"{tier['emoji']} {tier['name']}!\n\n", COLOR_YELLOW),
        ]
        if defeated_now:
            caption_parts += [
                ("🏆 BOSS ĐÃ BỊ ĐÁNH BẠI! 🏆\n", "b"),
                ("Phần thưởng đã chia cho toàn bộ người tham gia theo % sát thương gây ra.", COLOR_GREEN),
            ]
        else:
            caption_parts += [
                (f"❤️ HP còn lại: {_cc_hp_bar(state['hp'], state['hp_max'])}\n", None),
                (f"👉 Tiếp tục: {_cc(self)} boss attack", None),
            ]
        if _cc_send_image_card(self, data, userId, threadId, type,
                                draw_fn=_cc_draw_boss_card,
                                draw_data={"tier_id": tier["id"], "name": f"{tier['emoji']} {tier['name']}",
                                           "hp": state["hp"], "hp_max": state["hp_max"], "defeated": defeated_now},
                                caption_parts=caption_parts):
            return
        if _CC_LAST_IMG_ERROR:
            caption_parts = caption_parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
        _cc_reply_rich(self, data, userId, threadId, type, caption_parts)
        return
    if state.get("defeated"):
        remain = BOSS_SLOT_SEC - (int(time.time()) % BOSS_SLOT_SEC)
        body = f"  💀 {tier['emoji']} {tier['name']} đã bị đánh bại đợt này!\n  ⏳ Boss mới xuất hiện sau {max(1, remain // 60)} phút."
        self.replyMessageStyle(_cc_msg_box("💀", "SĂN BOSS THẾ GIỚI", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    strong_enough = power >= tier["min_power"]
    caption_parts = [
        ("🌊 SĂN BOSS THẾ GIỚI 🌊\n", "b"), (f"{DIV}\n\n", None),
        ("👹 Boss: ", None), (f"{tier['emoji']} {tier['name']}\n", COLOR_YELLOW),
        ("⚔️ Lực chiến của bạn: ", None), (f"{power}", COLOR_GREEN if strong_enough else COLOR_RED),
        (f" (cần tối thiểu {tier['min_power']})\n\n", None),
        ("✅ Đủ mạnh, tấn công ngay!\n" if strong_enough else "⚠️ Chưa đủ mạnh — nâng cấp trang bị/kỹ năng!\n", COLOR_GREEN if strong_enough else COLOR_RED),
        (f"👉 {_cc(self)} boss attack", None),
    ]
    if _cc_send_image_card(self, data, userId, threadId, type,
                            draw_fn=_cc_draw_boss_card,
                            draw_data={"tier_id": tier["id"], "name": f"{tier['emoji']} {tier['name']}",
                                       "hp": state["hp"], "hp_max": state["hp_max"], "defeated": False},
                            caption_parts=caption_parts):
        return
    if _CC_LAST_IMG_ERROR:
        caption_parts = caption_parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
    _cc_reply_rich(self, data, userId, threadId, type, caption_parts)
def _cc_cmd_boss(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    do_attack = sub in ("attack", "danh", "tancong")
    _cc_boss_logic(self, data, userId, threadId, type, p, do_attack)
def _cc_cmd_attack(self, data, userId, threadId, type, p, args):
    _cc_boss_logic(self, data, userId, threadId, type, p, True)
def _cc_cmd_autofill(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not p.get("nguthanh"):
        body = f"  Tính năng này chỉ dành cho Ngư Thánh!\n  👉 Sở hữu tại: {_cc(self)} nguthanh"
        self.replyMessageStyle(_cc_msg_box("🔒", "AUTOFILL", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["autofill"] = not p.get("autofill", False)
    _cc_save(uid, p)
    state = "BẬT ✅" if p["autofill"] else "TẮT ❌"
    body = f"  Đã {state} tự động mua {BAIT_SHOP[0]['emoji']} {BAIT_SHOP[0]['name']} khi hết mồi lúc bắt đầu câu."
    self.replyMessageStyle(_cc_msg_box("⚙️", "AUTOFILL", body), data, threadId, type, color="gr", title="", userId=userId)
def _cc_cmd_tank(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub in ("add", "tha"):
        if len(args) < 2:
            body = f"  Cú pháp: {_cc(self)} tank add <id cá>\n  (chỉ cá Hiếm trở lên mới nuôi được trong bể)"
            self.replyMessageStyle(_cc_msg_box("🐠", "BỂ CÁ", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        fish = _cc_resolve_fish_token(args[1])
        if not fish or fish["id"] not in p["bag"] or p["bag"][fish["id"]]["qty"] <= 0:
            body = f"  Đạo hữu không có cá '{args[1]}' trong kho!"
            self.replyMessageStyle(_cc_msg_box("❌", "BỂ CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if fish["rarity"] not in ("hiem", "cuchiem", "huyenthoai"):
            body = "  Chỉ cá Hiếm trở lên mới đủ linh khí sống trong Bể Cá Sinh Thái!"
            self.replyMessageStyle(_cc_msg_box("❌", "BỂ CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if len(p["tank"]["creatures"]) >= TANK_CAPACITY:
            body = f"  Bể cá đã đầy ({TANK_CAPACITY}/{TANK_CAPACITY})!"
            self.replyMessageStyle(_cc_msg_box("❌", "BỂ CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        slot = p["bag"][fish["id"]]
        avg_kg = slot["kg"] / slot["qty"] if slot["qty"] else 0
        slot["qty"] -= 1
        slot["kg"] = round(slot["kg"] - avg_kg, 2)
        if slot["qty"] <= 0:
            del p["bag"][fish["id"]]
        p["tank"]["creatures"].append(fish["id"])
        _cc_save(uid, p)
        body = f"  Đã thả {fish['emoji']} {fish['name']} vào bể cá!"
        self.replyMessageStyle(_cc_msg_box("🐠", "THẢ CÁ THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub in ("bo", "remove"):
        if len(args) < 2:
            body = f"  Cú pháp: {_cc(self)} tank bo <id cá>"
            self.replyMessageStyle(_cc_msg_box("🐠", "BỂ CÁ", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        fish = _cc_resolve_fish_token(args[1])
        fish_id = fish["id"] if fish else args[1].lower()
        if fish_id not in p["tank"]["creatures"]:
            body = "  Bể cá không có con này!"
            self.replyMessageStyle(_cc_msg_box("❌", "BỂ CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["tank"]["creatures"].remove(fish_id)
        fish = _cc_fish_by_id(fish_id)
        _cc_bag_add(p, fish, round(random.uniform(*fish["kg"]), 1))
        _cc_save(uid, p)
        body = f"  Đã rút {fish['emoji']} {fish['name']} khỏi bể cá, trả lại kho."
        self.replyMessageStyle(_cc_msg_box("🐠", "RÚT CÁ THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub in ("claim", "thu"):
        fc, tv, _r1, _r2 = _cc_tank_afk_accrued(p)
        if fc <= 0 and tv <= 0:
            body = "  Chưa có gì để thu hoạch (bể trống hoặc mới thu gần đây)."
            self.replyMessageStyle(_cc_msg_box("❌", "BỂ CÁ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["fishcoin"] += fc
        p["tuvi"] += tv
        p["tank"]["last_claim"] = int(time.time())
        _cc_save(uid, p)
        body = f"  Đã thu hoạch: +{_cc_format_vn(fc)} FishCoin, +{_cc_format_vn(tv)} TuVi!"
        self.replyMessageStyle(_cc_msg_box("🐠", "THU HOẠCH BỂ CÁ", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    page = 1
    if sub.isdigit():
        page = max(1, int(sub))
    fc_afk, tv_afk, fc_rate, tv_rate = _cc_tank_afk_accrued(p)
    creatures = []
    for fid in p["tank"]["creatures"]:
        fish = _cc_fish_by_id(fid)
        if fish:
            creatures.append({"id": _cc_fish_short_id(fish["id"]), "emoji": fish["emoji"], "name": fish["name"]})
    uname = None
    try:
        uname = self.userName(uid)
    except Exception:
        pass
    uname = uname or p.get("name", "Đạo hữu")
    draw_data = {
        "owner_name": uname,
        "fishcoin_rate": fc_rate, "tuvi_rate": tv_rate,
        "afk_fishcoin": fc_afk, "afk_tuvi": tv_afk,
        "capacity_used": len(creatures), "capacity_max": TANK_CAPACITY,
        "creatures": creatures,
        "page": page,
    }
    caption_parts = [
        (f"🔊 BỂ CÁ SINH THÁI CỦA {uname.upper()}\n", "b"),
        (f"{DIV}\n\n", None),
        (f"(Dùng '{_cc(self)} tank claim' để thu hoạch)\n", None),
        (f"(Dùng '{_cc(self)} tank add / bo <ID>' để thả/rút cá)\n", None),
        (f"(Bể dài quá 1 trang? Dùng '{_cc(self)} tank <số trang>' để xem tiếp)", None),
    ]
    if _cc_send_image_card(self, data, userId, threadId, type,
                            draw_fn=_cc_draw_tank_card, draw_data=draw_data,
                            caption_parts=caption_parts):
        return
    if _CC_LAST_IMG_ERROR:
        caption_parts = caption_parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
    _cc_reply_rich(self, data, userId, threadId, type, caption_parts)
_CC_TOP_CIRCLED = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩"]
def _cc_cmd_top(self, data, userId, threadId, type, p, args):
    mode = args[0].lower() if args else "daigia"
    rows_raw = []
    try:
        if os.path.isdir(DATA_DIR):
            for fname in os.listdir(DATA_DIR):
                if not fname.endswith(".json"):
                    continue
                uid = fname[:-5]
                raw = _cc_load_raw(uid)
                if raw:
                    raw["_uid"] = uid
                    rows_raw.append(raw)
    except Exception:
        pass
    if mode in ("satngu", "cau", "catches"):
        rows_raw.sort(key=lambda r: r.get("stats", {}).get("total_catches", 0), reverse=True)
        header_title, unit, other_mode = "SÁT NGƯ LÀNG CHÀI", "Con", "daigia"
        get_val = lambda r: f"{_cc_format_vn(r.get('stats', {}).get('total_catches', 0))} ({unit})"
    else:
        rows_raw.sort(key=lambda r: r.get("fishcoin", 0), reverse=True)
        header_title, unit, other_mode = "ĐẠI GIA LÀNG CHÀI", "Coin", "satngu"
        get_val = lambda r: f"{_cc_format_vn(r.get('fishcoin', 0))} ({unit})"
    top10 = rows_raw[:10]
    other_label = "Sát Ngư" if other_mode == "satngu" else "Đại Gia"
    caption_parts = [
        (f"👉 Gõ {_cc(self)} top {other_mode} để xem BXH {other_label}", None),
    ]
    if not top10:
        body = "  (Chưa có dữ liệu xếp hạng)"
        self.replyMessageStyle(_cc_msg_box("🏆", header_title, body), data, threadId, type, color="yl", title="", userId=userId)
        return
    card_rows = []
    avatar_tmp_paths = []
    for i, r in enumerate(top10):
        avt_path = _cc_fetch_avatar_local(self, r.get("_uid"))
        if avt_path:
            avatar_tmp_paths.append(avt_path)
        card_rows.append({
            "rank": i + 1,
            "name": r.get("name", "???"),
            "value": get_val(r),
            "avatar_path": avt_path,
        })
    try:
        if _cc_send_image_card(self, data, userId, threadId, type,
                                draw_fn=_cc_draw_top_card,
                                draw_data={"header_title": header_title, "unit": unit, "rows": card_rows},
                                caption_parts=caption_parts):
            return
    finally:
        for pth in avatar_tmp_paths:
            try:
                os.remove(pth)
            except Exception:
                pass
    parts = [("HD ", "b"), (f"{header_title}\n", "b"), (f"{DIV}\n\n", None)]
    for i, r in enumerate(top10):
        rank = _CC_TOP_CIRCLED[i] if i < 10 else f"{i + 1}."
        parts.append((f"{rank} ", COLOR_YELLOW))
        parts.append((f"{r.get('name', '???')} ", "b" if i < 3 else None))
        parts.append((f"{get_val(r)}\n", COLOR_GREEN))
    parts.append((f"\n{DIV}\n", None))
    parts.append((f"👉 Gõ {_cc(self)} top {other_mode} để xem BXH {other_label}", None))
    if _CC_LAST_IMG_ERROR:
        parts = parts + [(f"\n\n⚠️ (Debug ảnh) {_CC_LAST_IMG_ERROR}", COLOR_RED)]
    _cc_reply_rich(self, data, userId, threadId, type, parts)
ADVENTURE_CHAIN = [
    {"id": "so_xuat",   "name": "Ngư Dân Sơ Xuất",   "desc": "Câu cá ở 3 khu vực khác nhau.",
     "target": lambda p: 3, "progress": lambda p: min(3, len(p.get("explored_maps", []))),
     "reward_fc": 500_000, "reward_ht": 0},
    {"id": "tinh_anh",  "name": "Ngư Thủ Tinh Anh",  "desc": "Đạt cấp bậc Ngư Thủ Tinh Anh.",
     "target": lambda p: 1, "progress": lambda p: 1 if _cc_rank_by_exp(p.get("exp", 0))[0]["name"] in
        ("Ngư Thủ Tinh Anh", "Đại Ngư Sư", "Ngư Vương", "Ngư Thủ Huyền Thoại") else 0,
     "reward_fc": 1_500_000, "reward_ht": 1},
    {"id": "thuy_quai",  "name": "Đấu Thủy Quái",     "desc": "Câu được 5 cá Cực Hiếm trở lên.",
     "target": lambda p: 5, "progress": lambda p: min(5, p.get("stats", {}).get("cuchiem_plus_catches", 0)),
     "reward_fc": 3_000_000, "reward_ht": 2},
    {"id": "vuc_sau",   "name": "Khai Thác Vực Sâu",  "desc": "Câu tại Vực Thẳm 20 lần.",
     "target": lambda p: 20, "progress": lambda p: min(20, p.get("adventure_progress", {}).get("vuc_tham_casts", 0)),
     "reward_fc": 5_000_000, "reward_ht": 3},
    {"id": "huyen_thoai", "name": "Chạm Đến Huyền Thoại", "desc": "Câu được cá Huyền Thoại lần đầu tiên.",
     "target": lambda p: 1, "progress": lambda p: 1 if any(
        _cc_fish_by_id(fid) and _cc_fish_by_id(fid)["rarity"] == "huyenthoai" for fid in p.get("ngu_pha", [])) else 0,
     "reward_fc": 10_000_000, "reward_ht": 5},
]
def _cc_adventure_claimed_count(p):
    return len(p.get("adventure_claimed", []))
def _cc_cmd_adventure(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    claimed = p.setdefault("adventure_claimed", [])
    cur_idx = len(claimed)
    if sub in ("claim", "nhan"):
        if cur_idx >= len(ADVENTURE_CHAIN):
            body = "  Đạo hữu đã hoàn thành toàn bộ chuỗi Nhiệm Vụ Phiêu Lưu!"
            self.replyMessageStyle(_cc_msg_box("🎉", "NHIỆM VỤ PHIÊU LƯU", body), data, threadId, type, color="gr", title="", userId=userId)
            return
        quest = ADVENTURE_CHAIN[cur_idx]
        if quest["progress"](p) < quest["target"](p):
            body = f"  Nhiệm vụ [{quest['name']}] chưa hoàn thành!\n  📊 Tiến độ: {quest['progress'](p)}/{quest['target'](p)}"
            self.replyMessageStyle(_cc_msg_box("⚠️", "NHIỆM VỤ PHIÊU LƯU", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        p["fishcoin"] = p.get("fishcoin", 0) + quest["reward_fc"]
        p["hai_tran"] = p.get("hai_tran", 0) + quest["reward_ht"]
        claimed.append(quest["id"])
        _cc_save(uid, p)
        body = (
            f"  🎉 Hoàn thành [{quest['name']}]!\n"
            f"  💰 +{_cc_format_vn(quest['reward_fc'])} FishCoin" + (f"\n  🐚 +{quest['reward_ht']} Hải Trân" if quest["reward_ht"] else "")
        )
        self.replyMessageStyle(_cc_msg_box("🎁", "NHẬN THƯỞNG THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    parts = [
        ("🗺️ NHIỆM VỤ PHIÊU LƯU 🗺️\n", "b"), (f"{DIV}\n\n", None),
        ("📊 Hoàn thành: ", None), (f"{cur_idx}/{len(ADVENTURE_CHAIN)}\n\n", COLOR_GREEN),
    ]
    for i, quest in enumerate(ADVENTURE_CHAIN):
        if i < cur_idx:
            parts.append((f"✅ {quest['name']}\n", COLOR_GREEN))
        elif i == cur_idx:
            done = quest["progress"](p) >= quest["target"](p)
            tag = " 🎁(sẵn sàng nhận)" if done else " [ĐANG THỰC HIỆN]"
            parts.append((f"▶️ {quest['name']}{tag}\n", COLOR_YELLOW))
            parts.append((f"  → {quest['desc']}\n", None))
            parts.append((f"  📊 Tiến độ: {quest['progress'](p)}/{quest['target'](p)}\n", None))
        else:
            parts.append((f"🔒 {quest['name']}\n", None))
    parts.append((f"\n👉 {_cc(self)} adventure claim để nhận thưởng khi hoàn thành!", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
ACHIEVEMENTS = [
    {"id": "ngupha_25",  "cat": "📖 Sưu Tập Ngư Phả", "name": "Ngư Phả Sơ Học",
     "desc": "Sưu tập được 25% Ngư Phả.",
     "check": lambda p: len(p["ngu_pha"]) >= -(-len(FISH_DB) * 25 // 100),
     "reward_fc": 50_000, "reward_ht": 0},
    {"id": "ngupha_50",  "cat": "📖 Sưu Tập Ngư Phả", "name": "Ngư Phả Tinh Thông",
     "desc": "Sưu tập được 50% Ngư Phả.",
     "check": lambda p: len(p["ngu_pha"]) >= -(-len(FISH_DB) * 50 // 100),
     "reward_fc": 150_000, "reward_ht": 0},
    {"id": "ngupha_75",  "cat": "📖 Sưu Tập Ngư Phả", "name": "Ngư Phả Đại Thành",
     "desc": "Sưu tập được 75% Ngư Phả.",
     "check": lambda p: len(p["ngu_pha"]) >= -(-len(FISH_DB) * 75 // 100),
     "reward_fc": 400_000, "reward_ht": 1},
    {"id": "ngupha_100", "cat": "📖 Sưu Tập Ngư Phả", "name": "Ngư Phả Viên Mãn",
     "desc": "Sưu tập được 100% Ngư Phả!",
     "check": lambda p: len(p["ngu_pha"]) >= len(FISH_DB),
     "reward_fc": 1_000_000, "reward_ht": 3},
    {"id": "ren_5",   "cat": "🔨 Lò Rèn Thần Khí", "name": "Thợ Rèn Tập Sự",
     "desc": "Nâng cần câu lên +5.",
     "check": lambda p: p.get("dapcan_level", 0) >= 5,
     "reward_fc": 100_000, "reward_ht": 0},
    {"id": "ren_10",  "cat": "🔨 Lò Rèn Thần Khí", "name": "Thợ Rèn Điêu Luyện",
     "desc": "Nâng cần câu lên +10.",
     "check": lambda p: p.get("dapcan_level", 0) >= 10,
     "reward_fc": 300_000, "reward_ht": 0},
    {"id": "ren_max", "cat": "🔨 Lò Rèn Thần Khí", "name": "Thần Khí Trung Rèn",
     "desc": f"Nâng cần câu lên cấp MAX (+{DAPCAN_MAX_LEVEL}).",
     "check": lambda p: p.get("dapcan_level", 0) >= DAPCAN_MAX_LEVEL,
     "reward_fc": 800_000, "reward_ht": 2},
    {"id": "epic_first",   "cat": "🎣 Kỳ Ngộ Đại Ngư", "name": "Vận Trời Chiếu Cố",
     "desc": "Câu được cá Cực Hiếm lần đầu tiên.",
     "check": lambda p: any(_cc_fish_by_id(fid) and _cc_fish_by_id(fid)["rarity"] == "cuchiem" for fid in p["ngu_pha"]),
     "reward_fc": 200_000, "reward_ht": 0},
    {"id": "legend_first", "cat": "🎣 Kỳ Ngộ Đại Ngư", "name": "Thiên Mệnh Ngư Vương",
     "desc": "Câu được cá Huyền Thoại lần đầu tiên.",
     "check": lambda p: any(_cc_fish_by_id(fid) and _cc_fish_by_id(fid)["rarity"] == "huyenthoai" for fid in p["ngu_pha"]),
     "reward_fc": 500_000, "reward_ht": 2},
    {"id": "hai_tran_first", "cat": "🎣 Kỳ Ngộ Đại Ngư", "name": "Hải Trân Sơ Ngộ",
     "desc": "Nhận được Hải Trân lần đầu tiên (câu may mắn).",
     "check": lambda p: p["stats"].get("ever_hai_tran", False),
     "reward_fc": 100_000, "reward_ht": 0},
    {"id": "trieu_phu", "cat": "💎 Đại Gia Hải Cảng", "name": "Triệu Phú Hải Cảng",
     "desc": "Tích luỹ kiếm được 5.000.000 FishCoin (từ bán cá).",
     "check": lambda p: p["stats"].get("total_earned", 0) >= 5_000_000,
     "reward_fc": 200_000, "reward_ht": 0},
    {"id": "ty_phu", "cat": "💎 Đại Gia Hải Cảng", "name": "Tỷ Phú Đại Dương",
     "desc": "Tích luỹ kiếm được 50.000.000 FishCoin (từ bán cá).",
     "check": lambda p: p["stats"].get("total_earned", 0) >= 50_000_000,
     "reward_fc": 1_000_000, "reward_ht": 3},
    {"id": "can_thu_binh_thuong", "cat": "🗺️ Hành Trình Câu Cá", "name": "Cần Thủ Bình Thường",
     "desc": "Hoàn thành 100 buổi câu.",
     "check": lambda p: p["stats"].get("total_sessions", 0) >= 100,
     "reward_fc": 150_000, "reward_ht": 0},
    {"id": "van_dam", "cat": "🗺️ Hành Trình Câu Cá", "name": "Vạn Dặm Ngư Hành",
     "desc": f"Câu ở tất cả {len(MAPS)} khu vực.",
     "check": lambda p: len(p.get("explored_maps", [])) >= len(MAPS),
     "reward_fc": 150_000, "reward_ht": 0},
]
def _cc_achievement_status(p, achv):
    unlocked = False
    try:
        unlocked = bool(achv["check"](p))
    except Exception:
        unlocked = False
    claimed = achv["id"] in p.get("achievements_claimed", [])
    return unlocked, claimed
def _cc_cmd_trophy(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub == "claim":
        newly = []
        total_fc, total_ht = 0, 0
        for achv in ACHIEVEMENTS:
            unlocked, claimed = _cc_achievement_status(p, achv)
            if unlocked and not claimed:
                p.setdefault("achievements_claimed", []).append(achv["id"])
                p["fishcoin"] += achv["reward_fc"]
                p["hai_tran"] = p.get("hai_tran", 0) + achv["reward_ht"]
                total_fc += achv["reward_fc"]
                total_ht += achv["reward_ht"]
                newly.append(achv)
        if not newly:
            body = f"  Chưa có thành tựu mới nào để nhận thưởng!\n  👉 Xem danh sách: {_cc(self)} trophy"
            self.replyMessageStyle(_cc_msg_box("🏆", "NHẬN THƯỞNG THÀNH TỰU", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        _cc_save(uid, p)
        lines = "\n".join(f"  🏆 {a['name']}" for a in newly)
        reward_txt = f"  💰 +{_cc_format_vn(total_fc)} FishCoin"
        if total_ht:
            reward_txt += f"\n  🐚 +{total_ht} Hải Trân"
        body = f"  Đã mở khoá {len(newly)} thành tựu mới:\n{lines}\n\n{reward_txt}"
        self.replyMessageStyle(_cc_msg_box("🎉", "NHẬN THƯỞNG THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    total = len(ACHIEVEMENTS)
    opened = sum(1 for a in ACHIEVEMENTS if a["id"] in p.get("achievements_claimed", []))
    pct = round(opened * 100 / total, 1)
    parts = [
        ("🏆 THÀNH TỰU NGƯ PHU 🏆\n", "b"), (f"{DIV}\n\n", None),
        ("📊 Tiến độ: ", None), (f"{opened}/{total} ({pct}%)\n\n", COLOR_GREEN),
    ]
    last_cat = None
    for achv in ACHIEVEMENTS:
        if achv["cat"] != last_cat:
            parts.append((f"{achv['cat']}:\n", COLOR_YELLOW))
            last_cat = achv["cat"]
        unlocked, claimed = _cc_achievement_status(p, achv)
        icon = "✅" if claimed else ("🔓" if unlocked else "🔒")
        parts.append((f"{icon} {achv['name']}\n", COLOR_GREEN if claimed else None))
        parts.append((f"   → {achv['desc']}\n", None))
    unclaimed_ready = sum(1 for a in ACHIEVEMENTS if _cc_achievement_status(p, a) == (True, False))
    parts.append((f"\n{DIV}\n", None))
    if unclaimed_ready:
        parts.append((f"🎁 Có {unclaimed_ready} thành tựu đã đủ điều kiện — nhận ngay: {_cc(self)} trophy claim!", COLOR_ORANGE))
    else:
        parts.append((f"💡 Hoàn thành điều kiện rồi dùng `{_cc(self)} trophy claim` để nhận FishCoin & Hải Trân!", None))
    _cc_reply_rich(self, data, userId, threadId, type, parts)
GACHA_COST_HT = 1
GACHA_TABLE = [
    {"kind": "fishcoin", "amount": (1_000_000, 5_000_000),  "weight": 40, "label": "FishCoin"},
    {"kind": "item", "item_id": "bait_bi_truyen", "qty": (3, 8), "weight": 20, "label": "Thính Bí Truyền"},
    {"kind": "item", "item_id": "bait_thien_la",  "qty": (1, 3), "weight": 15, "label": "Thiên La Địa Võng"},
    {"kind": "item", "item_id": "forge_charm",    "qty": (1, 2), "weight": 15, "label": "Bùa Đập Cần"},
    {"kind": "item", "item_id": "luck_potion",    "qty": (1, 1), "weight": 8,  "label": "Bình May Mắn"},
    {"kind": "hai_tran", "qty": (1, 1), "weight": 2, "label": "Hải Trân (hoàn lại)"},
]
def _cc_cmd_gacha(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub in ("quay", "pull", "spin"):
        if p.get("hai_tran", 0) < GACHA_COST_HT:
            body = f"Không đủ Hải Trân! Cần {GACHA_COST_HT}, hiện có {p.get('hai_tran', 0)}."
            self.replyMessageStyle(body, data, threadId, type, color="r", title="ERROR", userId=userId)
            return
        p["hai_tran"] -= GACHA_COST_HT
        weights = [t["weight"] for t in GACHA_TABLE]
        reward = random.choices(GACHA_TABLE, weights=weights, k=1)[0]
        if reward["kind"] == "fishcoin":
            amt = random.randint(*reward["amount"])
            p["fishcoin"] += amt
            result = f"+{_cc_format_vn(amt)} FishCoin"
        elif reward["kind"] == "hai_tran":
            n = random.randint(*reward["qty"])
            p["hai_tran"] = p.get("hai_tran", 0) + n
            result = f"{reward['label']} x{n}"
        else:
            n = random.randint(*reward["qty"])
            _cc_item_add(p, reward["item_id"], n)
            result = f"{reward['label']} x{n}"
        _cc_save(uid, p)
        body = (
            f"Kết quả quay: {result}\n"
            f"Hải Trân còn lại: {p.get('hai_tran', 0)}\n\n"
            f"Quay tiếp: {_cc(self)} gacha quay"
        )
        self.replyMessageStyle(body, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
        return
    lines = [
        "QUAY RƯƠNG HẢI TẶC",
        DIV,
        f"1 lượt quay = {GACHA_COST_HT} Hải Trân",
        "",
        "Phần thưởng có thể nhận:",
    ]
    for t in GACHA_TABLE:
        lines.append(f"- {t['label']}")
    lines.append("")
    lines.append(f"Hải Trân hiện có: {p.get('hai_tran', 0)}")
    lines.append(f"Dùng {_cc(self)} gacha quay để quay 1 lượt.")
    self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
def _cc_cmd_ca(self, data, userId, threadId, type, p, args):
    if _cc_cadc is None:
        body = "  Module Cá Đại Chiến (cadaichien.py) chưa sẵn sàng.\n  Hãy chắc file cadaichien.py nằm cùng thư mục với cauca.py."
        self.replyMessageStyle(_cc_msg_box("❌", "CÁ ĐẠI CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    _cc_cadc.cd_dispatch(self, data, userId, threadId, type, args)
COMING_SOON_FEATURES = {
    "login":       {"emoji": "🔐", "name": "Hộ Chiếu & Liên Kết Tài Khoản"},
    "dk":          {"emoji": "🔐", "name": "Đăng Ký Tài Khoản"},
    "logout":      {"emoji": "🔐", "name": "Đăng Xuất Tài Khoản"},
    "pass":        {"emoji": "🔐", "name": "Đổi Mật Khẩu"},
}
def _cc_cmd_coming_soon(self, data, userId, threadId, type, p, cmd_key):
    f = COMING_SOON_FEATURES.get(cmd_key)
    if not f:
        return
    body = (
        f"  {f['name']}\n\n"
        f"  🔒 Tính năng đang được hoàn thiện, hãy quay lại sau!\n"
        f"  Trong lúc chờ, gõ {_cc(self)} để xem các lệnh đã dùng được."
    )
    self.replyMessageStyle(_cc_msg_box(f["emoji"], f"SẮP RA MẮT · {f['name'].upper()}", body), data, threadId, type, color="yl", title="", userId=userId)
def _cc_cmd_help(self, data, userId, threadId, type, p, args):
    def is_locked(cmd, key=None):
        return (key or cmd.split()[0]) in COMING_SOON_FEATURES
    def add_line(lines, cmd, desc, emoji="👉", key=None):
        locked = is_locked(cmd, key)
        line = f"{emoji} {_cc(self)} {cmd}: {desc}"
        if locked:
            line += " 🔒 Sắp ra mắt"
        lines.append(line)
    def add_section(lines, title):
        lines.append("")
        lines.append(title)
    map_list_txt = " · ".join(f"{m['emoji']}{m['name']}({m['id']})" for m in MAPS)
    lines = ["🎣 HƯỚNG DẪN CÂU CÁ 6.0 🎣", DIV]
    add_section(lines, "[Cơ Bản]")
    add_line(lines, "start [map] [mồi]", "Bắt đầu câu")
    lines.append(f"   🗺️ Map: {map_list_txt}")
    add_line(lines, "stop", "Kéo cần lên & Xem kết quả")
    add_line(lines, "sell <số|id|all>", "Bán cá theo số thứ tự/id, cách nhau dấu phẩy: sell 1,3,tlvuong")
    add_line(lines, "info", "Xem hồ sơ & Tình trạng câu")
    add_line(lines, "bag", "Xem kho cá & vật phẩm (có số thứ tự)")
    add_line(lines, "shop / buy", "Cửa hàng trang bị")
    add_line(lines, "use <id cần|thuyền>", "Đổi cần câu/thuyền đã sở hữu")
    add_line(lines, "sua", "Sửa thuyền khi bị hư (thua cá Huyền Thoại)")
    add_section(lines, "[Nâng Cấp 3.0]")
    add_line(lines, "thienvan", "Thời tiết & hiệu ứng", emoji="🌤️")
    add_line(lines, "ngu_pha", "Ngư Phả sưu tập cá", emoji="📜")
    add_line(lines, "skill", "Nâng cấp kỹ năng (gồm cả Ngộ Tính — tăng EXP)", emoji="✨")
    add_line(lines, "xem", "Nhận diện cá trước khi thu cần (cần skill Cảm Linh)", emoji="🔮")
    add_line(lines, "quest", "Nhiệm vụ hàng ngày", emoji="📅")
    add_section(lines, "[V4.0]")
    add_line(lines, "trophy", "Thành tựu & Huy hiệu", emoji="🏆", key="trophy")
    add_line(lines, "market", "Thị trường giá cá hôm nay", emoji="📈")
    add_line(lines, "tournament", "Giải đấu Ngư Vương hàng tuần", emoji="🥊")
    add_line(lines, "island", "Đảo cá AFK (Thuê NPC câu hộ)", emoji="🏝️")
    add_section(lines, "[V5.0]")
    add_line(lines, "haido", "Hải Đồ Bí Ẩn (Drop khi câu cá)", emoji="🗺️")
    add_line(lines, "adventure", "Nhiệm Vụ Phiêu Lưu", emoji="🧙")
    add_line(lines, "clan", "Tộc Ngư Dân — clan riêng của ngư thủ", emoji="🏰")
    add_line(lines, "event", "Sự kiện theo mùa", emoji="🎆")
    add_section(lines, "[V6.0 🔥]")
    add_line(lines, "daily", "Điểm danh nhận thưởng streak", emoji="📅")
    add_line(lines, "stats", "Thống kê hồ sơ cần thủ", emoji="📊")
    add_line(lines, "chebian", "Chế biến cá bán giá cao", emoji="🍱")
    add_section(lines, "[Kinh Tế & Cân Bằng]")
    add_line(lines, "craft", "Chế tạo mồi từ cá thường", emoji="🛠️")
    add_line(lines, "blackmarket", "Chợ đen đổi cá lấy HT", emoji="🕶️", key="blackmarket")
    add_line(lines, "premium", "Shop vật phẩm cao cấp", emoji="💎", key="premium")
    add_line(lines, "nguthanh", "Đặc quyền & Autofill", emoji="🔱", key="nguthanh")
    add_section(lines, "[Hệ Thống Phụ]")
    add_line(lines, "tank", "Bể cá AFK kiếm FishCoin", emoji="🏠")
    add_line(lines, "dapcan", "Cường hóa cần câu xịn", emoji="🔨")
    add_line(lines, "vip", "Đăng ký thẻ VIP Tài Lộc (10 HT/tuần) — mở khóa Long Cung", emoji="💎")
    add_line(lines, "gacha / gacha quay", "Quay Rương Hải Tặc (1 lượt = 1 Hải Trân)", emoji="🎲")
    add_line(lines, "boss / attack", "Săn Boss Thủy Quái Thế Giới (chỉ ở Long Cung, không phải lúc nào cũng có)", emoji="🌊")
    add_section(lines, "[Cá Đại Chiến 🐠]")
    add_line(lines, "ca start <id/alias cá>", "Nhập ngũ cá từ túi câu thành cá chiến đấu", emoji="🎖️")
    add_line(lines, "ca info / inv / bag", "Xem thông tin / túi riêng cá / túi tổng", emoji="📋")
    add_line(lines, "ca shop / buy", "Cửa hàng đồ ăn cho cá", emoji="🍤")
    add_line(lines, "ca an <mã đồ ăn>", "Cho cá ăn (exp/hồi máu/đột biến)", emoji="🍽️")
    add_line(lines, "ca dotbien", "Sổ tay Đột Biến (thay cho Thí Nghiệm của Pet)", emoji="🧬")
    add_line(lines, "ca pk @người chơi", "PK cá với người chơi khác", emoji="⚔️")
    lines.append("")
    add_line(lines, "top", "BXH Đại Gia / Sát Ngư")
    add_line(lines, "login/dk/logout/pass", "Hộ Chiếu & Liên kết", emoji="🔐", key="login")
    lines.append(DIV)
    lines.append("💡 Mẹo: Pity System sẽ giúp bạn dính cá Hiếm trở lên chắc chắn sau 100 lần hụt!")
    lines.append("⚠️ Lưu ý: Cá Huyền Thoại rất mạnh — cần/thuyền yếu + kỹ năng Sức Mạnh thấp dễ bị đứt dây, hư thuyền và rơi mất 50% cá!")
    full_text = "\n".join(lines)
    _cc_reply_rich(self, data, userId, threadId, type, [(full_text, "f_12")])
_CC_REAL_COMMANDS = {
    "start": _cc_cmd_start, "stop": _cc_cmd_stop, "sell": _cc_cmd_sell, "ban": _cc_cmd_sell,
    "sua": _cc_cmd_sua, "repair": _cc_cmd_sua,
    "info": _cc_cmd_info, "bag": _cc_cmd_bag, "shop": _cc_cmd_shop, "buy": _cc_cmd_buy,
    "thienvan": _cc_cmd_thoitiet, "thoitiet": _cc_cmd_thoitiet, "daily": _cc_cmd_daily, "quest": _cc_cmd_quest,
    "market": _cc_cmd_market, "skill": _cc_cmd_skill, "ngu_pha": _cc_cmd_ngu_pha,
    "island": _cc_cmd_island, "haido": _cc_cmd_haido, "stats": _cc_cmd_stats,
    "chebian": _cc_cmd_chebian, "craft": _cc_cmd_craft, "tank": _cc_cmd_tank,
    "dapcan": _cc_cmd_dapcan, "top": _cc_cmd_top, "trophy": _cc_cmd_trophy,
    "event": _cc_cmd_event, "tournament": _cc_cmd_tournament, "clan": _cc_cmd_clan,
    "adventure": _cc_cmd_adventure,
    "use": _cc_cmd_use, "trangbi": _cc_cmd_use,
    "blackmarket": _cc_cmd_blackmarket, "premium": _cc_cmd_premium,
    "nguthanh": _cc_cmd_nguthanh, "autofill": _cc_cmd_autofill,
    "vip": _cc_cmd_vip, "boss": _cc_cmd_boss, "attack": _cc_cmd_attack,
    "gacha": _cc_cmd_gacha,
    "xem": _cc_cmd_peek, "nhandien": _cc_cmd_peek,
    "co": _cc_cmd_confirm_yes, "yes": _cc_cmd_confirm_yes, "y": _cc_cmd_confirm_yes,
    "khong": _cc_cmd_confirm_no, "no": _cc_cmd_confirm_no, "huy": _cc_cmd_confirm_no,
    "ca": _cc_cmd_ca,
}
def cmd_cc(self, data, userId, threadId, type, args):
    p = _cc_get_player(self, userId)
    sub = args[0].lower() if args else ""
    rest = args[1:] if args else []
    if not sub or sub in ("help", "menu", "huongdan"):
        _cc_cmd_help(self, data, userId, threadId, type, p, rest)
        return
    handler = _CC_REAL_COMMANDS.get(sub)
    if handler:
        handler(self, data, userId, threadId, type, p, rest)
        return
    if sub in COMING_SOON_FEATURES:
        _cc_cmd_coming_soon(self, data, userId, threadId, type, p, sub)
        return
    body = f"  Không tìm thấy lệnh '{sub}'!\n  👉 Gõ {_cc(self)} để xem toàn bộ hướng dẫn."
    self.replyMessageStyle(_cc_msg_box("❌", "CÂU CÁ", body), data, threadId, type, color="r", title="", userId=userId)
def caucaCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:] if len(parts) > 1 else []
    try:
        cmd_cc(self, data, userId, threadId, type, args)
    except Exception as e:
        try:
            self.sendError(f"Đã có lỗi xảy ra, thử lại sau: {e}", threadId, type, data)
        except Exception:
            pass
dependencies = {
    "name": "cauca",
    "permission": PermissionLevel.USER.value,
    "cooldown": 1,
    "description": "Game Câu Cá",
    "alias": ["cc"],
    "main": caucaCommand,
}