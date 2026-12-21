from app.core.index import *
import os
import re
import math
import time
import random
import requests
from io import BytesIO
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageFilter
des = {
    'version': "4.0.0",
    'credits': "Taii Pham",
    'description': "Tài Xỉu - đặt cửa Tài/Xỉu/Chẵn/Lẻ, ảnh kết quả + thống kê cá nhân vẽ bằng Pillow",
}
MONEY_FILE = "data/money/money.json"
ADV_FILE   = "data/taixiu/tx_advanced.json"
TMP_DIR    = "data/taixiu/tmp"
JACKPOT_START     = 100_000_000
JACKPOT_RAKE_PCT  = 0.005
DEFAULT_ADV = {
    "enabled": True,
    "players": {},
    "jackpot": JACKPOT_START,
}
DEFAULT_PLAYER = {
    "wins": 0,
    "losses": 0,
    "totalWin": 0,
    "totalLose": 0,
    "history": [],
    "doorHistory": [],
    "joinDate": None,
    "lastPlay": None,
    "lastDaily": None,
}
DAILY_COOLDOWN_SEC = 24 * 3600
DAILY_REWARD_MIN   = 1_000_000
DAILY_REWARD_MAX   = 10_000_000
MIN_BET            = 1000
PAYOUT_MULTIPLIER  = 2
HISTORY_KEEP        = 10
DOOR_ALIASES = {
    "tài": "tai", "tai": "tai", "t": "tai",
    "xỉu": "xiu", "xiu": "xiu", "x": "xiu",
    "chẵn": "chan", "chan": "chan", "c": "chan",
    "lẻ": "le", "le": "le", "l": "le",
}
DOOR_LABEL = {"tai": "TÀI", "xiu": "XỈU", "chan": "CHẴN", "le": "LẺ"}
DOOR_COLOR = {
    "tai":  (255, 75, 75),
    "xiu":  (75, 155, 255),
    "chan": (95, 220, 125),
    "le":   (215, 100, 225),
}
MONEY_SUFFIX = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000, "t": 1_000_000_000_000}
BADGE_NEW_PLAYER_MAX_GAMES      = 10
BADGE_GRINDER_MIN_GAMES         = 30
BADGE_ADDICT_MIN_GAMES          = 100
BADGE_PRO_MIN_GAMES             = 20
BADGE_PRO_MIN_WINRATE           = 55
BADGE_MASTER_MIN_GAMES          = 50
BADGE_MASTER_MIN_WINRATE        = 65
BADGE_LOSE_STREAK_LEN           = 5
BADGE_DEEP_LOSS_PROFIT          = -5_000_000
def format_money(amount) -> str:
    try:
        n = int(amount)
    except Exception:
        return f"{amount} VNĐ"
    sign = "-" if n < 0 else ""
    n = abs(n)
    for div, suf in ((1_000_000_000_000, "t"), (1_000_000_000, "b"), (1_000_000, "m"), (1_000, "k")):
        if n >= div:
            v = n / div
            s = f"{v:.2f}".rstrip("0").rstrip(".")
            return f"{sign}{s}{suf} VNĐ"
    return f"{sign}{n} VNĐ"
def format_num(amount) -> str:
    try:
        n = int(amount)
    except Exception:
        return str(amount)
    return f"{n:,}".replace(",", ".")
def _vn_unit_name(groups: int) -> str:
    if groups <= 0:
        return ""
    cycle = (groups - 1) // 3
    rem = (groups - 1) % 3
    base = ["nghìn", "triệu", "tỷ"][rem]
    return base + (" tỷ" * cycle if cycle else "")
def format_money_vn(amount) -> str:
    try:
        n = int(amount)
    except Exception:
        return f"{amount} VNĐ"
    sign = "-" if n < 0 else ""
    n = abs(n)
    if n < 1000:
        return f"{sign}{n} VNĐ"
    groups = 0
    tmp = n
    while tmp >= 1000:
        tmp //= 1000
        groups += 1
    div = 1000 ** groups
    v = n / div
    if round(v, 2) >= 1000:
        groups += 1
        div = 1000 ** groups
        v = n / div
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    unit = _vn_unit_name(groups)
    return f"{sign}{s} {unit} VNĐ"
def parse_bet_amount(text):
    if not text:
        return None
    t = text.strip().lower().replace(" ", "")
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)([kmbt])?", t)
    if not m:
        return None
    try:
        value = float(m.group(1).replace(",", "."))
    except ValueError:
        return None
    suf = m.group(2)
    if suf:
        value *= MONEY_SUFFIX[suf]
    return int(value)
_FONT_NAMED_CANDIDATES_BOLD = [
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf",
    "fonts/Montserrat-Bold.ttf",
    "fonts/Roboto-Bold.ttf",
    "fonts/arial.ttf",
    "assets/fonts/BeVietnamPro-Bold.ttf",
]
_FONT_NAMED_CANDIDATES_REGULAR = [
    "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "modules/cache/font/BeVietnamPro-Regular.ttf",
    "fonts/BeVietnamPro-Regular.ttf",
    "fonts/Montserrat-Regular.ttf",
    "fonts/Roboto-Regular.ttf",
    "fonts/arial.ttf",
    "assets/fonts/BeVietnamPro-Regular.ttf",
]
_FONT_SCAN_DIRS = [
    "/system/fonts/",
    "/usr/share/fonts/",
    "/data/data/com.termux/files/usr/share/fonts/",
]
def _scan_system_font(bold=True):
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        found_any = None
        try:
            for root, _dirs, files in os.walk(base):
                for fn in files:
                    if not fn.lower().endswith((".ttf", ".otf")):
                        continue
                    full = os.path.join(root, fn)
                    if bold and "bold" in fn.lower():
                        return full
                    if found_any is None:
                        found_any = full
        except Exception:
            continue
        if found_any:
            return found_any
    return None
_font_cache = {}
def get_font(size, bold=True):
    key = (int(size), bool(bold))
    if key in _font_cache:
        return _font_cache[key]
    named = _FONT_NAMED_CANDIDATES_BOLD if bold else _FONT_NAMED_CANDIDATES_REGULAR
    other = _FONT_NAMED_CANDIDATES_REGULAR if bold else _FONT_NAMED_CANDIDATES_BOLD
    font = None
    for p in named + other:
        try:
            if os.path.exists(p):
                font = ImageFont.truetype(p, size)
                break
        except Exception:
            continue
    if font is None:
        sys_path = _scan_system_font(bold=bold)
        if sys_path:
            try:
                font = ImageFont.truetype(sys_path, size)
            except Exception:
                font = None
    if font is None:
        font = ImageFont.load_default()
    _font_cache[key] = font
    return font
def load_font(size, bold=True):
    return get_font(size, bold=bold)
def _fit_font(draw, text, max_width, start_size, min_size=16, bold=True):
    size = start_size
    font = get_font(size, bold)
    while size > min_size and draw.textlength(text, font=font) > max_width:
        size -= 2
        font = get_font(size, bold)
    return font
