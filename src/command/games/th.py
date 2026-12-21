from app.core.index import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, json, time, math, random, threading, colorsys, re
from collections import deque
import asset_manager
STORE_DIR = "data/config/th"
TMP_DIR   = "data/assets/cache/th"
os.makedirs(STORE_DIR, exist_ok=True)
os.makedirs(TMP_DIR,   exist_ok=True)
DATA_PATH       = os.path.join(STORE_DIR, "users.json")
PVP_PENDING_PATH = os.path.join(STORE_DIR, "pvp_pending.json")
json_lock = threading.Lock()
FREE_SPINS_PER_DAY = 5
TOWER_FLOOR_COST   = 200
TOWER_MAX_FLOOR    = 30
PVP_TTL            = 60
CMD = ".thkd"
_BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
_FONT_CACHE = {}
_FONT_BOLD = [
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf",
    "fonts/Montserrat-Bold.ttf",
    "fonts/Roboto-Bold.ttf",
    "assets/fonts/BeVietnamPro-Bold.ttf",
]
_FONT_EXTRABOLD = [
    "data/assets/fonts/BeVietnamPro-ExtraBold.ttf",
    "fonts/BeVietnamPro-ExtraBold.ttf",
    "assets/fonts/BeVietnamPro-ExtraBold.ttf",
]
_FONT_MEDIUM = [
    "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "modules/cache/font/BeVietnamPro-Regular.ttf",
    "fonts/BeVietnamPro-Regular.ttf",
    "fonts/Montserrat-Regular.ttf",
    "fonts/Roboto-Regular.ttf",
    "assets/fonts/BeVietnamPro-Regular.ttf",
]
_FONT_SCAN_DIRS = ["/system/fonts/", "/usr/share/fonts/",
                   "/data/data/com.termux/files/usr/share/fonts/"]
_font_scan_cache = {}
def _scan_system_font(bold=False):
    key = "bold" if bold else "regular"
    if key in _font_scan_cache:
        return _font_scan_cache[key]
    hints = ("bold",) if bold else ("regular", "medium")
    found = None
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base):
            for fn in files:
                if not fn.lower().endswith((".ttf", ".otf")):
                    continue
                if any(h in fn.lower() for h in hints):
                    found = os.path.join(root, fn)
                    break
            if found:
                break
        if found:
            break
    _font_scan_cache[key] = found
    return found
def _get_font(paths, size, bold=False):
    key = (tuple(paths), size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for p in paths:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    sysfont = _scan_system_font(bold)
    if sysfont:
        try:
            f = ImageFont.truetype(sysfont, size)
            _FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    try:
        f = ImageFont.load_default(size=size)
    except TypeError:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f
def F_BOLD(size):    return _get_font(_FONT_BOLD, size, bold=True)
def F_EXTRA(size):   return _get_font(_FONT_EXTRABOLD or _FONT_BOLD, size, bold=True)
def F_MED(size):     return _get_font(_FONT_MEDIUM, size, bold=False)
def _load(path, default):
    with json_lock:
        if not os.path.exists(path):
            return dict(default) if isinstance(default, dict) else default
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.errorw(f"[TH] Lỗi đọc {path}: {e}")
            return dict(default) if isinstance(default, dict) else default
def _save(path, data):
    with json_lock:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.errorw(f"[TH] Lỗi lưu {path}: {e}")
def _get_name(self, uid, fallback=None):
    try:
        n = self.userName(uid)
        if n:
            return n
    except Exception:
        pass
    try:
        info = self.fetchUserInfo(uid)
        profile = (getattr(info, "changed_profiles", None) or {}).get(str(uid), {})
        if isinstance(profile, dict):
            return profile.get("displayName") or profile.get("zaloName") or fallback or str(uid)
    except Exception:
        pass
    return fallback or str(uid)
def _today():
    return time.strftime("%Y-%m-%d")
def _bold(text):
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr(0x1D400 + (ord(ch) - ord("A"))))
        elif "a" <= ch <= "z":
            out.append(chr(0x1D41A + (ord(ch) - ord("a"))))
        elif "0" <= ch <= "9":
            out.append(chr(0x1D7CE + (ord(ch) - ord("0"))))
        else:
            out.append(ch)
    return "".join(out)
def _cmd(sub):
    return _bold(f"{CMD} {sub}".strip())
def _build_menu_text():
    L = []
    L.append(f"🏮 {_bold('TIÊN HIỆP KỲ DUYÊN')}")
    L.append(_bold("Game gacha tu tiên") + " — quay tướng, thu phục linh thú, luyện thần khí.")
    L.append("")
    L.append(f"📖 {_bold('BƯỚC ĐẦU TIÊN')}:")
    L.append(f"  1  {_cmd('checkin')}          {_bold('Điểm danh nhận Linh Thạch & lượt quay')}")
    L.append(f"  2  {_cmd('spin hero')}         {_bold('Quay tướng đầu tiên')}")
    L.append(f"  3  {_cmd('select hero 1')}     {_bold('Trang bị vào đội hình')}")
    L.append("")
    L.append(f"📜 {_bold('DANH SÁCH LỆNH')}")
    L.append("")
    L.append(f"🎰 {_bold('QUAY GACHA & MUA LƯỢT')}")
    L.append(f"  {_cmd('spin <hero | pet | item>')}  — {_bold('Quay 1 lượt gacha')} (5 lượt miễn phí/ngày)")
    L.append(f"  {_cmd('buy spin <số lượng>')}         — {_bold('Mua thêm lượt quay')} bằng Linh Thạch")
    L.append("")
    L.append(f"📅 {_bold('ƯU ĐÃI HẰNG NGÀY')}")
    L.append(f"  {_cmd('checkin')}  — {_bold('Điểm danh')} nhận Linh Thạch & lượt quay")
    L.append("")
    L.append(f"👤 {_bold('HỒ SƠ & KHO ĐỒ')}")
    L.append(f"  {_cmd('profile [@tag]')}                 — {_bold('Xem hồ sơ tu tiên')} + sticker tướng động")
    L.append(f"  {_cmd('check [@tag]')}                   — {_bold('Xem kho')} tướng/linh thú/thần khí")
    L.append(f"  {_cmd('select <hero | pet | item> <#stt>')} — {_bold('Trang bị vật phẩm')}")
    L.append("")
    L.append(f"🔍 {_bold('TRA CỨU VẬT PHẨM')}")
    L.append(f"  {_cmd('show list <hero | pet | item>')}  — {_bold('Danh sách toàn bộ')}")
    L.append(f"  {_cmd('show <hero | pet | item> <#mã>')} — {_bold('Xem chi tiết chỉ số')}")
    L.append("")
    L.append(f"🏪 {_bold('MUA BÁN & GIAO DỊCH')}")
    L.append(f"  {_cmd('shop <hero | pet | item | vip> [trang]')} — {_bold('Mở Tiên Thị')}")
    L.append(f"  {_cmd('buy <#mã> [số lượng]')}                   — {_bold('Mua vật phẩm')}")
    L.append(f"  {_cmd('giveaway @tag <loại> <#stt> [số]')}       — {_bold('Tặng vật phẩm')}")
    L.append("")
    L.append(f"⚔️ {_bold('LUẬN VÕ PVP')}")
    L.append(f"  {_cmd('pvp @tag')}     — {_bold('Thách đấu')} — đối phương gõ {_cmd('pvp accept')} để nhận chiến")
    L.append("")
    L.append(f"🗼 {_bold('VẤN ĐẠO THÁP')} (leo tháp PvE)")
    L.append(f"  {_cmd('tower climb [số tầng]')} — {_bold('Leo tháp')} (1..5 tầng, mỗi tầng tốn 200 💎)")
    L.append(f"  {_cmd('tower check')}            — {_bold('Xem tầng hiện tại')} + preview")
    L.append(f"  {_cmd('tower rank')}             — {_bold('Bảng xếp hạng leo tháp')}")
    L.append("")
    L.append(f"🏆 {_bold('BẢNG XẾP HẠNG')}")
    L.append(f"  {_cmd('rank global')} — {_bold('Cường Giả')} (theo lực chiến)")
    L.append(f"  {_cmd('rank vip')}    — {_bold('Bảng Vàng VIP')}")
    L.append(f"  {_cmd('rank tower')}  — {_bold('Leo Tháp')}")
    L.append("")
    L.append(f"👑 {_bold('VIP')}: {_bold('.donate')} <1..5 | tên hạng>")
    L.append("")
    L.append(f"💡 {_bold('THÔNG TIN NHANH')}")
    L.append(f"💎 {_bold('Tiền tệ')}: Linh Thạch (kiếm từ checkin, PvP, quay trùng, VIP)")
    L.append(f"🍀 {_bold('Tỷ lệ phẩm cấp')}:")
    L.append(f"  ⚪ {_bold('Common')} 55%   🔵 {_bold('Rare')} 28%   🟣 {_bold('Epic')} 12%   🟠 {_bold('Legendary')} 4%   🔴 {_bold('Mythic')} 1%")
    L.append("")
    L.append("☁️ Chúc đạo hữu sớm phi thăng thành tiên!")
    return "\n".join(L)
