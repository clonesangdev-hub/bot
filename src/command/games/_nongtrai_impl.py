\
\
\
\
\
import time, json, os, threading
from app.core.index import *
from src.command.games.game_db import (
    get_player, update_balance, is_banned, need_register,
    fmt, parse_amount, get_balance,
)
_LOCK     = threading.RLock()
_DB_PATH  = "data/game/nongtrai.json"
CROPS = {
    "lua":    {"name":"Lúa",       "icon":"🌾", "seed_price":5_000,   "grow_time":60,    "sell_price":15_000,  "exp":1},
    "ngo":    {"name":"Ngô",       "icon":"🌽", "seed_price":8_000,   "grow_time":120,   "sell_price":28_000,  "exp":2},
    "cathua": {"name":"Cà Chua",   "icon":"🍅", "seed_price":12_000,  "grow_time":180,   "sell_price":45_000,  "exp":3},
    "duahau": {"name":"Dưa Hấu",   "icon":"🍉", "seed_price":20_000,  "grow_time":360,   "sell_price":90_000,  "exp":5},
    "carot":  {"name":"Cà Rốt",    "icon":"🥕", "seed_price":10_000,  "grow_time":150,   "sell_price":38_000,  "exp":2},
    "khoaitay":{"name":"Khoai Tây","icon":"🥔", "seed_price":15_000,  "grow_time":240,   "sell_price":65_000,  "exp":4},
    "dau":    {"name":"Đậu",       "icon":"🫘", "seed_price":7_000,   "grow_time":100,   "sell_price":22_000,  "exp":2},
    "ot":     {"name":"Ớt",        "icon":"🌶️", "seed_price":18_000,  "grow_time":300,   "sell_price":80_000,  "exp":4},
}
MAX_SLOTS   = 6
CROP_ALIASES = {
    "lúa":"lua","ngô":"ngo","ngo":"ngo","cà chua":"cathua","cathua":"cathua",
    "dưa hấu":"duahau","duahau":"duahau","cà rốt":"carot","carot":"carot",
    "khoai tây":"khoaitay","khoaitay":"khoaitay","đậu":"dau","dau":"dau",
    "ớt":"ot","ot":"ot",
}
def _load_farm() -> dict:
    if not os.path.exists(_DB_PATH):
        os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)
        return {}
    try:
        with open(_DB_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _save_farm(db: dict):
    os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)
    with open(_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
def _get_farm(uid: str) -> dict:
    with _LOCK:
        db = _load_farm()
        if uid not in db:
            db[uid] = {"slots": [], "bag": {}, "exp": 0, "total_harvested": 0}
            _save_farm(db)
        return db[uid].copy()
def _save_player_farm(uid: str, data: dict):
    with _LOCK:
        db = _load_farm()
        db[uid] = data
        _save_farm(db)
def _farm_map(farm: dict) -> str:
    slots = farm.get("slots", [])
    now   = time.time()
    lines = []
    for i, slot in enumerate(slots):
        crop = CROPS.get(slot["crop"], {})
        elapsed   = now - slot["planted_at"]
        grow_time = CROPS[slot["crop"]]["grow_time"]
        if elapsed >= grow_time:
            lines.append(f"  Ô {i+1}: {crop.get('icon','?')} {crop.get('name','?')} ✅ SẴN SÀNG THU HOẠCH")
        else:
            remain = int(grow_time - elapsed)
            pct    = int(elapsed / grow_time * 100)
            lines.append(f"  Ô {i+1}: {crop.get('icon','?')} {crop.get('name','?')} [{pct}%] ⏳ còn {remain}s")
    for i in range(len(slots), MAX_SLOTS):
        lines.append(f"  Ô {i+1}: 🟫 Trống")
    return "\n".join(lines)
def _bag_str(bag: dict) -> str:
    if not bag:
        return "  Túi đồ trống"
    lines = []
    for crop_id, qty in bag.items():
        c = CROPS.get(crop_id, {})
        lines.append(f"  {c.get('icon','?')} {c.get('name', crop_id)}: {qty} cái (bán được {fmt(c.get('sell_price',0)*qty)} VNĐ)")
    return "\n".join(lines)
def _crop_list_str() -> str:
    lines = []
    for cid, c in CROPS.items():
        lines.append(
            f"  {c['icon']} {c['name']} ({cid})\n"
            f"    Giống: {fmt(c['seed_price'])} | Trồng: {c['grow_time']}s | Bán: {fmt(c['sell_price'])} VNĐ"
        )
    return "\n".trois().join(lines)
def nongtraiCommand(self, message, data, userId, threadId, type):
    text   = (message.text or "").strip()
    args   = text.split()
    prefix = getattr(self, "prefix", "_")
    name   = self.userName(userId)
    uid    = str(userId)
    err = need_register(uid)
    if err:
        self.replyMessageStyle(err, data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if is_banned(uid):
        self.replyMessageStyle("❌ Tài khoản bị khóa.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    sub = args[1].lower() if len(args) > 1 else ""
    if not sub or sub == "help":
        farm = _get_farm(uid)
        bal  = get_balance(uid)
        msg = (
            f"🌾 NÔNG TRẠI — {name}\n{'─'*30}\n"
            f"💰 Số dư: {fmt(bal)} VNĐ | 🌟 EXP: {farm.get('exp',0)}\n"
            f"{'─'*30}\n"
            f"{_farm_map(farm)}\n"
            f"{'─'*30}\n"
            f"Lệnh:\n"
            f"  {prefix}ntr trong [cây] — trồng cây (mua giống)\n"
            f"  {prefix}ntr thu          — thu hoạch tất cả\n"
            f"  {prefix}ntr ban           — bán tất cả nông sản\n"
            f"  {prefix}ntr tui           — xem túi đồ\n"
            f"  {prefix}ntr caytrong      — danh sách loại cây\n"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color="yl", title="WARNING", userId=userId); return
    if sub in ("caytrong","cay","list","giong"):
        lines = []
        for cid, c in CROPS.items():
            lines.append(
                f"{c['icon']} {c['name']} — lệnh: {cid}\n"
                f"   Giống: {fmt(c['seed_price'])} | {c['grow_time']}s | Bán: {fmt(c['sell_price'])}/cái"
            )
        msg = f"🌱 DANH SÁCH CÂY TRỒNG\n{'─'*30}\n" + "\n".join(lines)
        self.replyMessage(Message(text=msg), data, threadId, type, ttl=60000); return
    if sub in ("tui","bag","mybag"):
        farm = _get_farm(uid)
        msg  = f"🎒 TÚI ĐỒ — {name}\n{'─'*30}\n{_bag_str(farm.get('bag',{}))}"
        self.replyMessage(Message(text=msg), data, threadId, type, ttl=60000); return
    if sub in ("trong","trồng","plant"):
        if len(args) < 3:
            self.replyMessageStyle(f"❌ Cú pháp: {prefix}ntr trong [tên cây]", data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
        crop_raw = " ".join(args[2:]).lower()
        crop_id  = CROP_ALIASES.get(crop_raw) or (crop_raw if crop_raw in CROPS else None)
        if not crop_id:
            self.replyMessageStyle(f"❌ Cây không hợp lệ!\nDùng {prefix}ntr caytrong để xem danh sách.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
        crop    = CROPS[crop_id]
        balance = get_balance(uid)
        with _LOCK:
            farm = _get_farm(uid)
            if len(farm.get("slots", [])) >= MAX_SLOTS:
                self.replyMessageStyle(f"❌ Nông trại đầy! Thu hoạch trước khi trồng thêm.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
            if balance < crop["seed_price"]:
                self.replyMessageStyle(f"❌ Không đủ tiền!\nGiống {crop['name']}: {fmt(crop['seed_price'])} VNĐ\nSố dư: {fmt(balance)} VNĐ", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
            update_balance(uid, -crop["seed_price"], win=False)
            farm.setdefault("slots", []).append({
                "crop":       crop_id,
                "planted_at": time.time(),
            })
            farm["exp"] = farm.get("exp",0) + 1
            _save_player_farm(uid, farm)
        self.replyMessageStyle((
                f"🌱 Đã trồng {crop['icon']} {crop['name']}!\n"
                f"⏳ Thu hoạch sau: {crop['grow_time']}s\n"
                f"💰 Chi phí: -{fmt(crop['seed_price'])} VNĐ\n"
                f"📊 Số dư: {fmt(get_balance(uid))} VNĐ"
            ), data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId); return
    if sub in ("thu","harvest","thuhoach","thu hoạch"):
        with _LOCK:
            farm = _get_farm(uid)
            now  = time.time()
            slots     = farm.get("slots", [])
            harvested = []
            remaining = []
            for slot in slots:
                crop    = CROPS.get(slot["crop"], {})
                elapsed = now - slot["planted_at"]
                if elapsed >= crop.get("grow_time", 999999):
                    harvested.append(slot["crop"])
                    farm.setdefault("bag", {})[slot["crop"]] = farm["bag"].get(slot["crop"], 0) + 1
                    farm["exp"] = farm.get("exp",0) + crop.get("exp",1)
                    farm["total_harvested"] = farm.get("total_harvested",0) + 1
                else:
                    remaining.append(slot)
            farm["slots"] = remaining
            _save_player_farm(uid, farm)
        if not harvested:
            self.replyMessageStyle("⏳ Chưa có cây nào sẵn sàng thu hoạch.", data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
        result_lines = []
        counts = {}
        for cid in harvested:
            counts[cid] = counts.get(cid, 0) + 1
        for cid, qty in counts.items():
            c = CROPS.get(cid, {})
            result_lines.append(f"  {c.get('icon','?')} {c.get('name',cid)} x{qty}")
        self.replyMessageStyle((
                f"🌾 THU HOẠCH THÀNH CÔNG!\n{'─'*30}\n"
                + "\n".join(result_lines)
                + f"\n{'─'*30}\n"
                f"📦 Vào túi đồ. Dùng {prefix}ntr ban để bán."
            ), data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId); return
    if sub in ("ban","bán","sell"):
        with _LOCK:
            farm = _get_farm(uid)
            bag  = farm.get("bag", {})
            if not bag:
                self.replyMessageStyle("❌ Túi đồ trống! Thu hoạch trước.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
            total = 0
            lines = []
            for cid, qty in bag.items():
                c   = CROPS.get(cid, {})
                rev = c.get("sell_price", 0) * qty
                total += rev
                lines.append(f"  {c.get('icon','?')} {c.get('name',cid)} x{qty} → +{fmt(rev)} VNĐ")
            farm["bag"] = {}
            _save_player_farm(uid, farm)
        update_balance(uid, total, win=True)
        self.replyMessageStyle((
                f"💰 BÁN NÔNG SẢN\n{'─'*30}\n"
                + "\n".join(lines)
                + f"\n{'─'*30}\n"
                f"🏆 Tổng thu: +{fmt(total)} VNĐ\n"
                f"📈 Số dư: {fmt(get_balance(uid))} VNĐ"
            ), data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId); return
    self.replyMessageStyle(f"❌ Lệnh không hợp lệ!\nDùng {prefix}ntr để xem hướng dẫn.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId)
def mybagCommand(self, message, data, userId, threadId, type):
    uid  = str(userId)
    name = self.userName(userId)
    err  = need_register(uid)
    if err:
        self.replyMessageStyle(err, data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    farm = _get_farm(uid)
    msg  = f"🎒 TÚI ĐỒ — {name}\n{'─'*30}\n{_bag_str(farm.get('bag',{}))}"
    self.replyMessage(Message(text=msg), data, threadId, type, ttl=60000)