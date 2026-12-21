from app.core.index import *
import json
import os
import random
import time
des = {
    'version': "2.0.0",
    'credits': "taipham",
    'description': "PET ĐẠI CHIẾN",
    'category': "Game",
}
DATA_PATH = "modules/cache/pet.json"
HOIMAU_COST_XU = 150
AFK_RATE_PER_HOUR = (30, 60)
AFK_MAX_HOURS = 8
MAX_LEVEL = 150
WORK_COOLDOWN = 100
THAMHIEM_DURATION = 10 * 60
BOSS_ATK_COOLDOWN = 5
BOSS_RESPAWN_COOLDOWN_SEC = 1800
WORLD_BOSS_MAX_HP = 400_000
WORLD_BOSS_ATK_PCT = (0.06, 0.14)
REVIVE_COST_XU = 100_000
RD_EGG_TIERS = {
    "10k":  {"cost": 10_000,    "weights": [("epic", 70), ("mythic", 25),   ("legendary", 4.5), ("vip", 0.4), ("rainbow", 0.1)]},
    "100k": {"cost": 100_000,   "weights": [("epic", 50), ("mythic", 35),   ("legendary", 12),  ("vip", 2),   ("rainbow", 1)]},
    "200k": {"cost": 200_000,   "weights": [("epic", 35), ("mythic", 40),   ("legendary", 20),  ("vip", 3.5), ("rainbow", 1.5)]},
    "500k": {"cost": 500_000,   "weights": [("epic", 20), ("mythic", 35),   ("legendary", 30),  ("vip", 10),  ("rainbow", 5)]},
    "1m":   {"cost": 1_000_000, "weights": [("epic", 8),  ("mythic", 25),   ("legendary", 35),  ("vip", 22),  ("rainbow", 10)]},
}
RD_EGG_ORDER = ["10k", "100k", "200k", "500k", "1m"]
def weighted_choice(pairs):
    items = [p[0] for p in pairs]
    weights = [p[1] for p in pairs]
    return random.choices(items, weights=weights, k=1)[0]