RARITY_META = {
    "common":    {"label": "Common",    "emoji": "⚪", "weight": 55, "color": (200, 200, 205), "mult": 1.00, "grade": "Phàm Phẩm",  "stars": 1},
    "rare":      {"label": "Rare",      "emoji": "🔵", "weight": 28, "color": (70, 140, 255),  "mult": 1.30, "grade": "Linh Phẩm",  "stars": 2},
    "epic":      {"label": "Epic",      "emoji": "🟣", "weight": 12, "color": (175, 90, 235),  "mult": 1.70, "grade": "Tiên Phẩm",  "stars": 3},
    "legendary": {"label": "Legendary", "emoji": "🟠", "weight": 4,  "color": (255, 155, 45),  "mult": 2.20, "grade": "Thánh Phẩm", "stars": 4},
    "mythic":    {"label": "Mythic",    "emoji": "🔴", "weight": 1,  "color": (235, 45, 55),   "mult": 3.00, "grade": "Thần Phẩm",  "stars": 5},
}
RARITY_ORDER = ["common", "rare", "epic", "legendary", "mythic"]
HEROES = [
    {"id": "H01", "name": "Hồ Yêu Mị Ảnh",          "rarity": "common",    "atk": 39,  "def": 35,  "hp": 323,  "spd": 31, "luck": 5,  "story": "Hồ yêu tinh nghịch, ảo ảnh trùng trùng khiến địch nhân lạc lối.",            "color": (230, 90, 190),  "motif": "feather",   "asset": "hoyeu"},
    {"id": "H02", "name": "Thạch Yêu Bàn Sơn",       "rarity": "common",    "atk": 44,  "def": 46,  "hp": 300,  "spd": 18, "luck": 4,  "story": "Ngàn năm hấp thụ linh khí núi đá, thân cứng như kim cương.",                 "color": (150, 130, 100), "motif": "frost",     "asset": "thachyeu"},
    {"id": "H03", "name": "Na Tra Ma Đồng",           "rarity": "rare",      "atk": 67,  "def": 64,  "hp": 573,  "spd": 41, "luck": 6,  "story": "Liên hoa hóa thân, cước đạp phong hỏa luân, thương xuyên cửu thiên.",      "color": (255, 110, 30),  "motif": "flame",     "asset": "natra"},
    {"id": "H04", "name": "Bạch Xà Nương Nương",     "rarity": "rare",      "atk": 60,  "def": 58,  "hp": 610,  "spd": 37, "luck": 6,  "story": "Ngàn năm tu luyện đắc đạo, tình si khiến trời đất cũng động lòng.",        "color": (230, 240, 255), "motif": "frost",     "asset": "bachxa"},
    {"id": "H05", "name": "Hồng Hài Nhi Tam Muội",  "rarity": "rare",      "atk": 70,  "def": 50,  "hp": 540,  "spd": 45, "luck": 6,  "story": "Tam muội chân hỏa luyện thành, dù tiên ma cũng phải dè chừng.",             "color": (255, 80, 60),   "motif": "flame",     "asset": "honghainhi"},
    {"id": "H06", "name": "Dương Tiễn Nhị Lang Thần","rarity": "epic",      "atk": 95,  "def": 88,  "hp": 820,  "spd": 60, "luck": 8,  "story": "Tam giới chính thần, thiên nhãn khai mở soi thấu vạn vật hư thực.",        "color": (90, 150, 235),  "motif": "eye",       "asset": "yangjian"},
    {"id": "H07", "name": "Thanh Xà Kiếm Tiên",      "rarity": "epic",      "atk": 105, "def": 70,  "hp": 760,  "spd": 68, "luck": 8,  "story": "Kiếm khí xanh biếc tựa nước hồ thu, chớp mắt đã cách trăm trượng.",       "color": (60, 210, 150),  "motif": "lightning", "asset": "thanhxa"},
    {"id": "H08", "name": "Bích Dao Tiên Tử",        "rarity": "epic",      "atk": 85,  "def": 92,  "hp": 880,  "spd": 55, "luck": 9,  "story": "Ngọc bội ngân nga, một khúc dao cầm khiến vạn yêu quy phục.",              "color": (120, 230, 210), "motif": "feather",   "asset": "bichdao"},
    {"id": "H09", "name": "Tôn Ngộ Không Đại Thánh","rarity": "legendary", "atk": 150, "def": 120, "hp": 1200, "spd": 90, "luck": 10, "story": "Đại náo thiên cung, thất thập nhị huyền công, hô phong hoán vũ.",           "color": (255, 200, 40),  "motif": "lightning", "asset": "sunwukong"},
    {"id": "H10", "name": "Hắc Long Vương",          "rarity": "legendary", "atk": 140, "def": 145, "hp": 1350, "spd": 70, "luck": 9,  "story": "Chúa tể vực sâu, một tiếng gầm khiến trăm sông dậy sóng.",                "color": (40, 60, 150),   "motif": "frost",     "asset": "haclong"},
    {"id": "H11", "name": "Cửu Vĩ Thiên Hồ",        "rarity": "mythic",    "atk": 210, "def": 170, "hp": 1750, "spd": 120,"luck": 12, "story": "Chín đuôi hóa cửu thiên, thần thông quảng đại, khuynh đảo càn khôn.",     "color": (255, 215, 90),  "motif": "flame",     "asset": "cuuvi"},
    {"id": "H12", "name": "Bàn Cổ Chân Thân",       "rarity": "mythic",    "atk": 230, "def": 220, "hp": 2100, "spd": 80, "luck": 12, "story": "Khai thiên tịch địa, một búa chém xuống phân rõ trời đất.",                "color": (255, 245, 220), "motif": "lightning", "asset": "banco"},
]
PETS = [
    {"id": "P01", "name": "Tiểu Hồ Ly",       "rarity": "common",    "atk": 10, "def": 8,  "hp": 60,  "spd": 10, "luck": 3, "story": "Linh thú nhỏ nhắn, trung thành theo chủ khắp tam giới.",         "color": (255, 190, 120), "motif": "feather"},
    {"id": "P02", "name": "Bạch Hạc",          "rarity": "rare",      "atk": 16, "def": 12, "hp": 90,  "spd": 22, "luck": 4, "story": "Cưỡi gió mà đi, ngàn dặm chỉ trong chớp mắt.",                  "color": (240, 240, 245), "motif": "feather"},
    {"id": "P03", "name": "Hỏa Kỳ Lân",       "rarity": "epic",      "atk": 26, "def": 20, "hp": 140, "spd": 18, "luck": 5, "story": "Thần thú mang lửa thiêng, xua tan tà khí ngàn dặm.",            "color": (255, 120, 40),  "motif": "flame"},
    {"id": "P04", "name": "Băng Phượng Hoàng", "rarity": "legendary", "atk": 40, "def": 32, "hp": 220, "spd": 30, "luck": 6, "story": "Phượng hoàng mang băng hàn cổ đại, tái sinh từ tro lạnh.",       "color": (140, 220, 255), "motif": "frost"},
    {"id": "P05", "name": "Cửu Thiên Thần Long","rarity": "mythic",   "atk": 60, "def": 50, "hp": 320, "spd": 40, "luck": 8, "story": "Rồng thần chín tầng mây, hộ chủ vượt qua mọi kiếp nạn.",        "color": (255, 210, 60),  "motif": "lightning"},
]
ITEMS = [
    {"id": "I01", "name": "Linh Phù Sơ Cấp",  "rarity": "common",    "atk": 5,  "def": 5,  "hp": 20,  "spd": 2,  "luck": 1, "story": "Bùa linh cơ bản, tăng chút ít tu vi.",                       "color": (200, 200, 200), "motif": "feather"},
    {"id": "I02", "name": "Huyết Long Đao",    "rarity": "rare",      "atk": 18, "def": 4,  "hp": 10,  "spd": 6,  "luck": 1, "story": "Đao rèn từ vảy huyết long, sát khí ngút trời.",              "color": (200, 40, 40),   "motif": "flame"},
    {"id": "I03", "name": "Hộ Tâm Ngọc Bội",  "rarity": "epic",      "atk": 4,  "def": 24, "hp": 60,  "spd": 4,  "luck": 2, "story": "Ngọc bội gia truyền, hộ mệnh trong sinh tử.",                 "color": (80, 200, 160),  "motif": "frost"},
    {"id": "I04", "name": "Càn Khôn Quyển",    "rarity": "legendary", "atk": 30, "def": 30, "hp": 100, "spd": 10, "luck": 3, "story": "Pháp bảo thượng cổ, cuốn cả càn khôn vào trong.",            "color": (255, 200, 60),  "motif": "lightning"},
    {"id": "I05", "name": "Bàn Cổ Phủ",        "rarity": "mythic",    "atk": 55, "def": 45, "hp": 150, "spd": 12, "luck": 4, "story": "Rìu khai thiên, một nhát chém phá vỡ hư không.",              "color": (255, 240, 210), "motif": "lightning"},
]
TYPE_POOLS = {"hero": HEROES, "pet": PETS, "item": ITEMS}
TYPE_LABEL = {"hero": "Tướng", "pet": "Linh Thú", "item": "Thần Khí"}
TOWER_BOSSES = [
    {"id": "B01", "name": "Hồ Yêu Mị Ảnh",     "color": (230, 90, 190),  "motif": "feather",   "asset": "boss_hoyeu"},
    {"id": "B02", "name": "Bạch Cốt Ma Nữ",     "color": (210, 210, 220), "motif": "frost",     "asset": "boss_bachcot"},
    {"id": "B03", "name": "Lôi Đình Hộ Pháp",   "color": (255, 220, 60),  "motif": "lightning", "asset": "boss_loidinh"},
    {"id": "B04", "name": "Hắc Diễm Ma Quân",   "color": (230, 60, 50),   "motif": "flame",     "asset": "boss_hacdiem"},
    {"id": "B05", "name": "Thiên Nhãn Ma Tôn",  "color": (120, 170, 255), "motif": "eye",       "asset": "boss_thiennhan"},
]
VIP_TIERS = {
    1: {"name": "Đồng",    "daily_bonus": 100,  "spin_bonus": 1},
    2: {"name": "Bạc",     "daily_bonus": 250,  "spin_bonus": 2},
    3: {"name": "Vàng",    "daily_bonus": 500,  "spin_bonus": 3},
    4: {"name": "Bạch Kim","daily_bonus": 1000, "spin_bonus": 5},
    5: {"name": "Kim Cương","daily_bonus": 2000,"spin_bonus": 8},
}
VIP_NAME_TO_TIER = {v["name"].lower(): k for k, v in VIP_TIERS.items()}
def _boss_for_floor(floor):
    return TOWER_BOSSES[(floor - 1) % len(TOWER_BOSSES)]
_ASSET_KEY_TO_NAME = {}
for _d in HEROES + TOWER_BOSSES:
    _ak = _d.get("asset")
    if _ak:
        _ASSET_KEY_TO_NAME[_ak] = _d["name"]
_ASSET_NAME_TO_KEY = {v.lower(): k for k, v in _ASSET_KEY_TO_NAME.items()}
_ASSET_ID_TO_KEY = {}
for _d in HEROES + TOWER_BOSSES:
    _ak = _d.get("asset")
    if _ak:
        _ASSET_ID_TO_KEY[_d["id"].lower()] = _ak
_DOWNLOADED_DIR = os.path.join(TMP_DIR, "downloaded")
os.makedirs(_DOWNLOADED_DIR, exist_ok=True)
_VN_DIACRITICS = str.maketrans(
    "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
    "ÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ",
    "aaaaaaaaaaaaaaaaaeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyyd"
    "AAAAAAAAAAAAAAAAAEEEEEEEEEEEIIIIIOOOOOOOOOOOOOOOOOUUUUUUUUUUUYYYYYD",
)
def _strip_diacritics(text):
    return text.translate(_VN_DIACRITICS)
def _resolve_asset_key(query):
    q = query.strip().lower()
    if q in _ASSET_ID_TO_KEY:
        return _ASSET_ID_TO_KEY[q]
    if q in _ASSET_NAME_TO_KEY:
        return _ASSET_NAME_TO_KEY[q]
    for name_lower, key in _ASSET_NAME_TO_KEY.items():
        if q in name_lower or name_lower in q:
            return key
    return None
def _downloaded_asset_path(asset_key):
    for ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
        p = os.path.join(_DOWNLOADED_DIR, f"{asset_key}{ext}")
        if os.path.exists(p):
            return p
    return None
_MANUAL_HERO_DIR = os.path.join(_BASE_DIR, "hero_images")
os.makedirs(_MANUAL_HERO_DIR, exist_ok=True)
_manual_scan_cache = {"mtime": None, "map": {}}
def _resolve_asset_key_loose(query):
    key = _resolve_asset_key(query)
    if key:
        return key
    q = _strip_diacritics(query).strip().lower()
    if not q:
        return None
    for name_lower, k in _ASSET_NAME_TO_KEY.items():
        if _strip_diacritics(name_lower) == q:
            return k
    for name_lower, k in _ASSET_NAME_TO_KEY.items():
        nl = _strip_diacritics(name_lower)
        if q in nl or nl in q:
            return k
    return None
def _scan_manual_hero_dir():
    try:
        mtime = os.stat(_MANUAL_HERO_DIR).st_mtime
    except OSError:
        return {}
    if _manual_scan_cache["mtime"] == mtime:
        return _manual_scan_cache["map"]
    mapping = {}
    try:
        for fn in os.listdir(_MANUAL_HERO_DIR):
            if fn.startswith("_") or fn.startswith("."):
                continue
            stem, ext = os.path.splitext(fn)
            if ext.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                continue
            key = stem if stem in _ASSET_KEY_TO_NAME else _resolve_asset_key_loose(stem)
            if key:
                mapping[key] = os.path.join(_MANUAL_HERO_DIR, fn)
            else:
                logger.errorw(f"[TH] hero_images/{fn}: không khớp tướng nào — "
                               f"đặt tên file theo đúng ID hoặc tên tướng (VD 'thach_yeu_ban_son.png').")
    except OSError:
        pass
    _manual_scan_cache["mtime"] = mtime
    _manual_scan_cache["map"] = mapping
    return mapping
def _load_manual_hero_asset(key):
    src_path = _scan_manual_hero_dir().get(key)
    if not src_path:
        return None
    try:
        src_mtime = os.path.getmtime(src_path)
    except OSError:
        return None
    try:
        im = Image.open(src_path)
        n_frames = getattr(im, "n_frames", 1)
    except Exception as e:
        logger.errorw(f"[TH] Không mở được ảnh thủ công hero_images/{os.path.basename(src_path)}: {e}")
        return None
    animated = n_frames > 1
    out_path = os.path.join(_DOWNLOADED_DIR, f"_manual_{key}{'.webp' if animated else '.png'}")
    if os.path.exists(out_path) and os.path.getmtime(out_path) >= src_mtime:
        return out_path
    try:
        if animated:
            result = _remove_background_animated(src_path, out_path=out_path, delete_source=False)
        else:
            result = _remove_background_static(src_path, out_path=out_path, delete_source=False)
        logger.errorw(f"[TH] Đã convert ảnh thủ công '{os.path.basename(src_path)}' -> sticker "
                       f"({'động' if animated else 'tĩnh'}, nền đã xoá) -> {result}")
        return result
    except Exception as e:
        logger.errorw(f"[TH] Lỗi convert ảnh thủ công {src_path}: {e}")
        return None
def _search_image_duckduckgo(query):
    import requests
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        "Referer": "https://duckduckgo.com/",
    }
    token_resp = requests.get("https://duckduckgo.com/",
                               params={"q": query}, headers=headers, timeout=8)
    m = re.search(r"vqd=['\"]?([\d-]+)", token_resp.text)
    if not m:
        logger.errorw(f"[TH] DDG không lấy được vqd token cho '{query}' (status={token_resp.status_code})")
        return []
    vqd = m.group(1)
    resp = requests.get(
        "https://duckduckgo.com/i.js",
        params={"q": query, "vqd": vqd, "o": "json", "p": "1"},
        headers=headers, timeout=8,
    )
    if resp.status_code != 200:
        logger.errorw(f"[TH] DDG i.js status {resp.status_code} cho '{query}'")
        return []
    try:
        data = resp.json()
    except Exception as e:
        logger.errorw(f"[TH] DDG i.js không parse được JSON: {e} body={resp.text[:150]}")
        return []
    urls = []
    for item in data.get("results", []):
        u = item.get("image")
        if u:
            urls.append(u)
    if not urls:
        logger.errorw(f"[TH] DDG trả về 0 kết quả cho '{query}'")
    return urls
def _search_image_bing(query):
    import requests
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    }
    resp = requests.get(
        "https://www.bing.com/images/search",
        params={"q": query, "form": "HDRSC2", "first": 1, "count": 35},
        headers=headers, timeout=8,
    )
    if resp.status_code != 200:
        logger.errorw(f"[TH] Bing status {resp.status_code} cho '{query}'")
        return []
    urls = re.findall(r'murl&quot;:&quot;(https?[^&]+?)&quot;', resp.text)
    if not urls:
        urls = re.findall(r'"murl":"(https?[^"]+)"', resp.text)
    if not urls:
        logger.errorw(f"[TH] Bing trả về 0 kết quả cho '{query}' (có thể đổi HTML)")
    return urls
def _search_image_wikimedia(query):
    import requests
    resp = requests.get(
        "https://commons.wikimedia.org/w/api.php",
        params={
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": query, "gsrnamespace": 6, "gsrlimit": 8,
            "prop": "imageinfo", "iiprop": "url|size", "iiurlwidth": 800,
        },
        headers={"User-Agent": "thkd-bot/1.0"}, timeout=8,
    )
    if resp.status_code != 200:
        logger.errorw(f"[TH] Wikimedia status {resp.status_code} cho '{query}'")
        return []
    try:
        pages = resp.json().get("query", {}).get("pages", {})
    except Exception as e:
        logger.errorw(f"[TH] Wikimedia không parse được JSON: {e}")
        return []
    urls = []
    for page in pages.values():
        info = page.get("imageinfo")
        if not info:
            continue
        u = info[0].get("thumburl") or info[0].get("url")
        if u and u.lower().endswith((".jpg", ".jpeg", ".png")):
            urls.append(u)
    if not urls:
        logger.errorw(f"[TH] Wikimedia trả về 0 kết quả ảnh cho '{query}'")
    return urls