def _text_center(draw, cx, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)
    return w
def load_adv():
    data = load_json(ADV_FILE, dict(DEFAULT_ADV))
    data.setdefault("enabled", True)
    data.setdefault("players", {})
    data.setdefault("jackpot", JACKPOT_START)
    return data
def get_player(adv, uid):
    p = adv["players"].get(uid)
    if p is None:
        p = dict(DEFAULT_PLAYER)
        p["history"] = []
        adv["players"][uid] = p
    for k, v in DEFAULT_PLAYER.items():
        p.setdefault(k, v)
    return p
def calc_badges(p):
    games = p["wins"] + p["losses"]
    winrate = (p["wins"] / games * 100) if games else 0
    profit = p["totalWin"] - p["totalLose"]
    badges = []
    if games < BADGE_NEW_PLAYER_MAX_GAMES:
        badges.append("🌱 Tay Chơi Mới Nổi")
    if games >= BADGE_GRINDER_MIN_GAMES:
        badges.append("💪 Người Chơi Chăm Chỉ")
    if games >= BADGE_ADDICT_MIN_GAMES:
        badges.append("🎰 Mê Lắc Không Lối Thoát")
    if games >= BADGE_PRO_MIN_GAMES and winrate >= BADGE_PRO_MIN_WINRATE:
        badges.append("🎯 Cao Thủ Tài Xỉu")
    if games >= BADGE_MASTER_MIN_GAMES and winrate >= BADGE_MASTER_MIN_WINRATE:
        badges.append("👑 Bậc Thầy Chẵn Lẻ")
    last_streak = p["history"][-BADGE_LOSE_STREAK_LEN:]
    if len(last_streak) == BADGE_LOSE_STREAK_LEN and all(x == "L" for x in last_streak):
        badges.append("😵 Lắc Hoài Không Trúng")
    if profit <= BADGE_DEEP_LOSS_PROFIT:
        badges.append("🃏 Độc Vị Nhà Cái")
    if not badges:
        badges.append("🎲 Người Chơi Tài Xỉu")
    return badges
BADGE_RICH_MIN_BALANCE   = 1_000_000_000
BADGE_STREAK_LUCKY_LEN   = 3
_GOLD   = (255, 196, 64)
_GREEN  = (110, 235, 150)
_RED    = (255, 95, 95)
_ORANGE = (255, 165, 60)
_BLUE   = (120, 170, 255)
_GREY   = (190, 195, 220)
def _title_conditions(p, balance):
    games = p["wins"] + p["losses"]
    winrate = (p["wins"] / games * 100) if games else 0.0
    profit = p["totalWin"] - p["totalLose"]
    history = p.get("history", [])
    last_lose_streak = history[-BADGE_LOSE_STREAK_LEN:]
    is_lose_streak = (len(last_lose_streak) == BADGE_LOSE_STREAK_LEN
                       and all(x == "L" for x in last_lose_streak))
    last_win_streak = history[-BADGE_STREAK_LUCKY_LEN:]
    is_win_streak = (len(last_win_streak) == BADGE_STREAK_LUCKY_LEN
                      and all(x == "W" for x in last_win_streak))
    return {
        "rich":     balance >= BADGE_RICH_MIN_BALANCE,
        "new":      games < BADGE_NEW_PLAYER_MAX_GAMES,
        "grinder":  games >= BADGE_GRINDER_MIN_GAMES,
        "addict":   games >= BADGE_ADDICT_MIN_GAMES,
        "pro":      games >= BADGE_PRO_MIN_GAMES and winrate >= BADGE_PRO_MIN_WINRATE,
        "master":   games >= BADGE_MASTER_MIN_GAMES and winrate >= BADGE_MASTER_MIN_WINRATE,
        "losestk":  is_lose_streak,
        "luckystk": is_win_streak,
        "deeploss": profit <= BADGE_DEEP_LOSS_PROFIT,
        "comeback": profit > 0 and p["losses"] > p["wins"],
    }
TITLE_CATALOG = [
    {"id": "rich",     "name": "Đại Gia Bạc Tỷ",         "color": _GOLD,
     "desc": f"Số dư từ {format_money(BADGE_RICH_MIN_BALANCE)} trở lên"},
    {"id": "new",      "name": "Tay Chơi Mới Nổi",       "color": _BLUE,
     "desc": f"Chơi dưới {BADGE_NEW_PLAYER_MAX_GAMES} ván"},
    {"id": "grinder",  "name": "Người Chơi Chăm Chỉ",    "color": _GREEN,
     "desc": f"Chơi từ {BADGE_GRINDER_MIN_GAMES} ván trở lên"},
    {"id": "addict",   "name": "Mê Lắc Không Lối Thoát", "color": _ORANGE,
     "desc": f"Chơi từ {BADGE_ADDICT_MIN_GAMES} ván trở lên"},
    {"id": "pro",      "name": "Cao Thủ Tài Xỉu",        "color": _GREEN,
     "desc": f"≥{BADGE_PRO_MIN_GAMES} ván, tỉ lệ thắng ≥{BADGE_PRO_MIN_WINRATE}%"},
    {"id": "master",   "name": "Bậc Thầy Chẵn Lẻ",       "color": _GOLD,
     "desc": f"≥{BADGE_MASTER_MIN_GAMES} ván, tỉ lệ thắng ≥{BADGE_MASTER_MIN_WINRATE}%"},
    {"id": "losestk",  "name": "Lắc Hoài Không Trúng",   "color": _RED,
     "desc": f"Thua {BADGE_LOSE_STREAK_LEN} ván liên tiếp gần nhất"},
    {"id": "luckystk", "name": "May Mắn Đang Tới",       "color": _GREEN,
     "desc": f"Thắng {BADGE_STREAK_LUCKY_LEN} ván liên tiếp gần nhất"},
    {"id": "deeploss", "name": "Độc Vị Nhà Cái",         "color": _RED,
     "desc": f"Lỗ ròng từ {format_money(abs(BADGE_DEEP_LOSS_PROFIT))} trở lên"},
    {"id": "comeback", "name": "Thánh Gỡ",               "color": _GOLD,
     "desc": "Đang lời dù số ván thua nhiều hơn thắng"},
]
def _owned_title_ids(p, balance):
    conds = _title_conditions(p, balance)
    return {tid for tid, ok in conds.items() if ok}
def calc_badge_entries(p, balance):
    owned = _owned_title_ids(p, balance)
    entries = [(t["name"], t["color"]) for t in TITLE_CATALOG if t["id"] in owned]
    if not entries:
        entries.append(("Người Chơi Tài Xỉu", _GREY))
    return entries
