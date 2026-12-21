from app.core.index import *
import os
import sys as _sys
import json
import time
import random
import threading
des = {
    'version': "1.0.0",
    'credits': "taipham",
    'description': "CÁ ĐẠI CHIẾN - nuôi & PK cá câu được từ CÂU CÁ VẠN GIỚI",
    'category': "Game",
}
_CD_DIR = os.path.dirname(os.path.abspath(__file__))
if _CD_DIR not in _sys.path:
    _sys.path.insert(0, _CD_DIR)
try:
    import cauca as _cc
    _CD_IMPORT_ERROR = None
except Exception as _e:
    print(f"[CaDaiChien] import cauca.py lỗi: {_e}")
    _CD_IMPORT_ERROR = f"{type(_e).__name__}: {_e}"
    _cc = None
DATA_DIR = "data/cadaichien"
DIV = "━━━━━━━━━━━━━━"
MAX_LEVEL = 100
MAX_STORAGE = 5
BOAT_ALIAS_NOTE = None
def _cd_prefix(self):
    px = getattr(self, "prefix", None) or getattr(self, "PREFIX", None) or ","
    return f"{px}ca"
def now_ms():
    return int(time.time() * 1000)
def fmt_num(n):
    try:
        return f"{int(n):,}".replace(",", ".")
    except Exception:
        return str(n)
def gen_id():
    return "".join(random.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(5))
_cd_locks = {}
_cd_locks_guard = threading.Lock()
def _cd_lock(uid):
    with _cd_locks_guard:
        if uid not in _cd_locks:
            _cd_locks[uid] = threading.Lock()
        return _cd_locks[uid]
def _cd_path(uid):
    return os.path.join(DATA_DIR, f"{uid}.json")
def _cd_new_store():
    return {"active": None, "storage": [], "food": {}}
def _cd_load(uid):
    lock = _cd_lock(uid)
    with lock:
        path = _cd_path(uid)
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            d = _cd_new_store()
        d.setdefault("active", None)
        d.setdefault("storage", [])
        d.setdefault("food", {})
        return d
def _cd_save(uid, d):
    lock = _cd_lock(uid)
    with lock:
        path = _cd_path(uid)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
def ensure_fighter_fields(f):
    f.setdefault("id", gen_id())
    f.setdefault("level", 1)
    f.setdefault("exp", 0)
    f.setdefault("hp", 100)
    f.setdefault("wins", 0)
    f.setdefault("losses", 0)
    f.setdefault("inventory", {})
    f.setdefault("mutation", None)
    f.setdefault("lastFeed", 0)
    return f
RARITY_FIGHT_MULT = {
    "thuong":     1.0,
    "dacbiet":    1.2,
    "hiem":       1.45,
    "cuchiem":    1.8,
    "huyenthoai": 2.3,
}
def _species_fish(fish_id):
    if _cc is None:
        return None
    return _cc._cc_fish_by_id(fish_id)
def _species_rarity_mult(fish_id):
    fish = _species_fish(fish_id)
    if not fish:
        return 1.0
    return RARITY_FIGHT_MULT.get(fish.get("rarity", "thuong"), 1.0)
def _rarity_label(rarity):
    if _cc is None:
        return rarity
    meta = _cc.RARITY_META.get(rarity)
    return meta["label"] if meta else rarity
def _rarity_emoji(rarity):
    if _cc is None:
        return ""
    meta = _cc.RARITY_META.get(rarity)
    return meta["emoji"] if meta else ""
