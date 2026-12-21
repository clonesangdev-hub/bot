from __future__ import annotations
import os, re, json, time, random, logging, threading
from copy import deepcopy
from pathlib import Path
from app.core.index import *
from api.util.msg import Message
logger = logging.getLogger("zacl")
_MOD = Path(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = Path("data/zacl")
PLAYERS_DIR = DATA_DIR / "players"
CLANS_FILE = DATA_DIR / "clans.json"
CODES_FILE = DATA_DIR / "codes.json"
BOSS_FILE = DATA_DIR / "worldboss.json"
PLAYERS_DIR.mkdir(parents=True, exist_ok=True)
_lock = threading.RLock()
COMBATS, PVP_PENDING, TRADES = {}, {}, {}
R, G, Y, O = "c_db342e", "c_15a85f", "c_f7b503", "c_f27806"
DIV = "────────────────────"
def _dem_utf16(s):
    n = 0
    for ch in str(s or ""):
        n += 2 if ord(ch) > 0xFFFF else 1
    return n
def _fmt(n):
    try: return f"{int(n):,}".replace(",", ".")
    except Exception: return str(n)
def _cc(self):
    try: return getattr(self, "prefix", None) or "_"
    except Exception: return "_"
def _reply_rich(self, data, threadId, type, parts, userId=None):
    cursor, styles, out = 0, [], []
    for text, style in parts:
        text = str(text)
        if style == "b": tag = "b,f_12"
        elif style and str(style).endswith("+b"): tag = f"{str(style)[:-2]},b,f_12"
        elif style: tag = f"{style},f_12"
        else: tag = None
        if tag: styles.append({"start": cursor, "len": _dem_utf16(text), "st": tag})
        out.append(text); cursor += _dem_utf16(text)
    msg = Message(text="".join(out))
    if styles: msg.style = json.dumps({"styles": styles, "ver": 0})
    try: return self.replyMessage(msg, data, threadId, type)
    except Exception:
        try: return self.sendMessage(msg, threadId, type)
        except Exception as e: logger.error(f"[zacl] {e}")
def _find_json(name):
    for c in [DATA_DIR/name, _MOD/name, _MOD/"data"/name, _MOD/"zacl_data"/name, Path("zacl_data")/name, Path("data/zacl")/name]:
        if c.is_file(): return c
    return None
def _load_game_data():
    areas, items, monsters = {}, {}, {}
    p = _find_json("areas.json")
    if p:
        raw = json.loads(p.read_text(encoding="utf-8"))
        for a in (raw.get("areas") or []): areas[a["id"]] = a
    p = _find_json("items.json")
    if p:
        raw = json.loads(p.read_text(encoding="utf-8"))
        for it in (raw.get("items") or []): items[it["id"]] = it
    p = _find_json("monsters.json")
    if p:
        raw = json.loads(p.read_text(encoding="utf-8"))
        for m in (raw.get("monsters") or []): monsters[m["id"]] = m
    logger.info(f"[zacl] areas={len(areas)} items={len(items)} monsters={len(monsters)}")
    return areas, items, monsters
AREAS, ITEMS, MONSTERS = _load_game_data()
if not AREAS:
    AREAS = {"town": {"id":"town","name":"Thị Trấn","description":"An toàn","isHostile":False,"monsters":[],"connections":["forest_1"],"npcs":[]},
             "forest_1": {"id":"forest_1","name":"Rừng","description":"Quái","isHostile":True,"monsters":["slime1"],"connections":["town"],"npcs":[]}}
if not MONSTERS:
    MONSTERS = {"slime1": {"id":"slime1","name":"Slime","level":1,"stats":{"hp":50,"attack":8,"defense":3,"speed":5},"exp":10,"gold":5,"drops":[],"area":"forest_1"}}
if not ITEMS:
    ITEMS = {"potion": {"id":"potion","name":"Bình Máu","type":"consumable","effects":{"heal":50},"price":20,"sellPrice":8}}
CLASSES = {
    "warrior":{"name":"Chiến Binh","hp":130,"mp":35,"atk":15,"def":12,"spd":8},
    "mage":{"name":"Pháp Sư","hp":85,"mp":90,"atk":20,"def":5,"spd":9},
    "archer":{"name":"Cung Thủ","hp":100,"mp":50,"atk":17,"def":7,"spd":13},
    "assassin":{"name":"Sát Thủ","hp":90,"mp":45,"atk":18,"def":6,"spd":15},
    "tank":{"name":"Hộ Vệ","hp":160,"mp":30,"atk":12,"def":16,"spd":6},
}
SKILLS = {
    "slash":{"name":"Chém Mạnh","mp":8,"mult":1.6,"classes":["warrior","tank"],"level":1},
    "fireball":{"name":"Cầu Lửa","mp":15,"mult":2.1,"classes":["mage"],"level":1},
    "arrow_rain":{"name":"Mưa Tên","mp":12,"mult":1.9,"classes":["archer"],"level":1},
    "backstab":{"name":"Đâm Lén","mp":10,"mult":2.3,"classes":["assassin"],"level":1},
    "heal_light":{"name":"Hồi Quang","mp":12,"heal":60,"classes":list(CLASSES),"level":2},
    "berserk":{"name":"Cuồng Nộ","mp":20,"mult":2.6,"classes":["warrior","tank"],"level":12},
    "ice_lance":{"name":"Băng Thương","mp":18,"mult":2.4,"classes":["mage"],"level":8},
    "snipe":{"name":"Bắn Tỉa","mp":16,"mult":2.5,"classes":["archer"],"level":8},
    "shadow":{"name":"Ẩn Thân","mp":14,"mult":2.8,"classes":["assassin"],"level":8},
}
QUESTS = {
    "q1":{"name":"Săn Rừng 1","area":"forest_1","need":5,"reward_exp":80,"reward_gold":60},
    "q2":{"name":"Thám Hang","area":"cave_1","need":8,"reward_exp":250,"reward_gold":180},
    "q3":{"name":"Núi Lửa","area":"volcano_path","need":5,"reward_exp":600,"reward_gold":400},
}
DEFAULT_CODES = {"ZACL2024":{"gold":500,"once":True},"WARRIOR":{"gold":200,"exp":100,"once":True},"WELCOME":{"gold":150,"once":True}}
START_AREA = "town" if "town" in AREAS else next(iter(AREAS))
def _ppath(uid): return PLAYERS_DIR / f"{uid}.json"
def _load_json(path, default):
    with _lock:
        path = Path(path)
        if not path.exists(): return deepcopy(default)
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return deepcopy(default)
def _save_json(path, data):
    with _lock:
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e: logger.error(f"save {e}")
def load_player(uid):
    path = _ppath(uid)
    with _lock:
        if not path.exists(): return None
        try: return json.loads(path.read_text(encoding="utf-8"))
        except Exception: return None
def save_player(p): _save_json(_ppath(p["uid"]), p)
def _default_player(uid, name, class_id):
    c = CLASSES[class_id]
    starters = [k for k,s in SKILLS.items() if class_id in s["classes"] and s.get("level",1)<=1]
    inv = {}
    for pid in ITEMS:
        if ITEMS[pid].get("type")=="consumable" and ITEMS[pid].get("price",9999)<=100:
            inv[pid] = 3; break
    return {"uid":str(uid),"name":name,"class":class_id,"level":1,"exp":0,"exp_next":100,"gold":100,
            "hp":c["hp"],"max_hp":c["hp"],"mp":c["mp"],"max_mp":c["mp"],
            "base_atk":c["atk"],"base_def":c["def"],"base_spd":c["spd"],"area":START_AREA,
            "inventory":inv,"equipment":{"weapon":None,"armor":None,"helmet":None,"boots":None,"shield":None,"cape":None},
            "skills":starters[:2],"quests":{},"quests_done":[],"kills_area":{},"codes_used":[],"clan":None,"created":time.time()}
def _exp_need(lv): return int(100*(1.38**(lv-1)))
def _add_exp(p, amount):
    p["exp"] += int(amount); lv=0
    while p["exp"] >= p["exp_next"]:
        p["exp"]-=p["exp_next"]; p["level"]+=1; lv+=1; p["exp_next"]=_exp_need(p["level"])
        p["max_hp"]+=14; p["max_mp"]+=6; p["base_atk"]+=2; p["base_def"]+=1; p["base_spd"]+=1
        p["hp"]=p["max_hp"]; p["mp"]=p["max_mp"]
    return lv
def _item_stat(it, key):
    if not it: return 0
    st = it.get("stats") or {}
    return int(st.get(key) or st.get({"atk":"attack","def":"defense"}.get(key,key)) or 0)
def _stats(p):
    atk, de, spd = p["base_atk"], p["base_def"], p["base_spd"]
    for iid in (p.get("equipment") or {}).values():
        if iid and iid in ITEMS:
            it=ITEMS[iid]; atk+=_item_stat(it,"attack"); de+=_item_stat(it,"defense"); spd+=_item_stat(it,"speed")
    return {"atk":atk,"def":de,"spd":spd}
def _name(self, uid):
    try:
        if hasattr(self,"userText"):
            n=self.userText(uid)
            if n: return str(n)[:24]
    except Exception: pass
    return str(uid)[-8:]
def _need(self, uid, data, threadId, type, userId):
    p = load_player(uid)
    if not p:
        _reply_rich(self, data, threadId, type, [("❌ CHƯA ĐĂNG KÝ\n", f"{R}+b"),("Gõ ",None),(f"{_cc(self)}zw dangky <class>", f"{Y}+b")], userId)
        return None
    return p
def _inv_add(p,iid,qty=1):
    inv=p.setdefault("inventory",{}); inv[iid]=inv.get(iid,0)+qty
def _inv_take(p,iid,qty=1):
    inv=p.get("inventory") or {}
    if inv.get(iid,0)<qty: return False
    inv[iid]-=qty
    if inv[iid]<=0: inv.pop(iid)
    p["inventory"]=inv; return True
def _area_monsters(aid):
    a=AREAS.get(aid) or {}
    mids=list(a.get("monsters") or [])
    if not mids: mids=[mid for mid,m in MONSTERS.items() if m.get("area")==aid]
    return mids
def _shop_items(aid):
    a=AREAS.get(aid) or {}
    if a.get("shop"): return [i for i in a["shop"] if i in ITEMS]
    out=[]
    for iid,it in ITEMS.items():
        t=it.get("type")
        if t=="consumable" and it.get("price",0)<=2000: out.append(iid)
        elif t in ("weapon","armor","helmet","boots","shield") and it.get("price",99999)<=800: out.append(iid)
    return out[:25]
def _p_hit(p, combat, mult=1.0):
    st=_stats(p)
    dmg=max(1,int(st["atk"]*mult - combat["def"]*0.35 + random.randint(-3,5)))
    crit=random.random()<0.10+st["spd"]*0.004
    if crit: dmg=int(dmg*1.55)
    combat["hp"]=max(0,combat["hp"]-dmg)
    return dmg, crit
def _m_hit(p, combat):
    st=_stats(p)
    dmg=max(1,combat["atk"]-st["def"]//2+random.randint(-2,4))
    p["hp"]=max(0,p["hp"]-dmg); return dmg
def _win(self, data, threadId, type, userId, p, combat):
    COMBATS.pop(str(userId), None)
    exp, gold = combat["exp"], combat["gold"]+random.randint(0,5)
    lv=_add_exp(p,exp); p["gold"]+=gold
    area=p.get("area"); p.setdefault("kills_area",{})[area]=p.get("kills_area",{}).get(area,0)+1
    drops=[]
    for d in combat.get("drops") or []:
        if random.random()<float(d.get("chance") or 0.25):
            iid=d.get("itemId") or d.get("id")
            if iid and iid in ITEMS:
                amt=int(d.get("amount") or 1); _inv_add(p,iid,amt); drops.append(f"{ITEMS[iid].get('name',iid)} x{amt}")
    qlog=[]
    for qid,q in QUESTS.items():
        if qid in (p.get("quests_done") or []) or qid not in (p.get("quests") or {}): continue
        if q.get("area")==area:
            prog=min(q["need"], int(p["quests"].get(qid,0))+1); p["quests"][qid]=prog
            qlog.append(f"{q['name']}: {prog}/{q['need']}")
    save_player(p)
    parts=[("🏆 THẮNG\n", f"{G}+b"),(f"Hạ {combat['name']}!\n",None),(f"+{_fmt(exp)} EXP · +{_fmt(gold)}v\n", f"{Y}+b"),
           ("HP ",None),(f"{_fmt(p['hp'])}/{_fmt(p['max_hp'])}", f"{G}+b")]
    if drops: parts.append((f"\nDrop: {', '.join(drops)}",None))
    if lv: parts.append((f"\n⬆ LEVEL {p['level']}!", f"{Y}+b"))
    if qlog: parts.append(("\n"+"\n".join(qlog),None))
    _reply_rich(self, data, threadId, type, parts, userId)
def _lose(self, data, threadId, type, userId, p):
    COMBATS.pop(str(userId), None)
    lost=max(1,p["gold"]//15); p["gold"]=max(0,p["gold"]-lost)
    p["hp"]=max(1,p["max_hp"]//4); p["area"]=START_AREA; save_player(p)
    _reply_rich(self, data, threadId, type, [("💀 THUA\n", f"{R}+b"),(f"-{_fmt(lost)}v · về {AREAS.get(START_AREA,{}).get('name')}\n",None),
        ("HP ",None),(f"{_fmt(p['hp'])}", f"{G}+b")], userId)
def _help_menu(self, data, threadId, type, userId):
    pref=_cc(self)
    rows=[("📗","coban","Tân thủ · Đăng ký · Chỉ số"),("🗺️","khampha","Khu vực · Di chuyển · NPC"),
          ("⚔️","combat","Săn quái · Skill · Chí mạng"),("💰","kinhte","Shop · Trade · Code"),
          ("📜","quest","Nhiệm vụ · BXH"),("🛡️","clan","Bang · PvP · World Boss"),("⚡","nhanh","Phím tắt")]
    parts=[("⚔️ ZACL WARRIOR\n", f"{Y}+b"),(f"{DIV}\n",None),("Chọn mục: ",None),(f"{pref}zw help <mục>\n", f"{Y}+b"),(f"{DIV}\n",None)]
    for icon,key,title in rows:
        parts += [(f"{icon} ",None),(key, f"{Y}+b"),(f" — {title}\n",None)]
    parts += [(f"{DIV}\n",None),("VD: ",None),(f"{pref}zw help coban", f"{Y}+b")]
    _reply_rich(self, data, threadId, type, parts, userId)
def _help_cat(self, data, threadId, type, userId, cat):
    P=_cc(self)+"zw"
    def L(title, rows):
        parts=[(title+"\n", f"{Y}+b"),(f"{DIV}\n",None)]
        for cmd,desc in rows:
            parts += [(f"  {cmd}", f"{Y}+b"),(f" — {desc}\n",None)]
        parts.append((DIV,None)); _reply_rich(self, data, threadId, type, parts, userId)
    if cat in ("coban","tanthu","basic"):
        L("📗 TÂN THỦ",[(f"{P} dangky warrior","Tạo NV"),(f"{P} stats","Chỉ số · HP xanh"),
            (f"{P} inv / eq","Túi / trang bị"),(f"{P} use/equip <id>","Dùng / mặc"),(f"{P} rest","Hồi full")])
    elif cat in ("khampha","area"):
        L("🗺️ KHÁM PHÁ",[(f"{P} area","Khu hiện tại"),(f"{P} move <id>","Di chuyển"),
            (f"{P} list monsters","Quái"),(f"{P} list npc","NPC"),(f"{P} talk <id>","Nói NPC"),(f"{P} hunt","Săn")])
    elif cat in ("combat","pk"):
        L("⚔️ CHIẾN ĐẤU",[(f"{P} attack","Đánh · [CHÍ MẠNG] đỏ"),(f"{P} skill <id>","Skill"),
            (f"{P} learn","Học skill"),(f"{P} flee","Chạy"),(f"{P} pvp @user","Thách đấu")])
    elif cat in ("kinhte","shop"):
        L("💰 KINH TẾ",[(f"{P} shop","Cửa hàng"),(f"{P} buy/sell <id>","Mua/bán"),
            (f"{P} trade @user <id>","Giao dịch"),(f"{P} code WELCOME","Giftcode")])
    elif cat in ("quest","nv"):
        L("📜 QUEST",[(f"{P} quest","Danh sách"),(f"{P} quest accept q1","Nhận"),(f"{P} quest done q1","Trả"),(f"{P} rank","BXH")])
    elif cat in ("clan","boss","wb"):
        L("🛡️ BANG · BOSS",[(f"{P} clan create Tên","Tạo bang"),(f"{P} clan join/list/leave","Quản lý"),
            (f"{P} worldboss","Xem boss"),(f"{P} wb attack","Đánh boss")])
    elif cat in ("nhanh","tat"):
        L("⚡ TẮT",[(f"{P} tt","stats"),(f"{P} b","inv"),(f"{P} atk","attack"),(f"{P} sk","skill"),(f"{P} wb","boss")])
    else: _help_menu(self, data, threadId, type, userId)
def cmd_dangky(self, data, threadId, type, userId, args):
    uid=str(userId)
    if load_player(uid):
        _reply_rich(self, data, threadId, type, [("⚠️ ĐÃ CÓ NV", f"{Y}+b")], userId); return
    if not args or args[0].lower() not in CLASSES:
        parts=[("🗡️ ĐĂNG KÝ\n", f"{Y}+b")]
        for k,c in CLASSES.items():
            parts += [(f"  {k}", f"{Y}+b"),(f" — {c['name']}\n",None)]
        parts += [("VD: ",None),(f"{_cc(self)}zw dangky warrior", f"{Y}+b")]
        _reply_rich(self, data, threadId, type, parts, userId); return
    cid=args[0].lower(); p=_default_player(uid,_name(self,uid),cid); save_player(p)
    _reply_rich(self, data, threadId, type, [("✅ TẠO NV\n", f"{G}+b"),(f"{p['name']} · {CLASSES[cid]['name']}\n","b"),
        ("HP ",None),(f"{p['hp']}", f"{G}+b"),(f" · Vàng {p['gold']}\n",None),(f"{_cc(self)}zw hunt", f"{Y}+b")], userId)
def cmd_stats(self, data, threadId, type, userId, p):
    st=_stats(p); c=CLASSES.get(p["class"],{}); area=AREAS.get(p["area"],{}); eq=p.get("equipment") or {}
    parts=[("📊 CHỈ SỐ\n", f"{G}+b"),(f"{p['name']} · Lv.{p['level']} {c.get('name')}\n","b"),
           (f"EXP {p['exp']}/{p['exp_next']}\n",None),("HP ",None),(f"{_fmt(p['hp'])}/{_fmt(p['max_hp'])}", f"{G}+b"),
           (f" · MP {p['mp']}/{p['max_mp']}\n",None),(f"ATK {st['atk']} DEF {st['def']} SPD {st['spd']}\n",None),
           (f"💰 {_fmt(p['gold'])} · 🗺️ {area.get('name',p['area'])}\n", f"{Y}+b")]
    for slot,iid in eq.items():
        if iid: parts.append((f"  {slot}: {ITEMS.get(iid,{}).get('name',iid)}\n",None))
    parts.append((f"Skill: {', '.join(p.get('skills') or []) or '—'}",None))
    _reply_rich(self, data, threadId, type, parts, userId)
def cmd_inv(self, data, threadId, type, userId, p):
    inv=p.get("inventory") or {}
    if not inv: _reply_rich(self, data, threadId, type, [("🎒 Trống", f"{Y}+b")], userId); return
    parts=[("🎒 TÚI\n", f"{G}+b")]
    for iid,q in list(inv.items())[:40]:
        parts += [(f"  {iid}", f"{Y}+b"),(f": {ITEMS.get(iid,{}).get('name',iid)} x{q}\n",None)]
    _reply_rich(self, data, threadId, type, parts, userId)
def cmd_eq(self, data, threadId, type, userId, p):
    eq=p.get("equipment") or {}
    parts=[("🛡️ TRANG BỊ\n", f"{G}+b")]
    for slot in ("weapon","armor","helmet","boots","shield","cape"):
        iid=eq.get(slot); parts.append((f"  {slot}: {ITEMS.get(iid,{}).get('name','—') if iid else '—'}\n",None))
    parts += [(f"{_cc(self)}zw equip <id>", f"{Y}+b")]
    _reply_rich(self, data, threadId, type, parts, userId)
def cmd_use(self, data, threadId, type, userId, p, args):
    if not args: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw use <id>", f"{Y}+b")], userId); return
    iid=args[0]; it=ITEMS.get(iid)
    if not it or it.get("type") not in ("consumable","skill_book"):
        _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    if not _inv_take(p,iid): _reply_rich(self, data, threadId, type, [("❌ Thiếu", f"{R}+b")], userId); return
    parts=[("✅ ", f"{G}+b"),(it.get("name","")+"\n","b")]; eff=it.get("effects") or {}
    if "heal" in eff or it.get("heal"):
        h=int(eff.get("heal") or it.get("heal") or 50); b=p["hp"]; p["hp"]=min(p["max_hp"],p["hp"]+h)
        parts += [("HP ",None),(f"{_fmt(b)}→{_fmt(p['hp'])}", f"{G}+b")]
    if eff.get("special")=="exp_boost":
        g=_add_exp(p,500); parts.append(("\n+500 EXP", f"{Y}+b"))
        if g: parts.append((f" ⬆{p['level']}", f"{Y}+b"))
    save_player(p); _reply_rich(self, data, threadId, type, parts, userId)
def cmd_equip(self, data, threadId, type, userId, p, args):
    if not args: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw equip <id>", f"{Y}+b")], userId); return
    iid=args[0]; it=ITEMS.get(iid)
    sm={"weapon":"weapon","armor":"armor","helmet":"helmet","boots":"boots","shield":"shield","cape":"cape","accessory":"cape"}
    if not it or it.get("type") not in sm: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    req=(it.get("requirements") or {}).get("level",1)
    if p["level"]<req: _reply_rich(self, data, threadId, type, [("❌ Lv", f"{R}+b"),(str(req), f"{Y}+b")], userId); return
    if not _inv_take(p,iid): _reply_rich(self, data, threadId, type, [("❌ Thiếu", f"{R}+b")], userId); return
    slot=sm[it["type"]]; eq=p.setdefault("equipment",{}); old=eq.get(slot)
    if old: _inv_add(p,old)
    eq[slot]=iid; save_player(p)
    _reply_rich(self, data, threadId, type, [("✅ ", f"{G}+b"),(it.get("name",iid),"b")], userId)
def cmd_unequip(self, data, threadId, type, userId, p, args):
    slot=(args[0].lower() if args else "")
    if slot not in ("weapon","armor","helmet","boots","shield","cape"):
        _reply_rich(self, data, threadId, type, [("❓ unequip <slot>", f"{Y}+b")], userId); return
    eq=p.get("equipment") or {}; iid=eq.get(slot)
    if not iid: _reply_rich(self, data, threadId, type, [("⚠️ Trống", f"{Y}+b")], userId); return
    _inv_add(p,iid); eq[slot]=None; save_player(p)
    _reply_rich(self, data, threadId, type, [("✅ Tháo", f"{G}+b")], userId)
def cmd_rest(self, data, threadId, type, userId, p):
    if str(userId) in COMBATS: _reply_rich(self, data, threadId, type, [("❌ Combat", f"{R}+b")], userId); return
    cost=max(5,p["level"]*3)
    if p["gold"]<cost: _reply_rich(self, data, threadId, type, [("❌ Vàng", f"{R}+b")], userId); return
    p["gold"]-=cost; p["hp"]=p["max_hp"]; p["mp"]=p["max_mp"]; save_player(p)
    _reply_rich(self, data, threadId, type, [("💤 REST · HP ", f"{G}+b"),(f"{_fmt(p['hp'])}", f"{G}+b")], userId)
def cmd_respawn(self, data, threadId, type, userId, p):
    COMBATS.pop(str(userId),None); p["hp"]=max(1,p["max_hp"]//3); p["area"]=START_AREA; save_player(p)
    _reply_rich(self, data, threadId, type, [("♻️ Về ", f"{Y}+b"),(AREAS.get(START_AREA,{}).get("name",""),"b")], userId)
def cmd_area(self, data, threadId, type, userId, p):
    a=AREAS.get(p["area"],{}); mons=_area_monsters(p["area"])
    mnames=[MONSTERS[m]["name"] for m in mons if m in MONSTERS][:8]
    conns=a.get("connections") or []; npcs=[n.get("id") for n in (a.get("npcs") or [])]
    parts=[("🗺️ ", f"{G}+b"),(f"{a.get('name',p['area'])}\n","b"),(f"{a.get('description','')}\n",None),
           (f"Quái: {', '.join(mnames) or '—'}\n",None),(f"NPC: {', '.join(npcs) or '—'}\n",None),("Đi: ",None)]
    for c in conns: parts += [(c, f"{Y}+b"),(" ",None)]
    parts.append((f"\n{_cc(self)}zw move <id>", f"{Y}+b"))
    _reply_rich(self, data, threadId, type, parts, userId)
def cmd_move(self, data, threadId, type, userId, p, args):
    if str(userId) in COMBATS: _reply_rich(self, data, threadId, type, [("❌ Combat", f"{R}+b")], userId); return
    if not args: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw move forest_1", f"{Y}+b")], userId); return
    dest=args[0]; cur=AREAS.get(p["area"],{})
    if dest not in (cur.get("connections") or []) or dest not in AREAS:
        _reply_rich(self, data, threadId, type, [("❌ Có: ", f"{R}+b"),(", ".join(cur.get("connections") or []), f"{Y}+b")], userId); return
    p["area"]=dest; save_player(p)
    _reply_rich(self, data, threadId, type, [("✅ → ", f"{G}+b"),(AREAS[dest].get("name",dest),"b")], userId)
def cmd_list(self, data, threadId, type, userId, p, args):
    what=(args[0].lower() if args else "monsters")
    if what.startswith("mon"):
        parts=[("👹 QUÁI\n", f"{O}+b")]
        for mid in _area_monsters(p["area"]):
            m=MONSTERS.get(mid,{}); st=m.get("stats") or {}
            parts += [(f"  {mid}", f"{Y}+b"),(f": {m.get('name')} Lv{m.get('level')} HP{st.get('hp')}\n",None)]
        _reply_rich(self, data, threadId, type, parts or [("—",None)], userId)
    else:
        parts=[("👤 NPC\n", f"{Y}+b")]
        for n in (AREAS.get(p["area"],{}).get("npcs") or []):
            parts += [(f"  {n.get('id')}", f"{Y}+b"),(f": {n.get('name')}\n",None)]
        _reply_rich(self, data, threadId, type, parts or [("—",None)], userId)
def cmd_talk(self, data, threadId, type, userId, p, args):
    if not args: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw talk <npc>", f"{Y}+b")], userId); return
    nid=args[0]; a=AREAS.get(p["area"],{})
    npc=next((n for n in (a.get("npcs") or []) if n.get("id")==nid), None)
    if not npc: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    _reply_rich(self, data, threadId, type, [("💬 ",None),(npc.get("name","")+"\n","b"),(f"\"{npc.get('description','...')}\"",None)], userId)
def cmd_hunt(self, data, threadId, type, userId, p):
    uid=str(userId)
    if uid in COMBATS: _reply_rich(self, data, threadId, type, [("⚠️ Đang combat", f"{Y}+b")], userId); return
    pool=_area_monsters(p["area"])
    if not pool: _reply_rich(self, data, threadId, type, [("❌ Khu an toàn", f"{R}+b")], userId); return
    mid=random.choice(pool); m=MONSTERS[mid]; st=m.get("stats") or {}
    COMBATS[uid]={"id":mid,"name":m["name"],"hp":int(st.get("hp",50)),"max_hp":int(st.get("hp",50)),
        "atk":int(st.get("attack",10)),"def":int(st.get("defense",5)),"spd":int(st.get("speed",8)),
        "exp":int(m.get("exp",10)),"gold":int(m.get("gold",5)),"drops":list(m.get("drops") or []),"started":time.time()}
    c=COMBATS[uid]
    _reply_rich(self, data, threadId, type, [("⚔️ CHIẾN ĐẤU\n", f"{O}+b"),(f"Gặp {c['name']}!\n","b"),
        ("Quái HP ",None),(f"{_fmt(c['hp'])}", f"{G}+b"),("\nHP bạn ",None),(f"{_fmt(p['hp'])}/{_fmt(p['max_hp'])}", f"{G}+b"),
        ("\n",None),(f"{_cc(self)}zw attack", f"{Y}+b"),(" · ",None),(f"{_cc(self)}zw skill", f"{Y}+b")], userId)
def cmd_attack(self, data, threadId, type, userId, p):
    uid=str(userId); combat=COMBATS.get(uid)
    if not combat:
        _reply_rich(self, data, threadId, type, [("❌ ", f"{R}+b"),(f"{_cc(self)}zw hunt", f"{Y}+b")], userId); return
    dmg,crit=_p_hit(p,combat)
    parts=[("⚔️ TẤN CÔNG\n", f"{O}+b"),(f"Đánh {combat['name']}: ",None),(f"{_fmt(dmg)}", f"{O}+b")]
    if crit: parts.append((" [CHÍ MẠNG]", f"{R}+b"))
    parts += [("\nQuái HP ",None),(f"{_fmt(combat['hp'])}/{_fmt(combat['max_hp'])}", f"{G}+b")]
    if combat["hp"]<=0:
        save_player(p); _reply_rich(self, data, threadId, type, parts, userId); _win(self, data, threadId, type, userId, p, combat); return
    md=_m_hit(p,combat)
    parts += [(f"\n{combat['name']}: ",None),(f"{_fmt(md)}", f"{R}+b"),("\nHP bạn ",None),(f"{_fmt(p['hp'])}/{_fmt(p['max_hp'])}", f"{G}+b")]
    save_player(p); _reply_rich(self, data, threadId, type, parts, userId)
    if p["hp"]<=0: _lose(self, data, threadId, type, userId, p)
def cmd_skill(self, data, threadId, type, userId, p, args):
    uid=str(userId); combat=COMBATS.get(uid)
    if not args:
        parts=[("✨ SKILL\n", f"{Y}+b")]
        for sid in p.get("skills") or []:
            s=SKILLS.get(sid,{}); parts += [(f"  {sid}", f"{Y}+b"),(f": {s.get('name')} MP{s.get('mp',0)}\n",None)]
        _reply_rich(self, data, threadId, type, parts, userId); return
    if not combat: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    sid=args[0].lower()
    if sid not in (p.get("skills") or []): _reply_rich(self, data, threadId, type, [("❌ Chưa học", f"{R}+b")], userId); return
    sk=SKILLS[sid]
    if p["mp"]<sk.get("mp",0): _reply_rich(self, data, threadId, type, [("❌ MP", f"{R}+b")], userId); return
    p["mp"]-=sk["mp"]
    if sk.get("heal"):
        b=p["hp"]; p["hp"]=min(p["max_hp"],p["hp"]+sk["heal"]); save_player(p)
        _reply_rich(self, data, threadId, type, [("✨ ",None),(sk["name"]+"\n","b"),("HP ",None),(f"{_fmt(b)}→{_fmt(p['hp'])}", f"{G}+b")], userId); return
    dmg,crit=_p_hit(p,combat,mult=sk.get("mult",1.5))
    parts=[("✨ ",None),(sk["name"]+": ","b"),(f"{_fmt(dmg)}", f"{O}+b")]
    if crit: parts.append((" [CHÍ MẠNG]", f"{R}+b"))
    parts += [("\nQuái HP ",None),(f"{_fmt(combat['hp'])}/{_fmt(combat['max_hp'])}", f"{G}+b")]
    if combat["hp"]<=0:
        save_player(p); _reply_rich(self, data, threadId, type, parts, userId); _win(self, data, threadId, type, userId, p, combat); return
    md=_m_hit(p,combat)
    parts += [(f"\n{combat['name']}: ",None),(f"{_fmt(md)}", f"{R}+b"),(" · HP ",None),(f"{_fmt(p['hp'])}/{_fmt(p['max_hp'])}", f"{G}+b")]
    save_player(p); _reply_rich(self, data, threadId, type, parts, userId)
    if p["hp"]<=0: _lose(self, data, threadId, type, userId, p)
def cmd_learn(self, data, threadId, type, userId, p, args):
    cid=p["class"]
    if not args:
        parts=[("📖 LEARN\n", f"{Y}+b")]
        for sid,s in SKILLS.items():
            if cid not in s["classes"]: continue
            have="✓" if sid in (p.get("skills") or []) else f"Lv{s.get('level',1)}"
            parts += [(f"  {sid}", f"{Y}+b"),(f": {s['name']} [{have}]\n",None)]
        _reply_rich(self, data, threadId, type, parts, userId); return
    sid=args[0].lower(); s=SKILLS.get(sid)
    if not s or cid not in s["classes"]: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    if sid in (p.get("skills") or []): _reply_rich(self, data, threadId, type, [("⚠️ Đã có", f"{Y}+b")], userId); return
    if p["level"]<s.get("level",1): _reply_rich(self, data, threadId, type, [("❌ Lv", f"{R}+b")], userId); return
    cost=50*s.get("level",1)
    if p["gold"]<cost: _reply_rich(self, data, threadId, type, [("❌ Vàng", f"{R}+b")], userId); return
    p["gold"]-=cost; p.setdefault("skills",[]).append(sid); save_player(p)
    _reply_rich(self, data, threadId, type, [("✅ Học ", f"{G}+b"),(s["name"],"b")], userId)
def cmd_flee(self, data, threadId, type, userId, p):
    if str(userId) not in COMBATS: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    COMBATS.pop(str(userId)); dmg=max(1,p["max_hp"]//12); p["hp"]=max(1,p["hp"]-dmg); save_player(p)
    _reply_rich(self, data, threadId, type, [("🏃 HP ", f"{Y}+b"),(f"{_fmt(p['hp'])}", f"{G}+b")], userId)
def cmd_combat(self, data, threadId, type, userId, p):
    c=COMBATS.get(str(userId))
    if not c: _reply_rich(self, data, threadId, type, [("Không trong trận", f"{Y}+b")], userId); return
    _reply_rich(self, data, threadId, type, [("⚔️ ", f"{O}+b"),(f"{c['name']} HP ",None),(f"{_fmt(c['hp'])}/{_fmt(c['max_hp'])}", f"{G}+b"),
        ("\nBạn ",None),(f"{_fmt(p['hp'])}/{_fmt(p['max_hp'])}", f"{G}+b")], userId)
def cmd_shop(self, data, threadId, type, userId, p):
    items=_shop_items(p["area"]); parts=[("🏪 SHOP\n", f"{Y}+b"),(f"Vàng {_fmt(p['gold'])}\n", f"{Y}+b")]
    for iid in items[:25]:
        it=ITEMS[iid]; parts += [(f"  {iid}", f"{Y}+b"),(f": {it.get('name')} {_fmt(it.get('price',0))}v\n",None)]
    parts.append((f"{_cc(self)}zw buy <id>", f"{Y}+b"))
    _reply_rich(self, data, threadId, type, parts, userId)
def cmd_buy(self, data, threadId, type, userId, p, args):
    if not args: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw buy <id>", f"{Y}+b")], userId); return
    iid=args[0]
    if iid not in _shop_items(p["area"]) or iid not in ITEMS: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    price=int(ITEMS[iid].get("price") or 0)
    if p["gold"]<price: _reply_rich(self, data, threadId, type, [("❌ Vàng", f"{R}+b")], userId); return
    p["gold"]-=price; _inv_add(p,iid); save_player(p)
    _reply_rich(self, data, threadId, type, [("✅ ", f"{G}+b"),(ITEMS[iid].get("name",iid),"b")], userId)
def cmd_sell(self, data, threadId, type, userId, p, args):
    if not args: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw sell <id>", f"{Y}+b")], userId); return
    iid=args[0]
    if not _inv_take(p,iid): _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    price=max(1,int(ITEMS.get(iid,{}).get("sellPrice") or (ITEMS.get(iid,{}).get("price") or 10)//2))
    p["gold"]+=price; save_player(p)
    _reply_rich(self, data, threadId, type, [("✅ +", f"{G}+b"),(f"{_fmt(price)}v", f"{Y}+b")], userId)
def cmd_quest(self, data, threadId, type, userId, p, args):
    sub=args[0].lower() if args else "list"
    if sub=="accept" and len(args)>1:
        qid=args[1]
        if qid not in QUESTS: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
        p.setdefault("quests",{})[qid]=p.get("quests",{}).get(qid,0); save_player(p)
        _reply_rich(self, data, threadId, type, [("✅ ", f"{G}+b"),(QUESTS[qid]["name"],"b")], userId); return
    if sub in ("done","complete") and len(args)>1:
        qid=args[1]; q=QUESTS.get(qid)
        if not q or (p.get("quests") or {}).get(qid,0)<q["need"]:
            _reply_rich(self, data, threadId, type, [("❌ Chưa đủ", f"{R}+b")], userId); return
        p["quests"].pop(qid,None); p.setdefault("quests_done",[]).append(qid)
        lv=_add_exp(p,q["reward_exp"]); p["gold"]+=q["reward_gold"]; save_player(p)
        _reply_rich(self, data, threadId, type, [("🏆 ", f"{G}+b"),(q["name"]+"\n","b"),(f"+{q['reward_exp']}EXP +{q['reward_gold']}v", f"{Y}+b")], userId); return
    parts=[("📜 QUEST\n", f"{Y}+b")]
    for qid,q in QUESTS.items():
        st="✓" if qid in (p.get("quests_done") or []) else f"{(p.get('quests') or {}).get(qid,0)}/{q['need']}"
        parts += [(f"  {qid}", f"{Y}+b"),(f" {q['name']} [{st}]\n",None)]
    parts.append((f"{_cc(self)}zw quest accept q1", f"{Y}+b"))
    _reply_rich(self, data, threadId, type, parts, userId)
def cmd_clan(self, data, threadId, type, userId, p, args, mentions=None):
    uid=str(userId); db=_load_json(CLANS_FILE,{"clans":[]}); clans=db.setdefault("clans",[])
    sub=args[0].lower() if args else "info"
    def find(name=None, member=None):
        for c in clans:
            if name and c["name"].lower()==name.lower(): return c
            if member and member in c.get("members",[]): return c
        return None
    if sub=="list":
        parts=[("🛡️ BANG\n", f"{Y}+b")]+[(f"  {c['name']} · {len(c.get('members',[]))}TV\n",None) for c in clans[:20]]
        _reply_rich(self, data, threadId, type, parts or [("trống",None)], userId); return
    if sub=="create":
        if p.get("clan") or p["level"]<5 or p["gold"]<5000:
            _reply_rich(self, data, threadId, type, [("❌ Cần Lv5+5000v, chưa có bang", f"{R}+b")], userId); return
        name=" ".join(args[1:]).strip()
        if len(name)<2: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw clan create Tên", f"{Y}+b")], userId); return
        p["gold"]-=5000
        clans.append({"id":f"c{int(time.time())}","name":name,"leader":uid,"leader_name":p["name"],"members":[uid]})
        p["clan"]=name; save_player(p); _save_json(CLANS_FILE,db)
        _reply_rich(self, data, threadId, type, [("✅ ", f"{G}+b"),(name,"b")], userId); return
    if sub=="join":
        c=find(name=" ".join(args[1:]).strip())
        if not c or p.get("clan"): _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
        c["members"].append(uid); p["clan"]=c["name"]; save_player(p); _save_json(CLANS_FILE,db)
        _reply_rich(self, data, threadId, type, [("✅ Vào ", f"{G}+b"),(c["name"],"b")], userId); return
    if sub=="leave":
        c=find(member=uid)
        if not c or c["leader"]==uid: _reply_rich(self, data, threadId, type, [("❌ Chủ dùng disband", f"{R}+b")], userId); return
        c["members"]=[m for m in c["members"] if m!=uid]; p["clan"]=None; save_player(p); _save_json(CLANS_FILE,db)
        _reply_rich(self, data, threadId, type, [("✅ Rời", f"{Y}+b")], userId); return
    if sub=="disband":
        c=find(member=uid)
        if not c or c["leader"]!=uid: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
        for m in c["members"]:
            mp=load_player(m)
            if mp: mp["clan"]=None; save_player(mp)
        db["clans"]=[x for x in clans if x["id"]!=c["id"]]; _save_json(CLANS_FILE,db)
        _reply_rich(self, data, threadId, type, [("✅ Giải tán", f"{Y}+b")], userId); return
    c=find(member=uid)
    if not c: _reply_rich(self, data, threadId, type, [("🛡️ Chưa có bang · clan create/join/list", f"{Y}+b")], userId); return
    _reply_rich(self, data, threadId, type, [("🛡️ ",None),(c["name"]+"\n","b"),(f"Chủ {c['leader_name']} · {len(c['members'])} TV",None)], userId)
def cmd_pvp(self, data, threadId, type, userId, p, args, mentions=None):
    uid=str(userId); sub=args[0].lower() if args else ""
    if sub in ("ok","accept"):
        req=PVP_PENDING.get(uid)
        if not req or time.time()-req["ts"]>120: PVP_PENDING.pop(uid,None); _reply_rich(self, data, threadId, type, [("❌ Hết hạn", f"{R}+b")], userId); return
        foe=load_player(req["from"]); PVP_PENDING.pop(uid,None)
        if not foe: return
        st1,st2=_stats(p),_stats(foe)
        s1=st1["atk"]+st1["spd"]+p["level"]*3+random.randint(0,20)
        s2=st2["atk"]+st2["spd"]+foe["level"]*3+random.randint(0,20)
        stake=min(200,p["gold"]//15,foe["gold"]//15)
        if s1>=s2: p["gold"]+=stake; foe["gold"]=max(0,foe["gold"]-stake); w,l=p["name"],foe["name"]
        else: foe["gold"]+=stake; p["gold"]=max(0,p["gold"]-stake); w,l=foe["name"],p["name"]
        save_player(p); save_player(foe)
        _reply_rich(self, data, threadId, type, [("⚔️ ", f"{O}+b"),(w,"b"),(" thắng ",None),(l+"\n",None),(f"Cược {_fmt(stake)}v", f"{Y}+b")], userId); return
    if sub in ("no","tu"): PVP_PENDING.pop(uid,None); _reply_rich(self, data, threadId, type, [("Từ chối", f"{Y}+b")], userId); return
    if not mentions: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw pvp @user", f"{Y}+b")], userId); return
    tid=str(mentions[0])
    if tid==uid or not load_player(tid): _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    PVP_PENDING[tid]={"from":uid,"ts":time.time()}
    _reply_rich(self, data, threadId, type, [("⚔️ Thách đấu · gõ ", f"{O}+b"),(f"{_cc(self)}zw pvp ok", f"{Y}+b")], userId)
def cmd_worldboss(self, data, threadId, type, userId, p, args):
    sub=args[0].lower() if args else "status"
    boss=_load_json(BOSS_FILE,{"active":True,"name":"Hỏa Long Cổ","hp":50000,"max_hp":50000,"atk":80,"def":30,"exp":2500,"gold":4000,"participants":{},"ends":time.time()+86400})
    if not boss.get("active") or boss.get("hp",0)<=0:
        boss.update({"active":True,"hp":50000,"max_hp":50000,"participants":{},"ends":time.time()+86400}); _save_json(BOSS_FILE,boss)
    if sub in ("status","info",""):
        _reply_rich(self, data, threadId, type, [("🐉 ", f"{O}+b"),(f"{boss.get('name')}\n","b"),("HP ",None),(f"{_fmt(boss['hp'])}/{_fmt(boss['max_hp'])}", f"{G}+b"),
            (f"\n{_cc(self)}zw wb attack", f"{Y}+b")], userId); return
    if sub in ("attack","join","danh"):
        st=_stats(p); dmg=max(10,int(st["atk"]*random.uniform(1.2,2.0)-boss.get("def",30)*0.2))
        boss["hp"]=max(0,boss["hp"]-dmg); parts=boss.setdefault("participants",{})
        parts[str(userId)]=parts.get(str(userId),0)+dmg
        counter=max(5,boss.get("atk",80)-st["def"]//3+random.randint(-5,10)); p["hp"]=max(1,p["hp"]-counter); save_player(p)
        msg=[("🐉 +", f"{O}+b"),(f"{_fmt(dmg)} dmg\n", f"{O}+b"),("Boss HP ",None),(f"{_fmt(boss['hp'])}", f"{G}+b"),
             ("\n-" ,None),(f"{counter}", f"{R}+b"),(" HP còn ",None),(f"{_fmt(p['hp'])}", f"{G}+b")]
        if boss["hp"]<=0:
            boss["active"]=False; total=sum(parts.values()) or 1
            for pid,d in parts.items():
                pl=load_player(pid)
                if pl: _add_exp(pl,int(boss.get("exp",2000)*d/total)); pl["gold"]+=int(boss.get("gold",3000)*d/total); save_player(pl)
            msg.append(("\n🏆 BOSS NGÃ!", f"{Y}+b"))
        _save_json(BOSS_FILE,boss); _reply_rich(self, data, threadId, type, msg, userId); return
    _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw wb status|attack", f"{Y}+b")], userId)
def cmd_code(self, data, threadId, type, userId, p, args):
    if not args: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw code WELCOME", f"{Y}+b")], userId); return
    code=args[0].upper(); db=_load_json(CODES_FILE,{"codes":DEFAULT_CODES})
    info=(db.get("codes") or DEFAULT_CODES).get(code)
    if not info: _reply_rich(self, data, threadId, type, [("❌ Sai code", f"{R}+b")], userId); return
    if info.get("once") and code in (p.get("codes_used") or []):
        _reply_rich(self, data, threadId, type, [("⚠️ Đã dùng", f"{Y}+b")], userId); return
    parts=[("✅ CODE\n", f"{G}+b")]
    if info.get("gold"): p["gold"]+=info["gold"]; parts.append((f"+{_fmt(info['gold'])}v ", f"{Y}+b"))
    if info.get("exp"): _add_exp(p,info["exp"]); parts.append((f"+{info['exp']}EXP", f"{Y}+b"))
    p.setdefault("codes_used",[]).append(code); save_player(p)
    _reply_rich(self, data, threadId, type, parts, userId)
def cmd_trade(self, data, threadId, type, userId, p, args, mentions=None):
    uid=str(userId)
    if args and args[0].lower() in ("ok","accept"):
        req=TRADES.get(uid)
        if not req or time.time()-req["ts"]>120: TRADES.pop(uid,None); _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
        fr=load_player(req["from"])
        if not fr or not _inv_take(fr,req["item"],req["qty"]): TRADES.pop(uid,None); _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
        _inv_add(p,req["item"],req["qty"]); save_player(fr); save_player(p); TRADES.pop(uid,None)
        _reply_rich(self, data, threadId, type, [("✅ Nhận trade", f"{G}+b")], userId); return
    if not mentions: _reply_rich(self, data, threadId, type, [(f"{_cc(self)}zw trade @user <id>", f"{Y}+b")], userId); return
    tid=str(mentions[0]); tokens=[a for a in args if not a.startswith("@")]
    iid=tokens[0] if tokens else ""; qty=int(tokens[1]) if len(tokens)>1 and tokens[1].isdigit() else 1
    if (p.get("inventory") or {}).get(iid,0)<qty: _reply_rich(self, data, threadId, type, [("❌", f"{R}+b")], userId); return
    TRADES[tid]={"from":uid,"item":iid,"qty":qty,"ts":time.time()}
    _reply_rich(self, data, threadId, type, [("🤝 ", f"{Y}+b"),(f"{_cc(self)}zw trade ok", f"{Y}+b")], userId)
def cmd_rank(self, data, threadId, type, userId):
    rows=[]
    try:
        for fn in os.listdir(PLAYERS_DIR):
            if not fn.endswith(".json"): continue
            try:
                pl=json.loads((PLAYERS_DIR/fn).read_text(encoding="utf-8"))
                rows.append((pl.get("level",1),pl.get("exp",0),pl.get("name","?"),pl.get("gold",0)))
            except Exception: pass
    except Exception: pass
    rows.sort(key=lambda x:(-x[0],-x[1]))
    parts=[("🏆 BXH\n", f"{Y}+b")]+[(f"  {i}. {n} — Lv.{lv} · {_fmt(g)}v\n",None) for i,(lv,e,n,g) in enumerate(rows[:15],1)]
    _reply_rich(self, data, threadId, type, parts or [("—",None)], userId)
def _mentions_of(data, message):
    out=[]
    try:
        m=getattr(message,"mentions",None) or getattr(data,"mentions",None)
        if isinstance(m,dict): out=list(m.keys())
        elif isinstance(m,list):
            for x in m:
                out.append(str(x.get("uid") or x.get("id") or "") if isinstance(x,dict) else str(getattr(x,"uid",x)))
    except Exception: pass
    return [x for x in out if x]
def zaclCommand(self, message, data, userId, threadId, type):
    uid=str(userId)
    text=(getattr(message,"text",None) or str(message) or "").strip()
    parts=text.split()
    if not parts: return
    args=parts[1:]; sub=args[0].lower() if args else "help"; rest=args[1:]; mentions=_mentions_of(data,message)
    if sub in ("help","menu","?","h"):
        (_help_cat if rest else _help_menu)(self, data, threadId, type, userId, *( [rest[0].lower()] if rest else [])); return
    if sub in ("dangky","register","tao","start"): cmd_dangky(self, data, threadId, type, userId, rest); return
    if sub in ("rank","bxh","top"): cmd_rank(self, data, threadId, type, userId); return
    p=_need(self, uid, data, threadId, type, userId)
    if not p: return
    try: p["name"]=_name(self, uid)
    except Exception: pass
    routes={
        ("stats","stat","info","tt"): lambda: cmd_stats(self, data, threadId, type, userId, p),
        ("inv","inventory","bag","tui","b"): lambda: cmd_inv(self, data, threadId, type, userId, p),
        ("eq","equipment","eqm"): lambda: cmd_eq(self, data, threadId, type, userId, p),
        ("use","dung"): lambda: cmd_use(self, data, threadId, type, userId, p, rest),
        ("equip","mac"): lambda: cmd_equip(self, data, threadId, type, userId, p, rest),
        ("unequip","thao"): lambda: cmd_unequip(self, data, threadId, type, userId, p, rest),
        ("rest","nghi"): lambda: cmd_rest(self, data, threadId, type, userId, p),
        ("respawn",): lambda: cmd_respawn(self, data, threadId, type, userId, p),
        ("area","khu","map","check"): lambda: cmd_area(self, data, threadId, type, userId, p),
        ("move","di","go"): lambda: cmd_move(self, data, threadId, type, userId, p, rest),
        ("list","ls"): lambda: cmd_list(self, data, threadId, type, userId, p, rest),
        ("talk","noi"): lambda: cmd_talk(self, data, threadId, type, userId, p, rest),
        ("hunt","farm","san"): lambda: cmd_hunt(self, data, threadId, type, userId, p),
        ("attack","atk","danh","hit"): lambda: cmd_attack(self, data, threadId, type, userId, p),
        ("skill","sk"): lambda: cmd_skill(self, data, threadId, type, userId, p, rest),
        ("learn","hoc"): lambda: cmd_learn(self, data, threadId, type, userId, p, rest),
        ("flee","run","chay"): lambda: cmd_flee(self, data, threadId, type, userId, p),
        ("combat",): lambda: cmd_combat(self, data, threadId, type, userId, p),
        ("shop",): lambda: cmd_shop(self, data, threadId, type, userId, p),
        ("buy","mua"): lambda: cmd_buy(self, data, threadId, type, userId, p, rest),
        ("sell","ban"): lambda: cmd_sell(self, data, threadId, type, userId, p, rest),
        ("quest","nv"): lambda: cmd_quest(self, data, threadId, type, userId, p, rest),
        ("clan","bang"): lambda: cmd_clan(self, data, threadId, type, userId, p, rest, mentions),
        ("pvp",): lambda: cmd_pvp(self, data, threadId, type, userId, p, rest, mentions),
        ("worldboss","wb","boss"): lambda: cmd_worldboss(self, data, threadId, type, userId, p, rest),
        ("code",): lambda: cmd_code(self, data, threadId, type, userId, p, rest),
        ("trade",): lambda: cmd_trade(self, data, threadId, type, userId, p, rest, mentions),
    }
    for keys,fn in routes.items():
        if sub in keys: fn(); return
    _reply_rich(self, data, threadId, type, [("❓ ", f"{Y}+b"),(f"{_cc(self)}zw help", f"{Y}+b")], userId)
dependencies = {
    "name": "zacl", "permission": 0, "cooldown": 1,
    "description": "Zacl Warrior FULL — cmddd data, menu Tu Tiên, HP xanh, chí mạng đỏ",
    "alias": ["zw","zacl","warrior","zaclwarrior"], "main": zaclCommand,
}