_MAIN_BADGE_PRIORITY = [
    "Lắc Hoài Không Trúng",
    "May Mắn Đang Tới",
    "Đại Gia Bạc Tỷ",
    "Bậc Thầy Chẵn Lẻ",
    "Thánh Gỡ",
    "Cao Thủ Tài Xỉu",
    "Mê Lắc Không Lối Thoát",
    "Người Chơi Chăm Chỉ",
    "Độc Vị Nhà Cái",
    "Tay Chơi Mới Nổi",
]
def pick_main_badge(entries):
    by_name = {name: (name, color) for name, color in entries}
    for name in _MAIN_BADGE_PRIORITY:
        if name in by_name:
            return by_name[name]
    return entries[0]
FOOTER_QUOTES = [
    "Chúc Bạn 8386 | Mãi Đỉnh Mãi Đỉnh",
    "Chúc Bạn May Mắn",
    "Nhà Cái Đang Theo Dõi Bạn",
    "Lắc Nhẹ Thôi, Đời Còn Dài",
    "Hôm Nay Của Bạn, Ngày Mai Của Nhà Cái",
]
def _bg_gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return img.convert("RGBA")
def _add_glow(img, center, radius, color, alpha=130):
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(
        [center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius],
        fill=color + (alpha,),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius / 2.2))
    img.alpha_composite(glow)
def _shadow_card(img, box, radius, blur=18, alpha=110, offset=(0, 10)):
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    x0, y0, x1, y1 = box
    sd.rounded_rectangle(
        [x0 + offset[0], y0 + offset[1], x1 + offset[0], y1 + offset[1]],
        radius=radius, fill=(0, 0, 0, alpha),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(shadow)
def _panel(img, draw, box, radius=24, fill=(20, 24, 48, 235),
           border_color=None, border_width=0, glow=True,
           glow_color=None, glow_alpha=60):
    x0, y0, x1, y1 = box
    if glow:
        gc = glow_color or (fill[0], fill[1], fill[2])
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle([x0, y0 + 8, x1, y1 + 8], radius=radius,
                              fill=(gc[0], gc[1], gc[2], glow_alpha))
        shadow = shadow.filter(ImageFilter.GaussianBlur(18))
        img.alpha_composite(shadow)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle(
        [x0, y0, x1, y1], radius=radius, fill=fill,
        outline=border_color, width=border_width if border_color else 0,
    )
    img.alpha_composite(overlay)
_PIP_POS = {
    "tl": (0.26, 0.26), "tr": (0.74, 0.26),
    "ml": (0.26, 0.5),  "mr": (0.74, 0.5),
    "bl": (0.26, 0.74), "br": (0.74, 0.74),
    "c":  (0.5, 0.5),
}
_PIP_LAYOUT = {
    1: ["c"],
    2: ["tl", "br"],
    3: ["tl", "c", "br"],
    4: ["tl", "tr", "bl", "br"],
    5: ["tl", "tr", "c", "bl", "br"],
    6: ["tl", "tr", "ml", "mr", "bl", "br"],
}
def _draw_die(draw, x, y, size, value, face=(250, 250, 252), pip=(30, 30, 45)):
    draw.rounded_rectangle([x, y, x + size, y + size], radius=size * 0.2, fill=face)
    r = size * 0.075
    for key in _PIP_LAYOUT[value]:
        fx, fy = _PIP_POS[key]
        cx, cy = x + size * fx, y + size * fy
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pip)
def _die_tile(size, value, angle, face=(250, 250, 252), pip=(30, 30, 45)):
    pad = int(size * 0.5)
    tile = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    _draw_die(td, pad, pad, size, value, face=face, pip=pip)
    return tile.rotate(angle, resample=Image.BICUBIC, expand=True)
def _paste_with_shadow(img, tile, cx, cy, shadow_alpha=110, blur=10, offset=(6, 10)):
    tw, th = tile.size
    x0, y0 = int(cx - tw / 2), int(cy - th / 2)
    alpha = tile.split()[-1]
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, shadow_alpha), (x0 + offset[0], y0 + offset[1]), alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(shadow)
    img.alpha_composite(tile, (x0, y0))
def _draw_progress_ring(draw, center, radius, thickness, pct, color,
                         track=(255, 255, 255, 40)):
    x0, y0 = center[0] - radius, center[1] - radius
    x1, y1 = center[0] + radius, center[1] + radius
    draw.arc([x0, y0, x1, y1], 0, 360, fill=track, width=thickness)
    sweep = max(0, min(100, pct)) / 100 * 360
    if sweep > 0:
        draw.arc([x0, y0, x1, y1], -90, -90 + sweep, fill=color, width=thickness)
def _extract_avatar_url(info, uid):
    if info is None:
        return None
    def _get(obj, key):
        if isinstance(obj, dict):
            return obj.get(key)
        return getattr(obj, key, None)
    profiles = _get(info, "changed_profiles") or _get(info, "changedProfiles")
    prof = None
    if profiles:
        prof = _get(profiles, str(uid)) or _get(profiles, uid)
        if prof is None and isinstance(profiles, dict) and len(profiles) == 1:
            prof = next(iter(profiles.values()))
    if prof is None:
        prof = info
    for key in ("avatar", "avatarUrl", "avatar_url", "avt", "avatarThumb", "avatar_thumb"):
        val = _get(prof, key)
        if val:
            return val
    return None
def _fetch_avatar_image(url):
    if not url:
        return None
    if url.startswith("//"):
        url = "https:" + url
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    resp = requests.get(url, headers=headers, stream=True, timeout=10)
    resp.raise_for_status()
    return Image.open(BytesIO(resp.content)).convert("RGB")
def _download_avatar(self, uid, size):
    img = None
    try:
        info = self.fetchUserInfo(uid)
        url = _extract_avatar_url(info, uid)
        if url:
            img = _fetch_avatar_image(url).resize((size, size), Image.LANCZOS)
    except Exception:
        img = None
    if img is None:
        img = Image.new("RGB", (size, size), (56, 52, 92))
        d = ImageDraw.Draw(img)
        initial = "?"
        try:
            name = self.userName(uid)
            if name:
                initial = name.strip()[0].upper()
        except Exception:
            pass
        f = get_font(int(size * 0.42), bold=True)
        w = d.textlength(initial, font=f)
        d.text(((size - w) / 2, size * 0.24), initial, font=f, fill=(230, 230, 240))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out
def _add_stars(img, count, seed=None):
    rnd = random.Random(seed)
    w, h = img.size
    star_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(star_layer)
    for _ in range(count):
        x = rnd.randint(0, w - 1)
        y = rnd.randint(0, h - 1)
        r = rnd.choice([1, 1, 1, 2])
        alpha = rnd.randint(40, 150)
        sd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, alpha))
    img.alpha_composite(star_layer)