ZONE_CREATURES = [
    ["Sói Hoang", "Nhện Độc", "Gấu Rừng"],
    ["Bọ Cạp Sa Mạc", "Rắn Hổ Mang", "Linh Cẩu"],
    ["Yêu Tinh Rừng Rậm", "Ma Cây", "Quỷ Lùn"],
    ["Golem Đá", "Ma Sói", "Cú Ma"],
    ["Rồng Nhỏ", "Ma Điểu", "Quái Vực Sâu"],
    ["Ác Quỷ Lửa", "Băng Ma", "Kỵ Sĩ Xương"],
    ["Hắc Ám Chiến Binh", "Ma Vương Nhỏ", "Rồng Bóng Tối"],
    ["Thần Hộ Vệ Sa Ngã", "Ác Long", "Tử Thần Sứ Giả"],
    ["Hư Vô Chiến Thần", "Diệt Thế Ma Vương", "Cổ Thần Say Ngủ"],
    ["Tận Thế Chi Long", "Đại Ma Vương Tối Cổ", "Chúa Tể Vực Thẳm"],
]
TIER_LEVELS = [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
SPECIES = {
    "meo": {
        "icon": "🐱", "label": "Mèo",
        "tiers": ["Mèo", "Mèo Rừng", "Báo Mèo", "Hổ", "Hổ Vằn", "Sư Tử", "Sư Tử Bờm Lửa",
                  "Sư Tử Chiến Binh", "Sư Tử Hoàng Kim", "Sư Tử Tối Thượng", "Sư Tử Vua"],
        "ascendName": "Thiên Miêu Đế",
        "noitai": "Linh hoạt - né tránh nhanh nhẹn trong chiến đấu.",
        "bonus": {"crit": 5},
    },
    "cho": {
        "icon": "🐶", "label": "Chó",
        "tiers": ["Chó", "Chó Sói", "Sói Con", "Sói Xám", "Sói Đầu Đàn", "Sói Bạch", "Sói Chiến",
                  "Sói Băng", "Sói Vương", "Sói Tối Thượng", "Sói Vương Tối Cổ"],
        "ascendName": "Thiên Lang Đế",
        "noitai": "Trung thành - tăng sát thương khi phe ta yếu thế.",
        "bonus": {"atk": 5},
    },
    "ga": {
        "icon": "🐔", "label": "Gà",
        "tiers": ["Gà", "Gà Lôi", "Gà Chọi", "Đại Bàng", "Đại Bàng Vàng", "Bạch Ưng", "Ưng Bão Tố",
                  "Ưng Sấm Sét", "Phượng Hoàng Con", "Phượng Hoàng Lửa", "Phượng Hoàng"],
        "ascendName": "Thiên Phượng Đế",
        "noitai": "Võ Cánh - 10% bay lên né đòn, 15% đáp trả 60% sát thương.",
        "bonus": {"spd": 5},
    },
    "vit": {
        "icon": "🦆", "label": "Vịt",
        "tiers": ["Vịt", "Vịt Trời", "Thiên Nga", "Thiên Nga Đen", "Hồng Hạc", "Hồng Hạc Lửa", "Hạc",
                  "Hạc Tiên", "Thanh Long Con", "Thanh Long", "Thanh Long Vương"],
        "ascendName": "Thiên Hạc Đế",
        "noitai": "Thanh Nhã - hồi máu nhẹ mỗi lượt.",
        "bonus": {"def": 5},
    },
    "ca": {
        "icon": "🐟", "label": "Cá",
        "tiers": ["Cá", "Cá Kiếm", "Cá Mập", "Cá Mập Trắng", "Cá Voi", "Cá Voi Xanh", "Thủy Quái",
                  "Thủy Quái Vương", "Hải Long", "Hải Long Vương", "Hải Long Đế"],
        "ascendName": "Thiên Long Hải Đế",
        "noitai": "Đại Dương - tăng phòng thủ khi HP thấp.",
        "bonus": {"def": 8},
    },
    "tho-phan-chieu": {
        "icon": "🐰", "label": "Thỏ Phản Chiếu",
        "tiers": ["Thỏ Ngọc", "Thỏ Bạc", "Thỏ Pha Lê", "Thỏ Phản Chiếu", "Thỏ Gương Vỡ", "Thỏ Ma Quang",
                  "Thỏ Huyễn Ảnh", "Thỏ Không Gian", "Thỏ Thiên Không", "Thỏ Vũ Trụ", "Thỏ Thiên Không Tối Thượng"],
        "ascendName": "Thiên Thố Đế",
        "noitai": "Phản Chiếu - có tỉ lệ phản lại 1 phần sát thương nhận vào.",
        "bonus": {"crit": 8},
    },
    "dinosharus": {
        "icon": "🦕", "label": "Dinosharus",
        "tiers": ["Dinosharus Con", "Dinosharus", "Dinosharus Nhỏ Nanh", "Dinosharus Cuồng Nộ",
                  "Dinosharus Thiết Giáp", "Dinosharus Bạo Chúa", "Dinosharus Diệt Thế",
                  "Dinosharus Hủy Diệt", "Dinosharus Cổ Đại", "Dinosharus Viễn Cổ", "Dinosharus Thái Cổ"],
        "ascendName": "Thiên Cổ Long Đế",
        "noitai": "Cuồng Nộ - càng đánh lâu càng mạnh.",
        "bonus": {"atk": 10},
    },
    "nai-ma-2-sung": {
        "icon": "🦌💀", "label": "Nai Ma 2 Sừng",
        "tiers": ["Nai Ma Con", "Nai Ma", "Nai Ma Sừng Gãy", "Nai Ma Bóng Đêm", "Nai Ma Vực Sâu",
                  "Nai Ma Vương", "Nai Ma Địa Ngục", "Nai Thần Bóng Tối", "Nai Thần Hư Vô",
                  "Nai Thần Diệt Vong", "Nai Thần Tận Thế"],
        "ascendName": "Thiên Ma Đế",
        "noitai": "Bóng Tối - có tỉ lệ gây sợ hãi khiến đối thủ mất lượt.",
        "bonus": {"spd": 8},
    },
    "lon": {
        "icon": "🐷", "label": "Lợn",
        "tiers": ["Lợn", "Lợn Rừng", "Heo Chiến", "Trư Yêu", "Trư Ma", "Trư Vương", "Trư Thần",
                  "Trư Bát Giới", "Kim Trư", "Kim Trư Vương", "Kim Trư Đế"],
        "ascendName": "Thiên Trư Đế",
        "noitai": "Bền Bỉ - hồi phục HP nhẹ khi trúng đòn, càng đánh càng trâu.",
        "bonus": {"def": 6, "crit": 3},
    },
}
STARTER_SPECIES = ["cho", "ga", "lon", "meo"]
SPECIAL_SPECIES = {
    "chuot-dien":    {"icon": "🐭⚡", "label": "Chuột Điện", "rarity": "epic",
                       "skill": "5% sát thương chuẩn khi bị cận chiến, 1% choáng, +5 dame điện."},
    "dai-bang-epic": {"icon": "🦅", "label": "Đại Bàng", "rarity": "epic",
                       "skill": "Tầm nhìn rộng, 10% né đòn, 15% chí mạng."},
    "luon-dien":     {"icon": "🐍⚡", "label": "Lươn Điện", "rarity": "epic",
                       "skill": "25% dòng điện dưới nước gây choáng."},
    "pikachu":       {"icon": "⚡🐭", "label": "Pikachu", "rarity": "mythic",
                       "skill": "15% né, 10% phản 50% sát thương."},
    "bach-long":      {"icon": "🐉❄️", "label": "Bạch Long", "rarity": "mythic",
                       "skill": "Phủ băng toàn thân, 15% giảm 30% sát thương."},
    "phuong-hoang-xanh": {"icon": "🦅💚", "label": "Phượng Hoàng Xanh", "rarity": "mythic",
                       "skill": "10% thiêu đốt 5% HP đối thủ."},
    "linh-mieu":      {"icon": "👻🐱", "label": "Linh Miêu", "rarity": "mythic",
                       "skill": "20% né, 5% hút 30% sát thương thành máu."},
    "cau-ma":         {"icon": "👻🐶", "label": "Cẩu Ma", "rarity": "mythic",
                       "skill": "10% truy đuổi gây thêm 30% sát thương."},
    "kim-long":       {"icon": "🐲👑", "label": "Kim Long", "rarity": "legendary",
                       "skill": "1 lần/trận: hồi sinh với 30% HP khi gục."},
    "hac-phuong":     {"icon": "🖤🔥", "label": "Hắc Phượng", "rarity": "legendary",
                       "skill": "20% bùng cháy gây sát thương theo thời gian cực mạnh."},
    "sieu-nhan-cut":  {"icon": "💩🦸", "label": "Siêu Nhân Cứt", "rarity": "vip",
                       "skill": "50% né đòn, 30% chí mạng, hồi 10% HP mỗi hiệp - VIP TaiPham độc quyền."},
    "nguoi-ngoai-hanh-tinh": {"icon": "👽", "label": "Người Ngoài Hành Tinh Xanh", "rarity": "mythic",
                              "skill": "10% chiếu tia dị năng gây thêm 20% sát thương."},
    "ufo-quai-vat":          {"icon": "🛸👾", "label": "UFO Quái Vật", "rarity": "legendary",
                              "skill": "15% hút năng lượng đối thủ, hồi 20% HP đã mất."},
    "pet-wibu":            {"icon": "🎌", "label": "Pet Wibu", "rarity": "epic",
                             "skill": "5% 'plot armor' - né chắc chắn 1 đòn chí mạng."},
    "ninja-ho-ly":         {"icon": "🦊🥷", "label": "Ninja Hồ Ly", "rarity": "mythic",
                             "skill": "12% phân thân né đòn, đòn tiếp theo +25% sát thương."},
    "kiem-si-chuyen-sinh": {"icon": "⚔️✨", "label": "Kiếm Sĩ Chuyển Sinh", "rarity": "legendary",
                             "skill": "1 lần/trận: 'thức tỉnh' hồi 40% HP + tăng 30% ATK 2 vòng."},
    "rong-cau-vong":       {"icon": "🌈🐉", "label": "Rồng Cầu Vồng", "rarity": "rainbow",
                             "skill": "Cộng nhẹ mọi hiệu ứng: 10% né, 10% hút máu, 10% phản sát thương."},
    "gau-bang":            {"icon": "🐻❄️", "label": "Gấu Băng", "rarity": "epic",
                             "skill": "10% đóng băng đối thủ, giảm 15% SPD địch trong 1 hiệp."},
    "cu-toi":              {"icon": "🦉🌙", "label": "Cú Đêm", "rarity": "epic",
                             "skill": "12% tấn công bất ngờ trong bóng tối, +10% chính xác."},
    "ho-vang":             {"icon": "🐯👑", "label": "Hổ Vàng Vương Giả", "rarity": "mythic",
                             "skill": "15% gầm vang gây sợ hãi, đối thủ giảm 20% ATK 1 hiệp."},
    "long-quy":            {"icon": "🐢🐉", "label": "Long Quy", "rarity": "legendary",
                             "skill": "Mai giáp cực dày: giảm cố định 25% sát thương phải nhận."},
}
EGG_TO_RARITY = {"trung-epic": "epic", "trung-than-thoai": "mythic", "trung-huyen-thoai": "legendary",
                  "trung-taipham": "vip",
                  "egg_silver": "epic", "egg_gold": "mythic", "egg_diamond": "legendary", "egg_rainbow": "rainbow"}
ZONE_NAMES = [
    "Cánh Đồng Cỏ Xanh", "Khu Rừng Thưa", "Bờ Suối Trong", "Đồi Hoa Dại", "Hang Đá Nhỏ",
    "Rừng Rậm Nhiệt Đới", "Đầm Lầy Tối", "Thác Nước Bạc", "Hẻm Núi Đá", "Sa Mạc Cát Vàng",
    "Rừng Trúc Xanh", "Hang Động Băng", "Núi Lửa Ngủ Yên", "Đảo Hoang Bí Ẩn", "Vực Sâu Không Đáy",
    "Rừng Sương Mù", "Thảo Nguyên Gió", "Hang Rồng Cổ", "Biển Đêm Tối", "Đỉnh Núi Tuyết",
    "Cổ Mộ Hoang Phế", "Vườn Hoa Ma Quái", "Suối Nguồn Ánh Sáng", "Vực Thẳm Địa Ngục", "Thiên Không Đảo",
    "Cấm Địa Cổ Xưa", "Đại Dương Sâu Thẳm", "Thánh Địa Rồng Thiêng", "Hư Không Giới", "Thiên Đình Cổng Trời",
]
def zone_info(idx):
    name = ZONE_NAMES[idx - 1]
    reco_level = max(1, idx * 3)
    coin = 80 + idx * 40
    exp = 30 + idx * 20
    epic_pct = min(35.0, 8 + idx * 0.8)
    mythic_pct = min(10.0, 1 + idx * 0.25)
    legend_pct = 0.0 if idx < 20 else min(3.0, (idx - 19) * 0.3)
    linhdan_pct = max(0.10, 0.0 if idx < 15 else min(8.0, (idx - 14) * 0.5))
    return {
        "idx": idx, "name": name, "recoLevel": reco_level,
        "coin": coin, "exp": exp,
        "epicPct": epic_pct, "mythicPct": mythic_pct, "legendPct": legend_pct, "linhdanPct": linhdan_pct,
    }
SHOP = {
    "thoc":            {"label": "🌾 Thóc",            "price": 10,   "type": "food", "hunger": 15},
    "thucan":          {"label": "🍖 Thức Ăn",          "price": 20,   "type": "food", "hunger": 30},
    "banh":            {"label": "🍰 Bánh",             "price": 50,   "type": "food", "hunger": 60, "exp": 10},
    "sua":             {"label": "🥛 Sữa",              "price": 30,   "type": "heal", "hp": 30},
    "vitamin":         {"label": "💊 Vitamin",          "price": 100,  "type": "expboost", "exp": 50},
    "giap-da":         {"label": "🛡️ Giáp Da",          "price": 200,  "type": "giap", "def": 10},
    "giap-sat":        {"label": "🛡️ Giáp Sắt",         "price": 500,  "type": "giap", "def": 25},
    "giap-vang":       {"label": "🛡️ Giáp Vàng",        "price": 1200, "type": "giap", "def": 50},
    "giap-rong":       {"label": "🛡️ Giáp Rồng",        "price": 3000, "type": "giap", "def": 100},
    "vuot-da":         {"label": "🗡️ Vuốt Đá",          "price": 200,  "type": "vuot", "atk": 10},
    "vuot-sat":        {"label": "🗡️ Vuốt Sắt",         "price": 500,  "type": "vuot", "atk": 25},
    "vuot-kim-cuong":  {"label": "🗡️ Vuốt Kim Cương",   "price": 1500, "type": "vuot", "atk": 55},
    "vuot-than":       {"label": "🗡️ Vuốt Thần",        "price": 4000, "type": "vuot", "atk": 120},
    "bua-mau":         {"label": "📿 Bùa Máu",          "price": 300,  "type": "bua", "hp": 80},
    "bua-suc-manh":    {"label": "📿 Bùa Sức Mạnh",     "price": 800,  "type": "bua", "hp": 200},
    "bua-truong-sinh": {"label": "📿 Bùa Trường Sinh",  "price": 2000, "type": "bua", "hp": 500},
    "linh-dan":        {"label": "💠 Linh Đan Thí Nghiệm", "price": 500000, "type": "special"},
    "tinh-thach-toi-thuong": {"label": "🔮 Tinh Thạch Tối Thượng", "price": 5_000_000, "type": "special"},
    "chao":            {"label": "🥣 Cháo",              "price": 5,    "type": "food", "hunger": 8},
    "thuc-an-thuong-hang": {"label": "🍗 Thức Ăn Thượng Hạng", "price": 80, "type": "food", "hunger": 45, "exp": 20},
    "giap-kim-cuong":  {"label": "🛡️ Giáp Kim Cương",     "price": 6000, "type": "giap", "def": 160},
    "vuot-huyen-thoai": {"label": "🗡️ Vuốt Huyền Thoại",  "price": 7000, "type": "vuot", "atk": 180},
    "bua-bat-tu":      {"label": "📿 Bùa Bất Tử",         "price": 4500, "type": "bua", "hp": 900},
    "trung-taipham":   {"label": "👑 Trứng VIP TaiPham",  "price": 999999, "type": "special"},
}
for _k, _v in SHOP.items():
    if _v["type"] != "food":
        _v["price"] = int(_v["price"] * 3)
SHOP.update({
    "thuoc-atk-nho":   {"label": "🧪 Thuốc ATK Nhỏ",     "price": 4500,  "type": "potion", "buffStat": "atk", "buffAmt": 15},
    "thuoc-atk-lon":   {"label": "🧪 Thuốc ATK Lớn",     "price": 18000, "type": "potion", "buffStat": "atk", "buffAmt": 50},
    "thuoc-def-nho":   {"label": "🧪 Thuốc DEF Nhỏ",     "price": 4500,  "type": "potion", "buffStat": "def", "buffAmt": 12},
    "thuoc-def-lon":   {"label": "🧪 Thuốc DEF Lớn",     "price": 18000, "type": "potion", "buffStat": "def", "buffAmt": 40},
    "thuoc-spd":       {"label": "🧪 Thuốc Tốc Độ",      "price": 12000, "type": "potion", "buffStat": "spd", "buffAmt": 8},
    "thuoc-crit":      {"label": "🧪 Thuốc Chí Mạng",    "price": 15000, "type": "potion", "buffStat": "crit", "buffAmt": 5},
    "thuoc-hp":        {"label": "🧪 Thuốc Sinh Lực",    "price": 9000,  "type": "potion", "buffStat": "hp", "buffAmt": 150},
})
SHOP_ORDER = list(SHOP.keys())
ITEM_ALIAS = {}
_ALIAS_PREFIX = {"vuot": "vuot", "giap": "giap", "bua": "bua", "potion": "thuoc"}
for _type, _apfx in _ALIAS_PREFIX.items():
    _keys = [k for k, v in SHOP.items() if v["type"] == _type]
    for _i, _k in enumerate(_keys, start=1):
        ITEM_ALIAS[f"{_apfx}_{_i}"] = _k
for _i, _k in enumerate(["trung-epic", "trung-than-thoai", "trung-huyen-thoai", "trung-taipham"], start=1):
    ITEM_ALIAS[f"egg_{_i}"] = _k
def resolve_item_key(raw_key):
    if not raw_key:
        return raw_key
    return ITEM_ALIAS.get(raw_key.lower(), raw_key.lower())
EQUIP_SLOTS = ("giap", "vuot", "bua")
LINHDAN_CAN_DUNG = 3
TILE_THANH_CONG_TN = 50
PENDING_START = {}
MAX_STORAGE = 5
SLOT_PRICE = 200_000
HATCH_WAIT_SECONDS = 300
def max_storage_of(pet):
    return MAX_STORAGE + (pet.get("extraSlots", 0) if pet else 0)
def gen_pet_id():
    return "".join(random.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(5))
def get_storage(store, uid):
    store.setdefault("storage", {})
    store["storage"].setdefault(uid, [])
    return store["storage"][uid]
def find_pet_by_id(store, uid, pet_id):
    active = store["users"].get(uid)
    if active and ensure_pet_fields(active)["id"] == pet_id:
        return active, "active", None
    storage = get_storage(store, uid)
    for i, p in enumerate(storage):
        if ensure_pet_fields(p)["id"] == pet_id:
            return p, "storage", i
    return None, None, None
def load_data():
    if not os.path.exists(DATA_PATH):
        return {"users": {}, "worldBoss": {}}
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            d = json.load(f)
            d.setdefault("users", {})
            d.setdefault("worldBoss", {})
            return d
    except Exception:
        return {"users": {}, "worldBoss": {}}
def save_data(data):
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
def now_ms():
    return int(time.time() * 1000)
def get_pet(data, userId):
    return data.get("users", {}).get(str(userId))
def ensure_pet_fields(pet):
    pet.setdefault("id", gen_pet_id())
    pet.setdefault("name", pet.get("species", "Pet"))
    pet.setdefault("level", 1)
    pet.setdefault("exp", 0)
    pet.setdefault("hp", 100)
    pet.setdefault("hunger", 100)
    pet.setdefault("coin", 0)
    pet.setdefault("wins", 0)
    pet.setdefault("losses", 0)
    pet.setdefault("inventory", {})
    pet.setdefault("equipped", {"giap": None, "vuot": None, "bua": None})
    pet.setdefault("lastWork", 0)
    pet.setdefault("special", None)
    pet.setdefault("ascended", False)
    pet.setdefault("daKhamPha", [])
    pet.setdefault("thamHiem", None)
    pet.setdefault("lastBossAtk", 0)
    pet.setdefault("hiddenBuff", {})
    pet.setdefault("afkSince", None)
    pet.setdefault("curse", None)
    pet.setdefault("extraSlots", 0)
    pet.setdefault("hatching", None)
    pet.setdefault("rollStats", {})
    pet.setdefault("pendingRoll", None)
    pet.setdefault("rollLock", [])
    return pet
BOSS_NAMES = [
    "Cự Viêm", "Băng Long Vương", "Hắc Ám Ma Vương", "Thiên Lôi Đế", "Huyết Nguyệt Ma Tôn",
    "Cửu U Long Vương", "Tru Tiên Ma Đế", "Vô Diện Hủy Diệt", "Thần Sấm Zeus Tối Cổ",
    "Địa Ngục Chi Chủ", "Bão Tố Long Thần", "Ám Dạ Tử Thần", "Cửu Thiên Huyền Nữ Sa Đọa",
]
def ensure_boss(store):
    boss = store.get("worldBoss") or {}
    if "hp" not in boss:
        boss = {"hp": WORLD_BOSS_MAX_HP, "maxHp": WORLD_BOSS_MAX_HP, "contributors": {}, "kills": 0,
                 "nextSpawnAt": 0, "name": random.choice(BOSS_NAMES)}
    boss.setdefault("maxHp", WORLD_BOSS_MAX_HP)
    boss.setdefault("contributors", {})
    boss.setdefault("kills", 0)
    boss.setdefault("nextSpawnAt", 0)
    boss.setdefault("name", random.choice(BOSS_NAMES))
    if boss["hp"] <= 0 and boss["nextSpawnAt"] and now_ms() >= boss["nextSpawnAt"]:
        boss["hp"] = boss["maxHp"]
        boss["contributors"] = {}
        boss["nextSpawnAt"] = 0
        boss["name"] = random.choice(BOSS_NAMES)
    store["worldBoss"] = boss
    return boss
EVENT_THEME_POOL = {
    "alien":   ["nguoi-ngoai-hanh-tinh", "ufo-quai-vat"],
    "anime":   ["pet-wibu", "ninja-ho-ly", "kiem-si-chuyen-sinh"],
    "gravity": ["chuot-dien", "luon-dien", "bach-long"],
    "lunar":   ["pikachu", "bach-long", "phuong-hoang-xanh"],
    "default": list(SPECIAL_SPECIES.keys()),
}
EVENT_EGG_KEY = {
    "alien": "egg_gold", "anime": "egg_gold", "gravity": "egg_silver",
    "lunar": "egg_diamond", "default": "egg_silver",
}
EVENT_HATCH_RATE = {
    "alien": {"nguoi-ngoai-hanh-tinh": 65, "ufo-quai-vat": 30},
    "anime": {"pet-wibu": 55, "ninja-ho-ly": 35, "kiem-si-chuyen-sinh": 8},
    "gravity": {"chuot-dien": 45, "luon-dien": 30, "bach-long": 20},
    "lunar": {"pikachu": 40, "bach-long": 30, "phuong-hoang-xanh": 25},
    "default": None,
}
EVENT_QUEST_TARGETS = {"feed": 3, "work": 1, "thamhiem": 1, "pk": 1, "boss": 1}
EVENT_ADMIN_LEVEL = PermissionLevel.BOT_ADMIN.value
def detect_event_theme(slug_or_name):
    ten = slug_or_name.lower()
    for theme in EVENT_THEME_POOL:
        if theme != "default" and theme in ten:
            return theme
    return "default"
def today_str():
    return time.strftime("%Y-%m-%d")
def get_active_event(store):
    ev = store.get("events", {}).get("active")
    if not ev:
        return None
    if now_ms() > ev.get("endTs", 0):
        return None
    return ev
def create_event(store, slug, display_name, so_ngay):
    theme = detect_event_theme(slug)
    ev = {
        "slug": slug,
        "name": display_name,
        "theme": theme,
        "startTs": now_ms(),
        "endTs": now_ms() + so_ngay * 24 * 3600 * 1000,
        "eggKey": EVENT_EGG_KEY.get(theme, "egg_silver"),
        "pool": EVENT_THEME_POOL.get(theme, EVENT_THEME_POOL["default"]),
    }
    store.setdefault("events", {})
    store["events"]["active"] = ev
    store["events"].setdefault("progress", {})
    return ev
def get_event_progress(store, uid):
    store.setdefault("events", {})
    prog_all = store["events"].setdefault("progress", {})
    p = prog_all.get(uid)
    if not p or p.get("date") != today_str():
        p = {"date": today_str(), "feed": 0, "work": 0, "thamhiem": 0, "pk": 0, "boss": 0, "claimed": False}
        prog_all[uid] = p
    return p
def bump_event_quest(store, uid, quest_key):
    if not get_active_event(store):
        return
    p = get_event_progress(store, uid)
    target = EVENT_QUEST_TARGETS.get(quest_key, 1)
    if p.get(quest_key, 0) < target:
        p[quest_key] = p.get(quest_key, 0) + 1
def event_all_done(p):
    return all(p.get(k, 0) >= t for k, t in EVENT_QUEST_TARGETS.items())
def build_event_bar(cur, target, length=8):
    cur = min(cur, target)
    filled = int(round(length * cur / target)) if target else length
    return "[" + "█" * filled + "░" * (length - filled) + "]"
def build_event_text(store, uid, prefix):
    ev = get_active_event(store)
    if not ev:
        return f"Hiện không có sự kiện nào đang diễn ra.\n(Admin dùng {prefix}pet <tên> event <số ngày> để mở)"
    p = get_event_progress(store, uid)
    remain_ms = ev["endTs"] - now_ms()
    remain_d = int(remain_ms // (24 * 3600 * 1000))
    remain_h = int((remain_ms % (24 * 3600 * 1000)) // 3600000)
    quest_labels = [
        ("feed", "🍽️ Cho ăn"), ("work", "💼 Làm việc"),
        ("thamhiem", "🌍 Thám hiểm"), ("pk", "⚔️ PK"), ("boss", "🎯 Boss"),
    ]
    lines = [f"🌙 {ev['name'].upper()} 🌙", "━━━━━━━━━━━━━━", f"📋 NHIỆM VỤ NGÀY ({time.strftime('%d/%m/%Y')}):", ""]
    for key, label in quest_labels:
        target = EVENT_QUEST_TARGETS[key]
        cur = p.get(key, 0)
        tick = " ✅ ĐÃ NHẬN" if cur >= target else ""
        lines.append(f"{label}: {build_event_bar(cur, target)} {min(cur, target)}/{target}{tick}")
    lines.append("━━━━━━━━━━━━━━")
    egg_key = ev["eggKey"]
    lines.append(f"🏆 Phần thưởng: 1 🥚 {egg_key} / nhiệm vụ hoàn thành đủ trong ngày")
    pool_names = [SPECIAL_SPECIES[k]["label"] for k in ev["pool"] if k in SPECIAL_SPECIES]
    rate_map = EVENT_HATCH_RATE.get(ev["theme"])
    if rate_map:
        pct_txt = " | ".join(f"{SPECIAL_SPECIES[k]['label']} {v}%" for k, v in rate_map.items())
        lines.append(f"🐣 Tỉ lệ nở: {pct_txt}")
    else:
        lines.append(f"🐣 Có thể nở ra: {', '.join(pool_names)}")
    lines.append(f"⏳ Sự kiện còn: {remain_d} ngày {remain_h} giờ")
    lines.append("━━━━━━━━━━━━━━")
    if event_all_done(p) and not p.get("claimed"):
        lines.append(f"📌 {prefix}pet {ev['slug']} claim - Nhận thưởng!")
    elif p.get("claimed"):
        lines.append("✅ Đã nhận thưởng hôm nay, quay lại vào ngày mai!")
    else:
        lines.append(f"📌 Hoàn thành hết nhiệm vụ trên rồi gõ {prefix}pet {ev['slug']} claim!")
    return "\n".join(lines)
def hatch_from_event_pool(ev):
    rate_map = EVENT_HATCH_RATE.get(ev["theme"])
    pool = [k for k in ev["pool"] if k in SPECIAL_SPECIES]
    if not pool:
        pool = list(SPECIAL_SPECIES.keys())
    if rate_map:
        keys = [k for k in rate_map if k in pool]
        weights = [rate_map[k] for k in keys]
        remain = max(0.0, 100 - sum(weights))
        others = [k for k in pool if k not in keys]
        if remain > 0 and others:
            keys += others
            weights += [remain / len(others)] * len(others)
        return random.choices(keys, weights=weights, k=1)[0]
    return random.choice(pool)
def get_tier(level):
    idx = 0
    for i, lv in enumerate(TIER_LEVELS):
        if level >= lv:
            idx = i
    return idx
RARITY_LABEL_VN = {
    "epic": "Epic", "mythic": "Thần Thoại", "legendary": "Huyền Thoại",
    "rainbow": "Cầu Vồng", "vip": "VIP",
}
def rarity_label(pet):
    if pet.get("special") and pet["special"] in SPECIAL_SPECIES:
        r = SPECIAL_SPECIES[pet["special"]]["rarity"]
        return RARITY_LABEL_VN.get(r, r.capitalize())
    return "Thường"
def get_display_name(pet):
    if pet.get("special") and pet["special"] in SPECIAL_SPECIES:
        sp = SPECIAL_SPECIES[pet["special"]]
        base_name = f"{sp['icon']} {sp['label']}"
    else:
        sp = SPECIES[pet["species"]]
        tier_idx = get_tier(pet["level"])
        base_name = f"{sp['icon']} {sp['tiers'][tier_idx]}"
    rarity_txt = rarity_label(pet)
    if pet.get("ascended"):
        sp_common = SPECIES[pet["species"]]
        ascend_name = sp_common["ascendName"]
        return f"{sp_common['icon']}👑 {ascend_name} ({rarity_txt})"
    return f"{base_name} ({rarity_txt})"
def base_stats(level):
    buff = 200 + int((level - 1) / max(1, MAX_LEVEL - 1) * 400)
    hp_max = 100 + (level - 1) * 20 + buff
    atk = 10 + (level - 1) * 2 + int(buff * 0.35)
    defense = 5 + (level - 1) * 1 + int(buff * 0.2)
    spd = 5 + (level - 1) * 0.5
    crit = min(60.0, 5 + (level - 1) * 0.2)
    acc = min(98.0, 85 + (level - 1) * 0.15)
    eva = min(40.0, (level - 1) * 0.12)
    critres = min(50.0, (level - 1) * 0.1)
    pen = min(35.0, (level - 1) * 0.08)
    return hp_max, atk, defense, spd, crit, acc, eva, critres, pen
def equip_bonus(pet):
    bonus = {"atk": 0, "def": 0, "hp": 0}
    for slot, item_key in pet["equipped"].items():
        if not item_key:
            continue
        item = SHOP.get(item_key)
        if not item:
            continue
        bonus["atk"] += item.get("atk", 0)
        bonus["def"] += item.get("def", 0)
        bonus["hp"] += item.get("hp", 0)
    return bonus
def species_bonus(pet):
    if pet.get("special"):
        return {}
    return SPECIES.get(pet["species"], {}).get("bonus", {})
def exp_needed(level):
    return level * 100
RARITY_MULT = {"epic": 1.3, "mythic": 1.6, "legendary": 2.0, "rainbow": 2.4, "vip": 2.8}
RARITY_ORDER = ["epic", "mythic", "legendary", "rainbow", "vip"]
UPD_MATERIAL_COST = 5
ROLL_ALL_COST = 500_000
ROLL_SINGLE_COST = {"atk": 350_000, "def": 350_000, "spd": 320_000, "crit": 300_000, "hp": 400_000}
def rarity_mult(pet):
    if pet.get("special") and pet["special"] in SPECIAL_SPECIES:
        return RARITY_MULT.get(SPECIAL_SPECIES[pet["special"]]["rarity"], 1.0)
    return 1.0
STAT_HARD_CAP = {
    "hpMax": 9_999_999_999, "atk": 9_999_999_999, "def": 9_999_999_999,
    "spd": 100_000.0, "crit": 95.0, "acc": 99.0, "eva": 80.0, "critres": 80.0, "pen": 80.0,
}
HIDDEN_BUFF_CAP = 50_000_000_000
GLOBAL_STAT_MULT = 1.0
def full_stats(pet):
    hp_max, atk, defense, spd, crit, acc, eva, critres, pen = base_stats(pet["level"])
    bonus = equip_bonus(pet)
    sb = species_bonus(pet)
    hb = {k: max(-HIDDEN_BUFF_CAP, min(HIDDEN_BUFF_CAP, v)) for k, v in (pet.get("hiddenBuff") or {}).items()}
    curse = pet.get("curse") or {}
    cs, camt = curse.get("stat"), curse.get("amount", 0)
    ascend_mult = 1.5 if pet.get("ascended") else 1.0
    rmult = rarity_mult(pet)
    result = {
        "hpMax": int((hp_max + bonus["hp"] + hb.get("hp", 0)) * ascend_mult * rmult * GLOBAL_STAT_MULT),
        "atk": int((atk + bonus["atk"] + sb.get("atk", 0) + hb.get("atk", 0)) * ascend_mult * rmult * GLOBAL_STAT_MULT),
        "def": int((defense + bonus["def"] + sb.get("def", 0) + hb.get("def", 0)) * ascend_mult * rmult * GLOBAL_STAT_MULT),
        "spd": round((spd + sb.get("spd", 0) + hb.get("spd", 0)) * (1 + (rmult - 1) * 0.4), 1),
        "crit": round(min(80.0, crit + sb.get("crit", 0) + hb.get("crit", 0) + (rmult - 1) * 12), 1),
        "acc": round(acc, 1),
        "eva": round(min(60.0, eva + sb.get("eva", 0)), 1),
        "critres": round(critres, 1),
        "pen": round(pen, 1),
    }
    if cs and cs in result:
        result[cs] = max(0, result[cs] - camt) if not isinstance(result[cs], float) else round(max(0.0, result[cs] - camt), 1)
    rs = pet.get("rollStats") or {}
    if rs.get("hp"):
        result["hpMax"] = max(1, result["hpMax"] + rs["hp"])
    if rs.get("atk"):
        result["atk"] = max(1, result["atk"] + rs["atk"])
    if rs.get("def"):
        result["def"] = max(0, result["def"] + rs["def"])
    if rs.get("spd"):
        result["spd"] = round(max(0.1, result["spd"] + rs["spd"]), 1)
    if rs.get("crit"):
        result["crit"] = round(max(0.0, min(80.0, result["crit"] + rs["crit"])), 1)
    for k, cap in STAT_HARD_CAP.items():
        if result[k] > cap:
            result[k] = cap
        if result[k] < 0:
            result[k] = 0
    return result
def add_exp(pet, amount):
    if pet["level"] >= MAX_LEVEL:
        return 0
    pet["exp"] += amount
    ups = 0
    while pet["level"] < MAX_LEVEL and pet["exp"] >= exp_needed(pet["level"]):
        pet["exp"] -= exp_needed(pet["level"])
        pet["level"] += 1
        ups += 1
    if pet["level"] >= MAX_LEVEL:
        pet["level"] = MAX_LEVEL
        pet["exp"] = 0
    stt = full_stats(pet)
    pet["hp"] = min(pet["hp"], stt["hpMax"]) if ups == 0 else stt["hpMax"]
    return ups
def format_money(amount):
    try:
        return f"{int(amount):,} VNĐ".replace(",", ".")
    except Exception:
        return f"{amount} VNĐ"
def hp_bar(hp, hp_max, length=10):
    ratio = 0 if hp_max <= 0 else max(0, min(1, hp / hp_max))
    filled = int(round(ratio * length))
    return "[" + "▓" * filled + "░" * (length - filled) + "]"
def fmt_num(n):
    return f"{n:,}".replace(",", ".")
def dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def build_shop_text():
    lines = ["🏪 CỬA HÀNG PET", "━━━━━━━━━━━━━━"]
    for i, key in enumerate(SHOP_ORDER, start=1):
        it = SHOP[key]
        if it["type"] == "special":
            note = "Nguyên liệu Thí Nghiệm lên Thiên Thần" if key == "linh-dan" else "Nở ra 👑 Siêu Nhân Cứt (VIP độc quyền)"
            lines.append(f"{i}. {it['label']} - {fmt_num(it['price'])} xu")
            lines.append(f"   ✦ {note}")
            lines.append(f"   📌 .pet buy {key}")
            continue
        effs = []
        if "hunger" in it:
            effs.append(f"Giảm đói +{it['hunger']}")
        if it.get("exp"):
            effs.append(f"+{it['exp']} exp")
        if it.get("hp"):
            effs.append(f"HP +{it['hp']}" if it["type"] in ("bua",) else f"Hồi {it['hp']} HP")
        if it.get("def"):
            effs.append(f"DEF +{it['def']}")
        if it.get("atk"):
            effs.append(f"ATK +{it['atk']}")
        lines.append(f"{i}. {it['label']} - {fmt_num(it['price'])} xu")
        lines.append(f"   ✦ {', '.join(effs)}")
        lines.append(f"   📌 .pet buy {key}")
    lines.append("━━━━━━━━━━━━━━")
    lines.append("🥚 Trứng không bán — tìm thấy khi .pet work / .pet thamhiem")
    lines.append("🐣 .pet hatch <mã trứng> để nở!")
    return "\n".join(lines)
def build_help_text(prefix):
    return (
        "🐾 PET ĐẠI CHIẾN 🐾\n"
        "━━━━━━━━━━━━━━\n"
        "📌 Lệnh:\n"
        f"• {prefix}pet start - Roll 5 con thú ngẫu nhiên để chọn (có pet rồi thì roll thêm vào kho)\n"
        f"• {prefix}pet list - Xem pet của bạn (đang dùng + trong kho)\n"
        f"• {prefix}pet eq <id/tên> - Đổi pet đang dùng\n"
        f"• {prefix}pet loai - DS loài có thể nuôi\n"
        f"• {prefix}pet info - Xem thông tin\n"
        f"• {prefix}pet feed [mã] [sl] - Cho ăn\n"
        f"• {prefix}pet work - Làm việc (5% epic, 0.5% thần thoại)\n"
        f"• {prefix}pet thamhiem [số/ve] - Menu Thám Hiểm (xem/đi/gọi về)\n"
        f"• {prefix}pet hatch <mã trứng> - Nở trứng ra thú đặc biệt\n"
        f"• {prefix}pet rd egg <{'/'.join(RD_EGG_ORDER)}> - Quay trứng ngẫu nhiên, giá càng cao tỉ lệ pet xịn càng cao\n"
        f"• {prefix}pet tnghiem / thinghiem [id] - Menu Thí Nghiệm lên Thiên Thần (cần Lv.{MAX_LEVEL} + {LINHDAN_CAN_DUNG} Linh Đan)\n"
        f"• {prefix}pet atk boss - Đánh Boss Thế Giới\n"
        f"• {prefix}pet pk @tag - Đấu PK với người chơi khác\n"
        f"• {prefix}pet pay <số xu> (kèm @tag hoặc trả lời tin nhắn) - Chuyển xu cho người khác\n"
        f"• {prefix}pet give <id> @tag - Tặng 1 pet cụ thể của bạn cho người khác\n"
        f"• {prefix}pet name <tên mới> - Đặt tên mới cho pet, giữ vĩnh viễn ({RENAME_COST} xu)\n"
        f"• {prefix}pet hoimau - Hồi đầy máu (tốn {HOIMAU_COST_XU} xu nội bộ)\n"
        f"• {prefix}pet upd - Roll lại toàn bộ chỉ số ({fmt_num(ROLL_ALL_COST)} xu, giữ/bỏ bằng upd keep/bo)\n"
        f"• {prefix}pet roll <atk/def/spd/crit/hp> - Roll riêng 1 chỉ số (300k-400k xu)\n"
        f"• {prefix}pet rarityup <id> - Nâng phẩm chất pet đặc biệt (tốn Tinh Thạch Tối Thượng)\n"
        f"• {prefix}pet shop / buy <mã> [sl] [mã2] [sl2]... - Cửa hàng / mua nhiều đồ cùng lúc\n"
        f"• {prefix}pet inv / use <mã> [sl] - Túi đồ / dùng đồ\n"
        f"• {prefix}pet <tên sự kiện> - Xem/nhận thưởng sự kiện đang mở (nếu có)\n"
        f"• {prefix}pet macdo <id> / tho <slot> - Mặc / tháo trang bị\n"
        "━━━━━━━━━━━━━━\n"
        "🌟 THÚ THƯỜNG (100 cấp, 11 bậc tiến hóa):\n"
        + "\n".join(
            f"• {sp['icon']} {key}: " + " → ".join(
                f"{sp['tiers'][i]}(Lv{TIER_LEVELS[i]})" for i in (0, 3, 5, 8, 10)
            ) + f" → 👼 {sp['ascendName']} (Thí Nghiệm)"
            for key, sp in SPECIES.items()
        )
    )
def build_special_list_text():
    lines = ["✨ THÚ ĐẶC BIỆT (nở từ trứng)", "━━━━━━━━━━━━━━"]
    for rarity, title in (("epic", "💎 EPIC"), ("mythic", "🌌 THẦN THOẠI"), ("legendary", "🏆 HUYỀN THOẠI")):
        lines.append(title)
        for key, sp in SPECIAL_SPECIES.items():
            if sp["rarity"] != rarity:
                continue
            lines.append(f"  {sp['icon']} {sp['label']}: {sp['skill']}")
    lines.append("━━━━━━━━━━━━━━")
    lines.append("⚠️ Kỹ năng trên là mô tả - hệ PK thật để mô phỏng số học sẽ làm ở bản sau.")
    return "\n".join(lines)
COLOR_RED    = "c_db342e"
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_ORANGE = "c_f27806"
CURSE_COLOR = COLOR_RED
STAT_COLORS = {
    "atk": COLOR_RED, "def": COLOR_GREEN, "spd": COLOR_YELLOW, "crit": COLOR_ORANGE,
    "acc": COLOR_GREEN, "eva": COLOR_YELLOW, "critres": COLOR_ORANGE, "pen": COLOR_RED,
}
def build_info_message(pet):
    sp = SPECIES.get(pet["species"]) or SPECIAL_SPECIES.get(pet["species"], {"noitai": pet.get("skill", ""), "label": pet["species"]})
    stt = full_stats(pet)
    is_dead = pet["hp"] <= 0
    curse = pet.get("curse") or {}
    cursed_stat = curse.get("stat")
    hb = pet.get("hiddenBuff") or {}
    hb = {k: max(0, min(HIDDEN_BUFF_CAP, v)) for k, v in hb.items()}
    header = (
        f"📋 THÔNG TIN PET | {get_display_name(pet)}\n"
        "━━━━━━━━━━━━━━\n"
        f"{pet['name']} ({get_display_name(pet)})\n"
        f"⚡ Nội tại: {pet.get('skill') or sp.get('noitai', '')}\n"
        "━━━━━━━━━━━━━━\n"
        f"📊 Cấp: {pet['level']}/{MAX_LEVEL}" + (" 🏆 TỐI THƯỢNG" if pet.get("ascended") else "") + "\n"
        f"❤️ HP: {pet['hp']}/{stt['hpMax']} {hp_bar(pet['hp'], stt['hpMax'])}" + ("  💀 ĐÃ CHẾT" if is_dead else "") + "\n"
    )
    stat_rows = [
        ("atk", f"⚔️ ATK: {stt['atk']}"),
        ("def", f"🛡️ DEF: {stt['def']}"),
        ("spd", f"💨 SPD: {stt['spd']}"),
        ("crit", f"🎯 CRIT: {stt['crit']}%"),
        ("acc", f"🔍 Chính Xác: {stt['acc']}%"),
        ("eva", f"🌀 Né Tránh: {stt['eva']}%"),
        ("critres", f"🧿 Kháng Chí Mạng: {stt['critres']}%"),
        ("pen", f"🗡️ Xuyên Giáp: {stt['pen']}%"),
    ]
    footer = (
        f"🍖 Đói: {pet['hunger']}/100\n"
        f"✨ EXP: {pet['exp']}/{exp_needed(pet['level']) if pet['level'] < MAX_LEVEL else 'MAX'}\n"
        f"💰 Xu: {fmt_num(pet['coin'])}\n"
        f"🏆 Thắng: {pet['wins']} | Thua: {pet['losses']}\n"
        f"🗺️ Đã khám phá: {len(pet.get('daKhamPha', []))}/30 vùng\n"
        "━━━━━━━━━━━━━━\n"
        f"📌 .pet feed | .pet work | .pet thamhiem | .pet shop"
    )
    if cursed_stat:
        footer = f"👻 Đang dính lời nguyền ({cursed_stat.upper()}, dùng .pet giaicurse để gỡ)\n" + footer
    rs = pet.get("rollStats") or {}
    if any(rs.values()):
        roll_note = ", ".join(f"{k.upper()} {'+' if v >= 0 else ''}{v}" for k, v in rs.items() if v)
        footer = f"🎲 Đã roll: {roll_note}\n" + footer
    if pet.get("pendingRoll"):
        footer = "⏳ Có 1 lượt roll chưa xác nhận! Dùng .pet upd keep / .pet upd bo\n" + footer
    cursor = dem_utf16(header)
    styles = []
    body_lines = []
    for key, label in stat_rows:
        base_color = CURSE_COLOR if key == cursed_stat else STAT_COLORS.get(key, COLOR_GREEN)
        buff_amt = hb.get(key, 0)
        buff_suffix = f"  (buff +{fmt_num(buff_amt)})" if buff_amt else ""
        line = label + buff_suffix + "\n"
        styles.append({"start": cursor, "len": dem_utf16(label), "st": f"{base_color},f_12"})
        body_lines.append(line)
        cursor += dem_utf16(line)
    text = header + "".join(body_lines) + footer
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    return text, style_json
def build_zone_list_message(pet):
    header = "🗺️ 30 VÙNG ĐẤT THÁM HIỂM\n━━━━━━━━━━━━━━\n"
    lines_text = []
    styles = []
    cursor = dem_utf16(header)
    da_kham_pha = set(pet.get("daKhamPha", [])) if pet else set()
    for idx in range(1, 31):
        z = zone_info(idx)
        explored = idx in da_kham_pha
        if explored:
            bracket = f"[{idx}. {z['name']}]"
            rest = f" (Gợi ý Lv.{z['recoLevel']}+)\n   💰{fmt_num(z['coin'])} ✨{z['exp']} 💎{z['epicPct']:.1f}% 🌌{z['mythicPct']:.1f}%\n"
            color = COLOR_GREEN
        else:
            bracket = f"[{idx}. ???]"
            rest = f" Chưa khám phá (Gợi ý Lv.{z['recoLevel']}+)\n"
            color = COLOR_RED
        styles.append({"start": cursor, "len": dem_utf16(bracket), "st": f"{color},f_12"})
        line = bracket + rest
        lines_text.append(line)
        cursor += dem_utf16(line)
    footer = "━━━━━━━━━━━━━━\n👉 .pet thamhiem <số> để đi | .pet thamhiem ve để gọi về"
    full_text = header + "".join(lines_text) + footer
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    return full_text, style_json
SPECIES_FLAVOR = {
    "meo": {
        "normal": ["{a} lướt nhẹ như bóng rồi cào một vệt sắc lẹm vào {d}!"],
        "overwhelm": ["{a} nhe nanh gầm gừ, {d} chỉ biết co rúm né vuốt {a}!"],
    },
    "cho": {
        "normal": ["{a} gầm gừ lao thẳng, cắn thẳng vào {d}!"],
        "overwhelm": ["{a} tru một tiếng vang trời, {d} run rẩy trước khí thế đó!"],
    },
    "ga": {
        "normal": ["{a} vỗ cánh bay lên rồi mổ thẳng vào {d}!"],
        "overwhelm": ["Gà... {d} tức giận địch vô mặt gà, {a} lấn át hoàn toàn!"],
    },
    "lon": {
        "normal": ["{a} húc thẳng cả thân hình đồ sộ vào {d}!"],
        "overwhelm": ["{a} lì đòn tông thẳng, {d} bật ngửa không đỡ nổi sức nặng!"],
    },
    "pikachu": {
        "normal": ["{a} phóng điện xẹt qua người {d}!"],
        "crit": ["SẤM SÉT! {a} giáng 1 tia chớp trúng ngay tim {d}!"],
        "overwhelm": ["{a} phóng cả cơn bão điện, {d} tê liệt hoàn toàn không phản kháng nổi!"],
    },
    "kim-long": {
        "normal": ["{a} phun luồng hào quang vàng rực vào {d}!"],
        "overwhelm": ["{a} hóa rồng vàng thật thụ, {d} chỉ còn biết quỳ rạp trước uy lực đó!"],
    },
    "sieu-nhan-cut": {
        "normal": ["{a} tung cú đấm huyền thoại thối kinh hoàng vào {d}!"],
        "crit": ["{a} triệu hồi mùi thần thánh, {d} ngất xỉu tại chỗ vì choáng!"],
        "overwhelm": ["{a} bung hết uy lực VIP, {d} bó tay chịu trận không dám lại gần!"],
    },
}
def get_flavor_line(atk_name, def_name, power_ratio, is_crit, killed, atk_species=None):
    pool = SPECIES_FLAVOR.get(atk_species, {})
    def _pick(cat, fallback):
        opts = pool.get(cat)
        if opts:
            return random.choice(opts).format(a=atk_name, d=def_name)
        return random.choice(fallback)
    lines_normal = [
        f"{atk_name} lao vào tung một đòn chí mạng!",
        f"{atk_name} vờn quanh {def_name} rồi ra đòn bất ngờ!",
        f"{atk_name} gầm lên một tiếng rồi xông tới!",
    ]
    lines_crit = [
        f"CHÍ MẠNG! {atk_name} tung cú đánh xé gió vào {def_name}!",
        f"{atk_name} tìm ra điểm yếu, một đòn chí mạng chuẩn xác!",
    ]
    lines_overwhelm = [
        f"Gà... {def_name} tức giận địch vô mặt gà, {atk_name} lấn át hoàn toàn!",
        f"{atk_name} mạnh áp đảo, {def_name} chỉ biết gồng mình chịu trận!",
        f"Một chiều sức mạnh! {atk_name} nghiền nát mọi sự kháng cự của {def_name}!",
        f"{def_name} còn chưa kịp phản ứng thì đã lãnh trọn đòn từ {atk_name}!",
    ]
    lines_underdog = [
        f"{atk_name} liều mình lao vào dù yếu thế hơn hẳn!",
        f"Bất chấp chênh lệch sức mạnh, {atk_name} vẫn gắng gượng phản kháng!",
    ]
    lines_kill = [
        f"💀 {def_name} gục ngã, không thể tiếp tục chiến đấu!",
        f"⚰️ Một đòn kết liễu! {def_name} đã bị hạ gục hoàn toàn!",
    ]
    if killed:
        return random.choice(lines_kill)
    if power_ratio >= 1.8:
        return _pick("overwhelm", lines_overwhelm)
    if power_ratio <= 0.55:
        return random.choice(lines_underdog)
    if is_crit:
        return _pick("crit", lines_crit)
    return _pick("normal", lines_normal)
def simulate_pk(pet_a, pet_b, name_a, name_b, max_rounds=25):
    stt_a, stt_b = full_stats(pet_a), full_stats(pet_b)
    hp_a, hp_b = stt_a["hpMax"], stt_b["hpMax"]
    power_a = stt_a["atk"] + stt_a["def"] * 0.5 + stt_a["spd"]
    power_b = stt_b["atk"] + stt_b["def"] * 0.5 + stt_b["spd"]
    order = [("a", stt_a, stt_b), ("b", stt_b, stt_a)]
    order.sort(key=lambda x: x[1]["spd"], reverse=True)
    log = []
    for rnd in range(1, max_rounds + 1):
        for side, atk_stt, def_stt in order:
            if hp_a <= 0 or hp_b <= 0:
                break
            atk_name_now = pet_a["name"] if side == "a" else pet_b["name"]
            def_name_now = pet_b["name"] if side == "a" else pet_a["name"]
            hit_chance = max(5.0, min(99.0, atk_stt["acc"] - def_stt["eva"]))
            if random.random() * 100 > hit_chance:
                log.append(f"Hiệp {rnd}: {def_name_now} né được đòn tấn công của {atk_name_now}!")
                continue
            is_crit = random.random() * 100 < max(0.0, atk_stt["crit"] - def_stt["critres"])
            eff_def = def_stt["def"] * (1 - min(90, atk_stt["pen"]) / 100)
            raw = atk_stt["atk"] * random.uniform(0.85, 1.2) * (1.7 if is_crit else 1.0)
            dmg = max(1, int(raw - eff_def * 0.4))
            if side == "a":
                hp_b = max(0, hp_b - dmg)
                ratio = power_a / max(1, power_b)
                killed = hp_b <= 0
                sp_key = pet_a.get("special") or pet_a.get("species")
                tag = "[Mở màn] " if rnd == 1 else ("[Cao trào] " if rnd >= 5 else "")
                log.append(f"Hiệp {rnd}: {tag}{get_flavor_line(name_a, name_b, ratio, is_crit, killed, sp_key)} (-{dmg} HP)")
            else:
                hp_a = max(0, hp_a - dmg)
                ratio = power_b / max(1, power_a)
                killed = hp_a <= 0
                sp_key = pet_b.get("special") or pet_b.get("species")
                tag = "[Mở màn] " if rnd == 1 else ("[Cao trào] " if rnd >= 5 else "")
                log.append(f"Hiệp {rnd}: {tag}{get_flavor_line(name_b, name_a, ratio, is_crit, killed, sp_key)} (-{dmg} HP)")
        if hp_a <= 0 or hp_b <= 0:
            break
    if hp_a <= 0 and hp_b <= 0:
        winner = "draw"
    elif hp_b <= 0:
        winner = "a"
    elif hp_a <= 0:
        winner = "b"
    else:
        winner = "a" if hp_a >= hp_b else "b"
    return log, winner
RENAME_COST = 1000
def petCommand(self, message, data, userId, threadId, type):
    prefix = getattr(self, "prefix", ".")
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:]
    sub = args[0].lower() if args else ""
    store = load_data()
    store.setdefault("users", {})
    uid = str(userId)
    pet = store["users"].get(uid)
    if sub == "list":
        storage = get_storage(store, uid)
        if not pet and not storage:
            self.sendError(f"Bạn chưa có pet nào! Dùng {prefix}pet start để bắt đầu.", threadId, type, data)
            return
        lines = ["🐾 PET CỦA BẠN:", "━━━━━━━━━━━━━━"]
        if pet:
            p = ensure_pet_fields(pet)
            lines.append(f"⭐ [ĐANG DÙNG] (id: {p['id']}) {get_display_name(p)} - Lv.{p['level']} - \"{p['name']}\"")
        if storage:
            lines.append("── Trong kho ──")
            for sp_pet in storage:
                sp_pet = ensure_pet_fields(sp_pet)
                lines.append(f"📦 (id: {sp_pet['id']}) {get_display_name(sp_pet)} - Lv.{sp_pet['level']} - \"{sp_pet['name']}\"")
        else:
            lines.append("── Kho trống ──")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 {prefix}pet eq <id> để đổi pet đang dùng")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "eq":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}pet eq <id hoặc tên pet>. Dùng {prefix}pet list để xem id.", threadId, type, data)
            return
        key = " ".join(args[1:]).lower()
        storage = get_storage(store, uid)
        target_idx = None
        for i, sp_pet in enumerate(storage):
            sp_pet = ensure_pet_fields(sp_pet)
            if sp_pet["id"].lower() == key or sp_pet["name"].lower() == key:
                target_idx = i
                break
        if target_idx is None:
            self.sendError(f"Không tìm thấy pet '{key}' trong kho. Dùng {prefix}pet list để xem.", threadId, type, data)
            return
        new_active = ensure_pet_fields(storage.pop(target_idx))
        if pet:
            storage.append(ensure_pet_fields(pet))
        store["storage"][uid] = storage
        store["users"][uid] = new_active
        save_data(store)
        self.sendSuccess(
            f"🔄 Đã đổi sang dùng {get_display_name(new_active)} (\"{new_active['name']}\")!"
            + (f"\n📦 {get_display_name(pet)} (\"{pet['name']}\") đã được cất vào kho." if pet else ""),
            threadId, type, data
        )
        return
    if sub == "loai":
        lines = ["🐾 DANH SÁCH LOÀI CÓ THỂ NUÔI:", "━━━━━━━━━━━━━━"]
        for key, sp in SPECIES.items():
            lines.append(f"• {sp['icon']} {key} → {sp['label']}")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 {prefix}pet start để roll ngẫu nhiên 5 loài")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "special":
        self.replyMessage(Message(text=build_special_list_text()), data, threadId, type)
        return
    if sub == "start":
        storage = get_storage(store, uid)
        if pet and len(storage) >= max_storage_of(pet):
            self.sendWarning(
                f"Kho pet của bạn đã đầy ({max_storage_of(pet)} con)! Dùng {prefix}pet list để xem, "
                f"hoặc {prefix}pet eq <id> để đổi pet đang dùng.",
                threadId, type, data
            )
            return
        if len(args) >= 2 and args[1].isdigit():
            choice = int(args[1])
            pending = PENDING_START.get(uid)
            if not pending or now_ms() - pending["ts"] > 5 * 60 * 1000:
                self.sendError(f"Bạn chưa roll hoặc đã hết hạn chọn. Gõ {prefix}pet start để roll lại.", threadId, type, data)
                return
            if choice < 1 or choice > len(pending["options"]):
                self.sendError(f"Chỉ được chọn từ 1 đến {len(pending['options'])}.", threadId, type, data)
                return
            species_key = pending["options"][choice - 1]
            pet_name = " ".join(args[2:]) if len(args) > 2 else SPECIES[species_key]["label"]
            new_pet = ensure_pet_fields({"species": species_key, "name": pet_name})
            stt = full_stats(new_pet)
            new_pet["hp"] = stt["hpMax"]
            if not pet:
                store["users"][uid] = new_pet
            else:
                storage.append(new_pet)
                store["storage"][uid] = storage
            save_data(store)
            PENDING_START.pop(uid, None)
            sp = SPECIES[species_key]
            extra_note = "" if not pet else f"\n📦 Đã cất vào kho (id: {new_pet['id']}). Dùng {prefix}pet eq {new_pet['id']} để dùng ngay."
            self.sendSuccess(
                f"Chúc mừng! Bạn đã nhận được {sp['icon']} {get_display_name(new_pet)}!\n"
                "━━━━━━━━━━━━━━\n"
                "📊 Chỉ số (Thú Nhỏ):\n"
                "• Cấp: 1\n"
                f"• HP: {new_pet['hp']}/{stt['hpMax']}\n"
                f"• ATK: {stt['atk']} | DEF: {stt['def']} | SPD: {stt['spd']} | CRIT: {stt['crit']}%\n"
                f"• Chính Xác: {stt['acc']}% | Né Tránh: {stt['eva']}%\n"
                f"• Kháng Chí Mạng: {stt['critres']}% | Xuyên Giáp: {stt['pen']}%\n"
                f"• Đói: {new_pet['hunger']}/100\n"
                f"• ⚡ Nội tại: {sp['noitai']}\n"
                "━━━━━━━━━━━━━━\n"
                f"📌 Dùng {prefix}pet help để xem hướng dẫn!{extra_note}",
                threadId, type, data
            )
            return
        options = list(STARTER_SPECIES)
        PENDING_START[uid] = {"options": options, "ts": now_ms()}
        lines = ["🎲 CHỌN 1 TRONG 4 THÚ SAU:", "━━━━━━━━━━━━━━"]
        for i, key in enumerate(options, start=1):
            sp = SPECIES[key]
            lines.append(f"{i}. {sp['icon']} {sp['label']} - {sp['noitai']}")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 {prefix}pet start <số> [tên] (có 5 phút để chọn)")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if len(args) >= 3 and args[1].lower() == "event" and args[2].isdigit():
        user_level = self.permissionLevel(userId, threadId)
        if user_level < EVENT_ADMIN_LEVEL:
            self.sendError("Bạn không có quyền mở sự kiện.", threadId, type, data)
            return
        slug = sub
        so_ngay = int(args[2])
        display_name = " ".join(args[3:]) if len(args) > 3 else f"{slug.upper()} EVENT"
        ev = create_event(store, slug, display_name, so_ngay)
        save_data(store)
        egg = ev["eggKey"]
        pool_names = ", ".join(SPECIAL_SPECIES[k]["label"] for k in ev["pool"] if k in SPECIAL_SPECIES)
        self.replyMessageStyle(
            (
                f"ĐÃ MỞ SỰ KIỆN: {ev['name']}\n"
                "━━━━━━━━━━━━━━\n"
                f"Kéo dài: {so_ngay} ngày\n"
                f"Phần thưởng: {egg}\n"
                f"Pool thú đặc biệt: {pool_names}\n"
                "━━━━━━━━━━━━━━\n"
                f"Người chơi gõ {prefix}pet {slug} để xem nhiệm vụ!"
            ), data, threadId, type, color="gr", title="SUCCESS", userId=userId
        )
        return
    _active_ev = get_active_event(store)
    if _active_ev and sub == _active_ev["slug"].lower():
        if len(args) >= 2 and args[1].lower() == "claim":
            if not pet:
                self.sendError(f"Bạn chưa có pet! Dùng {prefix}pet start để bắt đầu.", threadId, type, data)
                return
            pet = ensure_pet_fields(pet)
            p = get_event_progress(store, uid)
            if not event_all_done(p):
                self.sendError(f"Bạn chưa hoàn thành hết nhiệm vụ ngày hôm nay! Dùng {prefix}pet {sub} để xem tiến độ.", threadId, type, data)
                return
            if p.get("claimed"):
                self.sendWarning("Bạn đã nhận thưởng sự kiện hôm nay rồi, quay lại vào ngày mai!", threadId, type, data)
                return
            egg_key = _active_ev["eggKey"]
            pet["inventory"][egg_key] = pet["inventory"].get(egg_key, 0) + 1
            p["claimed"] = True
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess(
                f"🎉 Đã nhận 1 🥚 {egg_key} từ {_active_ev['name']}!\n"
                f"📌 Dùng {prefix}pet hatch {egg_key} để nở!",
                threadId, type, data
            )
            return
        self.replyMessage(Message(text=build_event_text(store, uid, prefix)), data, threadId, type)
        return
    if sub in ("info", "feed", "work", "inv", "use", "macdo", "tho", "buy",
               "thamhiem", "hatch", "tnghiem", "atk", "attack", "hoimau", "pk", "afk", "pay", "name",
               "giaicurse", "rd", "sell", "unsell", "market", "trade", "upd", "rarityup", "roll") and not pet:
        self.sendError(
            f"Bạn chưa có pet! Dùng {prefix}pet start để bắt đầu.",
            threadId, type, data
        )
        return
    if pet:
        pet = ensure_pet_fields(pet)
    if pet and pet["hp"] <= 0 and sub in ("work", "thamhiem", "atk", "attack", "pk"):
        self.sendError(f"{pet['name']} đã kiệt sức (0 HP)! Dùng {prefix}pet hoimau để hồi sinh trước (tốn {fmt_num(REVIVE_COST_XU)} xu).", threadId, type, data)
        return
    if sub == "":
        self.replyMessageStyle(build_help_text(prefix), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if sub == "info":
        text, style_json = build_info_message(pet)
        msg = Message(text=text)
        if style_json:
            msg.style = style_json
        self.replyMessage(msg, data, threadId, type)
        return
    if sub == "help":
        self.replyMessageStyle(build_help_text(prefix), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if sub == "shop":
        self.replyMessage(Message(text=build_shop_text()), data, threadId, type)
        return
    if sub == "buy":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}pet buy <mã> [sl] [mã2] [sl2] ... (mua nhiều loại cùng lúc được)", threadId, type, data)
            return
        if args[1].lower() == "slot":
            if pet["coin"] < SLOT_PRICE:
                self.sendError(f"Cần {fmt_num(SLOT_PRICE)} xu để mua thêm 1 slot kho, bạn có {fmt_num(pet['coin'])} xu.", threadId, type, data)
                return
            pet["coin"] -= SLOT_PRICE
            pet["extraSlots"] += 1
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess(
                f"📦 Đã mua thêm 1 slot kho! Kho giờ chứa tối đa {max_storage_of(pet)} pet.\n"
                f"💰 -{fmt_num(SLOT_PRICE)} xu (còn {fmt_num(pet['coin'])} xu).",
                threadId, type, data
            )
            return
        purchases = []
        i = 1
        while i < len(args):
            key = resolve_item_key(args[i])
            qty = 1
            if i + 1 < len(args) and args[i + 1].isdigit():
                qty = max(1, int(args[i + 1]))
                i += 2
            else:
                i += 1
            purchases.append((key, qty))
        unknown = [k for k, _ in purchases if k not in SHOP]
        if unknown:
            self.sendError(
                f"Không tìm thấy vật phẩm: {', '.join(unknown)}. Dùng {prefix}pet shop để xem danh sách.",
                threadId, type, data
            )
            return
        total = sum(SHOP[k]["price"] * q for k, q in purchases)
        if pet["coin"] < total:
            self.sendError(f"Không đủ xu! Cần {fmt_num(total)} xu, bạn có {fmt_num(pet['coin'])} xu.", threadId, type, data)
            return
        pet["coin"] -= total
        lines = []
        for key, qty in purchases:
            item = SHOP[key]
            pet["inventory"][key] = pet["inventory"].get(key, 0) + qty
            lines.append(f"• {qty} {item['label']} - {fmt_num(item['price'] * qty)} xu")
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(
            "Đã mua thành công:\n" + "\n".join(lines) +
            f"\n━━━━━━━━━━━━━━\n💰 Tổng: {fmt_num(total)} xu | Còn lại: {fmt_num(pet['coin'])} xu",
            threadId, type, data
        )
        return
    if sub == "inv":
        lines = [f"🎒 TÚI ĐỒ CỦA {pet['name']}", "━━━━━━━━━━━━━━", f"💰 Xu: {fmt_num(pet['coin'])}", "━━━━━━━━━━━━━━"]
        if pet["inventory"]:
            for key, qty in pet["inventory"].items():
                if key in EGG_TO_RARITY:
                    lines.append(f"• 🥚 Trứng ({EGG_TO_RARITY[key]}) x{qty}  (mã: {key})")
                else:
                    it = SHOP.get(key, {"label": key})
                    lines.append(f"• {it['label']} x{qty}  (mã: {key})")
        else:
            lines.append("Trống.")
        lines.append("━━━━━━━━━━━━━━")
        eq = pet["equipped"]
        lines.append("🛡️ Đang trang bị:")
        lines.append(f"  Giáp: {SHOP[eq['giap']]['label'] if eq['giap'] else 'Không có'}")
        lines.append(f"  Vuốt: {SHOP[eq['vuot']]['label'] if eq['vuot'] else 'Không có'}")
        lines.append(f"  Bùa: {SHOP[eq['bua']]['label'] if eq['bua'] else 'Không có'}")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub in ("use", "feed"):
        item_key = resolve_item_key(args[1]) if len(args) > 1 else "thoc"
        qty = 1
        if len(args) > 2 and args[2].isdigit():
            qty = max(1, int(args[2]))
        item = SHOP.get(item_key)
        if not item or item["type"] not in ("food", "heal", "expboost", "potion"):
            self.sendError(f"'{item_key}' không phải vật phẩm dùng được (thức ăn/hồi máu/exp/thuốc buff).", threadId, type, data)
            return
        have = pet["inventory"].get(item_key, 0)
        if have < qty:
            self.sendError(f"Bạn không đủ {item['label']} trong túi đồ (có {have}, cần {qty}).", threadId, type, data)
            return
        pet["inventory"][item_key] -= qty
        if pet["inventory"][item_key] <= 0:
            del pet["inventory"][item_key]
        stt = full_stats(pet)
        result_lines = []
        if item["type"] == "food":
            gained_hunger = item.get("hunger", 0) * qty
            pet["hunger"] = min(100, pet["hunger"] + gained_hunger)
            result_lines.append(f"🍖 Giảm đói: +{gained_hunger}")
            if item.get("exp"):
                gained_exp = item["exp"] * qty
                ups = add_exp(pet, gained_exp)
                result_lines.append(f"✨ EXP: +{gained_exp}")
                if ups:
                    result_lines.append(f"🎉 Lên {ups} cấp! Hiện tại: Lv.{pet['level']}")
        elif item["type"] == "heal":
            gained_hp = item.get("hp", 0) * qty
            pet["hp"] = min(stt["hpMax"], pet["hp"] + gained_hp)
            result_lines.append(f"❤️ Hồi: +{gained_hp} HP (hiện {pet['hp']}/{stt['hpMax']})")
        elif item["type"] == "expboost":
            gained_exp = item.get("exp", 0) * qty
            ups = add_exp(pet, gained_exp)
            result_lines.append(f"✨ EXP: +{gained_exp}")
            if ups:
                result_lines.append(f"🎉 Lên {ups} cấp! Hiện tại: Lv.{pet['level']}")
        elif item["type"] == "potion":
            bstat, bamt = item["buffStat"], item.get("buffAmt", 0) * qty
            pet["hiddenBuff"][bstat] = pet["hiddenBuff"].get(bstat, 0) + bamt
            result_lines.append(f"🧪 Buff vĩnh viễn: +{bamt} {bstat.upper()}!")
        store["users"][uid] = pet
        if sub == "feed" and item["type"] == "food":
            bump_event_quest(store, uid, "feed")
        save_data(store)
        self.sendSuccess(
            f"{pet['name']} đã dùng {qty} {item['label']}!\n" + "\n".join(result_lines),
            threadId, type, data
        )
        return
    if sub == "macdo":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}pet macdo <mã vật phẩm>", threadId, type, data)
            return
        item_key = resolve_item_key(args[1])
        item = SHOP.get(item_key)
        if not item or item["type"] not in EQUIP_SLOTS:
            self.sendError(f"'{item_key}' không phải trang bị (giáp/vuốt/bùa) hợp lệ.", threadId, type, data)
            return
        if pet["inventory"].get(item_key, 0) < 1:
            self.sendError(f"Bạn không có {item['label']} trong túi đồ. Mua bằng {prefix}pet buy {item_key}.", threadId, type, data)
            return
        slot = item["type"]
        old_key = pet["equipped"].get(slot)
        if old_key:
            pet["inventory"][old_key] = pet["inventory"].get(old_key, 0) + 1
        pet["inventory"][item_key] -= 1
        if pet["inventory"][item_key] <= 0:
            del pet["inventory"][item_key]
        pet["equipped"][slot] = item_key
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(f"Đã mặc {item['label']} cho {pet['name']}!", threadId, type, data)
        return
    if sub == "tho":
        if len(args) < 2:
            eq = pet["equipped"]
            lines = ["🛡️ TRANG BỊ HIỆN TẠI:", "━━━━━━━━━━━━━━"]
            for slot in EQUIP_SLOTS:
                key = eq.get(slot)
                lines.append(f"• {slot}: {SHOP[key]['label'] if key else 'Không có'}")
            self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
            return
        slot = args[1].lower()
        if slot not in EQUIP_SLOTS:
            self.sendError(f"Ô trang bị không hợp lệ. Chọn: {', '.join(EQUIP_SLOTS)}", threadId, type, data)
            return
        item_key = pet["equipped"].get(slot)
        if not item_key:
            self.sendError(f"Ô '{slot}' đang trống, không có gì để tháo.", threadId, type, data)
            return
        pet["equipped"][slot] = None
        pet["inventory"][item_key] = pet["inventory"].get(item_key, 0) + 1
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(f"Đã tháo {SHOP[item_key]['label']}, trả về túi đồ.", threadId, type, data)
        return
    if sub == "code" and len(args) > 1 and args[1].lower() == "trian":
        code_args = args[2:]
        if not code_args:
            self.sendError(f"Cú pháp: {prefix}pet code trian <mã_code> [mã_đồ/trứng]", threadId, type, data)
            return
        code_name = code_args[0].upper()
        item_arg = code_args[1].lower() if len(code_args) > 1 else None
        store.setdefault("codes", {})
        existing = store["codes"].get(code_name)
        user_level = self.permissionLevel(userId, threadId)
        is_admin = user_level >= PermissionLevel.HIGH_ADMIN.value
        if not existing:
            if not is_admin:
                self.sendError("Mã code không tồn tại.", threadId, type, data)
                return
            if item_arg and item_arg not in SHOP and item_arg not in EGG_TO_RARITY:
                self.sendError(f"Mã đồ/trứng '{item_arg}' không hợp lệ.", threadId, type, data)
                return
            store["codes"][code_name] = {"item": item_arg, "redeemed": []}
            save_data(store)
            self.sendSuccess(
                f"🎁 Đã tạo code tri ân '{code_name}'"
                + (f" (phần thưởng cố định: {item_arg})" if item_arg else " (phần thưởng ngẫu nhiên)") + ".",
                threadId, type, data
            )
            return
        if not pet:
            self.sendError(f"Bạn chưa có pet! Dùng {prefix}pet start để bắt đầu.", threadId, type, data)
            return
        if uid in existing["redeemed"]:
            self.sendWarning("Bạn đã nhập code này rồi!", threadId, type, data)
            return
        reward_item = existing.get("item") or random.choice(list(SHOP.keys()) + list(EGG_TO_RARITY.keys()))
        coin_bonus = random.randint(500, 5000)
        pet["coin"] += coin_bonus
        pet["inventory"][reward_item] = pet["inventory"].get(reward_item, 0) + 1
        buff_note = ""
        if random.random() < 0.3:
            stat = random.choice(["atk", "def", "spd", "hp", "crit"])
            val = random.randint(20, 60) if stat == "hp" else random.randint(3, 10)
            pet["hiddenBuff"][stat] = min(HIDDEN_BUFF_CAP, pet["hiddenBuff"].get(stat, 0) + val)
            buff_note = "\n✨ Bạn cảm thấy có gì đó thay đổi kỳ lạ trong người..."
        existing["redeemed"].append(uid)
        store["users"][uid] = pet
        save_data(store)
        item_label = SHOP.get(reward_item, {}).get("label") or f"🥚 Trứng ({EGG_TO_RARITY.get(reward_item)})"
        self.replyMessageStyle(
            (
                "THÔNG BÁO TRI ÂN\n"
                "━━━━━━━━━━━━━━\n"
                f"Cảm ơn {pet['name']} đã đồng hành cùng chúng tôi!\n"
                f"Nhận được: {item_label}\n"
                f"+{fmt_num(coin_bonus)} xu"
                f"{buff_note}"
            ), data, threadId, type, color="gr", title="SUCCESS", userId=userId
        )
        return
    if sub == "trung-taipham":
        user_level = self.permissionLevel(userId, threadId)
        if user_level < PermissionLevel.HIGH_ADMIN.value:
            self.sendError("Bạn không có quyền dùng lệnh này.", threadId, type, data)
            return
        if len(args) < 2:
            self.sendError(
                f"Cú pháp: {prefix}pet trung-taipham <số_lượng|xoa|dlt> <me|@tag>",
                threadId, type, data
            )
            return
        amount_arg = args[1].lower()
        is_delete = amount_arg in ("dlt", "xoa", "xoá")
        mentions = extractUids(data)
        if mentions:
            target_id = str(mentions[0])
        elif len(args) > 2 and args[2].lower() == "me":
            target_id = uid
        elif len(args) <= 2:
            target_id = uid
        else:
            self.sendError("Tag người muốn cho/xoá trứng, hoặc dùng 'me' để tự áp dụng.", threadId, type, data)
            return
        target_pet = store["users"].get(target_id)
        if not target_pet:
            self.sendError("Người này chưa có pet.", threadId, type, data)
            return
        target_pet = ensure_pet_fields(target_pet)
        inv = target_pet.setdefault("inventory", {})
        if is_delete:
            inv.pop("trung-taipham", 0)
            result = "Đã xoá hết Trứng VIP."
        else:
            if not amount_arg.lstrip("-").isdigit():
                self.sendError(f"Số lượng không hợp lệ. Cú pháp: {prefix}pet trung-taipham <số_lượng|xoa> <me|@tag>", threadId, type, data)
                return
            qty = int(amount_arg)
            inv["trung-taipham"] = max(0, inv.get("trung-taipham", 0) + qty)
            if inv["trung-taipham"] <= 0:
                del inv["trung-taipham"]
            result = f"Trứng VIP hiện có: {inv.get('trung-taipham', 0)}"
        store["users"][target_id] = target_pet
        save_data(store)
        self.sendSuccess(f"🥚 Đã cập nhật Trứng VIP cho {target_pet['name']}. {result}", threadId, type, data)
        return
    if sub == "buff":
        user_level = self.permissionLevel(userId, threadId)
        if user_level < PermissionLevel.HIGH_ADMIN.value:
            self.sendError("Bạn không có quyền dùng lệnh này.", threadId, type, data)
            return
        if len(args) < 3:
            self.sendError(
                f"Cú pháp: {prefix}pet buff <coin|atk|def|hp|spd|crit|mã_đồ> <số_lượng|dlt> <me|@tag>",
                threadId, type, data
            )
            return
        field = args[1].lower()
        amount_arg = args[2].lower()
        mentions = extractUids(data)
        if mentions:
            target_id = str(mentions[0])
        elif len(args) > 3 and args[3].lower() == "me":
            target_id = uid
        elif len(args) <= 3:
            target_id = uid
        else:
            self.sendError("Tag người muốn buff, hoặc dùng 'me' để tự buff.", threadId, type, data)
            return
        target_pet = store["users"].get(target_id)
        if not target_pet:
            self.sendError("Người này chưa có pet.", threadId, type, data)
            return
        target_pet = ensure_pet_fields(target_pet)
        STAT_FIELDS = ("atk", "def", "hp", "spd", "crit")
        is_delete = amount_arg == "dlt"
        if field == "coin":
            if is_delete:
                target_pet["coin"] = 0
            else:
                target_pet["coin"] = max(0, target_pet["coin"] + int(amount_arg))
            result = f"Xu hiện tại: {fmt_num(target_pet['coin'])}"
        elif field in STAT_FIELDS:
            hb = target_pet.setdefault("hiddenBuff", {})
            if is_delete:
                hb[field] = 0
            else:
                hb[field] = hb.get(field, 0) + (int(amount_arg) if amount_arg.lstrip("-").isdigit() else 0)
            result = f"{field.upper()} buff ẩn hiện tại: {hb.get(field, 0)}"
        else:
            inv = target_pet.setdefault("inventory", {})
            if is_delete:
                inv.pop(field, 0)
                result = f"Đã xoá hết '{field}' trong túi đồ."
            else:
                qty = int(amount_arg) if amount_arg.lstrip("-").isdigit() else 0
                inv[field] = max(0, inv.get(field, 0) + qty)
                if inv[field] <= 0:
                    del inv[field]
                result = f"'{field}' hiện có: {inv.get(field, 0)}"
        store["users"][target_id] = target_pet
        save_data(store)
        self.sendSuccess(f"Đã buff cho {target_pet['name']}. {result}", threadId, type, data)
        return
    if sub == "boss" and len(args) > 1 and args[1].lower() == "spawn":
        user_level = self.permissionLevel(userId, threadId)
        if user_level < PermissionLevel.HIGH_ADMIN.value:
            self.sendError("Bạn không có quyền dùng lệnh này.", threadId, type, data)
            return
        boss = ensure_boss(store)
        boss["hp"] = boss["maxHp"]
        boss["contributors"] = {}
        boss["name"] = random.choice(BOSS_NAMES)
        store["worldBoss"] = boss
        save_data(store)
        self.replyMessageStyle(
            (
                "BOSS THẾ GIỚI ĐÃ XUẤT HIỆN!\n"
                "━━━━━━━━━━━━━━\n"
                f"{boss['name']}\n"
                f"HP: {fmt_num(boss['maxHp'])}/{fmt_num(boss['maxHp'])}\n"
                f"Dùng {prefix}pet atk boss để tham chiến, chia thưởng theo % sát thương đóng góp!"
            ),
            data, threadId, type, color="yl", title="WARNING", userId=userId
        )
        return
    if sub == "name":
        new_name = " ".join(args[1:]).strip()
        if not new_name:
            self.sendError(f"Cú pháp: {prefix}pet name <tên mới> (tốn {RENAME_COST} xu)", threadId, type, data)
            return
        if pet["coin"] < RENAME_COST:
            self.sendError(f"Không đủ xu! Cần {RENAME_COST} xu để đặt tên.", threadId, type, data)
            return
        pet["coin"] -= RENAME_COST
        old_name = pet["name"]
        pet["name"] = new_name
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(f"Đã đặt tên {old_name} → {new_name}! Tên này sẽ giữ nguyên từ giờ trở đi. (-{RENAME_COST} xu)", threadId, type, data)
        return
    if sub == "pay":
        if len(args) < 2 or not args[1].isdigit():
            self.sendError(f"Cú pháp: {prefix}pet pay <số xu> (kèm @tag hoặc trả lời tin nhắn người nhận).", threadId, type, data)
            return
        amount = int(args[1])
        if amount <= 0:
            self.sendError("Số xu phải lớn hơn 0.", threadId, type, data)
            return
        mentions = extractUids(data)
        if not mentions:
            self.sendError(f"Cú pháp: {prefix}pet pay <số xu> (kèm @tag hoặc trả lời tin nhắn người nhận).", threadId, type, data)
            return
        target_id = str(mentions[0])
        if target_id == uid:
            self.sendError("Không thể tự chuyển xu cho chính mình!", threadId, type, data)
            return
        target_pet = store["users"].get(target_id)
        if not target_pet:
            self.sendError("Người này chưa có pet, không thể nhận xu.", threadId, type, data)
            return
        target_pet = ensure_pet_fields(target_pet)
        if pet["coin"] < amount:
            self.sendError(f"Không đủ xu! Bạn có {fmt_num(pet['coin'])}, cần {fmt_num(amount)}.", threadId, type, data)
            return
        pet["coin"] -= amount
        target_pet["coin"] += amount
        store["users"][uid] = pet
        store["users"][target_id] = target_pet
        save_data(store)
        self.sendSuccess(
            f"💸 Đã chuyển {fmt_num(amount)} xu cho {target_pet['name']}!\n"
            f"💰 Xu còn lại của bạn: {fmt_num(pet['coin'])}",
            threadId, type, data
        )
        return
    if sub == "sell" and len(args) > 1 and args[1].lower() in ("market", "ttruong", "ttrung"):
        sub_args = args[2:]
        if sub_args and sub_args[0].lower() == "list":
            sub = "market"
        elif len(sub_args) < 2 or not sub_args[1].isdigit():
            self.sendError(f"Cú pháp: {prefix}pet sell market <id pet> <giá xu>. Dùng {prefix}pet list để xem id.", threadId, type, data)
            return
        else:
            pet_id, price = sub_args[0], int(sub_args[1])
            if price < 1000:
                self.sendError("Giá bán tối thiểu 1.000 xu.", threadId, type, data)
                return
            found_pet, loc, idx = find_pet_by_id(store, uid, pet_id)
            if not found_pet:
                self.sendError(f"Không tìm thấy pet id '{pet_id}' của bạn.", threadId, type, data)
                return
            found_pet = ensure_pet_fields(found_pet)
            if loc == "active":
                self.sendError("Không thể bán pet ĐANG DÙNG lên chợ. Dùng .pet eq đổi pet khác rồi bán.", threadId, type, data)
                return
            storage = get_storage(store, uid)
            storage.pop(idx)
            store["storage"][uid] = storage
            store.setdefault("market", [])
            listing_id = gen_pet_id()
            store["market"].append({"id": listing_id, "sellerId": uid, "pet": found_pet, "price": price})
            save_data(store)
            self.sendSuccess(
                f"🏪 Đã đăng bán {get_display_name(found_pet)} (Lv.{found_pet['level']}) giá {fmt_num(price)} xu lên chợ!\n"
                f"Mã tin đăng: {listing_id} (dùng .pet market để xem, hủy bằng .pet unsell {listing_id}).",
                threadId, type, data
            )
            return
    if sub == "unsell":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}pet unsell <mã tin đăng>", threadId, type, data)
            return
        listing_id = args[1]
        market = store.get("market", [])
        found_idx = next((i for i, l in enumerate(market) if l["id"] == listing_id and l["sellerId"] == uid), None)
        if found_idx is None:
            self.sendError("Không tìm thấy tin đăng đó của bạn.", threadId, type, data)
            return
        listing = market.pop(found_idx)
        storage = get_storage(store, uid)
        storage.append(listing["pet"])
        store["storage"][uid] = storage
        store["market"] = market
        save_data(store)
        self.sendSuccess(f"↩️ Đã hủy tin đăng, {get_display_name(listing['pet'])} về lại kho của bạn.", threadId, type, data)
        return
    if sub == "market":
        market = store.get("market", [])
        if not market:
            self.replyMessageStyle("Chợ hiện chưa có pet nào được rao bán.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        lines = ["🏪 CHỢ PET", "━━━━━━━━━━━━━━"]
        for l in market[:30]:
            p = ensure_pet_fields(l["pet"])
            try:
                seller_name = self.userName(l["sellerId"])
            except Exception:
                seller_name = "???"
            lines.append(f"[{l['id']}] {get_display_name(p)} Lv.{p['level']} - {fmt_num(l['price'])} xu (người bán: {seller_name})")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 {prefix}pet buy market <mã tin đăng> để mua")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "buy" and len(args) > 1 and args[1].lower() in ("market", "ttruong", "ttrung"):
        if len(args) < 3:
            self.sendError(f"Cú pháp: {prefix}pet buy market <mã tin đăng>. Dùng {prefix}pet market để xem.", threadId, type, data)
            return
        listing_id = args[2]
        market = store.get("market", [])
        found_idx = next((i for i, l in enumerate(market) if l["id"] == listing_id), None)
        if found_idx is None:
            self.sendError("Tin đăng không tồn tại hoặc đã được mua.", threadId, type, data)
            return
        listing = market[found_idx]
        if listing["sellerId"] == uid:
            self.sendError("Không thể tự mua tin đăng của chính mình.", threadId, type, data)
            return
        if pet["coin"] < listing["price"]:
            self.sendError(f"Cần {fmt_num(listing['price'])} xu, bạn có {fmt_num(pet['coin'])} xu.", threadId, type, data)
            return
        storage = get_storage(store, uid)
        if len(storage) >= max_storage_of(pet):
            self.sendError(f"Kho của bạn đã đầy ({max_storage_of(pet)} con), không thể mua thêm.", threadId, type, data)
            return
        market.pop(found_idx)
        pet["coin"] -= listing["price"]
        storage.append(ensure_pet_fields(listing["pet"]))
        store["storage"][uid] = storage
        store["users"][uid] = pet
        store["market"] = market
        seller_pet = store["users"].get(listing["sellerId"])
        if seller_pet:
            seller_pet = ensure_pet_fields(seller_pet)
            seller_pet["coin"] += listing["price"]
            store["users"][listing["sellerId"]] = seller_pet
        save_data(store)
        self.sendSuccess(
            f"✅ Đã mua {get_display_name(listing['pet'])} (Lv.{listing['pet']['level']}) giá {fmt_num(listing['price'])} xu! "
            f"Đã thêm vào kho.",
            threadId, type, data
        )
        return
    if sub == "trade":
        mentions = extractUids(data)
        if len(args) < 3 or not args[2].isdigit() or not mentions:
            self.sendError(f"Cú pháp: {prefix}pet trade <mã đồ/trứng> <số lượng> @tag. (Trade PET dùng {prefix}pet give <id> @tag)", threadId, type, data)
            return
        item_key = resolve_item_key(args[1])
        qty = max(1, int(args[2]))
        target_id = str(mentions[0])
        if target_id == uid:
            self.sendError("Không thể tự trade với chính mình!", threadId, type, data)
            return
        if pet["inventory"].get(item_key, 0) < qty:
            self.sendError(f"Bạn không đủ '{item_key}' để trade (có {pet['inventory'].get(item_key, 0)}).", threadId, type, data)
            return
        target_pet = store["users"].get(target_id)
        if not target_pet:
            self.sendError("Người này chưa có pet để nhận đồ.", threadId, type, data)
            return
        target_pet = ensure_pet_fields(target_pet)
        pet["inventory"][item_key] -= qty
        if pet["inventory"][item_key] <= 0:
            del pet["inventory"][item_key]
        target_pet["inventory"][item_key] = target_pet["inventory"].get(item_key, 0) + qty
        store["users"][uid] = pet
        store["users"][target_id] = target_pet
        save_data(store)
        item_label = SHOP.get(item_key, {}).get("label", item_key)
        try:
            target_name = self.userName(target_id)
        except Exception:
            target_name = "người nhận"
        self.sendSuccess(f"🔄 Đã trade {qty}x {item_label} cho {target_name}.", threadId, type, data)
        return
    if sub == "give":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}pet give <id> @tag người nhận. Dùng {prefix}pet list để xem id pet.", threadId, type, data)
            return
        give_id = args[1]
        mentions = extractUids(data)
        if not mentions:
            self.sendError(f"Cú pháp: {prefix}pet give <id> @tag người nhận.", threadId, type, data)
            return
        target_id = str(mentions[0])
        if target_id == uid:
            self.sendError("Không thể tự tặng pet cho chính mình!", threadId, type, data)
            return
        found_pet, loc, idx = find_pet_by_id(store, uid, give_id)
        if not found_pet:
            self.sendError(f"Không tìm thấy pet id '{give_id}' của bạn. Dùng {prefix}pet list để xem id.", threadId, type, data)
            return
        found_pet = ensure_pet_fields(found_pet)
        target_active = store["users"].get(target_id)
        target_storage = get_storage(store, target_id)
        if target_active and len(target_storage) >= max_storage_of(target_active):
            self.sendError(f"Kho pet của người nhận đã đầy ({max_storage_of(target_active)} con), không tặng được.", threadId, type, data)
            return
        if loc == "active":
            storage_giver = get_storage(store, uid)
            if storage_giver:
                store["users"][uid] = storage_giver.pop(0)
                store["storage"][uid] = storage_giver
            else:
                store["users"].pop(uid, None)
        else:
            storage_giver = get_storage(store, uid)
            storage_giver.pop(idx)
            store["storage"][uid] = storage_giver
        if not target_active:
            store["users"][target_id] = found_pet
            placed_note = "và trở thành pet đang dùng của họ (họ chưa có pet nào trước đó)"
        else:
            target_storage.append(found_pet)
            store["storage"][target_id] = target_storage
            placed_note = "vào KHO của họ"
        save_data(store)
        self.sendSuccess(
            f"🎁 TẶNG PET!\n━━━━━━━━━━━━━━\n"
            f"{get_display_name(found_pet)} (Lv.{found_pet['level']}) \"{found_pet['name']}\"\n"
            f"đã được tặng {placed_note}!",
            threadId, type, data
        )
        return
    if sub == "rd" and len(args) > 1 and args[1].lower() == "egg":
        tier_key = args[2].lower() if len(args) > 2 else "10k"
        tier = RD_EGG_TIERS.get(tier_key)
        if not tier:
            self.sendError(
                f"Bậc trứng không hợp lệ. Chọn 1 trong: {', '.join(RD_EGG_ORDER)}\n"
                f"Cú pháp: {prefix}pet rd egg <bậc>",
                threadId, type, data
            )
            return
        if pet["coin"] < tier["cost"]:
            self.sendError(f"Cần {fmt_num(tier['cost'])} xu để quay trứng bậc {tier_key}, bạn có {fmt_num(pet['coin'])} xu.", threadId, type, data)
            return
        pet["coin"] -= tier["cost"]
        rarity = weighted_choice(tier["weights"])
        egg_key = random.choice([k for k, v in EGG_TO_RARITY.items() if v == rarity])
        pet["inventory"][egg_key] = pet["inventory"].get(egg_key, 0) + 1
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(
            f"🎲 Quay trứng bậc {tier_key.upper()} ({fmt_num(tier['cost'])} xu)!\n"
            f"Bạn quay được 1 quả trứng: {egg_key} ({rarity.upper()})!\n"
            f"👉 Dùng {prefix}pet hatch {egg_key} để nở.",
            threadId, type, data
        )
        return
    if sub == "upd":
        action = args[1].lower() if len(args) > 1 else ""
        if action == "lock":
            valid_stats = {"atk", "def", "spd", "crit", "hp"}
            locks = {s for s in [a.strip().lower() for a in " ".join(args[2:]).split(",")] if s in valid_stats}
            pet["rollLock"] = list(locks)
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess(
                f"🔒 Đã khóa chỉ số: {', '.join(s.upper() for s in locks) if locks else '(không khóa gì)'}. "
                f"Các chỉ số này sẽ KHÔNG bị roll lại ở lần {prefix}pet upd tiếp theo.",
                threadId, type, data
            )
            return
        if action in ("keep", "giu"):
            if not pet.get("pendingRoll"):
                self.sendWarning("Bạn không có lượt roll nào đang chờ xác nhận.", threadId, type, data)
                return
            pet["pendingRoll"] = None
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess("✅ Đã GIỮ bộ chỉ số mới!", threadId, type, data)
            return
        if action in ("bo", "huy", "cancel"):
            if not pet.get("pendingRoll"):
                self.sendWarning("Bạn không có lượt roll nào đang chờ xác nhận.", threadId, type, data)
                return
            pet["rollStats"] = pet["pendingRoll"]
            pet["pendingRoll"] = None
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess("↩️ Đã BỎ, chỉ số quay về như trước khi roll.", threadId, type, data)
            return
        if pet.get("pendingRoll"):
            self.sendError(f"Bạn có 1 lượt roll chưa xác nhận! Dùng {prefix}pet upd keep hoặc {prefix}pet upd bo trước.", threadId, type, data)
            return
        if pet["coin"] < ROLL_ALL_COST:
            self.sendError(f"Cần {fmt_num(ROLL_ALL_COST)} xu để roll toàn bộ chỉ số, bạn có {fmt_num(pet['coin'])} xu.", threadId, type, data)
            return
        base = full_stats(pet)
        old_roll = dict(pet.get("rollStats") or {})
        locked = set(pet.get("rollLock") or [])
        new_roll = dict(old_roll)
        stat_base_ref = {"atk": base["atk"], "def": base["def"], "spd": base["spd"], "crit": base["crit"], "hp": base["hpMax"]}
        lines = ["🎲 KẾT QUẢ ROLL CHỈ SỐ", "━━━━━━━━━━━━━━"]
        for stat in ("atk", "def", "spd", "crit", "hp"):
            if stat in locked:
                lines.append(f"🔒 {stat.upper()}: giữ nguyên (đã khóa)")
                continue
            ref = max(1, stat_base_ref[stat] - old_roll.get(stat, 0))
            delta_pct = random.uniform(-25, 40)
            new_roll[stat] = int(ref * delta_pct / 100) if stat != "spd" else round(ref * delta_pct / 100, 1)
            arrow = "📈" if delta_pct >= 0 else "📉"
            lines.append(f"{arrow} {stat.upper()}: {delta_pct:+.1f}%")
        pet["coin"] -= ROLL_ALL_COST
        pet["pendingRoll"] = old_roll
        pet["rollStats"] = new_roll
        store["users"][uid] = pet
        save_data(store)
        new_stt = full_stats(pet)
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"⚔️ ATK: {new_stt['atk']} | 🛡️ DEF: {new_stt['def']} | 💨 SPD: {new_stt['spd']} | 🎯 CRIT: {new_stt['crit']}%")
        lines.append(f"❤️ HP: {new_stt['hpMax']}")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 {prefix}pet upd keep (giữ) hoặc {prefix}pet upd bo (bỏ, về như cũ)")
        self.sendSuccess("\n".join(lines), threadId, type, data)
        return
    if sub == "roll":
        stat = args[1].lower() if len(args) > 1 else ""
        stat_map = {"atk": "atk", "def": "def", "spd": "spd", "crit": "crit", "hp": "hp", "hpmax": "hp"}
        if stat not in stat_map:
            self.sendError(f"Cú pháp: {prefix}pet roll <atk|def|spd|crit|hp>", threadId, type, data)
            return
        stat = stat_map[stat]
        cost = ROLL_SINGLE_COST.get(stat, 300_000)
        if pet["coin"] < cost:
            self.sendError(f"Cần {fmt_num(cost)} xu để roll {stat.upper()}, bạn có {fmt_num(pet['coin'])} xu.", threadId, type, data)
            return
        base = full_stats(pet)
        old_roll_val = (pet.get("rollStats") or {}).get(stat, 0)
        base_ref_map = {"atk": base["atk"], "def": base["def"], "spd": base["spd"], "crit": base["crit"], "hp": base["hpMax"]}
        ref = max(1, base_ref_map[stat] - old_roll_val)
        delta_pct = random.uniform(-25, 40)
        new_val = int(ref * delta_pct / 100) if stat != "spd" else round(ref * delta_pct / 100, 1)
        pet["coin"] -= cost
        pet.setdefault("rollStats", {})
        pet["rollStats"][stat] = new_val
        store["users"][uid] = pet
        save_data(store)
        new_stt = full_stats(pet)
        display_val = new_stt["hpMax"] if stat == "hp" else new_stt[stat]
        arrow = "📈" if delta_pct >= 0 else "📉"
        self.sendSuccess(
            f"🎲 Roll {stat.upper()}: {arrow} {delta_pct:+.1f}%\n"
            f"Chỉ số mới: {stat.upper()} = {fmt_num(display_val) if stat in ('atk','def','hp') else display_val}\n"
            f"💰 -{fmt_num(cost)} xu (còn {fmt_num(pet['coin'])} xu).",
            threadId, type, data
        )
        return
    if sub == "rarityup":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}pet upd <id pet>. Dùng {prefix}pet list để xem id.", threadId, type, data)
            return
        target_pet, loc, idx = find_pet_by_id(store, uid, args[1])
        if not target_pet:
            self.sendError(f"Không tìm thấy pet id '{args[1]}' của bạn.", threadId, type, data)
            return
        target_pet = ensure_pet_fields(target_pet)
        cur_rarity = SPECIAL_SPECIES.get(target_pet.get("special"), {}).get("rarity")
        if not cur_rarity:
            self.sendError("Chỉ pet ĐẶC BIỆT (nở từ trứng) mới nâng phẩm chất được.", threadId, type, data)
            return
        cur_idx = RARITY_ORDER.index(cur_rarity)
        if cur_idx >= len(RARITY_ORDER) - 1:
            self.sendWarning(f"{get_display_name(target_pet)} đã đạt phẩm chất cao nhất ({cur_rarity.upper()})!", threadId, type, data)
            return
        if pet["inventory"].get("tinh-thach-toi-thuong", 0) < UPD_MATERIAL_COST:
            self.sendError(
                f"Cần {UPD_MATERIAL_COST} 🔮 Tinh Thạch Tối Thượng (hiện có {pet['inventory'].get('tinh-thach-toi-thuong', 0)}). "
                f"Kiếm ở {prefix}pet thamhiem vùng 20+.",
                threadId, type, data
            )
            return
        next_rarity = RARITY_ORDER[cur_idx + 1]
        candidates = [k for k, v in SPECIAL_SPECIES.items() if v["rarity"] == next_rarity]
        new_special = random.choice(candidates)
        sp = SPECIAL_SPECIES[new_special]
        pet["inventory"]["tinh-thach-toi-thuong"] -= UPD_MATERIAL_COST
        if pet["inventory"]["tinh-thach-toi-thuong"] <= 0:
            del pet["inventory"]["tinh-thach-toi-thuong"]
        target_pet["special"] = new_special
        target_pet["name"] = sp["label"]
        target_pet["skill"] = sp["skill"]
        if loc == "active":
            store["users"][uid] = target_pet
        else:
            storage = get_storage(store, uid)
            storage[idx] = target_pet
            store["storage"][uid] = storage
            store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(
            f"🔮 NÂNG PHẨM CHẤT THÀNH CÔNG!\n"
            f"{cur_rarity.upper()} ➜ {next_rarity.upper()}\n"
            f"Pet giờ là: {sp['icon']} {sp['label']}\n"
            f"⚡ Kỹ năng mới: {sp['skill']}",
            threadId, type, data
        )
        return
    if sub == "giaicurse":
        curse = pet.get("curse")
        if not curse:
            self.sendWarning(f"{pet['name']} không bị dính lời nguyền nào.", threadId, type, data)
            return
        cost = curse["amount"] * 50
        if pet["coin"] < cost:
            self.sendError(f"Cần {fmt_num(cost)} xu để giải nguyền, bạn có {fmt_num(pet['coin'])} xu.", threadId, type, data)
            return
        pet["coin"] -= cost
        pet["curse"] = None
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(f"✨ Đã giải lời nguyền cho {pet['name']}! (-{fmt_num(cost)} xu)", threadId, type, data)
        return
    if sub == "hoimau":
        stt = full_stats(pet)
        is_dead = pet["hp"] <= 0
        if pet["hp"] >= stt["hpMax"]:
            self.sendWarning(f"{pet['name']} đang đầy máu rồi, không cần hồi.", threadId, type, data)
            return
        cost = REVIVE_COST_XU if is_dead else HOIMAU_COST_XU
        if pet["coin"] < cost:
            self.sendError(
                f"Không đủ xu để {'hồi sinh' if is_dead else 'hồi máu'} "
                f"(cần {fmt_num(cost)} xu, bạn có {fmt_num(pet['coin'])} xu).",
                threadId, type, data
            )
            return
        pet["coin"] -= cost
        pet["hp"] = stt["hpMax"]
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(
            (f"👼 Đã hồi sinh {pet['name']}! " if is_dead else f"❤️ Đã hồi đầy máu cho {pet['name']}! ")
            + f"({pet['hp']}/{stt['hpMax']})\n"
            f"💰 Đã trừ {fmt_num(cost)} xu (còn {fmt_num(pet['coin'])} xu).",
            threadId, type, data
        )
        return
    if sub == "afk":
        now = now_ms()
        last = pet.get("afkSince")
        if not last:
            pet["afkSince"] = now
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess(
                f"💤 {pet['name']} bắt đầu tự động cày (AFK)! Quay lại sau (tối đa {AFK_MAX_HOURS} tiếng) "
                f"và gõ lại {prefix}pet afk để nhận thưởng.",
                threadId, type, data
            )
            return
        elapsed_h = min(AFK_MAX_HOURS, (now - last) / 3_600_000)
        if elapsed_h < 0.05:
            self.sendWarning("Mới bắt đầu AFK, quay lại sau nhé!", threadId, type, data)
            return
        rate = random.uniform(*AFK_RATE_PER_HOUR)
        gained = int(rate * elapsed_h)
        exp_gained = int(elapsed_h * random.uniform(8, 15))
        pet["coin"] += gained
        ups = add_exp(pet, exp_gained)
        pet["afkSince"] = now
        store["users"][uid] = pet
        save_data(store)
        lvup_note = f"\n🎉 Lên {ups} cấp! Hiện tại: Lv.{pet['level']}" if ups else ""
        self.sendSuccess(
            f"💤 {pet['name']} đã cày AFK {elapsed_h:.1f} tiếng, nhận {fmt_num(gained)} xu + {exp_gained} EXP!{lvup_note}\n"
            f"👉 Gõ lại {prefix}pet afk sau để tiếp tục nhận thêm.",
            threadId, type, data
        )
        return
    if sub == "work":
        remain = WORK_COOLDOWN - (now_ms() - pet.get("lastWork", 0)) // 1000
        if remain > 0:
            m, s = divmod(int(remain), 60)
            self.sendWarning(f"{pet['name']} cần nghỉ ngơi! Vui lòng đợi {m}p {s}s.", threadId, type, data)
            return
        pet["lastWork"] = now_ms()
        coin_gain = random.randint(50, 120)
        exp_gain = random.randint(5, 12)
        hunger_cost = random.randint(8, 15)
        pet["coin"] += coin_gain
        pet["hunger"] = max(0, pet["hunger"] - hunger_cost)
        ups = add_exp(pet, exp_gain)
        lines = [
            f"{SPECIES[pet['species']]['icon']} {pet['name']} đi làm về!",
            f"💰 Kiếm được: +{coin_gain} xu",
            f"✨ EXP: +{exp_gain}",
            f"🍖 Đói: -{hunger_cost}",
        ]
        if ups:
            lines.append(f"🎉 Lên {ups} cấp! Hiện tại: Lv.{pet['level']} ({get_display_name(pet)})")
        roll = random.random() * 100
        if roll < 0.5:
            pet["inventory"]["trung-than-thoai"] = pet["inventory"].get("trung-than-thoai", 0) + 1
            lines.append("🌌 May mắn cực hiếm! Nhặt được 1 Trứng Thần Thoại!")
        elif roll < 5.5:
            pet["inventory"]["trung-epic"] = pet["inventory"].get("trung-epic", 0) + 1
            lines.append("💎 Nhặt được 1 Trứng Epic!")
        store["users"][uid] = pet
        bump_event_quest(store, uid, "work")
        save_data(store)
        self.sendSuccess("\n".join(lines), threadId, type, data)
        return
    if sub == "hatch":
        pending_hatch = pet.get("hatching")
        if pending_hatch:
            remain = pending_hatch["readyAt"] - now_ms()
            if remain > 0:
                self.sendWarning(
                    f"🥚 Trứng đang ấp, còn {int(remain // 1000)}s nữa mới nở. Dùng {prefix}pet hatch để kiểm tra lại.",
                    threadId, type, data
                )
                return
            egg_key = pending_hatch["eggKey"]
            chosen = pending_hatch["chosen"]
            rarity = EGG_TO_RARITY[egg_key]
            sp = SPECIAL_SPECIES[chosen]
            new_pet = ensure_pet_fields({
                "species": "meo", "name": sp["label"], "special": chosen,
                "skill": sp["skill"], "level": 1,
            })
            stt = full_stats(new_pet)
            new_pet["hp"] = stt["hpMax"]
            storage = get_storage(store, uid)
            if len(storage) >= max_storage_of(pet):
                self.sendWarning(f"Kho đã đầy, không thể nhận pet! Dọn chỗ rồi gõ lại {prefix}pet hatch để nhận.", threadId, type, data)
                return
            storage.append(new_pet)
            store["storage"][uid] = storage
            pet["hatching"] = None
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess(
                f"🐣 Trứng nở rồi! Bạn nhận được 1 pet mới: {sp['icon']} {sp['label']} ({rarity.upper()})!\n"
                f"📊 Cấp 1 | HP {new_pet['hp']}/{stt['hpMax']} | ATK {stt['atk']} | DEF {stt['def']} | SPD {stt['spd']} | CRIT {stt['crit']}%\n"
                f"⚡ Kỹ năng riêng: {sp['skill']}\n"
                f"📦 Đã thêm vào KHO (id: {new_pet['id']}). Dùng {prefix}pet eq {new_pet['id']} để dùng ngay.",
                threadId, type, data
            )
            return
        _hatch_key = resolve_item_key(args[1]) if len(args) > 1 else ""
        if not _hatch_key or _hatch_key not in EGG_TO_RARITY:
            self.sendError(
                f"Cú pháp: {prefix}pet hatch <mã trứng>\nMã hợp lệ: {', '.join(EGG_TO_RARITY.keys())}",
                threadId, type, data
            )
            return
        egg_key = _hatch_key
        if pet["inventory"].get(egg_key, 0) < 1:
            self.sendError(f"Bạn không có {egg_key} trong túi đồ.", threadId, type, data)
            return
        storage = get_storage(store, uid)
        if len(storage) >= max_storage_of(pet):
            self.sendWarning(
                f"Kho pet đã đầy ({max_storage_of(pet)} con), không thể nở thêm! Dùng {prefix}pet list rồi {prefix}pet eq để dọn chỗ.",
                threadId, type, data
            )
            return
        rarity = EGG_TO_RARITY[egg_key]
        _ev_for_hatch = get_active_event(store)
        if _ev_for_hatch and _ev_for_hatch["eggKey"] == egg_key:
            chosen = hatch_from_event_pool(_ev_for_hatch)
        else:
            candidates = [k for k, v in SPECIAL_SPECIES.items() if v["rarity"] == rarity]
            chosen = random.choice(candidates)
        pet["inventory"][egg_key] -= 1
        if pet["inventory"][egg_key] <= 0:
            del pet["inventory"][egg_key]
        if HATCH_WAIT_SECONDS <= 0:
            sp = SPECIAL_SPECIES[chosen]
            new_pet = ensure_pet_fields({
                "species": "meo", "name": sp["label"], "special": chosen,
                "skill": sp["skill"], "level": 1,
            })
            stt = full_stats(new_pet)
            new_pet["hp"] = stt["hpMax"]
            storage.append(new_pet)
            store["storage"][uid] = storage
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess(
                f"🐣 Trứng nở rồi! Bạn nhận được 1 pet mới: {sp['icon']} {sp['label']} ({rarity.upper()})!\n"
                f"📊 Cấp 1 | HP {new_pet['hp']}/{stt['hpMax']} | ATK {stt['atk']} | DEF {stt['def']} | SPD {stt['spd']} | CRIT {stt['crit']}%\n"
                f"⚡ Kỹ năng riêng: {sp['skill']}\n"
                f"📦 Đã thêm vào KHO (id: {new_pet['id']}). Dùng {prefix}pet eq {new_pet['id']} để dùng ngay.",
                threadId, type, data
            )
            return
        pet["hatching"] = {"eggKey": egg_key, "chosen": chosen, "readyAt": now_ms() + HATCH_WAIT_SECONDS * 1000}
        store["users"][uid] = pet
        save_data(store)
        self.sendSuccess(
            f"🥚 Đã cho trứng {egg_key} vào ấp! Sẽ nở sau {HATCH_WAIT_SECONDS}s.\n"
            f"👉 Gõ lại {prefix}pet hatch khi hết giờ để nhận pet.",
            threadId, type, data
        )
        return
    if sub == "thamhiem":
        sub2 = args[1].lower() if len(args) > 1 else ""
        if sub2 == "ve":
            th = pet.get("thamHiem")
            if not th:
                self.sendError(f"Bạn không có chuyến thám hiểm nào đang diễn ra. Dùng {prefix}pet thamhiem <số> để đi.", threadId, type, data)
                return
            remain = th["end"] - now_ms()
            if remain > 0:
                m, s = divmod(int(remain / 1000), 60)
                self.sendWarning(f"{pet['name']} vẫn đang thám hiểm, còn {m}p {s}s nữa mới về.", threadId, type, data)
                return
            z = zone_info(th["zone"])
            pet["thamHiem"] = None
            creature = random.choice(ZONE_CREATURES[min(9, (th["zone"] - 1) // 3)])
            fail_chance = max(0, min(70, (z["recoLevel"] - pet["level"]) * 8))
            if random.random() * 100 < fail_chance:
                dmg = int(full_stats(pet)["hpMax"] * random.uniform(0.05, 0.15))
                pet["hp"] = max(0, pet["hp"] - dmg)
                store["users"][uid] = pet
                save_data(store)
                self.sendWarning(
                    f"💨 {pet['name']} chạm trán {creature} tại {z['name']} nhưng còn quá yếu, phải rút lui!\n"
                    f"🩸 Mất {fmt_num(dmg)} HP trên đường chạy (còn {pet['hp']}/{full_stats(pet)['hpMax']}).\n"
                    f"👉 Nên lên cấp cao hơn (gợi ý Lv.{z['recoLevel']}+) rồi quay lại.",
                    threadId, type, data
                )
                return
            if th["zone"] not in pet["daKhamPha"]:
                pet["daKhamPha"].append(th["zone"])
            pet["coin"] += z["coin"]
            ups = add_exp(pet, z["exp"])
            lines = [
                f"🗺️ {pet['name']} đã hạ gục {creature} và trở về từ {z['name']}!",
                f"💰 Kiếm được: +{fmt_num(z['coin'])} xu",
                f"✨ EXP: +{z['exp']}",
            ]
            if ups:
                lines.append(f"🎉 Lên {ups} cấp! Hiện tại: Lv.{pet['level']}")
            if not pet.get("curse") and random.random() * 100 < 10:
                curse_stat = random.choice(["atk", "def", "spd", "crit"])
                curse_amt = random.randint(5, 20)
                pet["curse"] = {"stat": curse_stat, "amount": curse_amt}
                lines.append(
                    f"👻 Phục kích! {pet['name']} chạm trán Boss vùng và dính LỜI NGUYỀN: "
                    f"-{curse_amt} {curse_stat.upper()} (hiện màu tím ở {prefix}pet info, "
                    f"dùng {prefix}pet giaicurse để gỡ, tốn xu)."
                )
            roll = random.random() * 100
            if roll < z["legendPct"]:
                pet["inventory"]["trung-huyen-thoai"] = pet["inventory"].get("trung-huyen-thoai", 0) + 1
                lines.append("🏆 CỰC PHẨM! Nhặt được 1 Trứng Huyền Thoại!")
            elif roll < z["legendPct"] + z["mythicPct"]:
                pet["inventory"]["trung-than-thoai"] = pet["inventory"].get("trung-than-thoai", 0) + 1
                lines.append("🌌 Nhặt được 1 Trứng Thần Thoại!")
            elif roll < z["legendPct"] + z["mythicPct"] + z["epicPct"]:
                pet["inventory"]["trung-epic"] = pet["inventory"].get("trung-epic", 0) + 1
                lines.append("💎 Nhặt được 1 Trứng Epic!")
            roll2 = random.random() * 100
            if roll2 < z["linhdanPct"]:
                pet["inventory"]["linh-dan"] = pet["inventory"].get("linh-dan", 0) + 1
                lines.append("💠 May mắn! Nhặt được 1 Linh Đan Thí Nghiệm!")
            if th["zone"] >= 20 and random.random() * 100 < 4:
                pet["inventory"]["tinh-thach-toi-thuong"] = pet["inventory"].get("tinh-thach-toi-thuong", 0) + 1
                lines.append("🔮 CỰC HIẾM! Nhặt được 1 Tinh Thạch Tối Thượng (dùng .pet upd để nâng phẩm chất pet)!")
            if random.random() * 100 < 3:
                pool = ["giap-vang", "giap-rong", "giap-kim-cuong", "vuot-kim-cuong",
                        "vuot-than", "vuot-huyen-thoai", "bua-truong-sinh", "bua-bat-tu"]
                gear_key = random.choice(pool)
                gear = SHOP[gear_key]
                slot = gear["type"]
                old = pet["equipped"].get(slot)
                if old:
                    pet["inventory"][old] = pet["inventory"].get(old, 0) + 1
                pet["equipped"][slot] = gear_key
                lines.append(f"✨ Nhặt được đồ xịn {gear['label']}, tự động mặc luôn!")
            store["users"][uid] = pet
            bump_event_quest(store, uid, "thamhiem")
            save_data(store)
            self.sendSuccess("\n".join(lines), threadId, type, data)
            return
        if sub2.isdigit():
            zone_idx = int(sub2)
            if zone_idx < 1 or zone_idx > 30:
                self.sendError("Chỉ có 30 vùng đất (1-30).", threadId, type, data)
                return
            if pet.get("thamHiem"):
                self.sendError(f"{pet['name']} đang đi thám hiểm rồi! Dùng {prefix}pet thamhiem ve để gọi về trước.", threadId, type, data)
                return
            z = zone_info(zone_idx)
            pet["thamHiem"] = {"zone": zone_idx, "end": now_ms() + THAMHIEM_DURATION * 1000}
            store["users"][uid] = pet
            save_data(store)
            self.sendSuccess(
                f"🗺️ {pet['name']} đã lên đường đến {z['name']}!\n"
                f"⏳ Thời gian: {THAMHIEM_DURATION // 60} phút\n"
                f"👉 Dùng {prefix}pet thamhiem ve khi hết giờ để nhận thưởng.",
                threadId, type, data
            )
            return
        text, style_json = build_zone_list_message(pet)
        msg = Message(text=text)
        if style_json:
            msg.style = style_json
        self.replyMessage(msg, data, threadId, type)
        return
    if sub in ("tnghiem", "thinghiem"):
        target_id_arg = args[1] if len(args) > 1 else None
        if not target_id_arg:
            storage = get_storage(store, uid)
            all_pets = ([ensure_pet_fields(pet)] if pet else []) + [ensure_pet_fields(p) for p in storage]
            eligible = [p for p in all_pets if p["level"] >= MAX_LEVEL and not p.get("ascended")]
            lines = ["👼 MENU THÍ NGHIỆM", "━━━━━━━━━━━━━━"]
            if eligible:
                for p in eligible:
                    lines.append(f"• (id: {p['id']}) {get_display_name(p)} - \"{p['name']}\"")
                lines.append("━━━━━━━━━━━━━━")
                lines.append(f"👉 {prefix}pet thinghiem <id> - Thí nghiệm pet đó")
            else:
                lines.append(f"Không có pet nào đủ điều kiện (cần Lv.{MAX_LEVEL}, chưa Thí Nghiệm).")
            lines.append(f"💠 Cần {LINHDAN_CAN_DUNG} Linh Đan/lần, tỉ lệ thành công {TILE_THANH_CONG_TN}%.")
            self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
            return
        target_pet, loc, idx = find_pet_by_id(store, uid, target_id_arg)
        if not target_pet:
            self.sendError(f"Không tìm thấy pet id '{target_id_arg}'. Dùng {prefix}pet thinghiem để xem menu.", threadId, type, data)
            return
        target_pet = ensure_pet_fields(target_pet)
        if target_pet.get("ascended"):
            self.sendWarning(f"{target_pet['name']} đã là bậc Thiên Thần rồi!", threadId, type, data)
            return
        if target_pet["level"] < MAX_LEVEL:
            self.sendError(f"Pet phải đạt cấp tối đa (Lv.{MAX_LEVEL})! Hiện tại: Lv.{target_pet['level']}.", threadId, type, data)
            return
        have = target_pet["inventory"].get("linh-dan", 0)
        if have < LINHDAN_CAN_DUNG:
            self.sendError(
                f"Cần {LINHDAN_CAN_DUNG} 💠 Linh Đan để thí nghiệm (hiện có {have}).\n"
                f"Kiếm bằng cách đánh Boss, thám hiểm vùng cao, hoặc mua trong shop.",
                threadId, type, data
            )
            return
        target_pet["inventory"]["linh-dan"] -= LINHDAN_CAN_DUNG
        if target_pet["inventory"]["linh-dan"] <= 0:
            del target_pet["inventory"]["linh-dan"]
        thanh_cong = random.random() * 100 < TILE_THANH_CONG_TN
        if thanh_cong:
            target_pet["ascended"] = True
            body = (
                f"👼 THÍ NGHIỆM THÀNH CÔNG!\n"
                f"{target_pet['name']} đã giáng hạ thành {get_display_name(target_pet)}!\n"
                f"📈 Toàn bộ chỉ số tăng vĩnh viễn +50%!"
            )
        else:
            target_pet["level"] = 1
            target_pet["exp"] = 0
            stt = full_stats(target_pet)
            target_pet["hp"] = stt["hpMax"]
            body = f"💥 THÍ NGHIỆM THẤT BẠI! {target_pet['name']} không chịu nổi năng lượng, rơi về Lv.1!"
        if loc == "active":
            store["users"][uid] = target_pet
        else:
            storage = get_storage(store, uid)
            storage[idx] = target_pet
            store["storage"][uid] = storage
        save_data(store)
        if thanh_cong:
            self.replyMessageStyle(body, data, threadId, type, color="yl", title="THIÊN THẦN GIÁNG THẾ", userId=userId)
        else:
            self.sendError(body, threadId, type, data)
        return
    if sub in ("atk", "attack"):
        target = args[1].lower() if len(args) > 1 else ""
        if target != "boss":
            self.sendError(f"Cú pháp: {prefix}pet atk boss", threadId, type, data)
            return
        remain = BOSS_ATK_COOLDOWN - (now_ms() - pet.get("lastBossAtk", 0)) // 1000
        if remain > 0:
            self.sendWarning(f"{pet['name']} cần hồi sức, đợi {int(remain)}s nữa mới đánh boss tiếp được.", threadId, type, data)
            return
        boss = ensure_boss(store)
        stt = full_stats(pet)
        if boss["hp"] <= 0:
            remain_boss = max(0, (boss.get("nextSpawnAt", 0) - now_ms()) // 1000)
            self.sendWarning(f"💤 {boss['name']} đã bị hạ, đang hồi sinh... còn {int(remain_boss)}s nữa.", threadId, type, data)
            return
        if pet["hp"] <= 0:
            self.sendError(f"{pet['name']} đã kiệt sức (0 HP)! Dùng {prefix}pet hoimau để hồi sinh trước (tốn {fmt_num(REVIVE_COST_XU)} xu).", threadId, type, data)
            return
        lines = ["⚔️ TẤN CÔNG BOSS! ⚔️", "━━━━━━━━━━━━━━"]
        is_crit = random.random() * 100 < stt["crit"]
        dmg = int(stt["atk"] * random.uniform(0.8, 1.3) * (1.8 if is_crit else 1.0))
        boss["hp"] = max(0, boss["hp"] - dmg)
        boss["contributors"][uid] = boss["contributors"].get(uid, 0) + dmg
        lines.append(f"{get_display_name(pet)} tấn công 👹 {boss['name']}!")
        lines.append(f"💥 Gây {fmt_num(dmg)} sát thương!" + (" (CHÍ MẠNG!)" if is_crit else ""))
        pet_died = False
        if boss["hp"] > 0:
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"👹 {boss['name']} nổi giận phản công!")
            boss_dmg = int(stt["hpMax"] * random.uniform(*WORLD_BOSS_ATK_PCT))
            pet["hp"] = max(0, pet["hp"] - boss_dmg)
            lines.append(f"💢 Boss gây {fmt_num(boss_dmg)} sát thương lên {get_display_name(pet)}!")
            lines.append(f"❤️ {get_display_name(pet)} còn {fmt_num(pet['hp'])}/{fmt_num(stt['hpMax'])} HP")
            if pet["hp"] <= 0:
                pet_died = True
                lines.append(f"💀 {pet['name']} đã kiệt sức và gục ngã trước {boss['name']}!")
        pet["lastBossAtk"] = now_ms()
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👹 {boss['name']} còn {fmt_num(boss['hp'])}/{fmt_num(boss['maxHp'])} HP")
        if pet_died:
            lines.append(f"⚠️ Dùng {prefix}pet hoimau để hồi sinh (tốn {fmt_num(REVIVE_COST_XU)} xu).")
        if boss["hp"] <= 0:
            total_dmg = sum(boss["contributors"].values()) or 1
            reward_pool_coin = max(1_000_000, boss["maxHp"] // 20)
            reward_pool_exp = max(500, boss["maxHp"] // 200000)
            for c_uid, c_dmg in boss["contributors"].items():
                share = c_dmg / total_dmg
                c_pet = store["users"].get(c_uid)
                if not c_pet:
                    continue
                c_pet = ensure_pet_fields(c_pet)
                c_pet["coin"] += int(reward_pool_coin * share)
                add_exp(c_pet, int(reward_pool_exp * share))
                if random.random() < 0.15:
                    c_pet["inventory"]["linh-dan"] = c_pet["inventory"].get("linh-dan", 0) + 1
                store["users"][c_uid] = c_pet
            n_participants = len(boss["contributors"])
            boss["kills"] += 1
            boss["hp"] = 0
            boss["nextSpawnAt"] = now_ms() + BOSS_RESPAWN_COOLDOWN_SEC * 1000
            boss["contributors"] = {}
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"🏆 {boss['name']} ĐÃ BỊ TIÊU DIỆT! ({n_participants} người tham gia)")
            lines.append("💰 Đã chia thưởng theo % sát thương đóng góp (mỗi người có 15% rớt thêm Linh Đan).")
            lines.append(f"⏳ Boss sẽ hồi sinh sau {BOSS_RESPAWN_COOLDOWN_SEC // 60} phút nữa.")
        store["worldBoss"] = boss
        store["users"][uid] = pet
        bump_event_quest(store, uid, "boss")
        save_data(store)
        self.sendSuccess("\n".join(lines), threadId, type, data)
        return
    if sub == "pk":
        mentions = extractUids(data)
        if not mentions:
            self.sendError(f"Cú pháp: {prefix}pet pk @tag người chơi bạn muốn đấu.", threadId, type, data)
            return
        opp_id = str(mentions[0])
        if opp_id == uid:
            self.sendError("Không thể tự đấu với chính mình!", threadId, type, data)
            return
        opp_pet = store["users"].get(opp_id)
        if not opp_pet:
            self.sendError("Người này chưa có pet để đấu.", threadId, type, data)
            return
        opp_pet = ensure_pet_fields(opp_pet)
        name_a = get_display_name(pet)
        name_b = get_display_name(opp_pet)
        log, winner = simulate_pk(pet, opp_pet, pet["name"], opp_pet["name"])
        if winner == "a":
            pet["wins"] += 1
            opp_pet["losses"] += 1
            reward = random.randint(30, 60)
            pet["coin"] += reward
            result_line = f"🏆 {pet['name']} CHIẾN THẮNG! (+{reward} xu)"
        elif winner == "b":
            opp_pet["wins"] += 1
            pet["losses"] += 1
            result_line = f"💀 {pet['name']} đã thua trận này."
        else:
            result_line = "🤝 Hòa! Cả hai đều kiệt sức."
        store["users"][uid] = pet
        store["users"][opp_id] = opp_pet
        bump_event_quest(store, uid, "pk")
        save_data(store)
        shown_log = log[:8] + (["...", f"(còn {len(log) - 8} vòng nữa)"] if len(log) > 8 else [])
        text = (
            f"⚔️ PK: {name_a} vs {name_b}\n"
            "━━━━━━━━━━━━━━\n" +
            "\n".join(shown_log) +
            "\n━━━━━━━━━━━━━━\n" +
            result_line
        )
        self.replyMessage(Message(text=text), data, threadId, type)
        return
    self.replyMessageStyle(build_help_text(prefix), data, threadId, type, color="yl", title="WARNING", userId=userId)
dependencies = {
    "name":        "pet",
    "permission":  0,
    "cooldown":    2,
    "description": "PET ĐẠI CHIẾNi",
    "alias":       [],
    "main":        petCommand,
}