MUTATION_DB = {
    "vay-bac": {
        "label": "Vảy Bạc", "icon": "⚪", "weight": 50,
        "mult": {"atk": 1.10, "def": 1.10, "hp": 1.05, "spd": 1.0, "crit": 1.0},
        "desc": "Lớp vảy ánh bạc nhẹ, tăng nhẹ công/thủ.",
    },
    "vay-vang": {
        "label": "Vảy Vàng", "icon": "🟡", "weight": 25,
        "mult": {"atk": 1.20, "def": 1.15, "hp": 1.15, "spd": 1.05, "crit": 1.0},
        "desc": "Vảy ánh kim, toàn thân cứng cáp hơn hẳn.",
    },
    "mang-tia-chop": {
        "label": "Màng Tia Chớp", "icon": "⚡", "weight": 12,
        "mult": {"atk": 1.15, "def": 1.0, "hp": 1.0, "spd": 1.5, "crit": 1.1},
        "desc": "Vây phóng điện, tốc độ bơi/tấn công vượt trội.",
    },
    "mat-ngoc-tim": {
        "label": "Mắt Ngọc Tím", "icon": "🟣", "weight": 8,
        "mult": {"atk": 1.15, "def": 1.05, "hp": 1.05, "spd": 1.05, "crit": 1.35},
        "desc": "Đôi mắt tinh tường, ra đòn hiểm ác hơn.",
    },
    "than-cau-vong": {
        "label": "Thân Cầu Vồng", "icon": "🌈", "weight": 4,
        "mult": {"atk": 1.40, "def": 1.30, "hp": 1.30, "spd": 1.20, "crit": 1.15},
        "desc": "Toàn thân ánh cầu vồng huyền ảo, sức mạnh vượt bậc.",
    },
    "long-toc-huyen-thoai": {
        "label": "Long Tộc Huyền Thoại", "icon": "🐲", "weight": 1,
        "mult": {"atk": 1.60, "def": 1.50, "hp": 1.50, "spd": 1.30, "crit": 1.40},
        "desc": "Đột biến tối thượng — mang huyết mạch Long Tộc.",
    },
}
def _mutation_roll():
    ids = list(MUTATION_DB.keys())
    weights = [MUTATION_DB[i]["weight"] for i in ids]
    return random.choices(ids, weights=weights, k=1)[0]
def _mutation_mult(fighter, stat):
    m = fighter.get("mutation")
    if not m or m not in MUTATION_DB:
        return 1.0
    return MUTATION_DB[m]["mult"].get(stat, 1.0)
FOOD_SHOP = {
    "cam-ca":         {"label": "🌾 Cám Cá",              "price": 20,     "type": "food",     "exp": 3},
    "trun-chi":       {"label": "🪱 Trùn Chỉ",             "price": 50,     "type": "food",     "exp": 6},
    "tom-kho":        {"label": "🍤 Tôm Khô",              "price": 150,    "type": "food",     "exp": 15, "hp": 15},
    "rong-bien-than": {"label": "🌿 Rong Biển Thần",       "price": 500,    "type": "food",     "exp": 40, "hp": 40},
    "thuoc-hoi-ca":   {"label": "💊 Thuốc Hồi Máu Cá",     "price": 300,    "type": "heal",     "hp": 100},
    "ngoc-linh-ca":   {"label": "🔮 Ngọc Linh Cá",         "price": 5_000,  "type": "expboost", "exp": 150},
    "moi-dot-bien":   {"label": "☢️ Mồi Đột Biến",         "price": 20_000, "type": "mutation", "exp": 20, "mutate_pct": 8},
    "tinh-the-dot-bien": {"label": "🧬 Tinh Thể Đột Biến Cao Cấp", "price": 150_000, "type": "mutation", "exp": 50, "mutate_pct": 25},
}
FOOD_ORDER = list(FOOD_SHOP.keys())
def _cd_resolve_food(token):
    if not token:
        return None
    token = token.lower().strip()
    if token in FOOD_SHOP:
        return token
    for i, k in enumerate(FOOD_ORDER, start=1):
        if token == f"food{i}" or token == str(i):
            return k
    return token if token in FOOD_SHOP else None
def exp_needed(level):
    return level * 80
def base_stats(level):
    hp_max = 80 + (level - 1) * 18
    atk = 8 + (level - 1) * 1.8
    defense = 4 + (level - 1) * 0.9
    spd = 5 + (level - 1) * 0.4
    crit = min(55.0, 4 + (level - 1) * 0.2)
    return hp_max, atk, defense, spd, crit