def _add_vignette(img, strength=140):
    w, h = img.size
    vign = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vign)
    vd.ellipse([-w * 0.25, -h * 0.35, w * 1.25, h * 1.35], fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGBA", (w, h), (0, 0, 0, strength))
    inv = Image.eval(vign, lambda p: 255 - p)
    dark.putalpha(inv)
    img.alpha_composite(dark)
def render_result_image(door_key, dice, total, win, profit_amount, out_path, door_history=None):
    W, H = 1600, 600
    DOOR_COLOR = {
        "tai": (255, 55, 70),
        "xiu": (55, 175, 255),
        "chan": (30, 230, 30),
        "le": (235, 80, 250),
    }
    DOOR_LABEL = {"tai": "TÀI", "xiu": "XỈU", "chan": "CHẴN", "le": "LẺ"}
    WIN_COLOR = (60, 255, 135)
    LOSE_COLOR = (255, 70, 80)
    GOLD = (255, 205, 40)
    accent = WIN_COLOR if win else LOSE_COLOR
    door_accent = DOOR_COLOR.get(door_key, accent)
    def _bg_base(w, h):
        img = Image.new("RGB", (w, h))
        px = img.load()
        cx, cy = w * 0.62, h * 0.46
        max_dist = math.hypot(max(cx, w - cx), max(cy, h - cy))
        top = (6, 7, 26)
        mid = (22, 22, 58)
        for y in range(h):
            for_row = []
        draw_img = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(draw_img)
        step = 4
        for y in range(0, h, step):
            for x in range(0, w, step):
                dist = math.hypot(x - cx, y - cy) / max_dist
                t = min(1.0, dist)
                r = int(mid[0] + (top[0] - mid[0]) * t)
                g = int(mid[1] + (top[1] - mid[1]) * t)
                b = int(mid[2] + (top[2] - mid[2]) * t)
                d.rectangle([x, y, x + step, y + step], fill=(r, g, b))
        return draw_img.convert("RGBA")
    def _add_glow(img, center, radius, color, alpha=100, blur_div=2.2):
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse(
            [center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius],
            fill=color + (alpha,),
        )
        glow = glow.filter(ImageFilter.GaussianBlur(radius / blur_div))
        img.alpha_composite(glow)
    def _add_texture(img, strength=10):
        w, h = img.size
        rnd = random.Random(7)
        noise = Image.new("L", (w // 2, h // 2), 0)
        npx = noise.load()
        for y in range(h // 2):
            for x in range(w // 2):
                npx[x, y] = rnd.randint(0, strength)
        noise = noise.resize((w, h))
        noise_rgba = Image.merge("RGBA", (noise, noise, noise, noise.point(lambda v: int(v * 0.5))))
        img.alpha_composite(noise_rgba)
    def _add_stars(img, count):
        rnd = random.Random(42)
        w, h = img.size
        star_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(star_layer)
        for _ in range(count):
            x = rnd.randint(0, w - 1)
            y = rnd.randint(0, h - 1)
            r = rnd.choice([1, 1, 1, 2])
            sd.ellipse([x - r, y - r, x + r, y + r], fill=(230, 235, 245, rnd.randint(45, 75)))
        img.alpha_composite(star_layer)
    def _add_vignette(img, strength=150):
        vign = Image.new("RGBA", img.size, (0, 0, 0, 0))
        vd = ImageDraw.Draw(vign)
        w, h = img.size
        cx, cy = w / 2, h / 2
        max_d = math.hypot(cx, cy)
        step = 6
        for y in range(0, h, step):
            for x in range(0, w, step):
                d = math.hypot(x - cx, y - cy) / max_d
                a = int(max(0, (d - 0.45)) * strength)
                if a > 0:
                    vd.rectangle([x, y, x + step, y + step], fill=(0, 0, 0, min(255, a)))
        img.alpha_composite(vign)
    img = _bg_base(W, H)
    _add_stars(img, 98)
    _add_glow(img, (int(W * 0.55), int(H * 0.48)), 360, (55, 58, 120), alpha=40, blur_div=1.3)
    _add_texture(img, strength=8)
    _add_vignette(img, strength=110)
    draw = ImageDraw.Draw(img)
    PAD = 55
    left_w = int(W * 0.32)
    lcx, lcy = left_w // 2, H // 2
    square_side = int(min(left_w, H) * 0.78)
    square_side = min(square_side, left_w - 2 * PAD, H - 2 * PAD)
    sq_x0, sq_y0 = lcx - square_side // 2, lcy - square_side // 2
    sq_x1, sq_y1 = sq_x0 + square_side, sq_y0 + square_side
    draw.rectangle([sq_x0, sq_y0, sq_x1, sq_y1], outline=(120, 128, 168), width=3)
    circle_r = int(square_side * 0.46)
    ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([lcx - circle_r, lcy - circle_r, lcx + circle_r, lcy + circle_r],
               fill=(70, 75, 130, 90), outline=(150, 160, 210, 170), width=3)
    img.alpha_composite(ring)
    draw = ImageDraw.Draw(img)
    die_size = int(circle_r * 0.56)
    def _draw_die(draw_, x, y, size, value, face=(250, 250, 252), pip=(30, 30, 45)):
        draw_.rounded_rectangle([x, y, x + size, y + size], radius=int(size * 0.2), fill=face)
        r = size * 0.075
        pip_pos = {
            "tl": (0.26, 0.26), "tr": (0.74, 0.26),
            "ml": (0.26, 0.5), "mr": (0.74, 0.5),
            "bl": (0.26, 0.74), "br": (0.74, 0.74),
            "c": (0.5, 0.5),
        }
        pip_layout = {
            1: ["c"], 2: ["tl", "br"], 3: ["tl", "c", "br"],
            4: ["tl", "tr", "bl", "br"], 5: ["tl", "tr", "c", "bl", "br"],
            6: ["tl", "tr", "ml", "mr", "bl", "br"],
        }
        for key in pip_layout.get(value, []):
            fx, fy = pip_pos[key]
            cx_, cy_ = x + size * fx, y + size * fy
            draw_.ellipse([cx_ - r, cy_ - r, cx_ + r, cy_ + r], fill=pip)
    def _die_tile(size, value, angle):
        pad = int(size * 0.5)
        tile = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        _draw_die(td, pad, pad, size, value)
        hi = Image.new("RGBA", tile.size, (0, 0, 0, 0))
        hd = ImageDraw.Draw(hi)
        hd.ellipse(
            [pad + size * 0.05, pad + size * 0.05, pad + size * 0.55, pad + size * 0.45],
            fill=(255, 255, 255, 90),
        )
        hi = hi.filter(ImageFilter.GaussianBlur(size * 0.08))
        mask = tile.split()[-1]
        hi.putalpha(Image.composite(hi.split()[-1], Image.new("L", hi.size, 0), mask))
        tile.alpha_composite(hi)
        return tile.rotate(angle, resample=Image.BICUBIC, expand=True)
    def _paste_with_shadow(img_, tile, cx_, cy_, shadow_alpha=120, blur=9):
        tw, th = tile.size
        x0, y0 = int(cx_ - tw / 2), int(cy_ - th / 2)
        alpha = tile.split()[-1] if tile.mode == "RGBA" else None
        if alpha:
            shadow = Image.new("RGBA", img_.size, (0, 0, 0, 0))
            shadow.paste((0, 0, 0, shadow_alpha), (x0 + 6, y0 + 10), alpha)
            shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
            img_.alpha_composite(shadow)
        img_.alpha_composite(tile, (x0, y0))
    rnd = random.Random(42 + hash(tuple(dice)))
    safe_r = circle_r - die_size * 0.72 - 14
    base_positions = []
    for i in range(3):
        base_ang = 90 + i * 120
        jitter_ang = rnd.uniform(-12, 12)
        jitter_dist = rnd.uniform(0.78, 1.0)
        ang = math.radians(base_ang + jitter_ang)
        dist = safe_r * jitter_dist
        px = lcx + math.cos(ang) * dist
        py = lcy - math.sin(ang) * dist
        base_positions.append((px, py))
    for i, v in enumerate(dice):
        px, py = base_positions[i % len(base_positions)]
        rot = rnd.uniform(-18, 18)
        tile = _die_tile(die_size, v, rot)
        _paste_with_shadow(img, tile, px, py)
    draw = ImageDraw.Draw(img)
    right_x0 = left_w
    right_w = W - left_w
    text_max_w = right_w - 2 * PAD
    rcx = right_x0 + right_w // 2
    door_size = 100
    total_size = 58
    amount_size = 56
    label_size = 34
    gap_1 = 18
    gap_2 = 16
    gap_3 = 18
    door_text = DOOR_LABEL[door_key]
    total_text = f"Tổng: {total}"
    if win:
        amount_text = f"Thắng: +{format_num(abs(profit_amount))} VNĐ"
    else:
        amount_text = f"Thua: -{format_num(abs(profit_amount))} VNĐ"
    door_font = _fit_font(draw, door_text, text_max_w, door_size, min_size=56, bold=True)
    total_font = _fit_font(draw, total_text, text_max_w, total_size, min_size=36, bold=True)
    amount_font = _fit_font(draw, amount_text, text_max_w, amount_size, min_size=34, bold=True)
    label_font = get_font(label_size, bold=True)
    def get_text_height(font, text):
        bbox = draw.textbbox((0, 0), text, font=font)
        return bbox[3] - bbox[1]
    door_h = get_text_height(door_font, door_text)
    total_h = get_text_height(total_font, total_text)
    amount_h = get_text_height(amount_font, amount_text)
    hist_dot_r = 12
    capsule_h = 66
    capsule_pad_x = 30
    content_h = door_h + gap_1 + total_h + gap_2 + amount_h + gap_3 + capsule_h
    y = H // 2 - content_h // 2
    def _draw_premium_text(text, cx_, top_y, font, fill, stroke_w=5, glow_r=None, glow_alpha=120):
        h_ = get_text_height(font, text)
        center_y = top_y + h_ / 2
        if glow_r is None:
            glow_r = int(h_ * 0.75)
        _add_glow(img, (cx_, int(center_y)), glow_r, fill, alpha=int(glow_alpha * 0.4), blur_div=3.6)
        d_ = ImageDraw.Draw(img)
        shadow_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd_ = ImageDraw.Draw(shadow_layer)
        sd_.text((cx_ + 4, top_y + 6), text, font=font, fill=(0, 0, 0, 170), anchor="ma")
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(4))
        img.alpha_composite(shadow_layer)
        d_ = ImageDraw.Draw(img)
        d_.text((cx_, top_y), text, font=font, fill=fill, anchor="ma",
                 stroke_width=stroke_w, stroke_fill=(6, 4, 14))
        return h_
    _draw_premium_text(door_text, rcx, y, door_font, door_accent, stroke_w=7, glow_alpha=0)
    y += door_h + gap_1
    _draw_premium_text(total_text, rcx, y, total_font, (255, 255, 255), stroke_w=5, glow_alpha=35)
    y += total_h + gap_2
    _draw_premium_text(amount_text, rcx, y, amount_font, GOLD, stroke_w=5, glow_alpha=70)
    y += amount_h + gap_3
    draw = ImageDraw.Draw(img)
    history = list(door_history or [])[-10:]
    label_text = "Lịch sử:"
    dot_gap = 26
    slots = 10
    label_w = draw.textlength(label_text, font=label_font)
    max_cap_w = text_max_w
    row_content_w = label_w + 18 + (slots - 1) * dot_gap + hist_dot_r * 2
    cap_w = row_content_w + capsule_pad_x * 2
    if cap_w > max_cap_w:
        overflow = cap_w - max_cap_w
        dot_gap = max(16, dot_gap - overflow / max(1, slots - 1))
        row_content_w = label_w + 18 + (slots - 1) * dot_gap + hist_dot_r * 2
        cap_w = row_content_w + capsule_pad_x * 2
    cap_x0 = rcx - cap_w / 2
    cap_x1 = rcx + cap_w / 2
    cap_y0 = y
    cap_y1 = y + capsule_h
    cap_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(cap_layer)
    cd.rounded_rectangle([cap_x0, cap_y0, cap_x1, cap_y1], radius=capsule_h // 2,
                          outline=(160, 168, 210, 220), width=2, fill=(22, 22, 46, 160))
    img.alpha_composite(cap_layer)
    draw = ImageDraw.Draw(img)
    row_y = (cap_y0 + cap_y1) / 2
    lx = cap_x0 + capsule_pad_x
    draw.text((lx, row_y), label_text, font=label_font, fill=(210, 214, 235), anchor="lm")
    dot_start_x = lx + label_w + 18 + hist_dot_r
    HIST_BLACK = (20, 20, 28)
    HIST_WHITE = (238, 240, 250)
    HIST_BORDER = (235, 238, 250)
    HIST_COLOR_BY_DOOR = {"chan": HIST_WHITE, "xiu": HIST_BLACK, "tai": HIST_BLACK, "le": HIST_BLACK}
    for i in range(slots):
        dcx = dot_start_x + i * dot_gap
        if i < len(history):
            door_val = history[i]
            fill_color = HIST_COLOR_BY_DOOR.get(door_val, HIST_BLACK)
            draw.ellipse([dcx - hist_dot_r, row_y - hist_dot_r, dcx + hist_dot_r, row_y + hist_dot_r],
                         fill=fill_color, outline=HIST_BORDER, width=2)
        else:
            draw.ellipse([dcx - hist_dot_r, row_y - hist_dot_r, dcx + hist_dot_r, row_y + hist_dot_r],
                          outline=(150, 155, 185), width=2)
    img.convert("RGB").save(out_path, "JPEG", quality=90)
    return W, H
def _fmt_date(ts):
    if not ts:
        return "N/A"
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return "N/A"
def _badge_pill_row(draw, x, y, w, text, color, font):
    h = 40
    draw.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=(28, 32, 58))
    dot_r = 5
    dot_cx, dot_cy = x + 18, y + h // 2
    draw.ellipse([dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r], fill=color)
    tx = dot_cx + dot_r + 12
    bbox = draw.textbbox((0, 0), text, font=font)
    th = bbox[3] - bbox[1]
    draw.text((tx, y + (h - th) / 2 - bbox[1]), text, font=font, fill=(225, 228, 240))
    return h
def _stat_box(img, draw, box, label, value, color, sub=None, ring_pct=None, ring_color=None):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(22, 26, 50),
                            outline=(55, 62, 96), width=2)
    pad = 20
    label_font = get_font(18, bold=False)
    draw.text((x0 + pad, y0 + 16), label, font=label_font, fill=(150, 158, 188))
    value_font = get_font(34, bold=True)
    vy = y0 + 48
    draw.text((x0 + pad, vy), value, font=value_font, fill=color)
    if sub:
        sub_font = get_font(16, bold=False)
        vw = draw.textlength(value, font=value_font)
        draw.text((x0 + pad + vw + 14, vy + 16), sub, font=sub_font, fill=(170, 176, 202))
    if ring_pct is not None:
        ring_r = min(32, (y1 - y0) * 0.32)
        ring_cx = x1 - pad - ring_r
        ring_cy = y0 + (y1 - y0) / 2 + 6
        _draw_progress_ring(draw, (ring_cx, ring_cy), ring_r, 7, ring_pct, ring_color or color)
def _add_grid_texture(img, spacing=46, color=(70, 130, 200, 22)):
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x in range(0, w, spacing):
        d.line([(x, 0), (x, h)], fill=color, width=1)
    for y in range(0, h, spacing):
        d.line([(0, y), (w, y)], fill=color, width=1)
    img.alpha_composite(layer)
def render_stats_image(self, uid, name, p, balance, out_path):
    TEAL = (86, 178, 168)
    RED_ACC = (214, 108, 116)
    W, H = 1500, 820
    img = _bg_gradient(W, H, (11, 10, 22), (21, 17, 33))
    _add_grid_texture(img, color=(70, 110, 170, 16))
    _add_glow(img, (int(W * 0.18), int(H * 0.22)), 300, (70, 84, 160), alpha=38)
    _add_glow(img, (int(W * 0.82), int(H * 0.78)), 340, (168, 130, 78), alpha=20)
    draw = ImageDraw.Draw(img)
    games   = p["wins"] + p["losses"]
    winrate = (p["wins"] / games * 100) if games else 0.0
    profit  = p["totalWin"] - p["totalLose"]
    badges  = calc_badge_entries(p, balance)
    main_badge_text, main_badge_color = pick_main_badge(badges)
    pad = 34
    outer_box = (pad, pad, W - pad, H - pad)
    _panel(img, draw, outer_box, radius=30, fill=(15, 18, 36, 235),
           border_color=(70, 110, 200, 160), border_width=2, glow=False)
    inner_pad = 26
    left_w = int((W - pad * 2 - inner_pad * 3) * 0.32)
    left_box = (pad + inner_pad, pad + inner_pad, pad + inner_pad + left_w, H - pad - inner_pad)
    right_box = (left_box[2] + inner_pad, pad + inner_pad, W - pad - inner_pad, H - pad - inner_pad)
    _panel(img, draw, left_box, radius=26, fill=(19, 23, 46, 235),
           border_color=(80, 130, 230, 130), border_width=2)
    lx0, ly0, lx1, ly1 = left_box
    panel_w = lx1 - lx0
    cx = (lx0 + lx1) // 2
    avatar_size = min(150, panel_w - 80)
    avatar = _download_avatar(self, uid, avatar_size)
    ax = cx - avatar_size // 2
    ay = ly0 + 34
    gold = (196, 164, 96)
    _add_glow(img, (cx, ay + avatar_size // 2), avatar_size // 2 + 26, gold, alpha=60)
    draw.ellipse([ax - 6, ay - 6, ax + avatar_size + 6, ay + avatar_size + 6],
                 outline=gold, width=5)
    img.paste(avatar, (ax, ay), avatar)
    y = ay + avatar_size + 22
    label_font = get_font(18, bold=True)
    _text_center(draw, cx, y, "THÔNG TIN NGƯỜI CHƠI", label_font, gold)
    y += 34
    name_font = _fit_font(draw, name, panel_w - 50, 34, bold=True)
    _text_center(draw, cx, y, name, name_font, (255, 255, 255))
    y += name_font.size + 20
    draw.line([(lx0 + 30, y), (lx1 - 30, y)], fill=(60, 66, 96), width=2)
    y += 20
    badge_label_font = get_font(17, bold=True)
    _text_center(draw, cx, y, f"DANH HIỆU NGƯỜI CHƠI • {len(badges)}", badge_label_font, (140, 148, 178))
    y += 34
    available_h = (ly1 - 24) - y
    n = len(badges)
    row_gap = 10
    row_h_needed = 40
    total_needed = n * row_h_needed + (n - 1) * row_gap
    badge_font_size = 20
    if total_needed > available_h and n > 0:
        scale = max(0.55, available_h / total_needed)
        badge_font_size = max(13, int(badge_font_size * scale))
        row_gap = max(4, int(row_gap * scale))
    badge_font = get_font(badge_font_size, bold=True)
    bx = lx0 + 30
    bw = panel_w - 60
    for text, color in badges:
        h = _badge_pill_row(draw, bx, y, bw, text, color, badge_font)
        y += h + row_gap
    rx0, ry0, rx1, ry1 = right_box
    right_w = rx1 - rx0
    ry = ry0 + 8
    label_font = get_font(20, bold=True)
    draw.text((rx0 + 6, ry), "SỐ DƯ", font=label_font, fill=(150, 158, 188))
    ry += 38
    balance_text = format_money(balance)
    balance_font = _fit_font(draw, balance_text, right_w - 12, 86, bold=True)
    draw.text((rx0 + 6, ry), balance_text, font=balance_font, fill=gold)
    ry += balance_font.size + 26
    profit_up = profit >= 0
    profit_color = TEAL if profit_up else RED_ACC
    arrow = "▲" if profit_up else "▼"
    profit_font = get_font(30, bold=True)
    plabel_font = get_font(22, bold=False)
    draw.text((rx0 + 6, ry), "Lợi nhuận", font=plabel_font, fill=(170, 176, 202))
    plabel_w = draw.textlength("Lợi nhuận", font=plabel_font)
    profit_text = f"{arrow} {'+' if profit_up else '-'}{format_money(abs(profit))}"
    draw.text((rx0 + 6 + plabel_w + 20, ry - 5), profit_text, font=profit_font, fill=profit_color)
    ry += 54
    grid_gap = 22
    box_w = (right_w - grid_gap) / 2
    box_h = 118
    grid_top = ry
    boxes = [
        (0, 0, "TỔNG THẮNG", format_money(p["totalWin"]), TEAL, None, None, None),
        (1, 0, "TỔNG THUA",  format_money(p["totalLose"]), RED_ACC, None, None, None),
        (0, 1, "TỈ LỆ THẮNG", f"{winrate:.1f}%", (255, 255, 255), None, winrate, TEAL),
        (1, 1, "LƯỢT CHƠI", f"{games}", (255, 255, 255), f"{p['wins']}W • {p['losses']}L", None, None),
    ]
    for col, row, label, value, color, sub, ring_pct, ring_color in boxes:
        bx0 = rx0 + col * (box_w + grid_gap)
        by0 = grid_top + row * (box_h + grid_gap)
        _stat_box(img, draw, (bx0, by0, bx0 + box_w, by0 + box_h), label, value, color,
                  sub=sub, ring_pct=ring_pct, ring_color=ring_color)
    grid_bottom = grid_top + box_h * 2 + grid_gap
    my = grid_bottom + 22
    mfont = get_font(20, bold=True)
    mtext = main_badge_text
    bar_h = 40
    pad_l, pad_r = 20, 24
    dot_r = 6
    tbbox = draw.textbbox((0, 0), mtext, font=mfont)
    th = tbbox[3] - tbbox[1]
    tw = draw.textlength(mtext, font=mfont)
    bar_w = min(right_w, pad_l + dot_r * 2 + 10 + tw + pad_r)
    draw.rounded_rectangle([rx0, my, rx0 + bar_w, my + bar_h], radius=bar_h / 2,
                            fill=(24, 28, 52), outline=main_badge_color, width=2)
    draw.ellipse([rx0 + pad_l - dot_r, my + bar_h / 2 - dot_r, rx0 + pad_l + dot_r, my + bar_h / 2 + dot_r],
                 fill=main_badge_color)
    draw.text((rx0 + pad_l + dot_r * 2 + 10, my + (bar_h - th) / 2 - tbbox[1]), mtext,
              font=mfont, fill=(240, 242, 252))
    my += bar_h + 22
    date_font = get_font(20, bold=False)
    join_text = f"Tham gia: {_fmt_date(p['joinDate'])}"
    last_text = f"Quà ngày: {_fmt_date(p.get('lastDaily'))}"
    gap_txt = "      "
    join_w = draw.textlength(join_text, font=date_font)
    gap_w = draw.textlength(gap_txt, font=date_font)
    last_w = draw.textlength(last_text, font=date_font)
    total_w = join_w + gap_w + last_w
    dx = rx0 + max(0, (right_w - total_w) / 2)
    draw.text((dx, my), join_text, font=date_font, fill=(170, 176, 202))
    draw.text((dx + join_w + gap_w, my), last_text, font=date_font, fill=(170, 176, 202))
    footer_font = get_font(20, bold=True)
    footer_text = random.choice(FOOTER_QUOTES)
    _text_center(draw, W // 2, H - pad - 34, footer_text, footer_font, gold)
    img.convert("RGB").save(out_path, "JPEG", quality=93)
    return W, H
def make_menu(prefix, cmd_name):
    return (
        "🎲 TÀI XỈU\n"
        "──────────────────\n"
        f"• {prefix}{cmd_name} tài [tiền] - Đặt cửa Tài (11-17, không tính bộ ba)\n"
        f"• {prefix}{cmd_name} xỉu [tiền] - Đặt cửa Xỉu (4-10, không tính bộ ba)\n"
        f"• {prefix}{cmd_name} chẵn [tiền] - Đặt cửa Chẵn\n"
        f"• {prefix}{cmd_name} lẻ [tiền] - Đặt cửa Lẻ\n"
        f"  (alias: t / x / c / l)\n"
        f"  Tiền: 500000, 500k, 2m, 5b ...\n\n"
        f"• {prefix}{cmd_name} check - Xem thống kê cá nhân\n"
        f"  (tag ai đó kèm lệnh -> xem hồ sơ người đó)\n"
        f"• {prefix}{cmd_name} daily - Điểm danh ngày, nhận quà (24h/lần)\n"
        f"• {prefix}{cmd_name} titles - Xem toàn bộ danh hiệu (đã có/chưa có)\n"
        f"• {prefix}{cmd_name} titles scr - Bản gọn, chỉ ID danh hiệu\n"
        "──────────────────\n"
        f"💰 Cược tối thiểu: {format_money(MIN_BET)}"
    )
def taixiuCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    raw = (getattr(message, "text", "") or "").strip()
    args = raw.split()
    if not args:
        return
    prefix   = getattr(self, "prefix", ".") or "."
    first    = args[0].lstrip(prefix).lower() if args[0].startswith(prefix) else args[0].lower()
    cmd_name = first
    ensure_dir(os.path.dirname(ADV_FILE))
    ensure_dir(TMP_DIR)
    adv = load_adv()
    if first in ("tắt", "tat", "bật", "bat") and len(args) >= 2 and\
            args[1].lstrip(prefix).lower() in ("tx", "taixiu"):
        if not self.checkPermission(uid, threadId, PermissionLevel.BOT_ADMIN.value):
            self._sendNoPermission(data, uid, threadId, type, PermissionLevel.BOT_ADMIN.value)
            return
        turn_on = first in ("bật", "bat")
        adv["enabled"] = turn_on
        save_json(ADV_FILE, adv)
        if turn_on:
            self.sendSuccess("✅ Tài Xỉu đã được BẬT lại, mọi người có thể đặt cược.", threadId, type, data)
        else:
            self.sendSuccess("⛔ Tài Xỉu đã TẮT. Sẽ không ai đặt cược được cho tới khi bật lại.", threadId, type, data)
        return
    if first not in ("tx", "taixiu"):
        return
    money_data = load_json(MONEY_FILE, {})
    current_balance = money_data.get(uid, 0)
    if len(args) < 2:
        self.replyMessageStyle(make_menu(prefix, cmd_name), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    sub = args[1].lower()
    if sub == "check":
        target_id = uid
        try:
            mentions = extractUids(data)
        except Exception:
            mentions = None
        if mentions:
            target_id = str(mentions[0])
        elif hasattr(data, "quote") and data.quote and getattr(data.quote, "ownerId", None):
            target_id = str(data.quote.ownerId)
        p = get_player(adv, target_id)
        target_name = self.userName(target_id)
        target_balance = money_data.get(target_id, 0)
        out_path = os.path.join(TMP_DIR, f"stats_{target_id}.jpg")
        img_w, img_h = render_stats_image(self, target_id, target_name, p, target_balance, out_path)
        self.sendLocalImage(imagePath=out_path, message=Message(text=""), threadId=threadId, type=type,
                             width=img_w, height=img_h)
        try:
            os.remove(out_path)
        except OSError:
            pass
        return
    if sub in ("daily", "diemdanh"):
        p = get_player(adv, uid)
        now = time.time()
        last = p.get("lastDaily")
        if last and (now - last) < DAILY_COOLDOWN_SEC:
            remain = int(DAILY_COOLDOWN_SEC - (now - last))
            hrs, mins = remain // 3600, (remain % 3600) // 60
            self.sendError(
                f"⏳ Bạn đã điểm danh hôm nay rồi.\nQuay lại sau {hrs} giờ {mins} phút nữa.",
                threadId, type, data,
            )
            return
        reward = random.randint(DAILY_REWARD_MIN, DAILY_REWARD_MAX)
        new_balance = current_balance + reward
        money_data[uid] = new_balance
        save_json(MONEY_FILE, money_data)
        if not p["joinDate"]:
            p["joinDate"] = now
        p["lastDaily"] = now
        save_json(ADV_FILE, adv)
        self.sendSuccess(
            "🎁 ĐIỂM DANH THÀNH CÔNG!\n"
            f"💰 Quà nhận được: +{format_num(reward)} VNĐ\n"
            f"💳 Số dư: {format_num(new_balance)} VNĐ\n"
            "Quay lại vào ngày mai để nhận thêm quà nhé!",
            threadId, type, data,
        )
        return
    if sub == "titles":
        p = get_player(adv, uid)
        owned = _owned_title_ids(p, current_balance)
        compact = len(args) >= 3 and args[2].lower() in ("scr", "short", "gon", "gọn")
        if compact:
            lines = [f"🏷️ DANH HIỆU (ID) • {len(owned)}/{len(TITLE_CATALOG)}"]
            lines += [f"{'✅' if t['id'] in owned else '▫️'} {t['id']}" for t in TITLE_CATALOG]
        else:
            lines = [f"🏷️ DANH HIỆU TÀI XỈU • Sở hữu {len(owned)}/{len(TITLE_CATALOG)}", ""]
            for t in TITLE_CATALOG:
                mark = "✅" if t["id"] in owned else "🔒"
                lines.append(f"{mark} [{t['id']}] {t['name']}")
                lines.append(f"    {t['desc']}")
            lines.append("")
            lines.append(f"Gõ {prefix}{cmd_name} titles scr để xem bản gọn (chỉ ID).")
        self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if not adv.get("enabled", True):
        self.sendError("⚠️ Tài Xỉu hiện đang bảo trì.", threadId, type, data)
        return
    door = DOOR_ALIASES.get(sub)
    if not door:
        self.sendError(
            f"Cửa cược không hợp lệ. Gõ {prefix}{cmd_name} để xem hướng dẫn.",
            threadId, type, data
        )
        return
    if len(args) < 3:
        self.sendError("Vui lòng nhập số tiền cược. Ví dụ: tx tài 100k", threadId, type, data)
        return
    bet_amount = parse_bet_amount(args[2])
    if bet_amount is None:
        self.sendError("Số tiền cược không hợp lệ. Ví dụ: 500000, 500k, 2m, 5b", threadId, type, data)
        return
    if bet_amount < MIN_BET:
        self.sendError(f"Số tiền cược tối thiểu là {format_money(MIN_BET)}.", threadId, type, data)
        return
    if bet_amount > current_balance:
        self.sendError(f"Số dư không đủ để đặt cược này ({format_money(current_balance)}).", threadId, type, data)
        return
    dice = [random.randint(1, 6) for _ in range(3)]
    total = sum(dice)
    is_triple = dice[0] == dice[1] == dice[2]
    is_even = total % 2 == 0
    if door == "tai":
        win = (not is_triple) and (11 <= total <= 17)
    elif door == "xiu":
        win = (not is_triple) and (4 <= total <= 10)
    elif door == "chan":
        win = is_even
    else:
        win = not is_even
    if win:
        profit = bet_amount * (PAYOUT_MULTIPLIER - 1)
        final_balance = current_balance + profit
    else:
        profit = -bet_amount
        final_balance = current_balance + profit
    money_data[uid] = final_balance
    save_json(MONEY_FILE, money_data)
    adv["jackpot"] = adv.get("jackpot", JACKPOT_START) + max(1, int(bet_amount * JACKPOT_RAKE_PCT))
    p = get_player(adv, uid)
    now = time.time()
    if not p["joinDate"]:
        p["joinDate"] = now
    p["lastPlay"] = now
    if win:
        p["wins"] += 1
        p["totalWin"] += profit
    else:
        p["losses"] += 1
        p["totalLose"] += abs(profit)
    p["history"].append("W" if win else "L")
    if len(p["history"]) > HISTORY_KEEP:
        p["history"] = p["history"][-HISTORY_KEEP:]
    p["doorHistory"].append(door)
    if len(p["doorHistory"]) > HISTORY_KEEP:
        p["doorHistory"] = p["doorHistory"][-HISTORY_KEEP:]
    save_json(ADV_FILE, adv)
    author_name = self.userName(uid)
    out_path = os.path.join(TMP_DIR, f"result_{uid}_{int(now * 1000)}.jpg")
    img_w, img_h = render_result_image(door, dice, total, win, profit, out_path, door_history=p["doorHistory"])
    result_text = build_result_text(
        author_name, door, bet_amount, win, profit,
        current_balance, final_balance, adv["jackpot"],
    )
    tag_text = f"@{author_name}"
    mention = Mention(uid, length=len(tag_text), offset=2)
    self.sendLocalImage(imagePath=out_path, message=Message(text=result_text, mention=mention),
                         threadId=threadId, type=type, width=img_w, height=img_h)
    try:
        os.remove(out_path)
    except OSError:
        pass
DOOR_DOT_EMOJI = {"tai": "⚫", "xiu": "⚫", "chan": "⚪", "le": "⚫"}
def build_result_text(author_name, door, bet_amount, win, profit, old_balance, new_balance, jackpot):
    lines = [
        f"[ @{author_name} ]",
        "🎲 KẾT QUẢ TÀI XỈU 🎲",
        f"• Đặt: {DOOR_LABEL[door]} {DOOR_DOT_EMOJI.get(door, '')}",
        f"• Cược: {format_num(bet_amount)} VNĐ",
        "",
    ]
    if win:
        lines += [
            "🎉 THẮNG CƯỢC",
            f"💰 +{format_num(abs(profit))} VNĐ",
        ]
    else:
        lines += [
            "❌ THUA CƯỢC",
            f"💸 -{format_num(abs(profit))} VNĐ",
        ]
    lines += [
        "",
        f"💳 Số dư: {format_money_vn(old_balance)} → {format_money_vn(new_balance)}",
        "",
        f"🎰 HŨ HIỆN TẠI: {format_money_vn(jackpot)}",
    ]
    return "\n".join(lines)
dependencies = {
    "name":        "taixiu",
    "permission":  0,
    "cooldown":    2,
    "description": "Tài Xỉu - đặt cửa Tài/Xỉu/Chẵn/Lẻ, ảnh kết quả + thống kê cá nhân",
    "alias":       ["tx", "taixiu", "tắt", "bật"],
    "main":        taixiuCommand,
}