def _score_candidate_image(path):
    try:
        im = Image.open(path)
        w, h = im.size
    except Exception:
        return None
    if min(w, h) < 250:
        return None
    ratio = w / h
    if ratio < 0.5 or ratio > 2.0:
        return None
    score = 100.0
    score -= abs(1.0 - ratio) * 30
    try:
        sample = im.convert("RGB").resize((64, 64))
        pixels = list(sample.getdata())
        near_white = sum(1 for p in pixels if p[0] > 235 and p[1] > 235 and p[2] > 235)
        near_black = sum(1 for p in pixels if p[0] < 20 and p[1] < 20 and p[2] < 20)
        white_ratio = near_white / len(pixels)
        black_ratio = near_black / len(pixels)
        if white_ratio > 0.55:
            score -= 60
        if black_ratio > 0.55:
            score -= 30
        unique_colors = len(set(pixels))
        if unique_colors < 12:
            score -= 40
    except Exception:
        pass
    long_side = max(w, h)
    if long_side > 3000:
        score -= 15
    return score
_BG_REMOVE_MAX_PIXELS = 1_600_000
_BG_REMOVE_TOL = 32
def _bg_color_from_corners(im):
    w, h = im.size
    px = im.load()
    pts = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    cols = [px[x, y][:3] for x, y in pts]
    r = sum(c[0] for c in cols) // len(cols)
    g = sum(c[1] for c in cols) // len(cols)
    b = sum(c[2] for c in cols) // len(cols)
    return (r, g, b)
def _color_close(c1, c2, tol):
    return (abs(c1[0] - c2[0]) <= tol and
            abs(c1[1] - c2[1]) <= tol and
            abs(c1[2] - c2[2]) <= tol)
def _flood_remove_bg(frame, tol=_BG_REMOVE_TOL):
    im = frame.convert("RGBA")
    w, h = im.size
    if w < 2 or h < 2:
        return im
    scale = 1.0
    work = im
    if w * h > _BG_REMOVE_MAX_PIXELS:
        scale = (_BG_REMOVE_MAX_PIXELS / (w * h)) ** 0.5
        work = im.resize((max(2, int(w * scale)), max(2, int(h * scale))), Image.LANCZOS)
    ww, wh = work.size
    bg = _bg_color_from_corners(work)
    px = work.load()
    visited = bytearray(ww * wh)
    dq = deque()
    def maybe_push(x, y):
        idx = y * ww + x
        if visited[idx]:
            return
        r, g, b, a = px[x, y]
        if a == 0:
            visited[idx] = 1
            return
        if _color_close((r, g, b), bg, tol):
            visited[idx] = 1
            dq.append((x, y))
    for x in range(ww):
        maybe_push(x, 0)
        maybe_push(x, wh - 1)
    for y in range(wh):
        maybe_push(0, y)
        maybe_push(ww - 1, y)
    mask = bytearray(ww * wh)
    while dq:
        x, y = dq.popleft()
        mask[y * ww + x] = 1
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < ww and 0 <= ny < wh:
                idx = ny * ww + nx
                if not visited[idx]:
                    maybe_push(nx, ny)
    if scale != 1.0:
        mask_img = Image.frombytes("L", (ww, wh), bytes(b * 255 for b in mask))
        mask_img = mask_img.resize((w, h), Image.NEAREST)
    else:
        mask_img = Image.frombytes("L", (ww, wh), bytes(b * 255 for b in mask))
    out = im.copy()
    _r, _g, _b, a = out.split()
    new_alpha = Image.composite(Image.new("L", out.size, 0), a, mask_img)
    out.putalpha(new_alpha)
    return out
def _remove_background_static(path, out_path=None, delete_source=True):
    try:
        im = Image.open(path).convert("RGBA")
    except Exception as e:
        logger.errorw(f"[TH] Không mở được ảnh để xoá nền ({path}): {e}")
        return path
    out = _flood_remove_bg(im)
    root, _ext = os.path.splitext(path)
    final_path = out_path or (root + ".png")
    try:
        out.save(final_path, "PNG")
    except Exception as e:
        logger.errorw(f"[TH] Lỗi lưu ảnh đã xoá nền ({path}): {e}")
        return path
    if delete_source and final_path != path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass
    return final_path
def _remove_background_animated(path, out_path=None, delete_source=True):
    try:
        im = Image.open(path)
        n_frames = getattr(im, "n_frames", 1)
        frames, durations = [], []
        for i in range(n_frames):
            im.seek(i)
            frame = _flood_remove_bg(im.convert("RGBA"))
            frames.append(frame)
            durations.append(im.info.get("duration", 80))
    except Exception as e:
        logger.errorw(f"[TH] Không mở được ảnh động để xoá nền ({path}): {e}")
        return path
    if not frames:
        return path
    root, _ext = os.path.splitext(path)
    final_path = out_path or (root + ".webp")
    try:
        frames[0].save(
            final_path, "WEBP", save_all=True,
            append_images=frames[1:] if len(frames) > 1 else [],
            duration=durations if len(durations) > 1 else durations[0],
            loop=0, quality=90,
        )
    except Exception as e:
        logger.errorw(f"[TH] Lỗi lưu sticker động đã xoá nền ({path}): {e}")
        return path
    if delete_source and final_path != path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass
    return final_path
def _search_animated_urls(query):
    q = query + " sticker gif animated"
    urls = []
    for search_fn, src_name in ((_search_image_bing, "Bing"), (_search_image_duckduckgo, "DDG")):
        try:
            found = search_fn(q)
        except Exception as e:
            logger.errorw(f"[TH] {src_name} animated search exception: {e}")
            found = []
        for u in found:
            lu = u.lower().split("?")[0]
            if lu.endswith(".gif") or lu.endswith(".webp"):
                urls.append(u)
        if len(urls) >= 10:
            break
    return urls
def _try_download_animated(asset_key, clean_name):
    import requests
    try:
        urls = _search_animated_urls(clean_name)
    except Exception as e:
        logger.errorw(f"[TH] Lỗi tìm sticker động: {e}")
        return None
    if not urls:
        return None
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    for url in urls[:8]:
        tmp_path = os.path.join(_DOWNLOADED_DIR, f"_tmp_anim_{asset_key}")
        try:
            resp = requests.get(url, headers=headers, timeout=8)
            if resp.status_code != 200 or len(resp.content) < 4000:
                continue
            with open(tmp_path, "wb") as f:
                f.write(resp.content)
            try:
                Image.open(tmp_path).verify()
                im = Image.open(tmp_path)
                n_frames = getattr(im, "n_frames", 1)
                fmt = (im.format or "").upper()
            except Exception:
                n_frames, fmt = 1, ""
            if n_frames < 2:
                continue
            ext = ".gif" if fmt == "GIF" else ".webp"
            final_path = os.path.join(_DOWNLOADED_DIR, f"{asset_key}{ext}")
            os.replace(tmp_path, final_path)
            try:
                final_path = _remove_background_animated(final_path) or final_path
            except Exception as e:
                logger.errorw(f"[TH] Lỗi xoá nền sticker động: {e}")
            logger.errorw(f"[TH] Đã tải sticker ĐỘNG cho '{clean_name}' ({n_frames} khung, nền đã xoá) -> {final_path}")
            return final_path
        except Exception as e:
            logger.errorw(f"[TH] Lỗi tải sticker động từ {url}: {e}")
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
    return None
def _download_hero_image(asset_key, query_name):
    clean_name = _strip_diacritics(query_name)
    anim_path = _try_download_animated(asset_key, clean_name)
    if anim_path:
        return anim_path
    query = clean_name + " full body character art transparent background -portrait -painting -document -text"
    urls = []
    for search_fn, src_name in ((_search_image_bing, "Bing"),
                                 (_search_image_duckduckgo, "DDG"),
                                 (_search_image_wikimedia, "Wikimedia")):
        try:
            found = search_fn(query)
        except Exception as e:
            logger.errorw(f"[TH] {src_name} search exception: {e}")
            found = []
        if found:
            logger.errorw(f"[TH] {src_name} tìm được {len(found)} ảnh cho '{query}'")
            urls.extend(found)
        if len(urls) >= 15:
            break
    if not urls:
        logger.errorw(f"[TH] Không nguồn nào có ảnh cho '{query}' — dùng fallback vẽ tay")
        return None
    import requests
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    candidates = []
    for url in urls[:15]:
        try:
            img_resp = requests.get(url, headers=headers, timeout=8)
            if img_resp.status_code != 200 or not img_resp.content:
                continue
            if len(img_resp.content) < 8000:
                continue
            tmp_path = os.path.join(_DOWNLOADED_DIR, f"_tmp_{asset_key}_{len(candidates)}")
            with open(tmp_path, "wb") as f:
                f.write(img_resp.content)
            try:
                Image.open(tmp_path).verify()
            except Exception as e:
                logger.errorw(f"[TH] Ảnh tải về không mở được ({url}): {e}")
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                continue
            score = _score_candidate_image(tmp_path)
            if score is None:
                os.remove(tmp_path)
                continue
            candidates.append((score, tmp_path))
        except Exception as e:
            logger.errorw(f"[TH] Lỗi tải ảnh từ {url}: {e}")
            continue
        if len(candidates) >= 6:
            break
    if not candidates:
        logger.errorw(f"[TH] Có {len(urls)} url nhưng không ảnh nào qua được bộ lọc cho '{query_name}'")
        return None
    candidates.sort(key=lambda c: c[0], reverse=True)
    best_score, best_tmp = candidates[0]
    try:
        im = Image.open(best_tmp)
        ext = ".png"
        fmt = (im.format or "PNG").upper()
        if fmt == "JPEG":
            ext = ".jpg"
        elif fmt == "WEBP":
            ext = ".webp"
        final_path = os.path.join(_DOWNLOADED_DIR, f"{asset_key}{ext}")
        os.replace(best_tmp, final_path)
        logger.errorw(f"[TH] Đã tải thành công ảnh cho '{query_name}' (score={best_score:.0f}) -> {final_path}")
        try:
            final_path = _remove_background_static(final_path) or final_path
            logger.errorw(f"[TH] Đã xoá nền ảnh cho '{query_name}' -> {final_path}")
        except Exception as e:
            logger.errorw(f"[TH] Lỗi xoá nền ảnh tĩnh: {e}")
    except Exception as e:
        logger.errorw(f"[TH] Lỗi finalize ảnh: {e}")
        final_path = None
    for _, tmp_path in candidates[1:]:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
    return final_path
def _default_user():
    return {
        "linh_thach": 500,
        "last_checkin": "",
        "spin_date": "",
        "spins_used": {"hero": 0, "pet": 0, "item": 0},
        "inventory": {"hero": [], "pet": [], "item": []},
        "equipped": {"hero": None, "pet": None, "item": None},
        "wins": 0, "losses": 0,
        "tower_floor": 0,
        "vip_tier": 0,
    }
def _get_user(users, uid):
    if uid not in users:
        users[uid] = _default_user()
    u = users[uid]
    for k, v in _default_user().items():
        if k not in u:
            u[k] = v
    return u
def _find_def(pool, item_id):
    for d in pool:
        if d["id"] == item_id:
            return d
    return None
def _roll_rarity():
    roll = random.uniform(0, 100)
    acc = 0
    for r in RARITY_ORDER:
        acc += RARITY_META[r]["weight"]
        if roll <= acc:
            return r
    return RARITY_ORDER[0]
def _add_to_inventory(u, itype, item_id):
    inv = u["inventory"][itype]
    for entry in inv:
        if entry["id"] == item_id:
            entry["copies"] += 1
            return entry["copies"]
    inv.append({"id": item_id, "copies": 1})
    return 1
def _stars_for(itype, item_id, copies):
    d = _find_def(TYPE_POOLS[itype], item_id)
    base = RARITY_META[d["rarity"]]["stars"]
    return min(base + (copies - 1), 10)
def _current_power(u):
    atk = df = hp = spd = 0
    for itype in ("hero", "pet", "item"):
        idx = u["equipped"][itype]
        if idx is None:
            continue
        inv = u["inventory"][itype]
        if idx >= len(inv):
            continue
        entry = inv[idx]
        d = _find_def(TYPE_POOLS[itype], entry["id"])
        if not d:
            continue
        mult = RARITY_META[d["rarity"]]["mult"]
        stars = _stars_for(itype, entry["id"], entry["copies"])
        star_mult = 1 + (stars - RARITY_META[d["rarity"]]["stars"]) * 0.06
        atk += d["atk"] * mult * star_mult
        df  += d["def"] * mult * star_mult
        hp  += d["hp"]  * mult * star_mult
        spd += d["spd"] * mult * star_mult
    power = int(atk + df + hp / 8 + spd * 2)
    return power, int(atk), int(df), int(hp), int(spd)