def full_stats(fighter):
    hp_max, atk, defense, spd, crit = base_stats(fighter["level"])
    rmult = _species_rarity_mult(fighter["fish_id"])
    kg = fighter.get("kg", 1.0) or 1.0
    kg_mult = 1 + min(0.6, kg / 150.0)
    def m(stat):
        return _mutation_mult(fighter, stat)
    result = {
        "hpMax": int(hp_max * rmult * kg_mult * m("hp")),
        "atk":   int(atk * rmult * kg_mult * m("atk")),
        "def":   int(defense * rmult * kg_mult * m("def")),
        "spd":   round(spd * rmult * m("spd"), 1),
        "crit":  round(min(85.0, crit * m("crit")), 1),
        "acc":   round(min(98.0, 85 + (fighter["level"] - 1) * 0.15), 1),
        "eva":   round(min(35.0, (fighter["level"] - 1) * 0.1), 1),
    }
    return result
def add_exp(fighter, amount):
    if fighter["level"] >= MAX_LEVEL:
        return 0
    fighter["exp"] += amount
    ups = 0
    while fighter["level"] < MAX_LEVEL and fighter["exp"] >= exp_needed(fighter["level"]):
        fighter["exp"] -= exp_needed(fighter["level"])
        fighter["level"] += 1
        ups += 1
    if fighter["level"] >= MAX_LEVEL:
        fighter["level"] = MAX_LEVEL
        fighter["exp"] = 0
    stt = full_stats(fighter)
    fighter["hp"] = stt["hpMax"] if ups else min(fighter["hp"], stt["hpMax"])
    return ups
def display_name(fighter):
    fish = _species_fish(fighter["fish_id"])
    base = fish["name"] if fish else fighter["fish_id"]
    emoji = fish.get("emoji", "🐟") if fish else "🐟"
    rarity = fish.get("rarity") if fish else "thuong"
    txt = f"{emoji} {base} ({_rarity_label(rarity)})"
    if fighter.get("mutation"):
        mu = MUTATION_DB.get(fighter["mutation"])
        if mu:
            txt += f" ✦ Đột Biến {mu['icon']} {mu['label']}"
    return txt
def hp_bar(hp, hp_max, length=10):
    ratio = 0 if hp_max <= 0 else max(0, min(1, hp / hp_max))
    filled = int(round(ratio * length))
    return "[" + "▓" * filled + "░" * (length - filled) + "]"
def simulate_pk(fa, fb, name_a, name_b, max_rounds=20):
    stt_a, stt_b = full_stats(fa), full_stats(fb)
    hp_a, hp_b = stt_a["hpMax"], stt_b["hpMax"]
    order = [("a", stt_a, stt_b), ("b", stt_b, stt_a)]
    order.sort(key=lambda x: x[1]["spd"], reverse=True)
    log = []
    for rnd in range(1, max_rounds + 1):
        for side, atk_stt, def_stt in order:
            if hp_a <= 0 or hp_b <= 0:
                break
            atk_name = name_a if side == "a" else name_b
            def_name = name_b if side == "a" else name_a
            hit_chance = max(10.0, min(97.0, atk_stt["acc"] - def_stt["eva"]))
            if random.random() * 100 > hit_chance:
                log.append(f"Hiệp {rnd}: {def_name} lượn né được đòn của {atk_name}!")
                continue
            is_crit = random.random() * 100 < atk_stt["crit"]
            raw = atk_stt["atk"] * random.uniform(0.85, 1.2) * (1.6 if is_crit else 1.0)
            dmg = max(1, int(raw - def_stt["def"] * 0.4))
            if side == "a":
                hp_b = max(0, hp_b - dmg)
            else:
                hp_a = max(0, hp_a - dmg)
            tag = " (CHÍ MẠNG!)" if is_crit else ""
            log.append(f"Hiệp {rnd}: {atk_name} cắn/húc {def_name} gây {fmt_num(dmg)} sát thương{tag}!")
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
def _take_fish_from_cauca_bag(cc_player, fish_id):
    entry = cc_player["bag"].get(fish_id)
    if not entry or entry.get("qty", 0) <= 0:
        return None
    qty = entry["qty"]
    total_kg = entry.get("kg", 0.0)
    avg_kg = round(total_kg / qty, 1) if qty else 1.0
    entry["qty"] -= 1
    entry["kg"] = round(max(0.0, total_kg - avg_kg), 1)
    if entry["qty"] <= 0:
        del cc_player["bag"][fish_id]
    return avg_kg
