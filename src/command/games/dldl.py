from app.core.index import *
import os, json, time, random, threading
from copy import deepcopy
DATA = "data/dldl"
os.makedirs(DATA, exist_ok=True)
R, G, Y, O = "c_db342e", "c_15a85f", "c_f7b503", "c_f27806"
ADMIN = {"647719623320781871"}
def _adm(u): return str(u) in ADMIN
def _px(s): return getattr(s, "prefix", "!") or "!"
def _p(n): return os.path.join(DATA, n)
_lk = threading.Lock()
def _ld(n, d=None):
    p = _p(n)
    if not os.path.exists(p):
        return deepcopy(d) if d is not None else {}
    try:
        with open(p, "r", encoding="utf-8") as f: return json.load(f)
    except Exception:
        return deepcopy(d) if d is not None else {}
def _sv(n, x):
    with _lk:
        with open(_p(n), "w", encoding="utf-8") as f:
            json.dump(x, f, ensure_ascii=False, indent=2)
def LP(u): return _ld(f"p_{u}.json", None)
def SP(u, p): _sv(f"p_{u}.json", p)
def ALL():
    o = {}
    for fn in os.listdir(DATA):
        if fn.startswith("p_") and fn.endswith(".json"):
            u = fn[2:-5]; pl = LP(u)
            if pl: o[u] = pl
    return o
def LB(): return _ld("boss.json", None)
def SB(b): _sv("boss.json", b)
def LG(): return _ld("guild.json", {})
def SG(g): _sv("guild.json", g)
def CG(lv):
    for m, n in [(100,"Thần cấp"),(99,"Cực Hạn Đấu La"),(95,"Siêu Cấp Đấu La"),(91,"Phong Hào Đấu La"),
                 (81,"Hồn Đấu La"),(71,"Hồn Thánh"),(61,"Hồn Đế"),(51,"Hồn Vương"),(41,"Hồn Tông"),
                 (31,"Hồn Tôn"),(21,"Đại Hồn Sư"),(11,"Hồn Sư")]:
        if lv >= m: return n
    return "Hồn Sĩ"
