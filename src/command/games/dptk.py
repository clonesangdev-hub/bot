import os
import re
import json
import time
import random
import threading
import tempfile
from api.util.msg import Message
from api.util.Enum import ThreadType
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in os.sys.path:
    os.sys.path.insert(0, _THIS_DIR)
try:
    import xianxia_bridge as _xxb
except Exception as _e:
    print(f"[DPTK] Không import được xianxia_bridge (sẽ dùng bản chữ): {_e}")
    _xxb = None
DATA_DIR = "data/dptk"
DIV = "━━━━━━━━━━━━━━━━━━━━"
COLOR_RED    = "c_db342e"
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_ORANGE = "c_f27806"
TULUYEN_COOLDOWN_SEC = 5 * 60
DOTPHA_BASE_RATE     = 0.85
def _cc(self):
    try:
        return self.prefix
    except Exception:
        return "}"
MAJOR_REALMS = [
    "Đấu Khí",
    "Đấu Giả",
    "Đấu Sư",
    "Đại Đấu Sư",
    "Đấu Linh",
    "Đấu Vương",
    "Đấu Hoàng",
    "Đấu Tông",
    "Đấu Tôn",
    "Bán Thánh",
    "Đấu Thánh",
    "Đấu Đế",
]
REALM_COLOR = {
    "Đấu Khí": "#9e9e9e", "Đấu Giả": "#4caf50", "Đấu Sư": "#2196f3",
    "Đại Đấu Sư": "#9c27b0", "Đấu Linh": "#673ab7", "Đấu Vương": "#ffc107",
    "Đấu Hoàng": "#ff9800", "Đấu Tông": "#f44336", "Đấu Tôn": "#e91e63",
    "Bán Thánh": "#fffde7", "Đấu Thánh": "#ffffff", "Đấu Đế": "#ffd700",
}
def _build_realms():
    realms = [{"name": "Đấu Khí", "major": "Đấu Khí", "sao": 0, "exp_need": 100}]
    exp_base = 100
    idx = 0
    for major in MAJOR_REALMS[1:]:
        n_sao = 3 if major == "Bán Thánh" else (1 if major == "Đấu Đế" else 9)
        for sao in range(1, n_sao + 1):
            idx += 1
            exp_base = int(exp_base * 1.35) + 150 * idx
            label = major if n_sao == 1 else f"{major} {sao} Tinh"
            realms.append({"name": label, "major": major, "sao": sao, "exp_need": exp_base})
    return realms
REALMS = _build_realms()
def _realm_at(realm_id):
    realm_id = max(0, min(realm_id, len(REALMS) - 1))
    return REALMS[realm_id]
def _realm_color(realm_id):
    major = _realm_at(realm_id)["major"]
    return REALM_COLOR.get(major, "#ffffff")
def _exp_need_next(realm_id):
    if realm_id + 1 >= len(REALMS):
        return None
    return REALMS[realm_id + 1]["exp_need"]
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
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/player_{uid}.json"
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
                with open(path, "r", encoding="utf-8") as f_old:
                    old_raw = f_old.read()
                with open(path + ".bak", "w", encoding="utf-8") as f_bak:
                    f_bak.write(old_raw)
            except Exception:
                pass
        fd, tmp_path = tempfile.mkstemp(prefix=".dptk_", suffix=".tmp", dir=os.path.dirname(path) or ".")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
def _new_player(uid, name):
    return {
        "uid": uid,
        "name": name,
        "realm": 0,
        "exp": 0,
        "hp": 100, "hp_max": 100,
        "atk": 10, "def": 10, "spd": 10,
        "linh_thach": 100,
        "created_at": int(time.time()),
        "last_tu": 0,
        "last_timkiem": 0,
        "dihoa_owned": [],
        "dihoa_id": None,
        "cong_phap_id": None,
        "kho": {},
        "buff_dotpha_pct": 0,
        "injury_until": 0,
    }
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def _rich_style_tag(style):
    if not style:
        return None
    if style == "b":
        return "b,f_12"
    if style.startswith("#"):
        return f"c_{style[1:]},f_12"
    if style.endswith("+b"):
        return f"{style[:-2]},b,f_12"
    return f"{style},f_12"
def _reply_rich(self, data, threadId, type, parts):
    cursor, styles, out = 0, [], []
    for text, style in parts:
        tag = _rich_style_tag(style)
        if tag:
            styles.append({"start": cursor, "len": _dem_utf16(text), "st": tag})
        out.append(text)
        cursor += _dem_utf16(text)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    try:
        msg = Message(text=full_text)
        if style_json:
            msg.style = style_json
        self.replyMessage(msg, data, threadId, type)
    except Exception as e:
        print(f"[DPTK] lỗi gửi tin style: {e}")
        try:
            self.replyMessage(Message(text=full_text), data, threadId, type)
        except Exception as e2:
            print(f"[DPTK] lỗi gửi tin thường: {e2}")
def _msg_box(emoji, title, body):
    return f"{emoji} {title}\n{DIV}\n{body}\n{DIV}"
def _cmd_dangky(self, data, userId, threadId, type, args):
    uid = str(userId)
    if type == ThreadType.GROUP:
        self._reply_err(data, threadId, type, userId, "Vui lòng nhắn RIÊNG cho bot để đăng ký nhân vật!")
        return
    if _load_player(uid):
        self._reply_err(data, threadId, type, userId, "Bạn đã có nhân vật rồi! Dùng lệnh `i` để xem thông tin.")
        return
    name = " ".join(args).strip() or f"Viêm Đế {uid[-4:]}"
    p = _new_player(uid, name)
    _save_player(uid, p)
    body = (
        f"  Chúc mừng {name} đã bước chân vào con đường Đấu Khí!\n\n"
        f"  🔥 Cảnh giới khởi đầu: Đấu Khí\n"
        f"  ❤️ HP: {p['hp']}  ⚔️ ATK: {p['atk']}  🛡️ DEF: {p['def']}\n\n"
        f"  Gõ `{_cc(self)}tu` để bắt đầu tu luyện, `{_cc(self)}i` để xem chỉ số."
    )
    _reply_rich(self, data, threadId, type, [
        ("🔥 GIA NHẬP ĐẤU KHÍ ĐẠI LỤC 🔥\n", COLOR_ORANGE),
        (body, None),
    ])