def _return_fish_to_cauca_bag(cc_player, fish_id, kg):
    entry = cc_player["bag"].setdefault(fish_id, {"qty": 0, "kg": 0.0})
    entry["qty"] += 1
    entry["kg"] = round(entry.get("kg", 0.0) + kg, 1)
def build_help_text(prefix):
    return (
        "🐠 CÁ ĐẠI CHIẾN 🐠\n"
        f"{DIV}\n"
        f"📌 Cá phải CÂU trước ở ,cc (start/stop) rồi mới nhập ngũ được!\n"
        f"• {prefix} start <id/alias cá trong túi câu> - Nhập ngũ 1 cá làm cá chiến đấu\n"
        f"• {prefix} info - Xem thông tin cá đang chiến đấu\n"
        f"• {prefix} inv - Xem túi riêng của cá (đồ ăn nó đang giữ)\n"
        f"• {prefix} bag - Xem cá đã nhập ngũ + cá còn trong túi câu (có thể nhập ngũ)\n"
        f"• {prefix} shop - Cửa hàng đồ ăn cho cá\n"
        f"• {prefix} buy <mã đồ ăn> [sl] - Mua đồ ăn (trừ FishCoin), vào thẳng túi cá\n"
        f"• {prefix} an <mã đồ ăn> [sl] - Cho cá ăn (exp/hồi máu/cơ hội đột biến)\n"
        f"• {prefix} dotbien - Xem sổ tay Đột Biến\n"
        f"• {prefix} pk @người chơi - Đấu cá với người khác\n"
        f"• {prefix} release - Thả cá đang chiến đấu về lại túi câu cá\n"
        f"{DIV}\n"
        "💡 Đột biến thay cho 'thí nghiệm' của Pet: cho ăn Mồi/Tinh Thể Đột Biến\n"
        "   để có cơ hội biến cá thành dạng mạnh hơn hẳn, KHÔNG mất cấp khi thất bại."
    )
def build_shop_text():
    lines = ["🏪 SHOP ĐỒ ĂN CHO CÁ", DIV]
    for i, key in enumerate(FOOD_ORDER, start=1):
        it = FOOD_SHOP[key]
        effs = []
        if it.get("exp"):
            effs.append(f"+{it['exp']} exp")
        if it.get("hp"):
            effs.append(f"hồi {it['hp']} HP" if it["type"] == "heal" else f"+{it['hp']} HP tối đa tức thời")
        if it.get("mutate_pct"):
            effs.append(f"{it['mutate_pct']}% cơ hội Đột Biến")
        lines.append(f"{i}. {it['label']} - {fmt_num(it['price'])} FishCoin")
        lines.append(f"   ✦ {', '.join(effs)}")
        lines.append(f"   📌 mã: {key}")
    lines.append(DIV)
    lines.append("Mua: ,ca buy <mã> [số lượng] — Cho ăn: ,ca an <mã> [số lượng]")
    return "\n".join(lines)
def build_mutation_text(fighter=None):
    lines = ["🧬 SỔ TAY ĐỘT BIẾN", DIV]
    for key, mu in sorted(MUTATION_DB.items(), key=lambda kv: kv[1]["weight"], reverse=True):
        lines.append(f"{mu['icon']} {mu['label']} (~{mu['weight']}% trên tổng số lần trúng)")
        lines.append(f"   {mu['desc']}")
    lines.append(DIV)
    if fighter is not None:
        if fighter.get("mutation"):
            mu = MUTATION_DB[fighter["mutation"]]
            lines.append(f"Cá của bạn hiện đã đột biến: {mu['icon']} {mu['label']}")
        else:
            lines.append("Cá của bạn CHƯA đột biến — cho ăn Mồi/Tinh Thể Đột Biến để thử vận may!")
    return "\n".join(lines)