def _pastel():
    h = random.random()
    s = random.uniform(0.2, 0.4)
    v = random.uniform(0.95, 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return int(r*255), int(g*255), int(b*255)
def _bright():
    h = random.random()
    s = random.uniform(0.6, 0.9)
    v = random.uniform(0.9, 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return int(r*255), int(g*255), int(b*255)
def _draw_glow_text(draw, img, x, y, text, font, color, glow_color=None, glow_radius=8, bold_pass=2, anchor="la"):
    if glow_color is None:
        glow_color = tuple(min(255, int(c * 1.4)) for c in color[:3])
    glow_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    glow_draw  = ImageDraw.Draw(glow_layer)
    for radius in range(glow_radius, 0, -2):
        alpha = int(80 * (glow_radius - radius + 1) / glow_radius)
        for dx in range(-radius, radius + 1, max(1, radius // 2)):
            for dy in range(-radius, radius + 1, max(1, radius // 2)):
                if dx*dx + dy*dy <= radius*radius:
                    glow_draw.text((x + dx, y + dy), text, font=font,
                                   fill=(*glow_color, alpha), anchor=anchor)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(glow_radius // 2))
    img.alpha_composite(glow_layer)
    draw2 = ImageDraw.Draw(img)
    for ox, oy in [(-bold_pass,0),(bold_pass,0),(0,-bold_pass),(0,bold_pass),
                   (-bold_pass,-bold_pass),(bold_pass,bold_pass),(-bold_pass,bold_pass),(bold_pass,-bold_pass)]:
        draw2.text((x + ox, y + oy), text, font=font, fill=(*color, 255), anchor=anchor)
    draw2.text((x, y), text, font=font, fill=color, anchor=anchor)
CARD_W, CARD_H = 1000, 676
BG_TOP    = (14, 34, 26)
BG_BOTTOM = (8, 20, 16)
GOLD      = (215, 178, 90)
def _draw_depth_bg(w, h, color_hint=None):
    img = Image.new("RGBA", (w, h))
    d   = ImageDraw.Draw(img)
    top    = BG_TOP
    bottom = BG_BOTTOM
    if color_hint:
        top    = tuple(min(255, int(top[i] + color_hint[i] * 0.12)) for i in range(3))
        bottom = tuple(min(255, int(bottom[i] + color_hint[i] * 0.08)) for i in range(3))
    for y in range(h):
        t = y / h
        row = tuple(int(top[i] * (1-t) + bottom[i] * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=(*row, 255))
    bokeh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd    = ImageDraw.Draw(bokeh)
    for _ in range(14):
        r  = random.randint(80, 320)
        x  = random.randint(-r//2, w)
        y  = random.randint(-r//2, h)
        if color_hint:
            c = tuple(min(255, int(color_hint[i] * random.uniform(0.5, 0.9))) for i in range(3))
        else:
            c = _bright()
        bd.ellipse((x, y, x+r, y+r), fill=(*c, random.randint(20, 60)))
    img.alpha_composite(bokeh.filter(ImageFilter.GaussianBlur(60)))
    random.seed(42)
    sd = ImageDraw.Draw(img)
    for _ in range(80):
        sx, sy = random.randint(0, w), random.randint(0, h)
        size   = random.choice([1, 1, 1, 2])
        alpha  = random.randint(60, 180)
        sd.ellipse([sx-size, sy-size, sx+size, sy+size], fill=(255, 255, 255, alpha))
    vig = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    vd  = ImageDraw.Draw(vig)
    for step in range(30):
        pad  = step * max(w, h) // 60
        alph = int(step * 2.5)
        vd.rounded_rectangle([pad, pad, w-pad, h-pad], radius=80, outline=(0, 0, 0, alph), width=6)
    img.alpha_composite(vig)
    return img
def _corner_brackets(draw, w, h, color=GOLD, size=30, pad=14, width=3):
    pts = [
        [(pad, pad+size), (pad, pad), (pad+size, pad)],
        [(w-pad-size, pad), (w-pad, pad), (w-pad, pad+size)],
        [(pad, h-pad-size), (pad, h-pad), (pad+size, h-pad)],
        [(w-pad-size, h-pad), (w-pad, h-pad), (w-pad, h-pad-size)],
    ]
    for p in pts:
        draw.line(p, fill=color, width=width)
def _draw_bar(draw, x, y, w, h, value, max_value, color, bg=(30, 45, 38)):
    draw.rounded_rectangle([x, y, x+w, y+h], radius=h//2, fill=bg)
    ratio = max(0.0, min(1.0, value / max_value if max_value else 0))
    if ratio > 0:
        bar_img = Image.new("RGBA", (int(w*ratio), h), (0, 0, 0, 0))
        bd      = ImageDraw.Draw(bar_img)
        for bx in range(int(w*ratio)):
            t = bx / max(1, int(w*ratio))
            c = tuple(int(color[i]*(1-t*0.4)) for i in range(3))
            bd.line([(bx, 0), (bx, h)], fill=(*c, 255))
        temp = Image.new("RGBA", (int(w*ratio)+4, h+4), (0,0,0,0))
        temp.paste(bar_img, (2, 2))
        temp = temp.filter(ImageFilter.GaussianBlur(1))
        canvas_patch = Image.new("RGBA", draw.im.size, (0,0,0,0))
        canvas_patch.paste(temp, (x, y))
        draw.rounded_rectangle([x, y, x+int(w*ratio), y+h], radius=h//2, fill=color)
        high_h = max(1, h//3)
        high_c = tuple(min(255, int(color[i]*1.5)) for i in range(3))
        draw.rounded_rectangle([x+2, y+1, x+int(w*ratio)-2, y+high_h], radius=high_h//2, fill=(*high_c, 120))
_asset_frame_cache = {}
_auto_download_failed = set()
_AUTO_DOWNLOAD_ENABLED = False
def _load_asset_frames(asset_ref, box_w, box_h):
    if not asset_ref:
        return None
    category, key = asset_ref
    box_w, box_h = max(1, int(box_w)), max(1, int(box_h))
    cache_key = (category, key, box_w, box_h)
    if cache_key in _asset_frame_cache:
        return _asset_frame_cache[cache_key]
    path = _load_manual_hero_asset(key)
    if not path:
        path = _downloaded_asset_path(key)
    if not path:
        path = asset_manager.get_manager().get_asset(category, key)
    if not path and _AUTO_DOWNLOAD_ENABLED and key not in _auto_download_failed:
        hero_name = _ASSET_KEY_TO_NAME.get(key)
        if hero_name:
            path = _download_hero_image(key, hero_name)
            if not path:
                _auto_download_failed.add(key)
    if not path:
        _asset_frame_cache[cache_key] = None
        return None
    frames = []
    try:
        im = Image.open(path)
        n_frames = getattr(im, "n_frames", 1)
        for i in range(n_frames):
            try:
                im.seek(i)
                frame = im.convert("RGBA")
                fw, fh = frame.size
                if fw <= 0 or fh <= 0:
                    continue
                scale  = min(box_w/fw, box_h/fh)
                nw, nh = max(1, round(fw*scale)), max(1, round(fh*scale))
                frame  = frame.resize((nw, nh), Image.LANCZOS)
                canvas = Image.new("RGBA", (box_w, box_h), (0,0,0,0))
                px, py = (box_w-nw)//2, (box_h-nh)//2
                canvas.paste(frame, (px, py), frame)
                frames.append(canvas)
            except Exception:
                continue
    except Exception as e:
        logger.errorw(f"[TH] Lỗi đọc asset {category}/{key}: {e}")
        _asset_frame_cache[cache_key] = None
        return None
    if not frames:
        _asset_frame_cache[cache_key] = None
        return None
    _asset_frame_cache[cache_key] = frames
    return frames
def _hero_aura_frame(size, color, motif, t):
    img = Image.new("RGBA", (size, size), (0,0,0,0))
    d   = ImageDraw.Draw(img)
    cx, cy = size//2, int(size*0.56)
    if motif == "flame":
        for i in range(12):
            ang = (i/12)*2*math.pi + t*2*math.pi
            wob = 0.15*math.sin(t*2*math.pi*2+i)
            r1  = size*(0.28+wob)
            r2  = size*(0.48+wob*1.3)
            x1, y1 = cx+r1*math.cos(ang), cy+r1*math.sin(ang)*0.9
            x2, y2 = cx+r2*math.cos(ang), cy+r2*math.sin(ang)*0.9
            alpha = int(100+80*math.sin(t*2*math.pi+i))
            d.line([(x1,y1),(x2,y2)], fill=(*color, max(0,alpha)), width=7)
    elif motif == "lightning":
        for i in range(8):
            ang  = (i/8)*2*math.pi + t*2*math.pi*1.5
            r    = size*0.44
            x1, y1 = cx+r*math.cos(ang), cy+r*math.sin(ang)*0.85
            midx = cx+r*0.5*math.cos(ang+0.3)
            midy = cy+r*0.5*math.sin(ang+0.3)*0.85
            alpha = int(140+100*math.sin(t*2*math.pi*3+i))
            d.line([(cx,cy),(midx,midy),(x1,y1)], fill=(*color, max(0,min(255,alpha))), width=5)
    elif motif == "frost":
        for i in range(10):
            ang = (i/10)*2*math.pi
            r   = size*(0.36+0.06*math.sin(t*2*math.pi+i))
            x, y = cx+r*math.cos(ang), cy+r*math.sin(ang)*0.9
            rad  = size*0.035
            alpha = int(150+70*math.sin(t*2*math.pi+i*0.7))
            d.ellipse([x-rad,y-rad,x+rad,y+rad], fill=(*color,max(0,alpha)))
    elif motif == "feather":
        for i in range(10):
            ang = (i/10)*2*math.pi + t*2*math.pi
            r   = size*0.42
            x, y = cx+r*math.cos(ang), cy+r*math.sin(ang)*0.85
            alpha = int(110+90*math.sin(t*2*math.pi+i))
            d.ellipse([x-11,y-20,x+11,y+20], fill=(*color,max(0,alpha)))
    elif motif == "eye":
        pulse = 0.5+0.5*math.sin(t*2*math.pi)
        rad   = size*(0.065+0.018*pulse)
        alpha = int(160+90*pulse)
        d.ellipse([cx-rad,cy-size*0.30-rad,cx+rad,cy-size*0.30+rad],
                  fill=(*color,max(0,min(255,alpha))))
        for i in range(8):
            ang = (i/8)*2*math.pi + t*2*math.pi
            r   = size*0.40
            x, y = cx+r*math.cos(ang), cy+r*math.sin(ang)*0.85
            d.line([(cx,cy),(x,y)], fill=(*color,70), width=2)
    return img.filter(ImageFilter.GaussianBlur(2))
def _hero_silhouette(size, color):
    img = Image.new("RGBA", (size, size), (0,0,0,0))
    d   = ImageDraw.Draw(img)
    cx  = size//2
    head_y = int(size*0.30)
    head_r = int(size*0.078)
    d.ellipse([cx-head_r,head_y-head_r,cx+head_r,head_y+head_r], fill=(30,26,24,240))
    body_top = head_y+head_r-5
    body_bot = int(size*0.66)
    body_w   = int(size*0.115)
    d.polygon([(cx-body_w,body_bot),(cx-body_w*1.5,body_top+10),
               (cx,body_top),(cx+body_w*1.5,body_top+10),(cx+body_w,body_bot)],
              fill=(30,26,24,240))
    d.line([(cx-body_w*1.3,body_top+20),(cx-size*0.36,body_top-size*0.06)],
           fill=(*color,210), width=9)
    d.line([(cx+body_w*1.3,body_top+20),(cx+size*0.36,body_top-size*0.06)],
           fill=(*color,210), width=9)
    return img
def _hero_visual_frame(asset_ref, box_w, box_h, color, motif, t):
    frames = _load_asset_frames(asset_ref, box_w, box_h)
    if frames:
        idx = min(len(frames)-1, int(t*len(frames)))
        return frames[idx]
    sq    = min(box_w, box_h)
    inner = Image.new("RGBA", (sq, sq), (0,0,0,0))
    aura  = _hero_aura_frame(sq, color, motif, t)
    sil   = _hero_silhouette(sq, color)
    inner.alpha_composite(aura)
    inner.alpha_composite(sil)
    if (box_w, box_h) == (sq, sq):
        return inner
    canvas = Image.new("RGBA", (box_w, box_h), (0,0,0,0))
    canvas.paste(inner, ((box_w-sq)//2, (box_h-sq)//2), inner)
    return canvas
def _generate_hero_sticker_from_asset(hero_def, timestamp, cache_dir):
    asset_key = hero_def.get("asset")
    if not asset_key:
        return None
    asset_ref = ("heroes", asset_key)
    W = H = 512
    frames = _load_asset_frames(asset_ref, W, H)
    if not frames:
        return None
    out_path = os.path.join(cache_dir, f"sticker_{hero_def['id']}_{timestamp}.webp")
    frames[0].save(
        out_path, "WEBP", save_all=True,
        append_images=frames[1:] if len(frames) > 1 else [],
        duration=80, loop=0, quality=90,
    )
    return out_path
def _generate_hero_sticker_fallback(hero_def, timestamp, cache_dir):
    W, H   = 512, 512
    N_FRAMES = 12
    hero_color = hero_def["color"]
    motif      = hero_def["motif"]
    frames_pil = []
    for i in range(N_FRAMES):
        t = i / N_FRAMES
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        visual = _hero_visual_frame(None, W, H, hero_color, motif, t)
        canvas.alpha_composite(visual)
        frames_pil.append(canvas)
    out_path = os.path.join(cache_dir, f"sticker_{hero_def['id']}_{timestamp}.webp")
    frames_pil[0].save(
        out_path, "WEBP", save_all=True,
        append_images=frames_pil[1:],
        duration=80, loop=0, quality=85,
    )
    return out_path
def _generate_hero_sticker(hero_def, timestamp, cache_dir):
    real = _generate_hero_sticker_from_asset(hero_def, timestamp, cache_dir)
    if real:
        return real
    return _generate_hero_sticker_fallback(hero_def, timestamp, cache_dir)
def _send_hero_sticker(self, hero_def, threadId, type, cache_dir):
    timestamp = int(time.time() * 1000)
    sticker_path = _generate_hero_sticker(hero_def, timestamp, cache_dir)
    try:
        upload_res  = self._uploadImage(sticker_path, threadId, type)
        sticker_url = None
        if isinstance(upload_res, dict):
            sticker_url = upload_res.get("normalUrl") or upload_res.get("hdUrl")
        elif isinstance(upload_res, str) and upload_res.startswith("http"):
            sticker_url = upload_res
        if sticker_url:
            self.sendCustomSticker(
                staticImgUrl=sticker_url,
                animationImgUrl=sticker_url,
                threadId=threadId,
                threadType=type,
                width=512,
                height=512,
            )
        else:
            self.sendLocalImage(sticker_path, threadId, type, width=512, height=512, message=None, ttl=0)
    finally:
        try:
            os.remove(sticker_path)
        except Exception:
            pass
def build_profile_frame(user_name, vip_tier, avatar_letter, power, linh_thach, spins_left, wins, losses,
                        atk, df, hp, spd, pet_label, item_label, hero_name, hero_rarity, hero_color,
                        hero_motif, has_hero, t, hero_id=None):
    img  = _draw_depth_bg(CARD_W, CARD_H, color_hint=hero_color if has_hero else None)
    draw = ImageDraw.Draw(img)
    _corner_brackets(draw, CARD_W, CARD_H)
    f_tag       = F_MED(20)
    f_title     = F_BOLD(44)
    f_name      = F_BOLD(30)
    f_vip       = F_MED(18)
    f_power_lbl = F_MED(20)
    f_power     = F_EXTRA(52)
    f_stat_lbl  = F_MED(16)
    f_stat_val  = F_BOLD(26)
    f_bar_lbl   = F_MED(18)
    f_bar_val   = F_BOLD(20)
    f_slot      = F_MED(17)
    f_hero_name = F_BOLD(26)
    f_hero_sub  = F_MED(18)
    _draw_glow_text(draw, img, 40, 34, "TIÊN HIỆP KỲ DUYÊN", f_tag,
                    (255,200,90), glow_radius=6, bold_pass=1, anchor="la")
    _draw_glow_text(draw, img, 40, 60, "HỒ SƠ", f_title,
                    (255,255,255), glow_color=(200,210,255), glow_radius=8, bold_pass=2, anchor="la")
    draw.line([(40,116),(270,116)], fill=GOLD, width=3)
    ax, ay, ar = 70, 175, 46
    shadow_layer = Image.new("RGBA", img.size, (0,0,0,0))
    ImageDraw.Draw(shadow_layer).ellipse([ax-ar+3,ay-ar+3,ax+ar+3,ay+ar+3],
                                         fill=(0,0,0,100))
    img.alpha_composite(shadow_layer.filter(ImageFilter.GaussianBlur(4)))
    draw = ImageDraw.Draw(img)
    draw.ellipse([ax-ar,ay-ar,ax+ar,ay+ar], outline=GOLD, width=3, fill=(40,40,45))
    draw.text((ax,ay), avatar_letter, font=F_BOLD(40), fill=(230,230,235), anchor="mm")
    nx = ax+ar+20
    _draw_glow_text(draw, img, nx, ay-30, user_name[:20], f_name,
                    (255,255,255), glow_color=(180,200,255), glow_radius=6, bold_pass=1, anchor="la")
    if vip_tier:
        vt    = VIP_TIERS.get(vip_tier, {}).get("name", "?")
        badge = f"VIP {vip_tier} · {vt}"
        bw    = draw.textlength(badge, font=f_vip)
        draw.rounded_rectangle([nx,ay+2,nx+bw+24,ay+30], radius=13, fill=(90,70,20))
        draw.text((nx+12,ay+16), badge, font=f_vip, fill=(255,220,130), anchor="lm")
    py = 260
    draw.text((40,py), _bold("TỔNG LỰC CHIẾN"), font=f_power_lbl, fill=(190,200,195))
    power_col = (255,205,60) if power > 500 else (200,220,200)
    _draw_glow_text(draw, img, 40, py+24, f"{power:,}", f_power,
                    power_col, glow_color=(255,230,100), glow_radius=12, bold_pass=3, anchor="la")
    box_y    = py+100
    bw_each  = 150
    for i, (lbl, val) in enumerate([(_bold("LINH THẠCH"), f"{linh_thach:,}"),
                                     (_bold("LƯỢT QUAY"),  f"{spins_left}"),
                                     (_bold("THẮNG/BẠI"),  f"{wins}/{losses}")]):
        bx = 40 + i*(bw_each+12)
        draw.rounded_rectangle([bx+3,box_y+3,bx+bw_each+3,box_y+62+3],
                                radius=10, fill=(0,0,0,80))
        draw.rounded_rectangle([bx,box_y,bx+bw_each,box_y+62],
                                radius=10, outline=(70,90,80), width=2, fill=(20,35,28))
        draw.text((bx+12,box_y+8),  lbl, font=f_stat_lbl, fill=(170,185,178))
        draw.text((bx+12,box_y+30), val, font=f_stat_val, fill=(255,255,255))
    bar_y      = box_y+100
    stat_rows  = [(_bold("ATK"), atk, 260, (235,90,90)),  (_bold("DEF"), df, 260, (90,170,235))]
    stat_rows2 = [(_bold("HP"),  hp,  2200,(80,220,150)), (_bold("TỐC ĐỘ"), spd, 160, (190,130,235))]
    for i, (lbl, val, mx, col) in enumerate(stat_rows):
        yy = bar_y + i*46
        draw.text((40,yy), lbl, font=f_bar_lbl, fill=(220,225,220))
        draw.text((320,yy), str(val), font=f_bar_val, fill=col)
        _draw_bar(draw, 100, yy+4, 200, 14, val, mx, col)
    right_x = 400
    for i, (lbl, val, mx, col) in enumerate(stat_rows2):
        yy = bar_y + i*46
        draw.text((right_x,yy), lbl, font=f_bar_lbl, fill=(220,225,220))
        draw.text((right_x+90,yy), str(val), font=f_bar_val, fill=col)
        _draw_bar(draw, right_x+140, yy+4, 180, 14, val, mx, col)
    slot_y = bar_y+110
    for i, (lbl, val) in enumerate([("THÚ CƯNG", pet_label), ("THẦN KHÍ", item_label)]):
        sx = 40 + i*200
        draw.rounded_rectangle([sx+2,slot_y+2,sx+187,slot_y+92], radius=14, fill=(0,0,0,70))
        draw.rounded_rectangle([sx,slot_y,sx+185,slot_y+90], radius=14, outline=(70,90,80), width=2, fill=(18,30,24))
        draw.text((sx+92,slot_y+20), _bold(lbl), font=f_slot, fill=(150,210,235), anchor="mm")
        draw.text((sx+92,slot_y+55), val,         font=f_slot, fill=(220,225,220), anchor="mm")
    panel_x0,panel_y0,panel_x1,panel_y1 = 540, 60, CARD_W-40, CARD_H-40
    panel_col = hero_color if has_hero else (90,100,95)
    shadow2 = Image.new("RGBA", img.size, (0,0,0,0))
    ImageDraw.Draw(shadow2).rounded_rectangle([panel_x0+6,panel_y0+6,panel_x1+6,panel_y1+6],
                                              radius=18, fill=(0,0,0,120))
    img.alpha_composite(shadow2.filter(ImageFilter.GaussianBlur(8)))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([panel_x0,panel_y0,panel_x1,panel_y1],
                            radius=18, outline=panel_col, width=3, fill=(15,28,22))
    if has_hero:
        pw     = panel_x1-panel_x0
        ph     = panel_y1-panel_y0
        visual = _hero_visual_frame(hero_id, pw, ph, hero_color, hero_motif, t)
        img.alpha_composite(visual, (panel_x0, panel_y0))
        draw   = ImageDraw.Draw(img)
        rarity_meta = RARITY_META[hero_rarity]
        _draw_glow_text(draw, img, panel_x1-20, panel_y1-74, hero_name,
                        f_hero_name, (255,255,255), glow_color=hero_color,
                        glow_radius=8, bold_pass=2, anchor="ra")
        sub = f"{rarity_meta['emoji']} {rarity_meta['grade']} · LỰC TƯỚNG +{power}"
        draw.text((panel_x1-20, panel_y1-38), sub, font=f_hero_sub,
                  fill=(255,210,120), anchor="ra")
    else:
        draw.text(((panel_x0+panel_x1)//2, (panel_y0+panel_y1)//2-14),
                  "CHƯA CHỌN TƯỚNG", font=F_BOLD(30), fill=(255,255,255), anchor="mm")
        draw.text(((panel_x0+panel_x1)//2, (panel_y0+panel_y1)//2+26),
                  f"Dùng {CMD} select hero <số> để trang bị",
                  font=F_MED(18), fill=(190,200,195), anchor="mm")
    return img.convert("RGB")
def build_profile_gif(out_path, **kwargs):
    frames = []
    n = 18
    for i in range(n):
        t     = i / n
        frame = build_profile_frame(t=t, **kwargs)
        frames.append(frame.convert("P", palette=Image.ADAPTIVE, colors=180))
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=80, loop=0, optimize=False)
BATTLE_W, BATTLE_H = 1000, 640
def build_battle_frame(title, a, b, t, caption, center_label=None):
    img  = _draw_depth_bg(BATTLE_W, BATTLE_H)
    draw = ImageDraw.Draw(img)
    _corner_brackets(draw, BATTLE_W, BATTLE_H)
    f_title   = F_BOLD(30)
    f_name    = F_BOLD(20)
    f_char_sub= F_MED(16)
    f_power   = F_MED(16)
    f_hp_bar  = F_MED(13)
    f_caption = F_MED(18)
    _draw_glow_text(draw, img, BATTLE_W//2, 16, title, f_title,
                    (255,215,110), glow_radius=10, bold_pass=2, anchor="mm")
    panel_w  = 370
    panel_h  = 330
    top_y    = 112
    left_x0  = 38
    right_x0 = BATTLE_W - 38 - panel_w
    def draw_side(x0, side, align):
        name_anchor = "la" if align == "l" else "ra"
        name_x      = x0 if align == "l" else x0+panel_w
        _draw_glow_text(draw, img, name_x, top_y-58, side["name"], f_name,
                        (255,255,255), glow_color=side["color"],
                        glow_radius=6, bold_pass=1, anchor=name_anchor)
        if side.get("hero_name"):
            draw.text((name_x, top_y-36), side["hero_name"], font=f_char_sub,
                      fill=side["color"], anchor=name_anchor)
        ratio   = max(0.0, min(1.0, side["hp_ratio"]))
        hp_cur  = int(side["hp_max"] * ratio)
        hp_txt  = f"{hp_cur:,} / {side['hp_max']:,} HP"
        bar_y   = top_y-20
        bar_col = (70,220,130) if ratio > 0.5 else ((230,195,55) if ratio > 0.2 else (220,60,60))
        _draw_bar(draw, x0, bar_y, panel_w, 14, ratio, 1.0, bar_col)
        hp_w = draw.textlength(hp_txt, font=f_hp_bar)
        draw.text((x0+panel_w/2-hp_w/2, bar_y-17), hp_txt, font=f_hp_bar, fill=(220,228,224))
        shad = Image.new("RGBA", img.size, (0,0,0,0))
        ImageDraw.Draw(shad).rounded_rectangle([x0+5,top_y+5,x0+panel_w+5,top_y+panel_h+5],
                                               radius=14, fill=(0,0,0,100))
        img.alpha_composite(shad.filter(ImageFilter.GaussianBlur(6)))
        draw2 = ImageDraw.Draw(img)
        panel_outline = side["color"] if side.get("flash",0) < 0.3 else (255,60,60)
        draw2.rounded_rectangle([x0,top_y,x0+panel_w,top_y+panel_h],
                                 radius=14, outline=panel_outline, width=3, fill=(15,25,20))
        visual = _hero_visual_frame(side.get("hero_id"), panel_w, panel_h,
                                    side["color"], side["motif"], t)
        img.alpha_composite(visual, (x0, top_y))
        if side.get("flash",0) > 0:
            ov = Image.new("RGBA", (panel_w,panel_h), (255,50,50,int(120*side["flash"])))
            img.paste(ov, (x0,top_y), ov)
        d3     = ImageDraw.Draw(img)
        pw_txt = f"LỰC CHIẾN {side['power']}"
        pw_w   = d3.textlength(pw_txt, font=f_power)
        d3.text((x0+panel_w/2-pw_w/2, top_y+panel_h+12), pw_txt, font=f_power, fill=(175,200,190))
    draw_side(left_x0,  a, "l")
    draw_side(right_x0, b, "r")
    draw = ImageDraw.Draw(img)
    if center_label:
        cx, cy = BATTLE_W//2, top_y+panel_h//2
        r = 34
        for ang in range(0, 360, 15):
            a_rad = math.radians(ang)
            px_ = int(cx + (r+6)*math.cos(a_rad))
            py_ = int(cy + (r+6)*math.sin(a_rad))
            draw.ellipse([px_-2,py_-2,px_+2,py_+2], fill=GOLD)
        draw.ellipse([cx-r,cy-r,cx+r,cy+r], outline=GOLD, width=3, fill=(18,22,20))
        _draw_glow_text(draw, img, cx, cy, center_label, F_BOLD(20),
                        (255,215,110), glow_radius=8, bold_pass=2, anchor="mm")
    cap_y  = top_y+panel_h+52
    box_w2 = min(740, BATTLE_W-80)
    box_x0 = BATTLE_W/2 - box_w2/2
    draw.rounded_rectangle([box_x0,cap_y,box_x0+box_w2,cap_y+44],
                            radius=20, outline=(70,95,82), width=2, fill=(20,30,25))
    draw.text((BATTLE_W/2, cap_y+22), caption, font=f_caption, fill=(255,255,255), anchor="mm")
    return img.convert("RGB")
def build_battle_gif(out_path, title, a_info, b_info, attacker_name, dmg, banner_text, center_label=None):
    total = 24
    idle_end, clash_end, drain_end = 6, 10, 18
    frames = []
    defender_side = "a" if a_info["hp_end_ratio"] < b_info["hp_end_ratio"] else "b"
    for i in range(total):
        prog_drain = max(0.0, min(1.0, (i-clash_end)/max(1,(drain_end-clash_end))))
        a_ratio = 1.0 if i < clash_end else (1.0*(1-prog_drain)+a_info["hp_end_ratio"]*prog_drain)
        b_ratio = 1.0 if i < clash_end else (1.0*(1-prog_drain)+b_info["hp_end_ratio"]*prog_drain)
        if i >= drain_end:
            a_ratio, b_ratio = a_info["hp_end_ratio"], b_info["hp_end_ratio"]
        flash = 0.0
        if clash_end <= i < drain_end:
            flash = abs(math.sin((i-clash_end)/max(1,(drain_end-clash_end))*math.pi))
        if   i < idle_end:   caption = "Khí tức hội tụ, trận chiến bắt đầu"
        elif i < clash_end:  caption = f"{attacker_name} phát động tấn công!"
        elif i < drain_end:  caption = f"{attacker_name} gây {dmg} sát thương"
        else:                caption = banner_text
        a_s = dict(a_info, hp_ratio=a_ratio, flash=flash if defender_side=="a" else 0.0)
        b_s = dict(b_info, hp_ratio=b_ratio, flash=flash if defender_side=="b" else 0.0)
        frame = build_battle_frame(title, a_s, b_s, i/total, caption, center_label=center_label)
        frames.append(frame.convert("P", palette=Image.ADAPTIVE, colors=180))
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=110, loop=0, optimize=False)
RESULT_W, RESULT_H = 860, 340
def build_tower_result_card(out_path, player_name, floor, total_floors, attempt,
                             boss_name, boss_color, boss_motif, boss_sub,
                             success, reward, boss_id=None):
    W, H    = RESULT_W, RESULT_H
    GOLD_C  = (215, 178, 90)
    GREEN   = (60, 200, 110)
    RED     = (220, 60, 60)
    WHITE   = (255, 255, 255)
    GREY    = (170, 185, 178)
    img = _draw_depth_bg(W, H, color_hint=boss_color)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([6,6,W-7,H-7],   radius=12, outline=GOLD_C, width=2)
    draw.rounded_rectangle([11,11,W-12,H-12],radius=9,  outline=(140,110,50), width=1)
    title_txt = _bold("KẾT QUẢ LEO THÁP")
    tf = F_BOLD(22)
    tw = draw.textlength(title_txt, font=tf)
    tx0, ty0 = (W-tw-40)//2, 18
    draw.rounded_rectangle([tx0-12,ty0-4,tx0+tw+12,ty0+32], radius=16,
                           fill=(50,40,15), outline=GOLD_C, width=2)
    _draw_glow_text(draw, img, W//2, ty0+14, title_txt, tf,
                    GOLD_C, glow_radius=8, bold_pass=2, anchor="mm")
    sub_txt = f"{player_name}  Từ tầng {floor}  Lần thử {attempt}  {'✅ VƯỢT' if success else '❌ THẤT BẠI'}"
    sf  = F_MED(15)
    sw  = draw.textlength(sub_txt, font=sf)
    draw.text((W//2-sw//2, ty0+38), sub_txt, font=sf, fill=(190,200,195))
    SEP_Y = ty0+64
    draw.line([(20,SEP_Y),(W-20,SEP_Y)], fill=(60,80,65), width=1)
    ROW_Y  = SEP_Y+16
    ROW_H  = 100
    ICON_W = 90
    PAD    = 18
    try:
        visual = _hero_visual_frame(boss_id, ICON_W, ICON_W, boss_color, boss_motif, 0.4)
        if visual.size != (ICON_W, ICON_W):
            visual = visual.resize((ICON_W, ICON_W), Image.LANCZOS)
    except Exception:
        visual = Image.new("RGBA", (ICON_W, ICON_W), (0,0,0,0))
    icon_bg = Image.new("RGB", (ICON_W,ICON_W), (22,34,28))
    icon_bg.paste(visual, (0,0), visual)
    icon_rgba = icon_bg.convert("RGBA")
    icon_mask = Image.new("L", (ICON_W,ICON_W), 0)
    ImageDraw.Draw(icon_mask).ellipse([0,0,ICON_W-1,ICON_W-1], fill=255)
    result_icon = Image.new("RGBA", (ICON_W,ICON_W), (0,0,0,0))
    result_icon.paste(icon_rgba, (0,0), icon_mask)
    icon_y = ROW_Y+(ROW_H-ICON_W)//2
    img.paste(result_icon.convert("RGB"), (PAD+6, icon_y), icon_mask)
    ellipse_y0 = icon_y-2
    ellipse_y1 = icon_y+ICON_W+2
    if ellipse_y1 < ellipse_y0:
        ellipse_y0, ellipse_y1 = ellipse_y1, ellipse_y0
    draw.ellipse([PAD+4, ellipse_y0, PAD+6+ICON_W+2, ellipse_y1],
                 outline=boss_color, width=2)
    text_x = PAD+ICON_W+20
    _draw_glow_text(draw, img, text_x, ROW_Y+8, f"🗼 {_bold(f'Tầng {floor}')}",
                    F_BOLD(22), GOLD_C, glow_radius=6, bold_pass=2, anchor="la")
    draw.text((text_x, ROW_Y+36), f"⚔ {boss_name}", font=F_MED(17), fill=WHITE)
    draw.text((text_x, ROW_Y+60), boss_sub,           font=F_MED(14), fill=GREY)
    RES_X = W-PAD-160
    if success:
        res_txt, res_col = f"✅ {_bold('VƯỢT')}", GREEN
        gem_txt = f"💎 {_bold(f'+{reward}')}"
    else:
        res_txt, res_col = f"❌ {_bold('THẤT BẠI')}", RED
        gem_txt = ""
    _draw_glow_text(draw, img, RES_X, ROW_Y+14, res_txt, F_BOLD(20),
                    res_col, glow_radius=8, bold_pass=2, anchor="la")
    if gem_txt:
        draw.text((RES_X, ROW_Y+44), gem_txt, font=F_BOLD(18), fill=(120,210,255))
    BOT_Y = ROW_Y+ROW_H+16
    draw.line([(20,BOT_Y),(W-20,BOT_Y)], fill=(60,80,65), width=1)
    draw.text((PAD, BOT_Y+14), f"🎁 {_bold('Tổng thưởng')}", font=F_BOLD(19), fill=GOLD_C)
    if success:
        draw.text((W-PAD, BOT_Y+14), f"💎 {_bold(str(reward))}", font=F_BOLD(19), fill=WHITE, anchor="ra")
    else:
        draw.text((W-PAD, BOT_Y+14), "—", font=F_BOLD(19), fill=GREY, anchor="ra")
    slogan = "🎉 Sạch lượt – đạo hữu bất khả chiến bại!" if success else "💪 Tôi luyện thêm, mai quyết tâm vượt tầng!"
    sw2 = draw.textlength(slogan, font=F_MED(15))
    draw.text(((W-sw2)//2, BOT_Y+44), slogan, font=F_MED(15), fill=GREY)
    img.convert("RGB").save(out_path, "PNG")
    return out_path
def _send_image(self, data, threadId, type, out_path):
    try:
        self.sendLocalImage(imagePath=out_path, message=Message(text=""), threadId=threadId, type=type)
    finally:
        try:
            os.remove(out_path)
        except OSError:
            pass
_send_gif    = _send_image
_send_result_card = _send_image
def _equipped_hero_visual(u):
    idx = u["equipped"]["hero"]
    if idx is not None:
        inv = u["inventory"]["hero"]
        if idx < len(inv):
            d = _find_def(HEROES, inv[idx]["id"])
            if d:
                asset_key = d.get("asset")
                asset_ref = ("heroes", asset_key) if asset_key else None
                return asset_ref, d["color"], d["motif"]
    return None, (150,150,150), "feather"
def _equipped_label(u, itype):
    idx = u["equipped"][itype]
    if idx is None:
        return "Chưa trang bị"
    inv = u["inventory"][itype]
    if idx >= len(inv):
        return "Chưa trang bị"
    d = _find_def(TYPE_POOLS[itype], inv[idx]["id"])
    return d["name"] if d else "Chưa trang bị"
def _reset_daily(u):
    if u["spin_date"] != _today():
        u["spin_date"] = _today()
        u["spins_used"] = {"hero": 0, "pet": 0, "item": 0}
def _item_line(d, entry=None):
    meta = RARITY_META[d["rarity"]]
    line = f"{meta['emoji']} [{_bold(d['id'])}] {_bold(d['name'])}"
    if entry:
        itype = "hero" if d in HEROES else ("pet" if d in PETS else "item")
        stars = _stars_for(itype, d["id"], entry["copies"])
        line += f"  ⭐x{stars} (x{entry['copies']})"
    return line
def _shop_price(d):
    return {"common":150,"rare":400,"epic":900,"legendary":2000,"mythic":5000}[d["rarity"]]
def _hp_max_for_power(power):
    return max(50, int(power * 3.93))
def _build_spin_text(itype, d, meta, copies, free_left):
    new_tag = ("\n🆕 Đây là lần đầu đạo hữu sở hữu vật phẩm này!"
               if copies == 1 else f"\n🔁 Trùng lặp! Số lượng hiện có: {_bold(str(copies))}")
    return (
        f"🎰 {_bold(f'Kết quả quay {TYPE_LABEL[itype]}')}\n\n"
        f"{meta['emoji']} {_bold('Tên')}: {_bold(d['name'])}\n"
        f"🏅 {_bold('Phẩm cấp')}: {meta['emoji']} {_bold(meta['label'])} · {_bold(meta['grade'])} {'⭐'*meta['stars']}\n"
        f"⚔️ {_bold('ATK')}: {_bold(str(d['atk']))} | 🛡️ {_bold('DEF')}: {_bold(str(d['def']))}\n"
        f"❤️ {_bold('HP')}: {_bold(str(d['hp']))} | 💨 {_bold('Tốc độ')}: {_bold(str(d['spd']))} | 🍀 {_bold('May mắn')}: {_bold(str(d['luck']))}\n"
        f"📖 {_bold('Sự tích')}: {d['story']}"
        f"{new_tag}\n\n"
        f"🎟️ {_bold('Lượt quay còn lại')}: {_bold(str(free_left - 1))}\n\n"
        f"💡 Gợi ý: trang bị ngay để tăng lực chiến\n"
        f"  {_cmd(f'select {itype} <#stt>')}   (xem stt tại {_cmd('check')})"
    )
def thCommand(self, message, data, userId, threadId, type):
    try:
        text  = message.text if hasattr(message, "text") else str(message)
        parts = text.strip().split()
        cmd0  = parts[0].lstrip("!/.,_").lower() if parts else ""
        args  = parts[1:]
        uid   = str(userId)
        users  = _load(DATA_PATH, {})
        u      = _get_user(users, uid)
        _reset_daily(u)
        my_name = _get_name(self, uid)
        if cmd0 == "donate":
            if not args:
                self.replyMessageStyle(f"👉 Cú pháp: {_bold(getattr(self, 'prefix', '.') + 'donate')} <1..5 | tên hạng>", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            key  = args[0].lower()
            tier = None
            if key.isdigit() and int(key) in VIP_TIERS:
                tier = int(key)
            elif key in VIP_NAME_TO_TIER:
                tier = VIP_NAME_TO_TIER[key]
            if not tier:
                self.replyMessageStyle("❌ Hạng không hợp lệ. Chọn 1-5 hoặc tên hạng.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            u["vip_tier"] = tier
            _save(DATA_PATH, users)
            vt = VIP_TIERS[tier]
            vt_name   = vt["name"]
            vt_bonus  = vt["daily_bonus"]
            vt_spin   = vt["spin_bonus"]
            self.replyMessageStyle((
                f"👑 {_bold(my_name)} đã nhận {_bold(f'VIP {tier} · {vt_name}')}!\n"
                f"🎁 Thưởng ngày: {_bold(f'+{vt_bonus}💎')}  |  {_bold(f'+{vt_spin} lượt quay/ngày')}"
            ), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if cmd0 not in ("th", "thkd"):
            return
        sub      = args[0].lower() if args else ""
        sub_args = args[1:]
        if sub == "checkin":
            if u["last_checkin"] == _today():
                self.replyMessageStyle("⏳ Bạn đã điểm danh hôm nay rồi, mai quay lại nhé!", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            u["last_checkin"] = _today()
            bonus = 200
            if u["vip_tier"]:
                bonus += VIP_TIERS[u["vip_tier"]]["daily_bonus"]
            u["linh_thach"] += bonus
            _save(DATA_PATH, users)
            self.replyMessageStyle((
                f"📅 {_bold(my_name)} điểm danh thành công!\n"
                f"💎 Nhận {_bold(str(bonus))} Linh Thạch.\n"
                f"🎰 Lượt quay miễn phí: {_bold(str(FREE_SPINS_PER_DAY))}/ngày (dùng {_cmd('spin hero')})"
            ), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if sub == "spin":
            itype = (sub_args[0].lower() if sub_args else "hero")
            if itype not in TYPE_POOLS:
                self.replyMessageStyle(f"👉 Cú pháp: {_cmd('spin <hero | pet | item>')}", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            free_left = FREE_SPINS_PER_DAY - u["spins_used"][itype]
            if u["vip_tier"]:
                free_left += VIP_TIERS[u["vip_tier"]]["spin_bonus"]
            if free_left <= 0:
                self.replyMessageStyle("💤 Bạn đã hết lượt quay miễn phí hôm nay cho loại này.", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            u["spins_used"][itype] += 1
            rarity = _roll_rarity()
            pool   = [d for d in TYPE_POOLS[itype] if d["rarity"] == rarity]
            d      = random.choice(pool)
            copies = _add_to_inventory(u, itype, d["id"])
            _save(DATA_PATH, users)
            meta = RARITY_META[rarity]
            if itype == "hero":
                try:
                    _send_hero_sticker(self, d, threadId, type, TMP_DIR)
                except Exception as se:
                    logger.errorw(f"[TH] Lỗi tạo sticker tướng: {se}")
            self.replyMessage(Message(text=_build_spin_text(itype, d, meta, copies, free_left)),
                              data, threadId, type)
            return
        if sub == "buy" and sub_args and sub_args[0].lower() == "spin":
            qty  = int(sub_args[1]) if len(sub_args) > 1 and sub_args[1].isdigit() else 1
            cost = qty * 100
            if u["linh_thach"] < cost:
                self.replyMessageStyle(f"❌ Không đủ Linh Thạch (cần {_bold(str(cost))} 💎).", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            u["linh_thach"] -= cost
            for k in u["spins_used"]:
                u["spins_used"][k] = max(0, u["spins_used"][k] - qty)
            _save(DATA_PATH, users)
            self.replyMessageStyle(f"✅ Đã mua {_bold(str(qty))} lượt quay với giá {_bold(str(cost))} 💎.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if sub == "profile":
            mentions = []
            try: mentions = extractUids(data)
            except Exception: pass
            target      = str(mentions[0]) if mentions else uid
            tu          = _get_user(users, target)
            _save(DATA_PATH, users)
            target_name = _get_name(self, target) if target != uid else my_name
            power, atk, df, hp, spd = _current_power(tu)
            free_left = sum(max(0, FREE_SPINS_PER_DAY - tu["spins_used"][t]) for t in TYPE_POOLS)
            hidx      = tu["equipped"]["hero"]
            has_hero  = hidx is not None and hidx < len(tu["inventory"]["hero"])
            hero_id = hero_name = hero_rarity = None
            hero_color, hero_motif = (150,150,150), "feather"
            hero_rarity = "common"
            if has_hero:
                entry = tu["inventory"]["hero"][hidx]
                d     = _find_def(HEROES, entry["id"])
                asset_key  = d.get("asset")
                hero_id    = ("heroes", asset_key) if asset_key else None
                hero_name, hero_rarity = d["name"], d["rarity"]
                hero_color, hero_motif = d["color"], d["motif"]
            out_path = os.path.join(TMP_DIR, f"profile_{target}_{int(time.time())}.gif")
            build_profile_gif(
                out_path,
                user_name=target_name, vip_tier=tu["vip_tier"], avatar_letter=target_name[:1].upper(),
                power=power, linh_thach=tu["linh_thach"], spins_left=free_left,
                wins=tu["wins"], losses=tu["losses"], atk=atk, df=df, hp=hp, spd=spd,
                pet_label=_equipped_label(tu,"pet"), item_label=_equipped_label(tu,"item"),
                hero_name=hero_name or "", hero_rarity=hero_rarity, hero_color=hero_color,
                hero_motif=hero_motif, has_hero=has_hero, hero_id=hero_id,
            )
            _send_gif(self, data, threadId, type, out_path)
            if has_hero:
                d = _find_def(HEROES, tu["inventory"]["hero"][hidx]["id"])
                if d:
                    try:
                        _send_hero_sticker(self, d, threadId, type, TMP_DIR)
                    except Exception as se:
                        logger.errorw(f"[TH] Lỗi sticker profile: {se}")
            return
        if sub == "check":
            mentions = []
            try: mentions = extractUids(data)
            except Exception: pass
            target      = str(mentions[0]) if mentions else uid
            tu          = _get_user(users, target)
            target_name = _get_name(self, target) if target != uid else my_name
            lines = [f"🎒 {_bold(f'Kho đồ của {target_name}')}"]
            for itype in ("hero","pet","item"):
                icon = "⚔️" if itype=="hero" else ("🐾" if itype=="pet" else "🗡️")
                lines.append(f"\n{icon} {_bold(TYPE_LABEL[itype])}:")
                inv = tu["inventory"][itype]
                if not inv:
                    lines.append("  (trống)")
                    continue
                for i, entry in enumerate(inv, start=1):
                    d  = _find_def(TYPE_POOLS[itype], entry["id"])
                    eq = "  ✅ (đang trang bị)" if tu["equipped"][itype] == i-1 else ""
                    lines.append(f"  {_bold(str(i))}. {_item_line(d, entry)}{eq}")
            self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
            return
        if sub == "select":
            if len(sub_args) < 2 or sub_args[0].lower() not in TYPE_POOLS or not sub_args[1].isdigit():
                self.replyMessageStyle(f"👉 Cú pháp: {_cmd('select <hero | pet | item> <#stt>')}", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            itype = sub_args[0].lower()
            stt   = int(sub_args[1])
            inv   = u["inventory"][itype]
            if stt < 1 or stt > len(inv):
                self.replyMessageStyle(f"❌ Số thứ tự không hợp lệ. Xem lại bằng {_cmd('check')}", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            if itype != "hero" and u["equipped"]["hero"] is None:
                self.replyMessageStyle("❌ Phải trang bị Tướng trước khi trang bị Linh Thú / Thần Khí.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            u["equipped"][itype] = stt-1
            _save(DATA_PATH, users)
            entry = inv[stt-1]
            d     = _find_def(TYPE_POOLS[itype], entry["id"])
            meta  = RARITY_META[d["rarity"]]
            power, *_ = _current_power(u)
            if itype == "hero":
                try:
                    _send_hero_sticker(self, d, threadId, type, TMP_DIR)
                except Exception as se:
                    logger.errorw(f"[TH] Lỗi sticker select: {se}")
            self.replyMessageStyle((
                f"✅ {_bold('Trang bị thành công!')}\n\n"
                f"{'⚔️ Tướng' if itype=='hero' else ('🐾 Linh Thú' if itype=='pet' else '🗡️ Thần Khí')}: {_bold(d['name'])}\n"
                f"🏅 {_bold('Phẩm cấp')}: {meta['emoji']} {_bold(meta['label'])} · {_bold(meta['grade'])} "
                f"{'⭐'*_stars_for(itype, d['id'], entry['copies'])}\n\n"
                f"🔥 {_bold('Tổng lực chiến hiện tại')}: {_bold(str(power))}\n\n"
                f"👤 Xem lại hồ sơ đầy đủ: {_cmd('profile')}"
            ), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if sub == "show" and sub_args and sub_args[0].lower() == "list" and len(sub_args) > 1:
            itype = sub_args[1].lower()
            if itype not in TYPE_POOLS:
                self.replyMessageStyle(f"👉 Cú pháp: {_cmd('show list <hero | pet | item>')}", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            lines = [f"📜 {_bold(f'Danh sách toàn bộ {TYPE_LABEL[itype]}:')}"]
            for d in TYPE_POOLS[itype]:
                lines.append("  " + _item_line(d))
            self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
            return
        if sub == "show" and sub_args:
            code, itype_hint = None, None
            if len(sub_args) >= 2 and sub_args[0].lower() in TYPE_POOLS:
                itype_hint = sub_args[0].lower()
                code = sub_args[1].upper()
            else:
                code = sub_args[0].upper()
            search_pools = [TYPE_POOLS[itype_hint]] if itype_hint else list(TYPE_POOLS.values())
            found = None
            for pool in search_pools:
                found = _find_def(pool, code)
                if found: break
            if not found:
                self.replyMessageStyle("❌ Không tìm thấy mã vật phẩm này.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            meta = RARITY_META[found["rarity"]]
            self.replyMessage(Message(text=(
                f"🔍 [{_bold(found['id'])}] {_bold(found['name'])}\n"
                f"🏅 {_bold('Phẩm cấp')}: {meta['emoji']} {_bold(meta['label'])} · {_bold(meta['grade'])}\n"
                f"⚔️ {_bold('ATK')}: {_bold(str(found['atk']))} | 🛡️ {_bold('DEF')}: {_bold(str(found['def']))}\n"
                f"❤️ {_bold('HP')}: {_bold(str(found['hp']))} | 💨 {_bold('Tốc độ')}: {_bold(str(found['spd']))} | 🍀 {_bold('May mắn')}: {_bold(str(found['luck']))}\n"
                f"📖 {_bold('Sự tích')}: {found['story']}\n"
                f"💰 {_bold('Giá bán tham khảo')}: {_bold(str(_shop_price(found)))} 💎"
            )), data, threadId, type)
            return
        if sub == "shop":
            kind = sub_args[0].lower() if sub_args else "hero"
            if kind == "vip":
                lines = [f"🏪 {_bold('Gian Hàng Tiên Thị — VIP:')}"]
                for tier, v in VIP_TIERS.items():
                    lines.append(f"  {_bold(str(tier))}. {_bold(v['name'])} — +{v['daily_bonus']} 💎/ngày, +{v['spin_bonus']} lượt quay")
                lines.append(f"\n👉 Kích hoạt: {_bold(getattr(self, 'prefix', '.') + 'donate')} <1..5 | tên hạng>")
                self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            if kind not in TYPE_POOLS:
                self.replyMessageStyle(f"👉 Cú pháp: {_cmd('shop <hero | pet | item | vip> [trang]')}", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            page       = int(sub_args[1]) if len(sub_args) > 1 and sub_args[1].isdigit() else 1
            per_page   = 6
            pool       = TYPE_POOLS[kind]
            start      = (page-1)*per_page
            page_items = pool[start:start+per_page]
            lines = [f"🏪 {_bold(f'Gian Hàng Tiên Thị — {TYPE_LABEL[kind]} (trang {page}):')}"]
            for d in page_items:
                lines.append(f"  {_item_line(d)}  —  💰 {_bold(str(_shop_price(d)))}")
            lines.append(f"\n👉 Mua: {_cmd('buy <#mã> [số lượng]')}")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if sub == "buy":
            if not sub_args:
                self.replyMessageStyle(f"👉 Cú pháp: {_cmd('buy <#mã> [số lượng]')}", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            code = sub_args[0].upper()
            qty  = int(sub_args[1]) if len(sub_args) > 1 and sub_args[1].isdigit() else 1
            d, itype = None, None
            for t, pool in TYPE_POOLS.items():
                d = _find_def(pool, code)
                if d: itype = t; break
            if not d:
                self.replyMessageStyle("❌ Không tìm thấy mã vật phẩm trong shop.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            cost = _shop_price(d)*qty
            if u["linh_thach"] < cost:
                self.replyMessageStyle(f"❌ Không đủ Linh Thạch (cần {_bold(str(cost))} 💎).", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            u["linh_thach"] -= cost
            for _ in range(qty): _add_to_inventory(u, itype, d["id"])
            _save(DATA_PATH, users)
            self.replyMessageStyle(f"✅ Đã mua {_bold(str(qty))}x {_bold(d['name'])} với giá {_bold(str(cost))} 💎.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if sub == "giveaway":
            mentions = []
            try: mentions = extractUids(data)
            except Exception: pass
            if not mentions or len(sub_args) < 2 or sub_args[0].lower() not in TYPE_POOLS or not sub_args[1].isdigit():
                self.replyMessageStyle(f"👉 Cú pháp: {_cmd('giveaway @tag <hero | pet | item> <#stt> [số lượng]')}", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            target = str(mentions[0])
            itype  = sub_args[0].lower()
            stt    = int(sub_args[1])
            qty    = int(sub_args[2]) if len(sub_args) > 2 and sub_args[2].isdigit() else 1
            inv    = u["inventory"][itype]
            if stt < 1 or stt > len(inv) or inv[stt-1]["copies"] < qty:
                self.replyMessageStyle("❌ Số lượng hoặc số thứ tự không hợp lệ.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            entry   = inv[stt-1]
            item_id = entry["id"]
            entry["copies"] -= qty
            if entry["copies"] <= 0:
                inv.pop(stt-1)
                if u["equipped"][itype] == stt-1:
                    u["equipped"][itype] = None
                elif u["equipped"][itype] is not None and u["equipped"][itype] > stt-1:
                    u["equipped"][itype] -= 1
            tu = _get_user(users, target)
            for _ in range(qty): _add_to_inventory(tu, itype, item_id)
            _save(DATA_PATH, users)
            target_name = _get_name(self, target)
            d = _find_def(TYPE_POOLS[itype], item_id)
            self.replyMessageStyle(f"🎁 {_bold(my_name)} đã tặng {_bold(str(qty))}x {_bold(d['name'])} cho {_bold(target_name)}!", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if sub == "pvp":
            pending = _load(PVP_PENDING_PATH, {})
            if sub_args and sub_args[0].lower() == "accept":
                req = pending.get(uid)
                if not req or req["expires_at"] < time.time():
                    pending.pop(uid, None)
                    _save(PVP_PENDING_PATH, pending)
                    self.replyMessageStyle("💤 Không có lời thách đấu nào đang chờ (hoặc đã hết hạn).", data, threadId, type, color="yl", title="WARNING", userId=userId)
                    return
                challenger_id = req["from"]
                cu            = _get_user(users, challenger_id)
                power_a, *_  = _current_power(cu)
                power_b, *_  = _current_power(u)
                pending.pop(uid, None)
                _save(PVP_PENDING_PATH, pending)
                a_roll = power_a * random.uniform(0.85, 1.15)
                b_roll = power_b * random.uniform(0.85, 1.15)
                challenger_name = req.get("from_name") or _get_name(self, challenger_id)
                if a_roll >= b_roll:
                    cu["wins"]  += 1; u["losses"] += 1
                    winner, loser = challenger_name, my_name
                else:
                    u["wins"]   += 1; cu["losses"] += 1
                    winner, loser = my_name, challenger_name
                _save(DATA_PATH, users)
                a_hp_max = _hp_max_for_power(power_a)
                b_hp_max = _hp_max_for_power(power_b)
                a_end    = random.uniform(0.75, 0.95) if winner == challenger_name else random.uniform(0.0, 0.25)
                b_end    = random.uniform(0.75, 0.95) if winner == my_name else random.uniform(0.0, 0.25)
                loser_hp_max = a_hp_max if a_end < b_end else b_hp_max
                dmg = int(loser_hp_max * (1-min(a_end,b_end)))
                a_hero_id, a_color, a_motif = _equipped_hero_visual(cu)
                b_hero_id, b_color, b_motif = _equipped_hero_visual(u)
                a_info = {"name":challenger_name,"power":int(power_a),"color":a_color,"motif":a_motif,
                          "hp_max":a_hp_max,"hp_end_ratio":a_end,"hero_id":a_hero_id}
                b_info = {"name":my_name,        "power":int(power_b),"color":b_color,"motif":b_motif,
                          "hp_max":b_hp_max,"hp_end_ratio":b_end,"hero_id":b_hero_id}
                out_path = os.path.join(TMP_DIR, f"pvp_{uid}_{int(time.time())}.gif")
                build_battle_gif(out_path, _bold("LUẬN VÕ PVP"), a_info, b_info, winner, dmg,
                                 f"🏆 {_bold(winner)} CHIẾN THẮNG!")
                _send_gif(self, data, threadId, type, out_path)
                self.replyMessage(Message(text=(
                    f"⚔️ {_bold('Luận Võ PvP')}\n{_bold(challenger_name)} ({_bold(str(int(power_a)))} lực chiến) 🆚 "
                    f"{_bold(my_name)} ({_bold(str(int(power_b)))} lực chiến)\n\n"
                    f"🏆 {_bold('Người thắng')}: {_bold(winner)}\n💔 Người thua: {loser}"
                )), data, threadId, type)
                return
            mentions = []
            try: mentions = extractUids(data)
            except Exception: pass
            if not mentions:
                self.replyMessageStyle(f"👉 Cú pháp: {_cmd('pvp @tag')}", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            target_id = str(mentions[0])
            if target_id == uid:
                self.replyMessageStyle("❌ Không thể thách đấu chính mình!", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            target_name = _get_name(self, target_id)
            pending[target_id] = {"from":uid,"from_name":my_name,"expires_at":time.time()+PVP_TTL}
            _save(PVP_PENDING_PATH, pending)
            self.replyMessageStyle((
                f"⚔️ {_bold(my_name)} thách đấu {_bold(target_name)}!\n"
                f"👉 {_bold(target_name)} gõ {_cmd('pvp accept')} trong {_bold(str(PVP_TTL))}s để nhận chiến."
            ), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if sub == "tower":
            action = sub_args[0].lower() if sub_args else "check"
            if action in ("climb","clim"):
                n    = int(sub_args[1]) if len(sub_args) > 1 and sub_args[1].isdigit() else 1
                n    = max(1, min(5, n))
                cost = n * TOWER_FLOOR_COST
                if u["linh_thach"] < cost:
                    self.replyMessageStyle(f"❌ Không đủ Linh Thạch (cần {_bold(str(cost))} 💎).", data, threadId, type, color="r", title="ERROR", userId=userId)
                    return
                power, *_ = _current_power(u)
                lines     = [f"🗼 {_bold('VẤN ĐẠO THÁP')}"]
                u["linh_thach"] -= cost
                cleared = total_reward = 0
                last_fight = None
                reward = 0
                for _ in range(n):
                    if u["tower_floor"] >= TOWER_MAX_FLOOR:
                        lines.append(f"🏁 Đã đạt tầng cao nhất ({TOWER_MAX_FLOOR}/{TOWER_MAX_FLOOR})!")
                        break
                    floor   = u["tower_floor"]+1
                    boss    = _boss_for_floor(floor)
                    boss_pw = 300+floor*45
                    roll    = power * random.uniform(0.8, 1.2)
                    success = roll >= boss_pw
                    last_fight = {"floor":floor,"boss":boss,"boss_power":boss_pw,"success":success}
                    if success:
                        u["tower_floor"] = floor
                        reward = 80+floor*20
                        u["linh_thach"] += reward
                        total_reward += reward
                        cleared += 1
                        lines.append(f"  Tầng {_bold(str(floor))}: ✅ {_bold('VƯỢT')}  (+{_bold(str(reward))} 💎)")
                    else:
                        lines.append(f"  Tầng {_bold(str(floor))}: ❌ {_bold('THẤT BẠI')} — dừng lại tại đây")
                        break
                _save(DATA_PATH, users)
                lines.append(f"\n🎁 Tổng thưởng: {_bold(f'+{total_reward}')} 💎  |  Phí đã trả: {_bold(str(cost))} 💎")
                lines.append(f"📍 Tầng cao nhất hiện tại: {_bold(str(u['tower_floor']))}/{TOWER_MAX_FLOOR}")
                if last_fight:
                    try:
                        boss          = last_fight["boss"]
                        boss_asset_key= boss.get("asset")
                        boss_asset_ref= ("heroes",boss_asset_key) if boss_asset_key else None
                        boss_sub_tag  = f"Tầng {last_fight['floor']}"
                        result_path   = os.path.join(TMP_DIR, f"result_{uid}_{int(time.time())}.png")
                        build_tower_result_card(
                            out_path=result_path, player_name=my_name, floor=last_fight["floor"],
                            total_floors=TOWER_MAX_FLOOR, attempt=1,
                            boss_name=boss["name"], boss_color=boss["color"], boss_motif=boss["motif"],
                            boss_sub=boss_sub_tag, success=last_fight["success"],
                            reward=reward if last_fight["success"] else 0, boss_id=boss_asset_ref,
                        )
                        _send_result_card(self, data, threadId, type, result_path)
                    except Exception:
                        pass
                self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
                return
            if action == "check":
                cur_floor = u["tower_floor"]
                lines = [f"🗼 {_bold(f'Tầng hiện tại: {cur_floor}/{TOWER_MAX_FLOOR}')}", "\nPreview tầng phía trên:"]
                for i in range(1, 6):
                    floor = u["tower_floor"]+i
                    if floor > TOWER_MAX_FLOOR: break
                    lines.append(f"  Tầng {_bold(str(floor))}: Boss lực chiến ~{_bold(str(300+floor*45))}")
                self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
                return
            if action == "rank":
                ranking = sorted(users.items(), key=lambda kv: kv[1].get("tower_floor",0), reverse=True)[:10]
                lines   = [f"🏆 {_bold('Bảng Xếp Hạng Leo Tháp:')}"]
                for i, (ouid, ou) in enumerate(ranking, start=1):
                    name = _get_name(self, ouid) if ouid != uid else my_name
                    lines.append(f"  {_bold(str(i))}. {name} — Tầng {_bold(str(ou.get('tower_floor',0)))}/{TOWER_MAX_FLOOR}")
                self.replyMessageStyle("\n".join(lines), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
                return
        if sub == "rank":
            kind = sub_args[0].lower() if sub_args else "global"
            if kind == "vip":
                ranking = sorted(users.items(), key=lambda kv: kv[1].get("vip_tier",0), reverse=True)[:10]
                lines   = [f"👑 {_bold('Bảng Vàng VIP:')}"]
                for i, (ouid, ou) in enumerate(ranking, start=1):
                    name = _get_name(self, ouid) if ouid != uid else my_name
                    vt   = VIP_TIERS.get(ou.get("vip_tier",0), {}).get("name","Chưa VIP")
                    lines.append(f"  {_bold(str(i))}. {name} — {_bold(vt)}")
                self.replyMessageStyle("\n".join(lines), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
                return
            if kind == "tower":
                return thCommand(self, Message(text=".thkd tower rank"), data, userId, threadId, type)
            ranking = sorted(users.items(), key=lambda kv: _current_power(kv[1])[0], reverse=True)[:10]
            lines   = [f"🏆 {_bold('Bảng Xếp Hạng Cường Giả:')}"]
            for i, (ouid, ou) in enumerate(ranking, start=1):
                name = _get_name(self, ouid) if ouid != uid else my_name
                lines.append(f"  {_bold(str(i))}. {name} — {_bold(str(_current_power(ou)[0]))} lực chiến")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if sub == "show":
            files = sorted(os.listdir(_DOWNLOADED_DIR)) if os.path.isdir(_DOWNLOADED_DIR) else []
            files = [f for f in files if not f.startswith("_tmp_")]
            if not files:
                self.replyMessageStyle("📁 Chưa có ảnh nhân vật nào được tải về.", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            lines = [f"🖼️ {_bold('Sticker nhân vật đã tải')} ({_bold(str(len(files)))} ảnh):"]
            for fn in files:
                key = os.path.splitext(fn)[0]
                name = _ASSET_KEY_TO_NAME.get(key, key)
                lines.append(f"  • {_bold(name)}  [{key}]")
            self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
            for fn in files[:20]:
                try:
                    self.sendLocalImage(imagePath=os.path.join(_DOWNLOADED_DIR, fn),
                                         message=Message(text=""), threadId=threadId, type=type)
                except Exception:
                    pass
            return
        if sub == "clean":
            target = sub_args[0] if sub_args else None
            removed = []
            if os.path.isdir(_DOWNLOADED_DIR):
                for fn in os.listdir(_DOWNLOADED_DIR):
                    key = os.path.splitext(fn)[0]
                    if key.startswith("_tmp_"):
                        continue
                    if target and _resolve_asset_key(target) != key:
                        continue
                    try:
                        os.remove(os.path.join(_DOWNLOADED_DIR, fn))
                        removed.append(fn)
                    except OSError:
                        pass
            _asset_frame_cache.clear()
            _auto_download_failed.clear()
            if removed:
                self.replyMessageStyle(f"🗑️ Đã xoá {_bold(str(len(removed)))} ảnh đã tải. Lần spin/tower tới sẽ tự tải lại.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            else:
                self.replyMessageStyle("📁 Không có ảnh nào để xoá.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if sub == "assets":
            action = sub_args[0].lower() if sub_args else "status"
            mgr    = asset_manager.get_manager()
            if action == "clear":
                cat = sub_args[1] if len(sub_args) > 1 else None
                mgr.clear_cache(cat)
                _asset_frame_cache.clear()
                self.replyMessageStyle(f"🗑️ Đã xoá cache asset{f' ({cat})' if cat else ' (toàn bộ)'}.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
                return
            if action in ("autodownload", "auto"):
                global _AUTO_DOWNLOAD_ENABLED
                choice = sub_args[1].lower() if len(sub_args) > 1 else ""
                if choice in ("on", "bat", "true", "1"):
                    _AUTO_DOWNLOAD_ENABLED = True
                elif choice in ("off", "tat", "false", "0"):
                    _AUTO_DOWNLOAD_ENABLED = False
                else:
                    state = "BẬT ✅" if _AUTO_DOWNLOAD_ENABLED else "TẮT ⛔"
                    self.replyMessageStyle((
                        f"🌐 Tự tải ảnh/gif qua mạng theo tên tướng hiện đang: {_bold(state)}\n"
                        f"⚠️ Tính năng này tìm ảnh trên mạng theo tên tướng (tên bịa trong game),"
                        f" nên dễ vơ nhầm ảnh không liên quan rồi gửi thẳng cho người dùng.\n"
                        f"👉 {_cmd('assets autodownload on')} / {_cmd('assets autodownload off')}"
                    ), data, threadId, type, color="yl", title="WARNING", userId=userId)
                    return
                state = "BẬT ✅ (tự chịu rủi ro ảnh vơ nhầm)" if _AUTO_DOWNLOAD_ENABLED else "TẮT ⛔ (chỉ dùng sticker vẽ tay an toàn)"
                self.replyMessageStyle(f"🌐 Đã chuyển tự tải ảnh/gif qua mạng sang: {_bold(state)}", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
                return
            if action in ("manual", "thumu", "hero"):
                mapping = _scan_manual_hero_dir()
                lines = [f"🖼️ {_bold('Ảnh tướng thủ công')}",
                         f"📂 Thư mục: {_bold(_MANUAL_HERO_DIR)}",
                         f"👉 Bỏ ảnh (tĩnh) hoặc GIF/WEBP (động) vào đây, đặt tên theo",
                         f"   ID hoặc tên tướng. Bot tự nhận,",
                         f"   tự xoá nền, tự convert thành sticker — không cần tải mạng."]
                if mapping:
                    lines.append(f"\n✅ Đã nhận diện {_bold(str(len(mapping)))} ảnh:")
                    for key, p in sorted(mapping.items()):
                        name = _ASSET_KEY_TO_NAME.get(key, key)
                        lines.append(f"  • {_bold(name)}  [{key}] — {os.path.basename(p)}")
                else:
                    lines.append("\n📭 Chưa có ảnh nào trong thư mục.")
                self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            status = mgr.list_status()
            lines  = [f"📁 {_bold('Asset cục bộ — Tiên Hiệp Kỳ Duyên')}"]
            total  = 0
            for cat, files in status.items():
                total += len(files)
                lines.append(f"  {cat}: {len(files)} file")
            lines.append(f"\nTổng: {_bold(str(total))} file.")
            lines.append(f"🌐 Tự tải qua mạng: {_bold('BẬT' if _AUTO_DOWNLOAD_ENABLED else 'TẮT')} "
                          f"(đổi bằng {_cmd('assets autodownload on|off')})")
            n_manual = len(_scan_manual_hero_dir())
            lines.append(f"🖼️ Ảnh tướng thủ công: {_bold(str(n_manual))} ảnh trong {_MANUAL_HERO_DIR}"
                          f" (xem {_cmd('assets manual')})")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        self.replyMessageStyle(_build_menu_text(), data, threadId, type, color="yl", title="WARNING", userId=userId)
    except Exception as e:
        import traceback
        traceback.print_exc()
        self.replyMessageStyle(f"❌ Lỗi lệnh th: {e}", data, threadId, type, color="r", title="ERROR", userId=userId)
dependencies = {
    "name": "th",
    "permission": 0,
    "cooldown": 2,
    "description": "Tiên Hiệp Kỳ Duyên — game gacha tu tiên: quay tướng/linh thú/thần khí, sticker động riêng từng tướng, hồ sơ GIF chiều sâu glow, PvP, Vấn Đạo Tháp, bảng xếp hạng, VIP.",
    "alias": ["th", "thkd", "donate"],
    "main": thCommand,
}