def _cmd_tuluyen(self, data, userId, threadId, type, p):
    uid = str(userId)
    now = int(time.time())
    if now < p.get("injury_until", 0):
        remain_inj = p["injury_until"] - now
        self._reply_err(data, threadId, type, userId, f"Bạn đang trọng thương do phản phệ dị hỏa, còn {remain_inj}s mới tu luyện lại được. Dùng Giải Thương Đan để hết ngay.")
        return
    remain = TULUYEN_COOLDOWN_SEC - (now - p.get("last_tu", 0))
    if remain > 0:
        self._reply_err(data, threadId, type, userId, f"Đấu khí trong người chưa vận chuyển xong! Chờ {remain}s nữa.")
        return
    gained = random.randint(20, 60) * (1 + p["realm"] // 9)
    gained = int(gained * (1 + _tu_luyen_speed_pct(p) / 100))
    p["exp"] = p.get("exp", 0) + gained
    p["last_tu"] = now
    lt_drop = random.randint(5, 20)
    p["linh_thach"] = p.get("linh_thach", 0) + lt_drop
    event_line = ""
    roll = random.random()
    if roll < 0.06:
        loss = int(gained * 0.5)
        p["exp"] = max(0, p["exp"] - loss)
        event_line = f"\n  ⚠️ Tẩu hỏa nhập ma nhẹ! Mất thêm {loss} đấu khí vừa tu được."
    elif roll > 0.97:
        bonus = int(gained * 0.5)
        p["exp"] += bonus
        event_line = f"\n  ✨ Kỳ ngộ! Nhặt được cảm ngộ lạ, +{bonus} đấu khí thưởng."
    breakthrough_msgs = []
    while True:
        need = _exp_need_next(p["realm"])
        if need is None or p["exp"] < need:
            break
        rate = max(0.15, DOTPHA_BASE_RATE - p["realm"] * 0.01)
        rate = min(0.99, rate + p.get("buff_dotpha_pct", 0) / 100)
        p["buff_dotpha_pct"] = 0
        if random.random() <= rate:
            p["realm"] += 1
            p["hp_max"] += 8
            p["hp"] = p["hp_max"]
            p["atk"] += 3
            p["def"] += 2
            p["spd"] += 1
            breakthrough_msgs.append(f"🎉 Đột phá thành công! Hiện tại: {_realm_at(p['realm'])['name']}")
        else:
            p["exp"] = int(need * 0.7)
            breakthrough_msgs.append("💥 Đột phá thất bại, đấu khí trào ngược, tụt lại một phần!")
            break
    _save_player(uid, p)
    body = f"  🔥 Vận chuyển đấu khí, thu được +{gained} đấu khí, +{lt_drop} Linh Thạch.{event_line}"
    if breakthrough_msgs:
        body += "\n\n  " + "\n  ".join(breakthrough_msgs)
    _reply_rich(self, data, threadId, type, [
        ("🧘 TU LUYỆN 🧘\n", COLOR_GREEN),
        (body, None),
    ])
DIHOA_DATA = [
    {"id": "coc_linh_lanh_hoa",  "name": "Cốt Linh Lãnh Hỏa",       "cap": 1,
     "atk_pct": 5,  "def_pct": 15, "hp_pct": 5,  "min_realm_major": "Đấu Khí",
     "success_base": 0.55, "phanphe_pct": 0.10,
     "desc": "Hàn khí thấu xương, tăng mạnh Phòng Thủ, khắc chế hệ hỏa yếu."},
    {"id": "thanh_lien_dia_tam_hoa", "name": "Thanh Liên Địa Tâm Hỏa", "cap": 2,
     "atk_pct": 15, "def_pct": 5,  "hp_pct": 5,  "min_realm_major": "Đấu Giả",
     "success_base": 0.45, "phanphe_pct": 0.15,
     "desc": "Dị hỏa nổi tiếng nhất Đấu Khí Đại Lục, luyện đan thần tốc, ATK cao."},
    {"id": "van_lac_tam_viem",   "name": "Vẫn Lạc Tâm Viêm",        "cap": 3,
     "atk_pct": 18, "def_pct": 8,  "hp_pct": 8,  "min_realm_major": "Đấu Sư",
     "success_base": 0.40, "phanphe_pct": 0.18,
     "desc": "Lửa vẫn thạch rơi từ trời, sát thương xuyên phá cao."},
    {"id": "hai_tam_diem",       "name": "Hải Tâm Diễm",            "cap": 4,
     "atk_pct": 20, "def_pct": 10, "hp_pct": 15, "min_realm_major": "Đại Đấu Sư",
     "success_base": 0.35, "phanphe_pct": 0.20,
     "desc": "Sinh ra từ đáy biển sâu, cân bằng công thủ, HP dồi dào."},
    {"id": "tinh_lien_yeu_hoa",  "name": "Tịnh Liên Yêu Hỏa",       "cap": 5,
     "atk_pct": 22, "def_pct": 12, "hp_pct": 10, "min_realm_major": "Đấu Linh",
     "success_base": 0.32, "phanphe_pct": 0.22,
     "desc": "Yêu khí ngùn ngụt, tăng tốc hấp thu đấu khí khi tu luyện."},
    {"id": "hu_vo_thon_viem",    "name": "Hư Vô Thôn Viêm",         "cap": 6,
     "atk_pct": 25, "def_pct": 10, "hp_pct": 10, "min_realm_major": "Đấu Vương",
     "success_base": 0.28, "phanphe_pct": 0.25,
     "desc": "Nuốt chửng linh khí xung quanh, cực mạnh nhưng khó khống chế."},
    {"id": "kim_de_phan_thien_viem", "name": "Kim Đế Phần Thiên Viêm", "cap": 7,
     "atk_pct": 30, "def_pct": 15, "hp_pct": 12, "min_realm_major": "Đấu Hoàng",
     "success_base": 0.22, "phanphe_pct": 0.30,
     "desc": "Kim hỏa thiêu trời, sát thương cực đại lên hệ kim/mộc."},
    {"id": "tam_thien_diem_viem_hoa", "name": "Tam Thiên Diễm Viêm Hỏa", "cap": 8,
     "atk_pct": 35, "def_pct": 18, "hp_pct": 15, "min_realm_major": "Đấu Tông",
     "success_base": 0.18, "phanphe_pct": 0.35,
     "desc": "Một trong Dị Hỏa Bảng thượng cổ, uy lực áp đảo đồng cảnh."},
    {"id": "vien_co_dia_hoa",    "name": "Viễn Cổ Địa Hỏa",         "cap": 9,
     "atk_pct": 40, "def_pct": 20, "hp_pct": 18, "min_realm_major": "Đấu Tôn",
     "success_base": 0.12, "phanphe_pct": 0.40,
     "desc": "Sinh cùng trời đất, chỉ cường giả Đấu Tôn trở lên mới khống chế nổi."},
    {"id": "de_viem",            "name": "Đế Viêm",                 "cap": 10,
     "atk_pct": 50, "def_pct": 25, "hp_pct": 25, "min_realm_major": "Đấu Thánh",
     "success_base": 0.08, "phanphe_pct": 0.50,
     "desc": "Đỉnh phong Dị Hỏa Bảng, tương truyền chỉ Đấu Đế mới thật sự chế ngự được."},
]
DIHOA_BY_ID = {d["id"]: d for d in DIHOA_DATA}
DIHOA_TIMKIEM_COOLDOWN_SEC = 10 * 60
DIHOA_INJURY_SEC = 5 * 60
def _dihoa_by_id(dihoa_id):
    return DIHOA_BY_ID.get(dihoa_id)
def _player_realm_major(p):
    return _realm_at(p["realm"])["major"]
def _dihoa_pool_for_player(p):
    major_order = MAJOR_REALMS
    player_idx = major_order.index(_player_realm_major(p))
    pool = []
    for d in DIHOA_DATA:
        req_idx = major_order.index(d["min_realm_major"])
        if req_idx <= player_idx + 2:
            pool.append(d)
    return pool or [DIHOA_DATA[0]]
def _cmd_dihoa_list(self, data, userId, threadId, type, p):
    owned = set(p.get("dihoa_owned", []))
    active = p.get("dihoa_id")
    parts = [("🔥 DỊ HỎA BẢNG 🔥\n", COLOR_ORANGE)]
    for d in DIHOA_DATA:
        mark = "✅ " if d["id"] in owned else "🔒 "
        act = "  ⭐ĐANG DÙNG" if d["id"] == active else ""
        parts.append((f"{mark}[Cấp {d['cap']}] ", None))
        parts.append((d["name"], "b" if d["id"] in owned else None))
        parts.append((f"{act}\n", COLOR_GREEN))
    parts.append((f"\n➜ `{_cc(self)}dihoa timkiem` — dò tìm dị hỏa quanh khu vực\n", None))
    parts.append((f"➜ `{_cc(self)}dihoa info <id>` — xem chi tiết\n", None))
    parts.append((f"➜ `{_cc(self)}dihoa dung <id>` — kích hoạt dị hỏa đã thu phục", None))
    _reply_rich(self, data, threadId, type, parts)
def _cmd_dihoa_info(self, data, userId, threadId, type, p, dihoa_id):
    d = _dihoa_by_id(dihoa_id)
    if not d:
        self._reply_err(data, threadId, type, userId, f"Không tìm thấy dị hỏa '{dihoa_id}'. Dùng `{_cc(self)}dihoa` để xem danh sách ID.")
        return
    owned = d["id"] in p.get("dihoa_owned", [])
    body = (
        f"  {d['desc']}\n\n"
        f"  ⚔️ ATK +{d['atk_pct']}%   🛡️ DEF +{d['def_pct']}%   ❤️ HP +{d['hp_pct']}%\n"
        f"  🎯 Tỉ lệ thu phục gốc: {int(d['success_base']*100)}%\n"
        f"  ⚠️ Rủi ro phản phệ: {int(d['phanphe_pct']*100)}%\n"
        f"  📌 Yêu cầu tối thiểu: {d['min_realm_major']}\n"
        f"  Trạng thái: {'✅ Đã thu phục' if owned else '🔒 Chưa thu phục'}"
    )
    _reply_rich(self, data, threadId, type, [
        (f"🔥 [Cấp {d['cap']}] {d['name']} 🔥\n", COLOR_ORANGE),
        (body, None),
    ])
def _cmd_dihoa_timkiem(self, data, userId, threadId, type, p):
    uid = str(userId)
    now = int(time.time())
    remain = DIHOA_TIMKIEM_COOLDOWN_SEC - (now - p.get("last_timkiem", 0))
    if remain > 0:
        self._reply_err(data, threadId, type, userId, f"Vừa dò tìm xong, chờ {remain}s nữa hãy thử lại.")
        return
    if now < p.get("injury_until", 0):
        self._reply_err(data, threadId, type, userId, "Bạn đang trọng thương vì phản phệ dị hỏa, chưa thể dò tìm tiếp!")
        return
    p["last_timkiem"] = now
    pool = _dihoa_pool_for_player(p)
    d = random.choice(pool)
    if d["id"] in p.get("dihoa_owned", []):
        _save_player(uid, p)
        _reply_rich(self, data, threadId, type, [
            ("🔍 DÒ TÌM DỊ HỎA 🔍\n", COLOR_ORANGE),
            (f"  Bạn cảm nhận được khí tức của {d['name']} nhưng đã thu phục nó rồi, không có gì mới.", None),
        ])
        return
    atk_bonus = min(0.25, p.get("atk", 10) / 400)
    rate = min(0.95, d["success_base"] + atk_bonus)
    success = random.random() <= rate
    if success:
        p.setdefault("dihoa_owned", []).append(d["id"])
        _save_player(uid, p)
        _reply_rich(self, data, threadId, type, [
            ("🎉 THU PHỤC THÀNH CÔNG 🎉\n", COLOR_GREEN),
            (f"  Bạn đã thu phục được ", None), (d["name"], "b"), (f" (Cấp {d['cap']})!\n", None),
            (f"  Dùng `{_cc(self)}dihoa dung {d['id']}` để kích hoạt.", None),
        ])
        return
    if random.random() <= d["phanphe_pct"]:
        dmg = int(p.get("hp_max", 100) * random.uniform(0.15, 0.35))
        p["hp"] = max(1, p.get("hp", 100) - dmg)
        p["injury_until"] = now + DIHOA_INJURY_SEC
        _save_player(uid, p)
        _reply_rich(self, data, threadId, type, [
            ("💥 PHẢN PHỆ! 💥\n", COLOR_RED),
            (f"  {d['name']} bùng nổ dữ dội, bạn mất {dmg} HP và trọng thương {DIHOA_INJURY_SEC//60} phút!", None),
        ])
    else:
        _save_player(uid, p)
        _reply_rich(self, data, threadId, type, [
            ("😮‍💨 THẤT BẠI 😮‍💨\n", COLOR_YELLOW),
            (f"  Bạn phát hiện {d['name']} nhưng chưa đủ sức khống chế, nó tự tản đi mất.", None),
        ])
def _cmd_dihoa_dung(self, data, userId, threadId, type, p, dihoa_id):
    uid = str(userId)
    if dihoa_id not in p.get("dihoa_owned", []):
        self._reply_err(data, threadId, type, userId, "Bạn chưa thu phục dị hỏa này!")
        return
    p["dihoa_id"] = dihoa_id
    _save_player(uid, p)
    d = _dihoa_by_id(dihoa_id)
    _reply_rich(self, data, threadId, type, [
        ("🔥 KÍCH HOẠT DỊ HỎA 🔥\n", COLOR_ORANGE),
        (f"  Đã kích hoạt ", None), (d["name"], "b"),
        (f" — ATK +{d['atk_pct']}%, DEF +{d['def_pct']}%, HP +{d['hp_pct']}%.", None),
    ])
def _cmd_dihoa(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("timkiem", "tk", "tim", "domtim", "search"):
        _cmd_dihoa_timkiem(self, data, userId, threadId, type, p)
    elif sub in ("info", "i") and len(args) > 1:
        _cmd_dihoa_info(self, data, userId, threadId, type, p, args[1])
    elif sub in ("dung", "set", "kichhoat", "active") and len(args) > 1:
        _cmd_dihoa_dung(self, data, userId, threadId, type, p, args[1])
    else:
        _cmd_dihoa_list(self, data, userId, threadId, type, p)
SHOP_ITEMS = [
    {"id": "hoi_khi_dan",   "name": "Hồi Khí Đan",   "price": 30,
     "desc": "Hồi đầy HP ngay lập tức.", "effect": "heal_full"},
    {"id": "pha_gioi_dan",  "name": "Phá Giới Đan",  "price": 150,
     "desc": "Tăng +20% tỉ lệ đột phá cho LẦN đột phá kế tiếp.", "effect": "dotpha_pct", "value": 20},
    {"id": "toc_tu_dan",    "name": "Tốc Tu Đan",    "price": 80,
     "desc": "Reset ngay cooldown tu luyện về 0.", "effect": "reset_cd"},
    {"id": "giai_thuong_dan", "name": "Giải Thương Đan", "price": 60,
     "desc": "Giải trọng thương do phản phệ dị hỏa ngay lập tức.", "effect": "cure_injury"},
]
SHOP_BY_ID = {i["id"]: i for i in SHOP_ITEMS}
def _cmd_shop(self, data, userId, threadId, type, p):
    parts = [("🏪 CỬA HÀNG ĐAN DƯỢC 🏪\n", COLOR_ORANGE)]
    for it in SHOP_ITEMS:
        parts.append((f"💊 [{it['id']}] ", None))
        parts.append((it["name"], "b"))
        parts.append((f" — {it['price']} Linh Thạch\n     {it['desc']}\n", None))
    parts.append((f"\n➜ `{_cc(self)}buy <id> [số lượng]`\n➜ `{_cc(self)}sd <id>` để dùng", None))
    _reply_rich(self, data, threadId, type, parts)
def _cmd_buy(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        self._reply_err(data, threadId, type, userId, f"Cú pháp: `{_cc(self)}buy <id> [số lượng]`. Xem `{_cc(self)}shop`.")
        return
    item_id = args[0].lower()
    qty = 1
    if len(args) > 1 and args[1].isdigit():
        qty = max(1, int(args[1]))
    it = SHOP_BY_ID.get(item_id)
    if not it:
        self._reply_err(data, threadId, type, userId, f"Không có vật phẩm '{item_id}' trong shop.")
        return
    cost = it["price"] * qty
    if p.get("linh_thach", 0) < cost:
        self._reply_err(data, threadId, type, userId, f"Không đủ Linh Thạch! Cần {cost}, hiện có {p.get('linh_thach', 0)}.")
        return
    p["linh_thach"] -= cost
    p.setdefault("kho", {})[item_id] = p["kho"].get(item_id, 0) + qty
    _save_player(uid, p)
    _reply_rich(self, data, threadId, type, [
        ("✅ MUA THÀNH CÔNG ✅\n", COLOR_GREEN),
        (f"  Đã mua {qty}x ", None), (it["name"], "b"), (f" (-{cost} Linh Thạch).", None),
    ])
def _cmd_kho(self, data, userId, threadId, type, p):
    kho = p.get("kho", {})
    if not kho:
        self._reply_err(data, threadId, type, userId, f"Túi đồ trống. Ghé `{_cc(self)}shop` để mua đan dược.")
        return
    parts = [("🎒 TÚI ĐỒ 🎒\n", COLOR_ORANGE)]
    for item_id, qty in kho.items():
        if qty <= 0:
            continue
        it = SHOP_BY_ID.get(item_id)
        name = it["name"] if it else item_id
        parts.append((f"  {name} ", None)), parts.append((f"x{qty}\n", COLOR_YELLOW))
    parts.append((f"\n➜ `{_cc(self)}sd <id>` để dùng", None))
    _reply_rich(self, data, threadId, type, parts)
def _cmd_sudung_item(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        self._reply_err(data, threadId, type, userId, f"Cú pháp: `{_cc(self)}sd <id>`. Xem túi đồ: `{_cc(self)}kho`.")
        return
    item_id = args[0].lower()
    kho = p.get("kho", {})
    if kho.get(item_id, 0) <= 0:
        self._reply_err(data, threadId, type, userId, "Bạn không có vật phẩm này trong túi đồ.")
        return
    it = SHOP_BY_ID.get(item_id)
    if not it:
        self._reply_err(data, threadId, type, userId, "Vật phẩm không hợp lệ.")
        return
    effect = it["effect"]
    msg = ""
    if effect == "heal_full":
        p["hp"] = p.get("hp_max", 100)
        msg = "Đã hồi đầy Sinh Lực."
    elif effect == "dotpha_pct":
        p["buff_dotpha_pct"] = p.get("buff_dotpha_pct", 0) + it["value"]
        msg = f"Tỉ lệ đột phá lần kế tiếp +{it['value']}%."
    elif effect == "reset_cd":
        p["last_tu"] = 0
        msg = "Cooldown tu luyện đã được reset."
    elif effect == "cure_injury":
        p["injury_until"] = 0
        msg = "Đã giải trọng thương."
    else:
        msg = "Vật phẩm chưa có hiệu ứng (đang phát triển)."
    kho[item_id] -= 1
    p["kho"] = kho
    _save_player(uid, p)
    _reply_rich(self, data, threadId, type, [
        ("✅ ĐÃ DÙNG ", COLOR_GREEN), (it["name"], "b"), ("\n", None),
        (f"  {msg}", None),
    ])
def _cmd_wiki_canhgioi(self, data, userId, threadId, type, args):
    if args:
        query = " ".join(args).strip().lower()
        found = None
        for i, r in enumerate(REALMS):
            if query in r["name"].lower() or query == str(i):
                found = (i, r)
                break
        if not found:
            self._reply_err(data, threadId, type, userId, f"Không tìm thấy cảnh giới '{' '.join(args)}'.")
            return
        i, r = found
        need_prev = REALMS[i]["exp_need"]
        need_next = _exp_need_next(i)
        body = (
            f"  🏅 Đại cảnh giới: {r['major']}\n"
            f"  🔥 Đấu khí cần đạt mốc này: {need_prev}\n"
            f"  🔥 Đấu khí cần để đột phá tiếp: {need_next if need_next else 'ĐÃ TỐI ĐA'}\n"
            f"  📌 Thứ tự: {i}/{len(REALMS)-1}\n"
        )
        _reply_rich(self, data, threadId, type, [
            (f"📖 [WIKI] {r['name']} 📖\n", COLOR_ORANGE),
            (body, None),
        ])
        return
    parts = [("📖 WIKI — CẢNH GIỚI ĐẤU KHÍ 📖\n", COLOR_ORANGE)]
    for major in MAJOR_REALMS:
        first = next(r for r in REALMS if r["major"] == major)
        idx = REALMS.index(first)
        parts.append(("🔥 ", None))
        parts.append((major, "b"))
        parts.append((f" (từ {first['exp_need']} đấu khí)\n", None))
    parts.append((f"\n➜ `{_cc(self)}wiki canhgioi <tên>` để xem chi tiết 1 mốc", None))
    _reply_rich(self, data, threadId, type, parts)
def _cmd_wiki_dihoa(self, data, userId, threadId, type, args):
    if args:
        _cmd_dihoa_info(self, data, userId, threadId, type, {"dihoa_owned": []}, args[0])
        return
    parts = [("📖 WIKI — DỊ HỎA BẢNG 📖\n", COLOR_ORANGE)]
    for d in DIHOA_DATA:
        parts.append((f"[Cấp {d['cap']}] ", None))
        parts.append((f"{d['name']} ", "b"))
        parts.append((f"({d['id']})\n", None))
    parts.append((f"\n➜ `{_cc(self)}wiki dihoa <id>` để xem chi tiết", None))
    _reply_rich(self, data, threadId, type, parts)
def _cmd_wiki(self, data, userId, threadId, type, args):
    sub = args[0].lower() if args else ""
    if sub in ("canhgioi", "cg", "realm"):
        _cmd_wiki_canhgioi(self, data, userId, threadId, type, args[1:])
    elif sub in ("dihoa", "dh"):
        _cmd_wiki_dihoa(self, data, userId, threadId, type, args[1:])
    else:
        parts = [
            ("📖 WIKI ĐẤU PHÁ THƯƠNG KHUNG 📖\n", COLOR_ORANGE),
            (f"➜ `{_cc(self)}wiki canhgioi [tên]` — 12 đại cảnh giới Đấu Khí\n", None),
            (f"➜ `{_cc(self)}wiki dihoa [id]` — Dị Hỏa Bảng\n", None),
            ("➜ Đấu Kỹ / Pet / Map / Boss / Tông Môn — sắp có trong wiki khi hệ thống tương ứng hoàn thành.", None),
        ]
        _reply_rich(self, data, threadId, type, parts)
CONGPHAP_DATA = [
    {"id": "hoang_phong_quyet", "name": "Hoàng Phong Quyết", "cap": "Hoàng",
     "price": 100, "min_realm_major": "Đấu Khí",
     "tu_pct": 8, "atk_pct": 5,
     "desc": "Công pháp nhập môn phổ biến nhất Đấu Khí Đại Lục."},
    {"id": "huyen_am_quyet", "name": "Huyền Âm Quyết", "cap": "Huyền",
     "price": 400, "min_realm_major": "Đấu Sư",
     "tu_pct": 15, "atk_pct": 10,
     "desc": "Vận công theo hàn khí, tu luyện ổn định, ít tẩu hỏa."},
    {"id": "dia_liet_quyet", "name": "Địa Liệt Quyết", "cap": "Địa",
     "price": 1200, "min_realm_major": "Đấu Vương",
     "tu_pct": 22, "atk_pct": 18,
     "desc": "Công pháp bá đạo, tăng mạnh sát thương nhưng hao đấu khí."},
    {"id": "thien_hoa_quyet", "name": "Thiên Hỏa Quyết", "cap": "Thiên",
     "price": 3500, "min_realm_major": "Đấu Tông",
     "tu_pct": 30, "atk_pct": 28,
     "desc": "Tương truyền có liên hệ với Dị Hỏa, cộng hưởng cực mạnh khi có dị hỏa kích hoạt."},
    {"id": "than_diet_quyet", "name": "Thần Diệt Quyết", "cap": "Thần",
     "price": 10000, "min_realm_major": "Bán Thánh",
     "tu_pct": 45, "atk_pct": 40,
     "desc": "Công pháp thất truyền, chỉ Bán Thánh trở lên mới lĩnh ngộ nổi."},
]
CONGPHAP_BY_ID = {c["id"]: c for c in CONGPHAP_DATA}
def _cmd_congphap_list(self, data, userId, threadId, type, p):
    player_idx = MAJOR_REALMS.index(_player_realm_major(p))
    parts = [("📖 CÔNG PHÁP 📖\n", COLOR_ORANGE)]
    for c in CONGPHAP_DATA:
        req_idx = MAJOR_REALMS.index(c["min_realm_major"])
        locked = req_idx > player_idx
        learned = p.get("cong_phap_id") == c["id"]
        mark = "⭐" if learned else ("🔒" if locked else "🔓")
        parts.append((f"{mark} [{c['cap']}] ", None))
        parts.append((c["name"], "b" if learned else None))
        parts.append((f" — {c['price']} Linh Thạch (yêu cầu {c['min_realm_major']})\n", None))
    parts.append((f"\n➜ `{_cc(self)}cp hoc <id>` — học/đổi công pháp (mất phí, không hoàn lại công pháp cũ)\n", None))
    parts.append((f"➜ `{_cc(self)}cp info <id>` — chi tiết", None))
    _reply_rich(self, data, threadId, type, parts)
def _cmd_congphap_info(self, data, userId, threadId, type, userId2, c_id):
    c = CONGPHAP_BY_ID.get(c_id)
    if not c:
        self._reply_err(data, threadId, type, userId2, f"Không có công pháp '{c_id}'.")
        return
    body = (
        f"  {c['desc']}\n\n"
        f"  ⚡ Tốc độ tu luyện: +{c['tu_pct']}%\n"
        f"  ⚔️ Công Kích: +{c['atk_pct']}%\n"
        f"  💰 Giá: {c['price']} Linh Thạch\n"
        f"  📌 Yêu cầu: {c['min_realm_major']}"
    )
    _reply_rich(self, data, threadId, type, [
        (f"📖 [{c['cap']}] {c['name']} 📖\n", COLOR_ORANGE),
        (body, None),
    ])
def _cmd_congphap_hoc(self, data, userId, threadId, type, p, c_id):
    uid = str(userId)
    c = CONGPHAP_BY_ID.get(c_id)
    if not c:
        self._reply_err(data, threadId, type, userId, f"Không có công pháp '{c_id}'.")
        return
    player_idx = MAJOR_REALMS.index(_player_realm_major(p))
    req_idx = MAJOR_REALMS.index(c["min_realm_major"])
    if req_idx > player_idx:
        self._reply_err(data, threadId, type, userId, f"Cần đạt cảnh giới {c['min_realm_major']} trở lên mới lĩnh ngộ được!")
        return
    if p.get("cong_phap_id") == c["id"]:
        self._reply_err(data, threadId, type, userId, "Bạn đang tu luyện đúng công pháp này rồi!")
        return
    if p.get("linh_thach", 0) < c["price"]:
        self._reply_err(data, threadId, type, userId, f"Không đủ Linh Thạch! Cần {c['price']}, hiện có {p.get('linh_thach', 0)}.")
        return
    p["linh_thach"] -= c["price"]
    p["cong_phap_id"] = c["id"]
    _save_player(uid, p)
    _reply_rich(self, data, threadId, type, [
        ("✅ LĨNH NGỘ CÔNG PHÁP ✅\n", COLOR_GREEN),
        (f"  Đã tu luyện theo ", None), (c["name"], "b"), (f" (-{c['price']} Linh Thạch).", None),
    ])
def _cmd_congphap(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("info", "i") and len(args) > 1:
        _cmd_congphap_info(self, data, userId, threadId, type, userId, args[1])
    elif sub in ("hoc", "hoc_cp", "learn", "equip") and len(args) > 1:
        _cmd_congphap_hoc(self, data, userId, threadId, type, p, args[1])
    else:
        _cmd_congphap_list(self, data, userId, threadId, type, p)
def _apply_equip_bonus(p):
    atk, def_, hp_max = p.get("atk", 10), p.get("def", 10), p.get("hp_max", 100)
    atk_pct = def_pct = hp_pct = 0
    d = _dihoa_by_id(p.get("dihoa_id"))
    if d:
        atk_pct += d["atk_pct"]; def_pct += d["def_pct"]; hp_pct += d["hp_pct"]
    c = CONGPHAP_BY_ID.get(p.get("cong_phap_id"))
    if c:
        atk_pct += c["atk_pct"]
        if c["id"] == "thien_hoa_quyet" and d:
            atk_pct += 10
    atk = int(atk * (1 + atk_pct / 100))
    def_ = int(def_ * (1 + def_pct / 100))
    hp_max = int(hp_max * (1 + hp_pct / 100))
    return atk, def_, hp_max
def _tu_luyen_speed_pct(p):
    pct = 0
    d = _dihoa_by_id(p.get("dihoa_id"))
    if d:
        pct += d["atk_pct"] / 2
    c = CONGPHAP_BY_ID.get(p.get("cong_phap_id"))
    if c:
        pct += c["tu_pct"]
    return pct
def _collect_info_stats(p):
    realm = _realm_at(p["realm"])
    need_next = _exp_need_next(p["realm"])
    atk, def_, hp_max = _apply_equip_bonus(p)
    d = _dihoa_by_id(p.get("dihoa_id"))
    cp = CONGPHAP_BY_ID.get(p.get("cong_phap_id"))
    return {
        "uid": p["uid"],
        "name": p["name"],
        "realm_name": realm["name"],
        "realm_major": realm["major"],
        "realm_color": _realm_color(p["realm"]),
        "exp": p.get("exp", 0),
        "exp_need_next": need_next,
        "hp": p.get("hp", 0), "hp_max": hp_max,
        "atk": atk, "def": def_, "spd": p.get("spd", 0),
        "linh_thach": p.get("linh_thach", 0),
        "dihoa_id": p.get("dihoa_id"),
        "dihoa_name": d["name"] if d else None,
        "dihoa_owned_count": len(p.get("dihoa_owned", [])),
        "cong_phap_id": p.get("cong_phap_id"),
        "cong_phap_name": cp["name"] if cp else None,
        "kho_count": sum(v for v in p.get("kho", {}).values() if v > 0),
        "injured": bool(p.get("injury_until", 0) and time.time() < p["injury_until"]),
    }
def _render_info_text(self, data, threadId, type, stats):
    pct = ""
    if stats["exp_need_next"]:
        pct = f" ({stats['exp']}/{stats['exp_need_next']})"
    else:
        pct = " (ĐỈNH PHONG)"
    status_line = "⚠️ Trọng Thương" if stats["injured"] else "✅ Khỏe Mạnh"
    parts = [
        ("📊 CHỈ SỐ ĐẤU GIẢ 📊\n", COLOR_ORANGE),
        ("👤 Đấu Giả: ", None), (f"{stats['name']}\n", COLOR_YELLOW),
        ("🔥 Cảnh Giới: ", None), (f"{stats['realm_name']}{pct}\n", COLOR_RED),
        ("🏙️ Tình Trạng: ", None), (f"{status_line}\n", COLOR_RED if stats["injured"] else COLOR_GREEN),
        ("❤️ Sinh Lực: ", None), (f"{stats['hp']}/{stats['hp_max']}\n", COLOR_GREEN),
        ("⚔️ Công Kích: ", None), (f"{stats['atk']}\n", COLOR_RED),
        ("🛡️ Phòng Thủ: ", None), (f"{stats['def']}\n", COLOR_GREEN),
        ("⚡ Tốc Độ: ", None), (f"{stats['spd']}\n", COLOR_YELLOW),
        ("💎 Linh Thạch: ", None), (f"{stats['linh_thach']}\n", COLOR_YELLOW),
        ("🔥 Dị Hỏa: ", None), (f"{stats['dihoa_name'] or 'Chưa kích hoạt'} ", "b" if stats["dihoa_name"] else None),
        (f"({stats['dihoa_owned_count']}/{len(DIHOA_DATA)} đã thu phục)\n", None),
        ("📖 Công Pháp: ", None), (f"{stats['cong_phap_name'] or 'Chưa học'}\n", "b" if stats['cong_phap_name'] else None),
        ("🎒 Túi Đồ: ", None), (f"{stats['kho_count']} vật phẩm\n", None),
    ]
    _reply_rich(self, data, threadId, type, parts)
def _render_info_image(self, data, threadId, type, stats):
    if _xxb is None:
        return None
    try:
        combat_power = int(stats["atk"] * 2 + stats["def"] + stats["spd"] * 0.5 + stats["hp_max"] * 0.1)
        card_data = {
            "name": stats["name"],
            "daoTam": "Đấu Phá",
            "realm": stats["realm_name"],
            "sect": "Chưa Gia Nhập",
            "linhThach": str(stats["linh_thach"]),
            "theLucCur": 0, "theLucMax": 0,
            "stats": [
                {"label": "LỰC CHIẾN", "value": str(combat_power)},
                {"label": "CÔNG KÍCH", "value": str(stats["atk"])},
                {"label": "PHÁP PHÒNG", "value": str(stats["def"])},
                {"label": "THẦN TỐC", "value": str(stats["spd"])},
                {"label": "DỊ HỎA", "value": stats["dihoa_name"] or "Chưa Có"},
                {"label": "CÔNG PHÁP", "value": stats["cong_phap_name"] or "Chưa Học"},
            ],
            "progressCur": stats["exp"],
            "progressMax": stats["exp_need_next"] or stats["exp"] or 1,
            "hpCur": stats["hp"], "hpMax": stats["hp_max"],
            "hpPercent": (stats["hp"] / stats["hp_max"]) if stats["hp_max"] else 1.0,
            "equipment": [
                {"name": "Chưa Trang Bị", "slot_type": "THẦN BINH"},
                {"name": "Chưa Trang Bị", "slot_type": "THÁNH Y"},
                {"name": "Chưa Trang Bị", "slot_type": "HỘ PHÁP"},
            ],
        }
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".png")
        os.close(tmp_fd)
        img_w, img_h = _xxb.render_xianxia_card(card_data, tmp_path)
        return tmp_path, img_w, img_h
    except Exception as e:
        print(f"[DPTK] _render_info_image lỗi khi gọi xianxia_bridge (fallback chữ): {e}")
        return None
def _cmd_info(self, data, userId, threadId, type, p):
    stats = _collect_info_stats(p)
    result = None
    try:
        result = _render_info_image(self, data, threadId, type, stats)
    except Exception as e:
        print(f"[DPTK] _render_info_image lỗi (bỏ qua, dùng bản chữ): {e}")
    if result:
        tmp_path, img_w, img_h = result
        try:
            res = self._uploadImage(tmp_path, threadId, type)
            img_url = res.get("normalUrl") or res.get("hdUrl") if isinstance(res, dict) else\
                (res if isinstance(res, str) and res.startswith("http") else None)
            if img_url:
                self.sendRemoteImage(img_url, threadId, type, width=img_w, height=img_h,
                                      message=Message(text=""), ttl=0)
                return
        except Exception as e:
            print(f"[DPTK] gửi ảnh lỗi, fallback sang chữ: {e}")
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    _render_info_text(self, data, threadId, type, stats)
def _cmd_help(self, data, userId, threadId, type):
    rows = [
        ("🔥", "dangky <tên>", "Tạo nhân vật (nhắn riêng)"),
        ("🧘", "tu", "Tu luyện, tích đấu khí, tự đột phá"),
        ("📊", "i", "Xem chỉ số Đấu Giả"),
        ("🔥", "dihoa", "Dị Hỏa: xem/tìm/thu phục/kích hoạt"),
        ("🏪", "shop", "Cửa hàng đan dược"),
        ("🛍️", "buy <id> [sl]", "Mua đan dược"),
        ("🎒", "kho", "Xem túi đồ"),
        ("💊", "sd <id>", "Dùng đan dược"),
        ("📖", "cp", "Công Pháp: xem/học"),
        ("🗺️", "map", "Bản đồ Đại Lục (sắp ra mắt)"),
        ("⚔️", "pk", "PK (sắp ra mắt)"),
        ("⛩️", "tongmon", "Tông Môn (sắp ra mắt)"),
    ]
    parts = [("✦ ĐẤU KHÍ ĐẠI LỤC ✦\n", COLOR_ORANGE)]
    for icon, cmd, desc in rows:
        parts.append((f"{icon} ", None))
        parts.append((f"`{_cc(self)}{cmd}`", "b"))
        parts.append((f" - {desc}\n", None))
    _reply_rich(self, data, threadId, type, parts)
COMING_SOON = {
    "map": "Bản Đồ / Di Chuyển (Hắc Giác Vực, Gia Mã Đế Quốc, Ma Thú Sơn Mạch...)",
    "di": "Di chuyển bản đồ",
    "move": "Di chuyển bản đồ",
    "danh": "Săn quái",
    "hunt": "Săn quái",
    "farm": "Săn quái",
    "boss": "Boss Thế Giới",
    "dauky": "Đấu Kỹ",
    "dk": "Đấu Kỹ",
    "pet": "Pet / Ma Thú",
    "tongmon": "Tông Môn",
    "tm": "Tông Môn",
    "loidai": "Lôi Đài PvP",
    "ld": "Lôi Đài PvP",
    "pk": "PK ngoài map",
    "nhiemvu": "Nhiệm Vụ",
    "n": "Nhiệm Vụ",
    "daily": "Nhiệm Vụ Ngày",
}
def _cmd_coming_soon(self, data, userId, threadId, type, key):
    label = COMING_SOON.get(key, key)
    self._reply_err(data, threadId, type, userId, f"Hệ thống [{label}] đang được xây dựng, sắp ra mắt!")
def _reply_err_default(self, data, threadId, type, userId, text):
    _reply_rich(self, data, threadId, type, [("❌ ", None), (text, COLOR_RED)])
DPTK_LOCK = threading.Lock()
DPTK_BUSY_UIDS = set()
def _dptk_command_impl(self, message, data, userId, threadId, type):
    if not hasattr(self, "_reply_err"):
        import types
        self._reply_err = types.MethodType(_reply_err_default, self)
    text = (getattr(message, "text", None) or "").strip()
    args = text.split()[1:] if text else []
    sub = args[0].lower() if args else "help"
    uid = str(userId)
    if sub in ("dangky", "dk", "register"):
        _cmd_dangky(self, data, userId, threadId, type, args[1:])
        return
    p = _load_player(uid)
    if not p and sub not in ("help", "?", "h", "wiki"):
        self._reply_err(data, threadId, type, userId,
                         f"Bạn chưa có nhân vật! Nhắn riêng `{_cc(self)}dangky <tên>` để bắt đầu.")
        return
    if sub in ("tu", "tuluyen", "tl"):
        _cmd_tuluyen(self, data, userId, threadId, type, p)
    elif sub in ("i", "info", "chiso", "cs"):
        _cmd_info(self, data, userId, threadId, type, p)
    elif sub in ("dihoa", "dh"):
        _cmd_dihoa(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("shop", "cua", "hang"):
        _cmd_shop(self, data, userId, threadId, type, p)
    elif sub in ("buy", "mua"):
        _cmd_buy(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("kho", "tui", "inventory", "b"):
        _cmd_kho(self, data, userId, threadId, type, p)
    elif sub in ("sd", "dung", "use", "sudung"):
        _cmd_sudung_item(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("wiki",):
        _cmd_wiki(self, data, userId, threadId, type, args[1:])
    elif sub in ("cp", "congphap"):
        _cmd_congphap(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("help", "?", "h"):
        _cmd_help(self, data, userId, threadId, type)
    elif sub in COMING_SOON:
        _cmd_coming_soon(self, data, userId, threadId, type, sub)
    else:
        self._reply_err(data, threadId, type, userId,
                         f"Lệnh '{sub}' không tồn tại! Dùng `{_cc(self)}dptk help`.")
def dptkCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    with DPTK_LOCK:
        busy = uid in DPTK_BUSY_UIDS
        if not busy:
            DPTK_BUSY_UIDS.add(uid)
    if busy:
        self._reply_err(data, threadId, type, userId, "Thao tác trước vẫn đang xử lý, chờ chút rồi thử lại!")\
            if hasattr(self, "_reply_err") else None
        return
    try:
        return _dptk_command_impl(self, message, data, userId, threadId, type)
    finally:
        with DPTK_LOCK:
            DPTK_BUSY_UIDS.discard(uid)
dependencies = {
    "name":        "dptk",
    "permission":  0,
    "cooldown":    0,
    "description": "Game Đấu Phá Thương Khung - Đấu Khí Đại Lục",
    "alias":       ["dptk", "dp", "daupha"],
    "main":        dptkCommand,
}