def MX(lv): return 9 if lv >= 100 else min(9, lv // 10)
def EN(lv): return int(80 * (lv ** 1.5)) + 40
def RC(y):
    if y >= 1_000_000: return "Kim"
    if y >= 100_000: return "Đỏ"
    if y >= 10_000: return "Đen"
    if y >= 1_000: return "Tím"
    if y >= 100: return "Vàng"
    return "Trắng"
WUHUN = [
    {"id":"lnt","name":"Lam Ngân Thảo","type":"Thực Vật","q":"B","atk":8,"df":12,"hp":120,"spd":10},
    {"id":"htc","name":"Hạo Thiên Chùy","type":"Cường Công","q":"S","atk":25,"df":18,"hp":150,"spd":6},
    {"id":"bh","name":"Bạch Hổ","type":"Cường Công","q":"A","atk":20,"df":15,"hp":140,"spd":12},
    {"id":"umlm","name":"U Minh Linh Miêu","type":"Mẫn Công","q":"A","atk":16,"df":8,"hp":100,"spd":22},
    {"id":"tbll","name":"Thất Bảo Lưu Ly Tháp","type":"Phụ Trợ","q":"S","atk":5,"df":10,"hp":110,"spd":8},
    {"id":"thph","name":"Tà Hỏa Phượng Hoàng","type":"Cường Công","q":"SS","atk":28,"df":12,"hp":130,"spd":14},
    {"id":"nct","name":"Nhu Cốt Thỏ","type":"Mẫn Công","q":"B","atk":12,"df":6,"hp":90,"spd":25},
    {"id":"blx","name":"Bích Lân Xà","type":"Khống Chế","q":"A","atk":14,"df":11,"hp":115,"spd":13},
    {"id":"hv","name":"Huyền Vũ","type":"Phòng Ngự","q":"A","atk":8,"df":28,"hp":200,"spd":5},
    {"id":"ldbv","name":"Lam Điện Bá Vương Long","type":"Cường Công","q":"SS","atk":30,"df":16,"hp":160,"spd":11},
    {"id":"ak","name":"Ám Kim Ma Nha","type":"Thú Võ Hồn","q":"A","atk":18,"df":9,"hp":110,"spd":16},
    {"id":"kl","name":"Kim Lân Long","type":"Cường Công","q":"S","atk":26,"df":17,"hp":155,"spd":10},
]
BEAST = {
    1:{"n":"Hồn Lang","lv":5,"y":80,"hp":500,"atk":40,"df":20,"spd":12,"z":"Ngoại Vi","exp":(50,100),"g":(20,80),"rc":.12,"bc":.01},
    2:{"n":"Hồn Thố","lv":8,"y":150,"hp":700,"atk":50,"df":25,"spd":18,"z":"Ngoại Vi","exp":(80,140),"g":(30,100),"rc":.14,"bc":.01},
    3:{"n":"Bích Lân Xà","lv":15,"y":500,"hp":1500,"atk":90,"df":45,"spd":14,"z":"Tinh Đấu","exp":(150,280),"g":(60,180),"rc":.18,"bc":.02},
    4:{"n":"Ma Chu","lv":30,"y":3000,"hp":4000,"atk":180,"df":80,"spd":16,"z":"Tinh Đấu","exp":(350,600),"g":(120,350),"rc":.22,"bc":.04},
    5:{"n":"Hỏa Lân","lv":40,"y":8000,"hp":7000,"atk":260,"df":110,"spd":13,"z":"Lạc Nhật","exp":(500,900),"g":(200,500),"rc":.25,"bc":.06},
    6:{"n":"Thiên Thanh Ngưu Mãng","lv":55,"y":30000,"hp":15000,"atk":400,"df":200,"spd":10,"z":"Cao Cấp","exp":(900,1600),"g":(400,900),"rc":.30,"bc":.10},
    7:{"n":"U Minh Hổ","lv":65,"y":50000,"hp":22000,"atk":520,"df":240,"spd":15,"z":"Cấm Khu","exp":(1200,2200),"g":(600,1200),"rc":.35,"bc":.12},
    8:{"n":"Thái Thản Cự Viên","lv":80,"y":100000,"hp":50000,"atk":800,"df":400,"spd":8,"z":"Cấm Khu","exp":(2500,4500),"g":(1000,2500),"rc":.40,"bc":.18},
}
SLOTS = ["dau","than","tay_t","tay_p","chan_t","chan_p"]
SN = {"dau":"Đầu","than":"Thân","tay_t":"Tay trái","tay_p":"Tay phải","chan_t":"Chân trái","chan_p":"Chân phải"}
SHOP = {
    "1":{"n":"Hồi Huyết Đan","p":200,"i":"hh","e":"hp","v":.4},
    "2":{"n":"Hồi Hồn Đan","p":200,"i":"hl","e":"mp","v":.4},
    "3":{"n":"Thể Lực Đan","p":150,"i":"tl","e":"sta","v":40},
    "4":{"n":"EXP Đan","p":800,"i":"expd","e":"exp","v":500},
}
QUEST = [
    {"id":"t","n":"Tập luyện 5 lần","k":"train","need":5,"exp":200,"g":300},
    {"id":"h","n":"Săn 3 Hồn Thú","k":"hunt","need":3,"exp":250,"g":400},
    {"id":"b","n":"Đánh Boss 1 lần","k":"boss","need":1,"exp":300,"g":500},
    {"id":"p","n":"Đấu Hồn 1 trận","k":"pvp","need":1,"exp":200,"g":350},
]
def NP(uid, name=None):
    w1 = random.choice(WUHUN)
    twin = random.random() < 0.12
    w2 = None
    if twin:
        pool = [w for w in WUHUN if w["id"] != w1["id"]]
        w2 = random.choice(pool)
    innate = random.randint(1, 10)
    if random.random() < .08: innate = random.randint(8, 10)
    start_rings = []
    if random.random() < .15:
        y = random.choice([10, 50, 80, 100])
        start_rings.append({
            "name": f"Hồn Hoàn Khởi Nguyên", "years": y, "color": RC(y),
            "attack": max(1, y // 40), "defense": max(1, y // 60), "hp": max(10, y // 8),
            "skill": "Khởi Nguyên Chi Lực"
        })
    p = {
        "uid": uid, "name": name or f"Đấu La_{uid[-4:]}",
        "level": 1, "exp": 0,
        "hp": 1000, "hp_max": 1000,
        "mp": 100 + innate * 10, "mp_max": 100 + innate * 10,
        "sta": 100, "sta_max": 100, "sta_ts": time.time(),
        "gold": 1000, "kht": 0, "innate": innate,
        "wuhun": w1, "wuhun2": w2, "twin": twin,
        "rings": start_rings[:], "pending": [],
        "bones": {s: None for s in SLOTS},
        "inv": {}, "skills": [],
        "atk": w1["atk"], "df": w1["df"], "spd": w1["spd"],
        "gid": None, "daily": {}, "qp": {},
        "tday": "", "tcnt": 0, "lt": 0, "lh": 0, "lb": 0, "lp": 0,
        "pw": 0, "pl": 0, "bdmg": 0, "created": time.time(),
    }
    for r in start_rings:
        p["skills"].append({"name": r["skill"], "dmg": 40 + r["years"] // 25, "cost": 8})
    RC2(p)
    return p
def RC2(p):
    w = p.get("wuhun") or {}
    lv = p.get("level", 1)
    atk = w.get("atk", 10) + lv * 3
    df = w.get("df", 10) + lv * 2
    hp = w.get("hp", 100) + lv * 55
    spd = w.get("spd", 10) + lv // 5
    if p.get("twin") and p.get("wuhun2"):
        w2 = p["wuhun2"]
        atk += w2.get("atk", 0) // 2
        df += w2.get("df", 0) // 2
        hp += w2.get("hp", 0) // 3
        spd += w2.get("spd", 0) // 3
    for r in p.get("rings") or []:
        atk += r.get("attack", 0); df += r.get("defense", 0); hp += r.get("hp", 0)
    for b in (p.get("bones") or {}).values():
        if b:
            atk += b.get("atk", 0); df += b.get("df", 0); hp += b.get("hp", 0)
    p["atk"], p["df"], p["hp_max"], p["spd"] = atk, df, hp, spd
    if p.get("hp", 0) > hp: p["hp"] = hp
    return p
def RST(p):
    now = time.time()
    g = int((now - p.get("sta_ts", now)) / 60)
    if g > 0:
        p["sta"] = min(p.get("sta_max", 100), p.get("sta", 0) + g)
        p["sta_ts"] = now
    return p
def AXP(p, n):
    p["exp"] = p.get("exp", 0) + max(0, int(n))
    up = 0
    while p["level"] < 100 and p["exp"] >= EN(p["level"]):
        p["exp"] -= EN(p["level"]); p["level"] += 1; up += 1
        p["mp_max"] = p.get("mp_max", 100) + 25; p["mp"] = p["mp_max"]
    if up: RC2(p); p["hp"] = p["hp_max"]
    return up
def AIT(p, i, q=1):
    inv = p.setdefault("inv", {}); inv[i] = inv.get(i, 0) + q
def QP(p, k, n=1):
    t = time.strftime("%Y-%m-%d")
    qp = p.setdefault("qp", {})
    if qp.get("d") != t: p["qp"] = {"d": t}; qp = p["qp"]
    qp[k] = qp.get(k, 0) + n
def RP(self, data, uid, tid, tt, text, color="g"):
    try:
        self.replyMessageStyle(text, data, tid, tt, color=color, title="", userId=uid)
    except Exception:
        try: self.replyMessage(Message(text=text), data, tid, tt)
        except Exception: pass
def BX(t, b): return f"╔══════════════════╗\n║ {t}\n╚══════════════════╝\n{b}"
def FIGHT(p, en, ehp, eatk, edf, espd, mt=35):
    php, bhp = p["hp"], ehp
    pa = max(1, p["atk"] - edf // 3); ba = max(1, eatk - p["df"] // 3)
    log = []; sk = p.get("skills") or []; turn = 0
    while php > 0 and bhp > 0 and turn < mt:
        turn += 1
        if sk and random.random() < .35:
            s = random.choice(sk); d = int(s.get("dmg", pa) * random.uniform(.9, 1.2))
            c = s.get("cost", 10)
            if p.get("mp", 0) >= c:
                p["mp"] -= c; bhp -= d; log.append(f"T{turn}: ⚡{s['name']} →{d}")
            else:
                d = int(pa * random.uniform(.85, 1.15)); bhp -= d; log.append(f"T{turn}: Đánh →{d}")
        else:
            d = int(pa * random.uniform(.85, 1.15))
            if random.random() < .08: d = int(d * 1.8); log.append(f"T{turn}: Chí mạng →{d}")
            else: log.append(f"T{turn}: Đánh →{d}")
            bhp -= d
        if bhp <= 0: break
        d2 = int(ba * random.uniform(.85, 1.15)); php -= d2
        log.append(f"  {en} →{d2}")
    return php, bhp, log
def c_start(self, data, uid, tid, tt, args):
    if LP(uid):
        return RP(self, data, uid, tid, tt, "❌ Đã giác tỉnh rồi! Gõ .dl i", "r")
    name = " ".join(args)[:20].strip() if args else None
    p = NP(uid, name)
    SP(uid, p)
    w = p["wuhun"]
    body = f"Tên: {p['name']}\nVõ Hồn: {w['name']} ({w['type']}|{w['q']})"
    if p["twin"] and p["wuhun2"]:
        w2 = p["wuhun2"]
        body += f"\n🔥 SONG VÕ HỒN: {w2['name']} ({w2['type']}|{w2['q']})"
    body += (f"\nTiên thiên HL: {p['innate']}\nCấp 1 | {CG(1)}"
             f"\nHP {p['hp']}/{p['hp_max']} | HL {p['mp']}/{p['mp_max']}"
             f"\nATK {p['atk']} DEF {p['df']} SPD {p['spd']}"
             f"\nVàng {p['gold']}")
    if p["rings"]:
        body += f"\n💍 Thức tỉnh Hồn Hoàn: {p['rings'][0]['name']} ({p['rings'][0]['years']}n-{p['rings'][0]['color']})"
    RP(self, data, uid, tid, tt, BX("GIÁC TỈNH VÕ HỒN", body), "g")
def c_info(self, data, uid, tid, tt, p):
    RC2(p); w = p.get("wuhun") or {}
    lines = [f"👤 {p['name']} | Lv{p['level']} {CG(p['level'])}",
             f"Võ Hồn: {w.get('name')} ({w.get('type')}|{w.get('q')})"]
    if p.get("twin") and p.get("wuhun2"):
        w2 = p["wuhun2"]; lines.append(f"🔥 Song: {w2['name']} ({w2['type']})")
    lines += [f"EXP {p.get('exp',0)}/{EN(p['level'])}",
              f"HP {p['hp']}/{p['hp_max']} | HL {p['mp']}/{p['mp_max']} | STA {p['sta']}/{p['sta_max']}",
              f"ATK {p['atk']} DEF {p['df']} SPD {p['spd']}",
              f"Vàng {p['gold']} | KHT {p['kht']} | TT {p.get('innate',0)}",
              f"PVP {p.get('pw',0)}W/{p.get('pl',0)}L | TM {p.get('gid') or '—'}"]
    rings = p.get("rings") or []; mr = MX(p["level"])
    lines.append("── Hồn Hoàn ──")
    for i in range(9):
        m = "①②③④⑤⑥⑦⑧⑨"[i]
        if i < len(rings):
            r = rings[i]; lines.append(f"{m} {r['name']} {r['years']}n-{r['color']}")
        elif i < mr: lines.append(f"{m} trống")
        else: lines.append(f"{m} khóa")
    RP(self, data, uid, tid, tt, "\n".join(lines), "g")
def c_train(self, data, uid, tid, tt, p, args):
    p = RST(p)
    md = (args[0].lower() if args else "cb")
    M = {
        "cb": {"n":"Cơ bản","s":10,"e":(80,160),"h":(1,3),"cd":40},
        "nc": {"n":"Nâng cao","s":20,"e":(180,350),"h":(2,6),"cd":80},
        "vh": {"n":"Võ Hồn","s":15,"e":(130,250),"h":(3,7),"cd":70},
        "hl": {"n":"Hồn Lực","s":12,"e":(100,200),"h":(5,12),"cd":70},
    }
    alias = {"coban":"cb","nangcao":"nc","vohun":"vh","honluc":"hl"}
    md = alias.get(md, md)
    if md not in M: md = "cb"
    m = M[md]
    today = time.strftime("%Y-%m-%d")
    if p.get("tday") != today: p["tday"] = today; p["tcnt"] = 0
    if p.get("tcnt", 0) >= 40: return RP(self, data, uid, tid, tt, "❌ Hết 40 lượt/ngày!", "r")
    if time.time() - p.get("lt", 0) < m["cd"]:
        return RP(self, data, uid, tid, tt, f"⏳ CD {int(m['cd']-(time.time()-p['lt']))}s", "yl")
    if p["sta"] < m["s"]: return RP(self, data, uid, tid, tt, f"❌ Cần {m['s']} STA!", "r")
    p["sta"] -= m["s"]
    eg = random.randint(*m["e"]); hg = random.randint(*m["h"])
    up = AXP(p, eg); p["mp"] = min(p["mp_max"], p["mp"] + hg)
    p["lt"] = time.time(); p["tcnt"] = p.get("tcnt", 0) + 1; QP(p, "train")
    SP(uid, p)
    b = f"⚔ {m['n']}\nEXP +{eg} | HL +{hg}\nSTA -{m['s']} ({p['sta']}) | {p['tcnt']}/40"
    if up: b += f"\n🌟 Lv{p['level']} {CG(p['level'])}"
    RP(self, data, uid, tid, tt, b, "g")
def c_hunt_list(self, data, uid, tid, tt, p):
    lines = ["🐺 HỒN THÚ"]
    z = {}
    for i, b in BEAST.items():
        z.setdefault(b["z"], []).append((i, b))
    for zn, lst in z.items():
        lines.append(f"── {zn} ──")
        for i, b in lst:
            lines.append(f"[{i}] {b['n']} Lv{b['lv']} {b['y']}năm")
    lines.append(f"\nSăn: {_px(self)}dl s <id>")
    RP(self, data, uid, tid, tt, "\n".join(lines), "g")
def c_san(self, data, uid, tid, tt, p, args):
    p = RST(p)
    if not args or not args[0].isdigit():
        return RP(self, data, uid, tid, tt, f"Dùng: {_px(self)}dl s <id>", "yl")
    bid = int(args[0]); b = BEAST.get(bid)
    if not b: return RP(self, data, uid, tid, tt, "❌ Sai ID!", "r")
    if p["level"] + 20 < b["lv"]: return RP(self, data, uid, tid, tt, "❌ Quá mạnh!", "r")
    if p["sta"] < 15: return RP(self, data, uid, tid, tt, "❌ Cần 15 STA!", "r")
    if time.time() - p.get("lh", 0) < 12: return RP(self, data, uid, tid, tt, "⏳ CD 12s!", "yl")
    p["sta"] -= 15; p["lh"] = time.time()
    php, bhp, log = FIGHT(p, b["n"], b["hp"], b["atk"], b["df"], b["spd"])
    if bhp <= 0:
        p["hp"] = max(1, php)
        eg = random.randint(*b["exp"]); gg = random.randint(*b["g"])
        up = AXP(p, eg); p["gold"] += gg
        drop = [f"EXP+{eg}", f"Vàng+{gg}"]
        if random.random() < b["rc"]:
            ring = {"name": f"HH {b['n']}", "years": b["y"], "color": RC(b["y"]),
                    "attack": max(1, b["y"] // 45), "defense": max(1, b["y"] // 70),
                    "hp": max(10, b["y"] // 8), "skill": f"{b['n']} Chi Lực"}
            p.setdefault("pending", []).append(ring)
            drop.append(f"💍 {ring['color']} {ring['years']}n")
        if random.random() < b["bc"]:
            sl = random.choice(SLOTS)
            AIT(p, f"bone_{sl}", 1)
            drop.append(f"🦴 Hồn Cốt {SN[sl]}")
        QP(p, "hunt"); RC2(p); SP(uid, p)
        msg = "\n".join(log[-8:]) + "\n✅ THẮNG\n" + " | ".join(drop)
        if up: msg += f"\n🌟 Lv{p['level']}"
        RP(self, data, uid, tid, tt, msg, "g")
    else:
        p["hp"] = max(1, php); SP(uid, p)
        RP(self, data, uid, tid, tt, "\n".join(log[-8:]) + f"\n💀 THUA HP {p['hp']}", "r")
def c_hh(self, data, uid, tid, tt, p):
    pend = p.get("pending") or []; abs_ = p.get("rings") or []
    lines = ["💍 HỒN HOÀN", "── Đã hấp thụ ──"]
    if not abs_: lines.append("(trống)")
    for i, r in enumerate(abs_, 1):
        lines.append(f"{i}. {r['name']} {r['years']}n-{r['color']}")
    lines.append("── Chờ ──")
    if not pend: lines.append("(không)")
    else:
        for i, r in enumerate(pend, 1):
            lines.append(f"{i}. {r['name']} {r['years']}n-{r['color']}")
        lines.append(f"Hấp thụ: {_px(self)}dl ht <số>")
    lines.append(f"Vòng {len(abs_)}/{MX(p['level'])}")
    RP(self, data, uid, tid, tt, "\n".join(lines), "g")
def c_ht(self, data, uid, tid, tt, p, args):
    pend = p.get("pending") or []
    if not args or not args[0].isdigit():
        return RP(self, data, uid, tid, tt, f"{_px(self)}dl ht <số>", "yl")
    idx = int(args[0]) - 1
    if idx < 0 or idx >= len(pend): return RP(self, data, uid, tid, tt, "❌ Sai số!", "r")
    if len(p.get("rings") or []) >= MX(p["level"]):
        return RP(self, data, uid, tid, tt, f"❌ Đủ vòng (max {MX(p['level'])})!", "r")
    ring = pend.pop(idx)
    ch = .92 if ring["years"] < 1000 else (.75 if ring["years"] < 10000 else (.5 if ring["years"] < 100000 else .3))
    if random.random() > ch:
        p["sta"] = max(0, p["sta"] - 20); p["hp"] = max(1, p["hp"] - p["hp_max"] // 8)
        p["pending"] = pend; SP(uid, p)
        return RP(self, data, uid, tid, tt, "💥 Thất bại! Phản phệ STA-20", "r")
    p.setdefault("rings", []).append(ring)
    p.setdefault("skills", []).append({"name": ring.get("skill", "HK"), "dmg": 40 + ring["years"] // 25, "cost": 8 + ring["years"] // 400})
    p["pending"] = pend; RC2(p); SP(uid, p)
    RP(self, data, uid, tid, tt, f"✅ Hấp thụ {ring['name']} ({ring['years']}n-{ring['color']})!\n⚡ {ring.get('skill')}", "g")
def c_bone(self, data, uid, tid, tt, p, args):
    bones = p.get("bones") or {}
    if not args:
        lines = ["🦴 HỒN CỐT"]
        for s in SLOTS:
            b = bones.get(s)
            lines.append(f"{SN[s]}: {b['name'] if b else '—'}")
        invb = [k for k, v in (p.get("inv") or {}).items() if k.startswith("bone_") and v > 0]
        if invb:
            lines.append("Túi: " + ", ".join(f"{k}x{p['inv'][k]}" for k in invb))
            lines.append(f"Mặc: {_px(self)}dl cot mac <item>")
        return RP(self, data, uid, tid, tt, "\n".join(lines), "g")
    if args[0] == "mac" and len(args) > 1:
        item = args[1]; inv = p.get("inv") or {}
        if inv.get(item, 0) < 1: return RP(self, data, uid, tid, tt, "❌ Không có!", "r")
        parts = item.split("_"); sl = parts[1] if len(parts) > 1 and parts[1] in SLOTS else random.choice(SLOTS)
        bone = {"name": item, "atk": random.randint(15, 70), "df": random.randint(8, 40), "hp": random.randint(80, 400)}
        bones[sl] = bone; inv[item] -= 1
        if inv[item] <= 0: del inv[item]
        p["bones"] = bones; p["inv"] = inv; RC2(p); SP(uid, p)
        return RP(self, data, uid, tid, tt, f"✅ Mặc vào {SN[sl]}!", "g")
    RP(self, data, uid, tid, tt, "cot | cot mac <item>", "yl")
def c_skill(self, data, uid, tid, tt, p):
    sk = p.get("skills") or []
    if not sk: return RP(self, data, uid, tid, tt, "❌ Chưa có Hồn Kỹ!", "r")
    lines = ["⚡ HỒN KỸ"] + [f"{i}. {s['name']} DMG{s['dmg']} HL-{s['cost']}" for i, s in enumerate(sk, 1)]
    RP(self, data, uid, tid, tt, "\n".join(lines), "g")
def c_boss(self, data, uid, tid, tt, p, args):
    sub = (args[0].lower() if args else "i")
    boss = LB()
    if sub == "spawn" and _adm(uid):
        nm = random.choice(["Thái Thản Cự Viên", "Thiên Thanh Ngưu Mãng", "Hồn Thú Vương"])
        hp = random.randint(3_000_000, 7_000_000)
        boss = {"n": nm, "hp": hp, "hm": hp, "atk": random.randint(3000, 7000),
                "ex": time.time() + 1800, "dmg": {}, "ok": True}
        SB(boss)
        return RP(self, data, uid, tid, tt, f"🐉 {nm} xuất hiện! HP {hp:,}", "g")
    if not boss or not boss.get("ok") or time.time() > boss.get("ex", 0):
        return RP(self, data, uid, tid, tt, "❌ Không có Boss. Admin: dl boss spawn", "yl")
    if sub in ("a", "atk", "danh", "attack"):
        p = RST(p)
        if p["sta"] < 5: return RP(self, data, uid, tid, tt, "❌ Cần 5 STA!", "r")
        if time.time() - p.get("lb", 0) < 10: return RP(self, data, uid, tid, tt, "⏳ CD 10s!", "yl")
        p["sta"] -= 5; p["lb"] = time.time()
        dmg = int(p["atk"] * random.uniform(10, 18))
        boss["hp"] = max(0, boss["hp"] - dmg)
        boss.setdefault("dmg", {})[uid] = boss["dmg"].get(uid, 0) + dmg
        p["bdmg"] = p.get("bdmg", 0) + dmg
        ref = ""
        if random.random() < .35:
            rd = int(boss["atk"] * random.uniform(.25, .5))
            p["hp"] = max(1, p["hp"] - rd); ref = f"\n⚠ Phản -{rd}HP"
        QP(p, "boss"); SP(uid, p)
        if boss["hp"] <= 0:
            boss["ok"] = False
            rank = sorted(boss["dmg"].items(), key=lambda x: -x[1])
            lines = [f"🏆 {boss['n']} NGÃ!", "TOP:"]
            for i, (u, d) in enumerate(rank[:10], 1):
                pl = LP(u); nm = pl["name"] if pl else u
                lines.append(f"{i}. {nm} {d:,}")
                if pl:
                    if i == 1: pl["kht"] = pl.get("kht", 0) + 50; pl["gold"] += 25000; AXP(pl, 6000); AIT(pl, "chest_leg", 1)
                    elif i <= 3: pl["kht"] = pl.get("kht", 0) + 20; pl["gold"] += 10000; AXP(pl, 3000)
                    else: pl["gold"] += 2000; AXP(pl, 800)
                    SP(u, pl)
            SB(boss)
            RP(self, data, uid, tid, tt, "\n".join(lines) + ref, "g")
        else:
            SB(boss)
            RP(self, data, uid, tid, tt, f"🐉 +{dmg:,} dmg | Boss {boss['hp']:,}/{boss['hm']:,}{ref}", "g")
        return
    left = max(0, int(boss["ex"] - time.time()))
    top = sorted(boss.get("dmg", {}).items(), key=lambda x: -x[1])[:5]
    tops = "\n".join(f"{i}. {(LP(u) or {}).get('name', u)} {d:,}" for i, (u, d) in enumerate(top, 1)) or "(chưa)"
    RP(self, data, uid, tid, tt, f"🐉 {boss['n']}\nHP {boss['hp']:,}/{boss['hm']:,}\nCòn {left//60}p\n{tops}\n{_px(self)}dl boss a", "g")
def c_pvp(self, data, uid, tid, tt, p, mentions):
    p = RST(p)
    if p["sta"] < 10: return RP(self, data, uid, tid, tt, "❌ Cần 10 STA!", "r")
    if time.time() - p.get("lp", 0) < 25: return RP(self, data, uid, tid, tt, "⏳ CD 25s!", "yl")
    tid2 = None; tg = None
    if mentions:
        tid2 = str(mentions[0] if not hasattr(mentions[0], "uid") else mentions[0].uid)
        tg = LP(tid2)
    if not tg:
        cands = [u for u, pl in ALL().items() if u != uid and abs(pl.get("level", 1) - p["level"]) <= 20]
        if not cands: return RP(self, data, uid, tid, tt, "❌ Không có đối thủ!", "r")
        tid2 = random.choice(cands); tg = LP(tid2)
    if not tg: return RP(self, data, uid, tid, tt, "❌ Đối thủ chưa chơi!", "r")
    p["sta"] -= 10; p["lp"] = time.time(); RC2(tg)
    php, el, log = FIGHT(p, tg["name"], tg["hp_max"], tg["atk"], tg["df"], tg["spd"], 25)
    p["hp"] = max(1, php)
    if el <= 0:
        p["pw"] = p.get("pw", 0) + 1
        eg = 120 + tg["level"] * 5; gg = 80 + tg["level"] * 3
        up = AXP(p, eg); p["gold"] += gg
        tg["pl"] = tg.get("pl", 0) + 1; tg["hp"] = max(1, tg["hp_max"] // 2)
        QP(p, "pvp"); SP(uid, p); SP(tid2, tg)
        msg = "\n".join(log[-6:]) + f"\n🏆 Thắng {tg['name']}! EXP+{eg} Vàng+{gg}"
        if up: msg += f" 🌟Lv{p['level']}"
        RP(self, data, uid, tid, tt, msg, "g")
    else:
        p["pl"] = p.get("pl", 0) + 1; tg["pw"] = tg.get("pw", 0) + 1
        SP(uid, p); SP(tid2, tg)
        RP(self, data, uid, tid, tt, "\n".join(log[-6:]) + f"\n💀 Thua {tg['name']}", "r")
def c_nv(self, data, uid, tid, tt, p, args):
    t = time.strftime("%Y-%m-%d")
    qp = p.get("qp") or {}
    if qp.get("d") != t: qp = {"d": t}; p["qp"] = qp
    if args and args[0].lower() == "nhan":
        if p.get("daily", {}).get("qc") == t:
            return RP(self, data, uid, tid, tt, "❌ Đã nhận!", "r")
        te = tg = ok = 0
        for q in QUEST:
            if qp.get(q["k"], 0) >= q["need"]:
                te += q["exp"]; tg += q["g"]; ok += 1
        if not ok: return RP(self, data, uid, tid, tt, "❌ Chưa xong NV nào!", "r")
        up = AXP(p, te); p["gold"] += tg
        p.setdefault("daily", {})["qc"] = t; SP(uid, p)
        msg = f"🎁 {ok} NV | EXP+{te} Vàng+{tg}"
        if up: msg += f" 🌟Lv{p['level']}"
        return RP(self, data, uid, tid, tt, msg, "g")
    lines = ["📜 NHIỆM VỤ"]
    for q in QUEST:
        cur = qp.get(q["k"], 0)
        lines.append(f"{'✅' if cur >= q['need'] else '☐'} {q['n']} ({min(cur, q['need'])}/{q['need']})")
    lines.append(f"Nhận: {_px(self)}dl nv nhan")
    RP(self, data, uid, tid, tt, "\n".join(lines), "g")
def c_daily(self, data, uid, tid, tt, p):
    t = time.strftime("%Y-%m-%d")
    d = p.get("daily") or {}
    if d.get("s") == t: return RP(self, data, uid, tid, tt, "❌ Đã điểm danh!", "r")
    y = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
    st = d.get("st", 0) + 1 if d.get("s") == y else 1
    g = 250 + st * 50; e = 120 + st * 35
    p["gold"] += g; up = AXP(p, e)
    p["sta"] = min(p["sta_max"], p["sta"] + 30)
    p["daily"] = {**d, "s": t, "st": st}; SP(uid, p)
    msg = f"🎁 Điểm danh ngày {st}\nVàng+{g} EXP+{e} STA+30"
    if up: msg += f"\n🌟 Lv{p['level']}"
    RP(self, data, uid, tid, tt, msg, "g")
def c_bag(self, data, uid, tid, tt, p):
    inv = p.get("inv") or {}
    lines = [f"🎒 {p['name']}", f"Vàng {p['gold']} | KHT {p['kht']}",
             f"HH chờ {len(p.get('pending') or [])} | hấp thụ {len(p.get('rings') or [])}", "── Item ──"]
    if not inv: lines.append("(trống)")
    else:
        for k, v in inv.items(): lines.append(f"• {k} x{v}")
    lines.append(f"Dùng: {_px(self)}dl dung <item>")
    RP(self, data, uid, tid, tt, "\n".join(lines), "g")
def c_dung(self, data, uid, tid, tt, p, args):
    if not args: return RP(self, data, uid, tid, tt, "dl dung <item>", "yl")
    item = args[0]; inv = p.get("inv") or {}
    if inv.get(item, 0) < 1: return RP(self, data, uid, tid, tt, "❌ Không có!", "r")
    em = {v["i"]: v for v in SHOP.values()}
    info = em.get(item)
    inv[item] -= 1
    if inv[item] <= 0: del inv[item]
    p["inv"] = inv; msg = f"Dùng {item}!"
    if info:
        if info["e"] == "hp":
            h = int(p["hp_max"] * info["v"]); p["hp"] = min(p["hp_max"], p["hp"] + h); msg += f" HP+{h}"
        elif info["e"] == "mp":
            m = int(p["mp_max"] * info["v"]); p["mp"] = min(p["mp_max"], p["mp"] + m); msg += f" HL+{m}"
        elif info["e"] == "sta":
            p["sta"] = min(p["sta_max"], p["sta"] + info["v"]); msg += f" STA+{info['v']}"
        elif info["e"] == "exp":
            up = AXP(p, info["v"]); msg += f" EXP+{info['v']}"
            if up: msg += f" 🌟Lv{p['level']}"
    SP(uid, p); RP(self, data, uid, tid, tt, msg, "g")
def c_shop(self, data, uid, tid, tt, p, args):
    if not args:
        lines = ["🏪 SHOP"] + [f"{k}. {v['n']} — {v['p']} vàng" for k, v in SHOP.items()]
        lines.append(f"Mua: {_px(self)}dl shop mua <số>")
        return RP(self, data, uid, tid, tt, "\n".join(lines), "g")
    if args[0] == "mua" and len(args) > 1 and args[1] in SHOP:
        it = SHOP[args[1]]
        if p["gold"] < it["p"]: return RP(self, data, uid, tid, tt, "❌ Thiếu vàng!", "r")
        p["gold"] -= it["p"]; AIT(p, it["i"], 1); SP(uid, p)
        return RP(self, data, uid, tid, tt, f"✅ Mua {it['n']}!", "g")
    RP(self, data, uid, tid, tt, "Sai!", "r")
def c_top(self, data, uid, tid, tt, args):
    k = (args[0].lower() if args else "lv")
    pls = list(ALL().values())
    if k in ("boss", "dmg"):
        pls.sort(key=lambda x: -x.get("bdmg", 0))
        lines = ["🏆 TOP BOSS"] + [f"{i}. {x.get('name')} {x.get('bdmg',0):,}" for i, x in enumerate(pls[:10], 1)]
    elif k in ("pvp", "dh"):
        pls.sort(key=lambda x: -x.get("pw", 0))
        lines = ["🏆 TOP PVP"] + [f"{i}. {x.get('name')} {x.get('pw',0)}W" for i, x in enumerate(pls[:10], 1)]
    else:
        pls.sort(key=lambda x: (-x.get("level", 0), -x.get("exp", 0)))
        lines = ["🏆 TOP CẤP"] + [f"{i}. {x.get('name')} Lv{x.get('level')} {CG(x.get('level',1))}" for i, x in enumerate(pls[:10], 1)]
    RP(self, data, uid, tid, tt, "\n".join(lines), "g")
def c_tm(self, data, uid, tid, tt, p, args):
    gs = LG(); sub = (args[0].lower() if args else "i")
    if sub == "tao" and len(args) > 1:
        if p.get("gid"): return RP(self, data, uid, tid, tt, "❌ Đã có TM!", "r")
        if p["gold"] < 5000: return RP(self, data, uid, tid, tt, "❌ Cần 5000 vàng!", "r")
        name = " ".join(args[1:])[:20]; gid = f"g{int(time.time())}"
        gs[gid] = {"id": gid, "n": name, "ld": uid, "m": [uid], "lv": 1, "exp": 0, "fund": 0}
        p["gold"] -= 5000; p["gid"] = gid; SG(gs); SP(uid, p)
        return RP(self, data, uid, tid, tt, f"✅ Tạo {name}!", "g")
    if sub == "vao" and len(args) > 1:
        gid = args[1]
        if p.get("gid"): return RP(self, data, uid, tid, tt, "❌ Đã có TM!", "r")
        if gid not in gs: return RP(self, data, uid, tid, tt, "❌ Không có!", "r")
        g = gs[gid]
        if len(g["m"]) >= 20 + g["lv"] * 5: return RP(self, data, uid, tid, tt, "❌ Đầy!", "r")
        g["m"].append(uid); p["gid"] = gid; SG(gs); SP(uid, p)
        return RP(self, data, uid, tid, tt, f"✅ Vào {g['n']}!", "g")
    if sub == "roi":
        gid = p.get("gid")
        if not gid or gid not in gs: return RP(self, data, uid, tid, tt, "❌ Chưa có TM!", "r")
        g = gs[gid]
        if uid in g["m"]: g["m"].remove(uid)
        p["gid"] = None
        if not g["m"] or uid == g.get("ld"): del gs[gid]
        SG(gs); SP(uid, p)
        return RP(self, data, uid, tid, tt, "✅ Đã rời!", "g")
    if sub == "list":
        lines = ["🏯 TÔNG MÔN"] + [f"[{g['id']}] {g['n']} Lv{g['lv']} {len(g['m'])}TV" for g in list(gs.values())[:15]]
        return RP(self, data, uid, tid, tt, "\n".join(lines) or "Trống", "g")
    gid = p.get("gid")
    if not gid or gid not in gs:
        return RP(self, data, uid, tid, tt, f"TM: tao/list/vao/roi", "yl")
    g = gs[gid]
    RP(self, data, uid, tid, tt, f"🏯 {g['n']}\nLv{g['lv']} | TV {len(g['m'])} | Quỹ {g['fund']}", "g")
def c_menu(self, data, uid, tid, tt):
    pf = _px(self)
    b = (
        f"🔥 {pf}dl start [tên] — Giác tỉnh (Song VH / HH random)\n"
        f"👤 {pf}dl i — Hồ sơ\n"
        f"🏋 {pf}dl t [cb/nc/vh/hl] — Tập luyện\n"
        f"🐉 {pf}dl ht — DS Hồn Thú | {pf}dl s <id> — Săn\n"
        f"💍 {pf}dl hh — Hồn Hoàn | {pf}dl ht <số> — Hấp thụ\n"
        f"🦴 {pf}dl cot — Hồn Cốt\n"
        f"⚡ {pf}dl sk — Hồn Kỹ\n"
        f"👑 {pf}dl boss | boss a — Boss\n"
        f"⚔ {pf}dl dh [@] — Đấu Hồn\n"
        f"📜 {pf}dl nv | nv nhan — Nhiệm vụ\n"
        f"🎁 {pf}dl dd — Điểm danh\n"
        f"🎒 {pf}dl bag | dung <item>\n"
        f"🏪 {pf}dl shop | shop mua <số>\n"
        f"🏯 {pf}dl tm ... — Tông Môn\n"
        f"🏆 {pf}dl top [lv/boss/pvp]"
    )
    RP(self, data, uid, tid, tt, BX("ĐẤU LA ĐẠI LỤC", b), "g")
BUSY = set(); BL = threading.Lock()
def _run(self, message, data, userId, threadId, tt):
    uid = str(userId)
    raw = (getattr(message, "text", "") or "").strip()
    px = getattr(self, "prefix", "") or ""
    if px and raw.startswith(px): raw = raw[len(px):].strip()
    parts = raw.split()
    if parts and parts[0].lower() in ("dldl", "dl", "douluo", "daula"):
        parts = parts[1:]
    sub = parts[0].lower() if parts else "menu"
    args = parts[1:]
    mentions = []
    try:
        mentions = extractUids(data)
    except Exception:
        m = getattr(data, "mentions", None) or []
        mentions = [getattr(x, "uid", x) for x in m]
    if sub in ("start", "batdau", "gt", "giactinh"):
        return c_start(self, data, uid, threadId, tt, args)
    p = LP(uid)
    if not p and sub not in ("menu", "help", "?", "top"):
        return RP(self, data, uid, threadId, tt, f"❌ Chưa giác tỉnh!\n{_px(self)}dl start [tên]", "r")
    if p: p = RST(p)
    if sub in ("menu", "help", "?"): c_menu(self, data, uid, threadId, tt)
    elif sub in ("i", "info", "tt", "hoso"): c_info(self, data, uid, threadId, tt, p)
    elif sub in ("t", "train", "lt", "luyentap"): c_train(self, data, uid, threadId, tt, p, args)
    elif sub in ("beast", "honthu"): c_hunt_list(self, data, uid, threadId, tt, p)
    elif sub in ("s", "san", "hunt"): c_san(self, data, uid, threadId, tt, p, args)
    elif sub in ("hh", "honhoan"): c_hh(self, data, uid, threadId, tt, p)
    elif sub in ("ht", "hapthu"):
        if args and args[0].isdigit(): c_ht(self, data, uid, threadId, tt, p, args)
        else: c_hunt_list(self, data, uid, threadId, tt, p)
    elif sub in ("cot", "honcot", "bone"): c_bone(self, data, uid, threadId, tt, p, args)
    elif sub in ("sk", "skill", "hk"): c_skill(self, data, uid, threadId, tt, p)
    elif sub == "boss": c_boss(self, data, uid, threadId, tt, p, args)
    elif sub in ("dh", "dauhon", "pvp"): c_pvp(self, data, uid, threadId, tt, p, mentions)
    elif sub in ("nv", "nhiemvu", "quest"): c_nv(self, data, uid, threadId, tt, p, args)
    elif sub in ("dd", "daily", "diemdanh"): c_daily(self, data, uid, threadId, tt, p)
    elif sub in ("bag", "tui", "inv"): c_bag(self, data, uid, threadId, tt, p)
    elif sub in ("dung", "use"): c_dung(self, data, uid, threadId, tt, p, args)
    elif sub == "shop": c_shop(self, data, uid, threadId, tt, p, args)
    elif sub in ("top", "bxh"): c_top(self, data, uid, threadId, tt, args)
    elif sub in ("tm", "tongmon", "guild"): c_tm(self, data, uid, threadId, tt, p, args)
    else:
        RP(self, data, uid, threadId, tt, f"❓ {_px(self)}dl menu", "yl")
def DldlCommand(self, message, data, userId, threadId, thread_type):
    uid = str(userId)
    with BL:
        if uid in BUSY:
            return RP(self, data, uid, threadId, thread_type, "⏳ Đang xử lý...", "yl")
        BUSY.add(uid)
    try:
        _run(self, message, data, userId, threadId, thread_type)
    except Exception as e:
        print("[DL]", e)
        try: RP(self, data, uid, threadId, thread_type, f"❌ {e}", "r")
        except Exception: pass
    finally:
        with BL:
            BUSY.discard(uid)
dependencies = {
    "name": "dldl",
    "permission": 0,
    "cooldown": 0,
    "description": "Đấu La Đại Lục — lệnh tắt",
    "alias": ["dl", "douluo", "daula"],
    "main": DldlCommand,
}