def build_info_text(fighter):
    stt = full_stats(fighter)
    lines = [
        f"🐠 {display_name(fighter)}",
        DIV,
        f"⭐ Cấp: {fighter['level']}/{MAX_LEVEL}  (EXP {fighter['exp']}/{exp_needed(fighter['level'])})",
        f"❤️ HP: {fighter['hp']}/{stt['hpMax']}  {hp_bar(fighter['hp'], stt['hpMax'])}",
        f"⚔️ ATK: {fmt_num(stt['atk'])}   🛡️ DEF: {fmt_num(stt['def'])}",
        f"🏃 SPD: {stt['spd']}   💥 CRIT: {stt['crit']}%",
        f"⚖️ Cân nặng: {fighter.get('kg', 0)} kg",
        f"🏆 Thắng/Thua: {fighter['wins']}/{fighter['losses']}",
    ]
    return "\n".join(lines)
def build_bag_text(self, uid, store, cc_player, prefix):
    lines = ["🎒 TÚI CÁ ĐẠI CHIẾN", DIV, "— Đã nhập ngũ —"]
    active = store.get("active")
    if active:
        lines.append(f"⭐ [Đang chiến đấu] {display_name(active)} · Lv.{active['level']}")
    for i, f in enumerate(store.get("storage", []), start=1):
        lines.append(f"{i}. {display_name(f)} · Lv.{f['level']}")
    if not active and not store.get("storage"):
        lines.append("(chưa có cá nào nhập ngũ)")
    lines.append("")
    lines.append("— Cá trong túi câu (,cc bag) có thể nhập ngũ —")
    bag = cc_player.get("bag", {}) if cc_player else {}
    if not bag:
        lines.append("(túi câu trống — đi câu ở ,cc start)")
    else:
        for fish_id, entry in bag.items():
            fish = _species_fish(fish_id)
            if not fish:
                continue
            alias = _cc._cc_fish_short_id(fish_id) if _cc else fish_id
            lines.append(f"{_rarity_emoji(fish['rarity'])} {fish['name']} x{entry['qty']} ({entry['kg']}kg) — nhập ngũ: {prefix} start {alias}")
    return "\n".join(lines)
def cmd_start(self, data, userId, threadId, type, args):
    uid = str(userId)
    if _cc is None:
        self.sendError("Module cauca.py chưa sẵn sàng (lỗi import).", threadId, type, data)
        return
    cc_player = _cc._cc_get_player(self, userId)
    store = _cd_load(uid)
    if not args:
        self.sendError(f"Cú pháp: {_cd_prefix(self)} start <id/alias cá trong túi câu>. Xem: {_cd_prefix(self)} bag", threadId, type, data)
        return
    token = args[0].lower()
    fish = _cc._cc_resolve_fish_token(token)
    if not fish:
        self.sendError(f"Không nhận ra cá '{token}'. Xem túi câu bằng {_cd_prefix(self)} bag.", threadId, type, data)
        return
    if store.get("active"):
        if len(store.get("storage", [])) >= MAX_STORAGE:
            self.sendError(f"Kho cá chiến đấu đã đầy ({MAX_STORAGE} con). Hãy release bớt hoặc PK để rèn luyện.", threadId, type, data)
            return
    avg_kg = _take_fish_from_cauca_bag(cc_player, fish["id"])
    if avg_kg is None:
        self.sendError(f"Bạn không có {fish['name']} trong túi câu để nhập ngũ. Đi câu ở ,cc trước đã!", threadId, type, data)
        return
    fighter = ensure_fighter_fields({"fish_id": fish["id"], "kg": avg_kg})
    stt = full_stats(fighter)
    fighter["hp"] = stt["hpMax"]
    if store.get("active"):
        store.setdefault("storage", []).append(store["active"])
    store["active"] = fighter
    _cd_save(uid, store)
    _cc._cc_save(uid, cc_player)
    self.sendSuccess(
        f"🎖️ {display_name(fighter)} ({avg_kg}kg) đã nhập ngũ Cá Đại Chiến, sẵn sàng PK!",
        threadId, type, data
    )
def cmd_info(self, data, userId, threadId, type, args):
    uid = str(userId)
    store = _cd_load(uid)
    fighter = store.get("active")
    if not fighter:
        self.sendError(f"Bạn chưa có cá chiến đấu nào. Dùng {_cd_prefix(self)} start <cá> để nhập ngũ.", threadId, type, data)
        return
    fighter = ensure_fighter_fields(fighter)
    self.replyMessageStyle(build_info_text(fighter), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
def cmd_inv(self, data, userId, threadId, type, args):
    uid = str(userId)
    store = _cd_load(uid)
    fighter = store.get("active")
    if not fighter:
        self.sendError(f"Bạn chưa có cá chiến đấu nào. Dùng {_cd_prefix(self)} start <cá> để nhập ngũ.", threadId, type, data)
        return
    fighter = ensure_fighter_fields(fighter)
    lines = [f"🎒 Túi riêng của {display_name(fighter)}", DIV]
    inv = fighter.get("inventory", {})
    if not inv:
        lines.append(f"(túi trống — mua đồ ăn bằng {_cd_prefix(self)} buy <mã>)")
    else:
        for key, qty in inv.items():
            it = FOOD_SHOP.get(key)
            label = it["label"] if it else key
            lines.append(f"- {label} x{qty}")
    self.replyMessageStyle("\n".join(lines), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
def cmd_bag(self, data, userId, threadId, type, args):
    uid = str(userId)
    store = _cd_load(uid)
    cc_player = _cc._cc_get_player(self, userId) if _cc else None
    text = build_bag_text(self, uid, store, cc_player, _cd_prefix(self))
    self.replyMessageStyle(text, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
def cmd_shop(self, data, userId, threadId, type, args):
    self.replyMessageStyle(build_shop_text(), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
def cmd_buy(self, data, userId, threadId, type, args):
    uid = str(userId)
    if _cc is None:
        self.sendError("Module cauca.py chưa sẵn sàng (lỗi import).", threadId, type, data)
        return
    store = _cd_load(uid)
    fighter = store.get("active")
    if not fighter:
        self.sendError(f"Bạn chưa có cá chiến đấu nào để nhận đồ ăn. Dùng {_cd_prefix(self)} start <cá> trước.", threadId, type, data)
        return
    fighter = ensure_fighter_fields(fighter)
    if not args:
        self.sendError(f"Cú pháp: {_cd_prefix(self)} buy <mã đồ ăn> [số lượng]. Xem shop: {_cd_prefix(self)} shop", threadId, type, data)
        return
    key = _cd_resolve_food(args[0])
    item = FOOD_SHOP.get(key)
    if not item:
        self.sendError(f"Không có đồ ăn '{args[0]}' trong shop. Xem: {_cd_prefix(self)} shop", threadId, type, data)
        return
    qty = 1
    if len(args) > 1 and args[1].isdigit():
        qty = max(1, int(args[1]))
    cc_player = _cc._cc_get_player(self, userId)
    cost = item["price"] * qty
    if cc_player.get("fishcoin", 0) < cost:
        self.sendError(f"Không đủ FishCoin! Cần {fmt_num(cost)}, hiện có {fmt_num(cc_player.get('fishcoin', 0))}.", threadId, type, data)
        return
    cc_player["fishcoin"] -= cost
    fighter["inventory"][key] = fighter["inventory"].get(key, 0) + qty
    store["active"] = fighter
    _cc._cc_save(uid, cc_player)
    _cd_save(uid, store)
    self.sendSuccess(f"Đã mua {qty} {item['label']} (-{fmt_num(cost)} FishCoin), đã vào túi của {display_name(fighter)}.", threadId, type, data)
def cmd_an(self, data, userId, threadId, type, args):
    uid = str(userId)
    store = _cd_load(uid)
    fighter = store.get("active")
    if not fighter:
        self.sendError(f"Bạn chưa có cá chiến đấu nào. Dùng {_cd_prefix(self)} start <cá> để nhập ngũ.", threadId, type, data)
        return
    fighter = ensure_fighter_fields(fighter)
    if not args:
        self.sendError(f"Cú pháp: {_cd_prefix(self)} an <mã đồ ăn> [số lượng]. Xem túi: {_cd_prefix(self)} inv", threadId, type, data)
        return
    key = _cd_resolve_food(args[0])
    item = FOOD_SHOP.get(key)
    if not item:
        self.sendError(f"'{args[0]}' không phải đồ ăn hợp lệ.", threadId, type, data)
        return
    qty = 1
    if len(args) > 1 and args[1].isdigit():
        qty = max(1, int(args[1]))
    have = fighter["inventory"].get(key, 0)
    if have < qty:
        self.sendError(f"Không đủ {item['label']} trong túi cá (có {have}, cần {qty}). Mua thêm: {_cd_prefix(self)} buy {key}", threadId, type, data)
        return
    fighter["inventory"][key] -= qty
    if fighter["inventory"][key] <= 0:
        del fighter["inventory"][key]
    result_lines = []
    stt = full_stats(fighter)
    if item.get("exp"):
        gained = item["exp"] * qty
        ups = add_exp(fighter, gained)
        result_lines.append(f"✨ EXP +{gained}")
        if ups:
            result_lines.append(f"🎉 Lên {ups} cấp! Hiện Lv.{fighter['level']}")
    if item["type"] == "heal" and item.get("hp"):
        gained_hp = item["hp"] * qty
        fighter["hp"] = min(stt["hpMax"], fighter["hp"] + gained_hp)
        result_lines.append(f"❤️ Hồi {gained_hp} HP (hiện {fighter['hp']}/{stt['hpMax']})")
    elif item.get("hp"):
        fighter["hp"] = min(stt["hpMax"], fighter["hp"] + item["hp"])
    if item["type"] == "mutation":
        if fighter.get("mutation"):
            result_lines.append("🧬 Cá đã đột biến rồi, mồi đột biến chỉ còn tác dụng bồi bổ EXP.")
        else:
            pct = item.get("mutate_pct", 0) * qty
            roll = random.random() * 100
            if roll < pct:
                new_mu = _mutation_roll()
                fighter["mutation"] = new_mu
                mu = MUTATION_DB[new_mu]
                result_lines.append(f"🧬✨ ĐỘT BIẾN THÀNH CÔNG! {display_name(fighter)}")
                result_lines.append(f"   → {mu['icon']} {mu['label']}: {mu['desc']}")
            else:
                result_lines.append("🧬 Chưa đột biến lần này, thử lại sau nhé (không mất gì khác ngoài đồ ăn).")
    fighter["lastFeed"] = now_ms()
    store["active"] = fighter
    _cd_save(uid, store)
    self.sendSuccess(f"{display_name(fighter)} đã ăn {qty} {item['label']}!\n" + "\n".join(result_lines), threadId, type, data)
def cmd_dotbien(self, data, userId, threadId, type, args):
    uid = str(userId)
    store = _cd_load(uid)
    fighter = store.get("active")
    text = build_mutation_text(ensure_fighter_fields(fighter) if fighter else None)
    self.replyMessageStyle(text, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
def cmd_pk(self, data, userId, threadId, type, args):
    uid = str(userId)
    mentions = extractUids(data)
    if not mentions:
        self.sendError(f"Cú pháp: {_cd_prefix(self)} pk @tag người chơi bạn muốn đấu.", threadId, type, data)
        return
    opp_id = str(mentions[0])
    if opp_id == uid:
        self.sendError("Không thể tự đấu với chính mình!", threadId, type, data)
        return
    store = _cd_load(uid)
    fighter = store.get("active")
    if not fighter:
        self.sendError(f"Bạn chưa có cá chiến đấu nào. Dùng {_cd_prefix(self)} start <cá> để nhập ngũ.", threadId, type, data)
        return
    fighter = ensure_fighter_fields(fighter)
    opp_store = _cd_load(opp_id)
    opp_fighter = opp_store.get("active")
    if not opp_fighter:
        self.sendError("Người này chưa có cá chiến đấu để đấu.", threadId, type, data)
        return
    opp_fighter = ensure_fighter_fields(opp_fighter)
    name_a, name_b = display_name(fighter), display_name(opp_fighter)
    log, winner = simulate_pk(fighter, opp_fighter, name_a, name_b)
    if winner == "a":
        fighter["wins"] += 1
        opp_fighter["losses"] += 1
        result_line = f"🏆 {name_a} CHIẾN THẮNG!"
    elif winner == "b":
        opp_fighter["wins"] += 1
        fighter["losses"] += 1
        result_line = f"💀 {name_a} đã thua trận này."
    else:
        result_line = "🤝 Hòa! Cả hai đều kiệt sức."
    store["active"] = fighter
    opp_store["active"] = opp_fighter
    _cd_save(uid, store)
    _cd_save(opp_id, opp_store)
    shown_log = log[:8] + (["...", f"(còn {len(log) - 8} hiệp nữa)"] if len(log) > 8 else [])
    text = (
        f"⚔️ PK CÁ: {name_a} vs {name_b}\n{DIV}\n" +
        "\n".join(shown_log) +
        f"\n{DIV}\n{result_line}"
    )
    self.replyMessage(Message(text=text), data, threadId, type)
def cmd_release(self, data, userId, threadId, type, args):
    uid = str(userId)
    if _cc is None:
        self.sendError("Module cauca.py chưa sẵn sàng (lỗi import).", threadId, type, data)
        return
    store = _cd_load(uid)
    fighter = store.get("active")
    if not fighter:
        self.sendError("Bạn không có cá chiến đấu nào đang active để thả.", threadId, type, data)
        return
    fighter = ensure_fighter_fields(fighter)
    cc_player = _cc._cc_get_player(self, userId)
    _return_fish_to_cauca_bag(cc_player, fighter["fish_id"], fighter.get("kg", 1.0))
    _cc._cc_save(uid, cc_player)
    storage = store.get("storage", [])
    store["active"] = storage.pop(0) if storage else None
    store["storage"] = storage
    _cd_save(uid, store)
    self.sendSuccess(f"Đã thả {display_name(fighter)} về lại túi câu cá (,cc bag).", threadId, type, data)
_CD_COMMANDS = {
    "start": cmd_start, "nhapngu": cmd_start,
    "info": cmd_info,
    "inv": cmd_inv, "tui": cmd_inv,
    "bag": cmd_bag,
    "shop": cmd_shop,
    "buy": cmd_buy, "mua": cmd_buy,
    "an": cmd_an, "feed": cmd_an, "choan": cmd_an,
    "dotbien": cmd_dotbien, "mutation": cmd_dotbien,
    "pk": cmd_pk,
    "release": cmd_release, "tha": cmd_release,
}
def cd_dispatch(self, data, userId, threadId, type, args):
    sub = args[0].lower() if args else ""
    rest = args[1:] if args else []
    if not sub or sub in ("help", "menu"):
        self.replyMessageStyle(build_help_text(_cd_prefix(self)), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    handler = _CD_COMMANDS.get(sub)
    if handler:
        handler(self, data, userId, threadId, type, rest)
        return
    self.sendError(f"Không tìm thấy lệnh '{sub}'. Gõ {_cd_prefix(self)} để xem hướng dẫn.", threadId, type, data)
def caCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:] if len(parts) > 1 else []
    try:
        cd_dispatch(self, data, userId, threadId, type, args)
    except Exception as e:
        print(f"[CaDaiChien] caCommand lỗi: {e}")
        try:
            self.sendError(f"Đã có lỗi xảy ra, thử lại sau: {e}", threadId, type, data)
        except Exception:
            pass
dependencies = {
    "name": "cadaichien",
    "permission": PermissionLevel.USER.value,
    "cooldown": 2,
    "description": "Cá Đại Chiến - nuôi & PK cá câu được",
    "alias": ["ca"],
    "main": caCommand,
}