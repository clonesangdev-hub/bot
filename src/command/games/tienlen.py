import os
import re
import json
import time
import random
import threading
from io import BytesIO
from collections import Counter
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from app.core.index import *
MONEY_FILE = "data/money/money.json"
TL_CACHE_DIR = "modules/cache/tlmb"
DEFAULT_BASE_BET = 10_000
MIN_PLAYERS = 2
MAX_PLAYERS = 4
os.makedirs(TL_CACHE_DIR, exist_ok=True)
_money_lock = threading.Lock()
def _load_money():
    with _money_lock:
        try:
            if os.path.exists(MONEY_FILE):
                with open(MONEY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"[tlmb] Lỗi đọc {MONEY_FILE}: {e}")
        return {}
def _save_money(data):
    with _money_lock:
        try:
            os.makedirs(os.path.dirname(MONEY_FILE), exist_ok=True)
            with open(MONEY_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"[tlmb] Lỗi ghi {MONEY_FILE}: {e}")
def get_balance(uid):
    return int(_load_money().get(str(uid), 0))
def add_balance(uid, amount):
    data = _load_money()
    data[str(uid)] = int(data.get(str(uid), 0)) + int(amount)
    _save_money(data)
    return data[str(uid)]
def _format_num(n):
    return f"{int(n):,}".replace(",", ".")
def _format_stack(n):
    n = int(n)
    if n >= 1_000_000_000_000:
        v = n / 1_000_000_000_000
        return f"{f'{v:.2f}'.rstrip('0').rstrip('.')}nT"
    if n >= 1_000_000_000:
        v = n / 1_000_000_000
        return f"{f'{v:.2f}'.rstrip('0').rstrip('.')}T"
    if n >= 1_000_000:
        v = n / 1_000_000
        return f"{f'{v:.1f}'.rstrip('0').rstrip('.')}M"
    if n >= 1_000:
        v = n / 1_000
        return f"{f'{v:.1f}'.rstrip('0').rstrip('.')}K"
    return str(n)
def _parse_amount(text):
    text = text.strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)([kmb]?)$", text)
    if not m:
        return None
    num = float(m.group(1))
    mult = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000, "": 1}[m.group(2)]
    return int(num * mult)
RANKS_TL = ["3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2"]
RANK_VALUE = {r: i for i, r in enumerate(RANKS_TL)}
SUITS = ["spade", "club", "diamond", "heart"]
SUIT_ORDER = {"spade": 0, "club": 1, "diamond": 2, "heart": 3}
SUIT_ICONS = {"spade": "♠", "heart": "♥", "club": "♣", "diamond": "♦"}
SUIT_COLOR = {"spade": (225, 225, 225), "club": (225, 225, 225),
              "heart": (232, 92, 100), "diamond": (232, 92, 100)}
_BOM_TIER = {"pairs3": 1, "pairs4": 2, "pairs5": 3, "quad": 4}
_HEO_CHOP_SINGLE = 4
_HEO_CHOP_PAIR = 8
def new_deck_tl():
    deck = [(r, s) for r in RANKS_TL for s in SUITS]
    random.shuffle(deck)
    return deck
def _tokenize_ranks(raw):
    s = raw.strip().lower()
    tokens = []
    i = 0
    while i < len(s):
        if s[i:i + 2] == "10":
            tokens.append("10")
            i += 2
        elif s[i] in "23456789":
            tokens.append(s[i])
            i += 1
        elif s[i] in "jqka":
            tokens.append(s[i].upper())
            i += 1
        else:
            i += 1
    return tokens
def pick_cards_from_hand(hand, tokens):
    if not tokens:
        return None
    need = Counter(tokens)
    hand_copy = list(hand)
    chosen = []
    for rank, qty in need.items():
        matches = [c for c in hand_copy if c[0] == rank]
        if len(matches) < qty:
            return None
        for _ in range(qty):
            card = matches.pop(0)
            chosen.append(card)
            hand_copy.remove(card)
    return chosen, hand_copy
def classify_combo(cards):
    if not cards:
        return None
    n = len(cards)
    ranks = [c[0] for c in cards]
    rank_vals = sorted(RANK_VALUE[r] for r in ranks)
    cnt = Counter(ranks)
    if len(cnt) == 1:
        rv = rank_vals[0]
        top_suit = max(SUIT_ORDER[s] for r, s in cards)
        if n == 1:
            return {"type": "single", "cards": cards, "is_bomb": False,
                    "power": (rv, top_suit), "high": rv}
        if n == 2:
            return {"type": "pair", "cards": cards, "is_bomb": False,
                    "power": (rv, top_suit), "high": rv}
        if n == 3:
            return {"type": "triple", "cards": cards, "is_bomb": False,
                    "power": (rv,), "high": rv}
        if n == 4:
            return {"type": "quad", "cards": cards, "is_bomb": True,
                    "power": (_BOM_TIER["quad"], rv), "high": rv,
                    "bomb_tier": "quad"}
        return None
    if n >= 3 and len(cnt) == n and 12 not in rank_vals:
        uniq = sorted(set(rank_vals))
        if uniq[-1] - uniq[0] == n - 1:
            return {"type": "straight", "cards": cards, "is_bomb": False,
                    "power": (n, uniq[-1]), "high": uniq[-1], "length": n}
        return None
    if n >= 6 and n % 2 == 0 and all(v == 2 for v in cnt.values()):
        uniq = sorted(RANK_VALUE[r] for r in cnt.keys())
        if 12 in uniq:
            return None
        if uniq[-1] - uniq[0] == len(uniq) - 1:
            pair_count = len(uniq)
            tier_key = {3: "pairs3", 4: "pairs4", 5: "pairs5"}.get(pair_count, "pairs5")
            return {"type": "pairs", "cards": cards, "is_bomb": True,
                    "power": (_BOM_TIER[tier_key], uniq[-1]), "high": uniq[-1],
                    "pair_count": pair_count, "bomb_tier": tier_key}
    return None
def is_all_twos(combo):
    if combo is None:
        return False
    return combo["type"] in ("single", "pair") and combo["high"] == RANK_VALUE["2"]
def can_beat(new_combo, table_combo):
    if table_combo is None:
        return True
    if new_combo["is_bomb"] and not table_combo["is_bomb"]:
        return True
    if new_combo["is_bomb"] and table_combo["is_bomb"]:
        return new_combo["power"] > table_combo["power"]
    if table_combo["is_bomb"]:
        return False
    if new_combo["type"] != table_combo["type"]:
        return False
    if new_combo["type"] == "straight" and new_combo.get("length") != table_combo.get("length"):
        return False
    return new_combo["power"] > table_combo["power"]
def combo_to_text(combo):
    return " ".join(f"{r}{SUIT_ICONS[s]}" for r, s in combo["cards"])
TL_TABLES = {}
_TABLES_LOCK = threading.RLock()
TL_FONT_SIZE_FILE = "data/tlmb/font_size.json"
def _load_font_size_map():
    try:
        if os.path.exists(TL_FONT_SIZE_FILE):
            with open(TL_FONT_SIZE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"[tlmb] Lỗi đọc {TL_FONT_SIZE_FILE}: {e}")
    return {}
def _save_font_size_map(m):
    try:
        os.makedirs(os.path.dirname(TL_FONT_SIZE_FILE), exist_ok=True)
        with open(TL_FONT_SIZE_FILE, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error(f"[tlmb] Lỗi ghi {TL_FONT_SIZE_FILE}: {e}")
TL_FONT_SIZE = _load_font_size_map()
def _new_table(host_uid, host_name, thread_id, base_bet):
    return {
        "host": str(host_uid),
        "thread_id": str(thread_id),
        "base_bet": int(base_bet),
        "status": "waiting",
        "seats": [str(host_uid)],
        "names": {str(host_uid): host_name},
        "created_at": time.time(),
        "hands": {}, "turn_order": [], "turn_idx": 0,
        "table_combo": None, "last_play_uid": None, "passed_this_trick": set(),
        "finish_order": [], "bonus_log": [],
        "starter_uid": None, "first_trick": True,
        "last_table_img": None,
    }
def _get_table(thread_id):
    with _TABLES_LOCK:
        return TL_TABLES.get(str(thread_id))
FONT_BOLD = "assets/fonts/BeVietnamPro-Bold.ttf"
FONT_REG = "assets/fonts/BeVietnamPro-Regular.ttf"
W, H = 1520, 976
SEAT_BOXES = [
    (560, 88, 960, 196),
    (30, 424, 322, 540),
    (1198, 424, 1490, 540),
    (560, 802, 960, 910),
]
def _tl_font_dirs():
    dirs = ["assets/fonts"]
    try:
        _here = os.path.dirname(os.path.abspath(__file__))
        dirs += [os.path.join(_here, "..", "..", "assets", "fonts"),
                 os.path.join(_here, "assets", "fonts")]
    except Exception:
        pass
    dirs += [
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu",
        "/data/data/com.termux/files/usr/share/fonts/truetype",
        "/system/fonts", "/system/product/fonts", "/data/fonts/files",
        "/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/freefont",
        "/usr/share/fonts/truetype/liberation", "/usr/share/fonts/truetype/google-fonts",
        "/usr/share/fonts/truetype",
    ]
    return dirs
_TL_FONT_DIRS = _tl_font_dirs()
_TL_FONT_CACHE = {}
_TL_BOLD_NAMES = ["BeVietnamPro-Bold.ttf", "BeVietnamPro-SemiBold.ttf", "DejaVuSans-Bold.ttf",
                   "Roboto-Bold.ttf", "Roboto-Medium.ttf", "NotoSans-Bold.ttf",
                   "DroidSans-Bold.ttf", "FreeSansBold.ttf", "LiberationSans-Bold.ttf"]
_TL_REG_NAMES = ["BeVietnamPro-Regular.ttf", "BeVietnamPro-Light.ttf", "DejaVuSans.ttf",
                  "Roboto-Regular.ttf", "NotoSans-Regular.ttf", "DroidSans.ttf",
                  "FreeSans.ttf", "LiberationSans-Regular.ttf"]
def _scan_tl_font(names):
    for d in _TL_FONT_DIRS:
        try:
            if not os.path.isdir(d):
                continue
            for n in names:
                p = os.path.join(d, n)
                if os.path.isfile(p):
                    return p
        except Exception:
            continue
    return None
_TL_RESOLVED_BOLD = _scan_tl_font(_TL_BOLD_NAMES)
_TL_RESOLVED_REG = _scan_tl_font(_TL_REG_NAMES)
if _TL_RESOLVED_BOLD:
    FONT_BOLD = _TL_RESOLVED_BOLD
if _TL_RESOLVED_REG:
    FONT_REG = _TL_RESOLVED_REG
def _font(path, size):
    key = (path, size)
    if key in _TL_FONT_CACHE:
        return _TL_FONT_CACHE[key]
    if path and os.path.isfile(path):
        try:
            f = ImageFont.truetype(path, size)
            _TL_FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    fname = os.path.basename(path) if path else ""
    if fname:
        for d in _TL_FONT_DIRS:
            try:
                p = os.path.join(d, fname)
                if os.path.isfile(p):
                    f = ImageFont.truetype(p, size)
                    _TL_FONT_CACHE[key] = f
                    return f
            except Exception:
                continue
    fb = _TL_RESOLVED_BOLD if "bold" in (path or "").lower() else _TL_RESOLVED_REG
    if fb and os.path.isfile(fb):
        try:
            f = ImageFont.truetype(fb, size)
            _TL_FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    try:
        f = ImageFont.load_default(size=size)
        _TL_FONT_CACHE[key] = f
        return f
    except TypeError:
        pass
    f = ImageFont.load_default()
    _TL_FONT_CACHE[key] = f
    return f
def _text_center(draw, cx, y, text, font_obj, fill):
    bbox = draw.textbbox((0, 0), text, font=font_obj)
    w = bbox[2] - bbox[0]
    draw.text((cx - w / 2, y), text, font=font_obj, fill=fill)
    return w
def _draw_suit_shape(draw, suit, cx, cy, size, color):
    s = float(size) / 2.0
    if suit == "heart":
        r = s * 0.52
        draw.ellipse([cx - s * 0.02 - 2 * r, cy - s * 0.55, cx - s * 0.02, cy - s * 0.55 + 2 * r], fill=color)
        draw.ellipse([cx + s * 0.02, cy - s * 0.55, cx + s * 0.02 + 2 * r, cy - s * 0.55 + 2 * r], fill=color)
        draw.polygon([(cx - s * 0.98, cy - s * 0.08), (cx + s * 0.98, cy - s * 0.08), (cx, cy + s * 1.05)], fill=color)
    elif suit == "diamond":
        draw.polygon([(cx, cy - s * 1.12), (cx + s * 0.68, cy), (cx, cy + s * 1.12), (cx - s * 0.68, cy)], fill=color)
    elif suit == "spade":
        r = s * 0.50
        draw.ellipse([cx - s * 0.98, cy - s * 0.15, cx - s * 0.98 + 2 * r, cy - s * 0.15 + 2 * r], fill=color)
        draw.ellipse([cx + s * 0.98 - 2 * r, cy - s * 0.15, cx + s * 0.98, cy - s * 0.15 + 2 * r], fill=color)
        draw.polygon([(cx - s * 0.98, cy + s * 0.30), (cx + s * 0.98, cy + s * 0.30), (cx, cy - s * 1.10)], fill=color)
        draw.polygon([(cx - s * 0.12, cy + s * 0.25), (cx + s * 0.12, cy + s * 0.25),
                       (cx + s * 0.38, cy + s * 1.08), (cx - s * 0.38, cy + s * 1.08)], fill=color)
    elif suit == "club":
        r = s * 0.38
        for ox, oy in ((0.0, -s * 0.52), (-s * 0.50, s * 0.18), (s * 0.50, s * 0.18)):
            draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=color)
        draw.ellipse([cx - r * 0.45, cy - r * 0.05, cx + r * 0.45, cy + r * 0.95], fill=color)
        draw.polygon([(cx - s * 0.11, cy + s * 0.22), (cx + s * 0.11, cy + s * 0.22),
                       (cx + s * 0.36, cy + s * 1.08), (cx - s * 0.36, cy + s * 1.08)], fill=color)
def _draw_corner_suit(img, suit, cx, cy, size, alpha=32):
    icon = SUIT_ICONS.get(suit, "?")
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = _font(FONT_BOLD, max(80, int(size * 1.15)))
    color = (40, 46, 44, alpha) if suit in ("spade", "club") else (100, 30, 36, alpha)
    try:
        bbox = d.textbbox((0, 0), icon, font=f)
        tw, th, ox, oy = bbox[2] - bbox[0], bbox[3] - bbox[1], bbox[0], bbox[1]
    except Exception:
        tw = th = size
        ox = oy = 0
    x, y = cx - tw / 2 - ox, cy - th / 2 - oy
    d.text((x, y), icon, font=f, fill=color)
    d.text((x + 1, y), icon, font=f, fill=color)
    img.alpha_composite(layer)
def _draw_crown(draw, cx, cy, size, color=(198, 158, 92, 255)):
    s = size / 2.0
    draw.polygon([(cx - s, cy + s * 0.55), (cx + s, cy + s * 0.55),
                   (cx + s * 0.85, cy + s * 0.15), (cx - s * 0.85, cy + s * 0.15)], fill=color)
    dark = (max(0, color[0] - 55), max(0, color[1] - 45), max(0, color[2] - 25), 255)
    draw.line([(cx - s * 0.85, cy + s * 0.35), (cx + s * 0.85, cy + s * 0.35)], fill=dark, width=max(1, int(s * 0.08)))
    tips = [
        ((cx - s * 0.85, cy + s * 0.15), (cx - s * 0.55, cy - s * 0.7), (cx - s * 0.25, cy + s * 0.15)),
        ((cx - s * 0.30, cy + s * 0.15), (cx, cy - s * 0.95), (cx + s * 0.30, cy + s * 0.15)),
        ((cx + s * 0.25, cy + s * 0.15), (cx + s * 0.55, cy - s * 0.7), (cx + s * 0.85, cy + s * 0.15)),
    ]
    for tri in tips:
        draw.polygon(list(tri), fill=color)
    gem = (255, 246, 214, 255)
    draw.ellipse([cx - s * 0.12, cy - s * 1.05, cx + s * 0.12, cy - s * 0.80], fill=color)
    draw.ellipse([cx - s * 0.62, cy - s * 0.10, cx - s * 0.62 + s * 0.22, cy - s * 0.10 + s * 0.22], fill=gem)
    draw.ellipse([cx - s * 0.11, cy - s * 0.30, cx - s * 0.11 + s * 0.22, cy - s * 0.30 + s * 0.22], fill=gem)
    draw.ellipse([cx + s * 0.40, cy - s * 0.10, cx + s * 0.40 + s * 0.22, cy - s * 0.10 + s * 0.22], fill=gem)
def _draw_coin(draw, cx, cy, size, color=(198, 158, 92, 255)):
    r = size / 2.0
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    inner = (max(0, color[0] - 40), max(0, color[1] - 40), max(0, color[2] - 30), 255)
    draw.ellipse([cx - r * 0.65, cy - r * 0.65, cx + r * 0.65, cy + r * 0.65], outline=inner, width=max(1, int(r * 0.15)))
def _draw_small_heart(draw, cx, cy, size, color=(220, 78, 92)):
    s = size / 2.0
    r = s * 0.55
    draw.ellipse([cx - s * 0.95, cy - s * 0.55, cx - s * 0.95 + 2 * r, cy - s * 0.55 + 2 * r], fill=color)
    draw.ellipse([cx + s * 0.95 - 2 * r, cy - s * 0.55, cx + s * 0.95, cy - s * 0.55 + 2 * r], fill=color)
    draw.polygon([(cx - s * 0.95, cy - s * 0.05), (cx + s * 0.95, cy - s * 0.05), (cx, cy + s * 0.95)], fill=color)
def _circle_avatar(avatar_img, size):
    if avatar_img is None:
        av = Image.new("RGBA", (size, size), (48, 52, 56, 255))
    else:
        av = avatar_img.convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(av, (0, 0), mask)
    return out, mask
def _dashed_rounded_rect(draw, box, radius=18, dash=10, gap=7, color=(80, 88, 84, 150), width=2):
    import math
    x0, y0, x1, y1 = box
    segs = [((x0 + radius, y0), (x1 - radius, y0)), ((x1, y0 + radius), (x1, y1 - radius)),
             ((x1 - radius, y1), (x0 + radius, y1)), ((x0, y1 - radius), (x0, y0 + radius))]
    for (sx, sy), (ex, ey) in segs:
        length = math.hypot(ex - sx, ey - sy)
        nseg = max(1, int(length // (dash + gap))) if length else 0
        for i in range(nseg + 1):
            t0 = i * (dash + gap) / length if length else 0
            if t0 >= 1.0:
                break
            t1 = min(1.0, t0 + dash / length if length else 0)
            draw.line([(sx + (ex - sx) * t0, sy + (ey - sy) * t0), (sx + (ex - sx) * t1, sy + (ey - sy) * t1)],
                      fill=color, width=width)
    draw.arc([x0, y0, x0 + radius * 2, y0 + radius * 2], 180, 270, fill=color, width=width)
    draw.arc([x1 - radius * 2, y0, x1, y0 + radius * 2], 270, 360, fill=color, width=width)
    draw.arc([x1 - radius * 2, y1 - radius * 2, x1, y1], 0, 90, fill=color, width=width)
    draw.arc([x0, y1 - radius * 2, x0 + radius * 2, y1], 90, 180, fill=color, width=width)
def _draw_empty_seat(img, box, compact=False):
    draw = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    _dashed_rounded_rect(draw, box, radius=20, color=(90, 98, 94, 140), width=2)
    r = 24 if compact else 32
    ccx, ccy = x0 + 22 + r, (y0 + y1) / 2
    draw.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], outline=(105, 113, 109, 170), width=2)
    f_label = _font(FONT_BOLD, 15 if compact else 19)
    draw.text((ccx + r + (10 if compact else 16), ccy), "Trống · thả tim", font=f_label, fill=(140, 148, 142), anchor="lm")
def _draw_occupied_seat(img, box, name, is_host, avatar_img=None, tag=None, cards_left=None, compact=False):
    x0, y0, x1, y1 = box
    gold = (196, 156, 90)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), radius=22, outline=gold + (70,), width=5)
    ld.rounded_rectangle(box, radius=20, fill=(24, 20, 14, 238), outline=gold + (255,), width=2)
    img.alpha_composite(layer)
    draw = ImageDraw.Draw(img)
    r = 24 if compact else 32
    ccx, ccy = x0 + 22 + r, (y0 + y1) / 2
    av, mask = _circle_avatar(avatar_img, r * 2)
    img.paste(av, (int(ccx - r), int(ccy - r)), mask)
    draw.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], outline=gold, width=3)
    f_name = _font(FONT_BOLD, 17 if compact else 24)
    f_tag = _font(FONT_BOLD, 14 if compact else 18)
    tx = ccx + r + (12 if compact else 20)
    max_chars = 11 if compact else 15
    name_disp = name if len(name) <= max_chars else name[:max_chars - 1] + "…"
    name_y = y0 + (14 if compact else 22)
    if is_host:
        _draw_crown(draw, tx + 9, name_y + (9 if compact else 12), 15 if compact else 19)
        draw.text((tx + (24 if compact else 30), name_y), name_disp, font=f_name, fill=(255, 232, 190))
    else:
        draw.text((tx, name_y), name_disp, font=f_name, fill=(255, 232, 190))
    pill_y = y0 + (42 if compact else 58)
    ph = 24 if compact else 30
    label = tag or (f"{cards_left} lá" if cards_left is not None else "")
    if label:
        lw = draw.textlength(label, font=f_tag)
        pad = 12
        pw = pad * 2 + lw + (20 if tag == "Chủ phòng" else 0)
        draw.rounded_rectangle([tx, pill_y, tx + pw, pill_y + ph], radius=ph // 2,
                                fill=(46, 37, 17, 255), outline=gold, width=1)
        draw.text((tx + pad, pill_y + ph / 2), label, font=f_tag, fill=gold, anchor="lm")
def _paste_card(img, card, x, y, w, h, dim=False):
    rank, suit = card
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bg = (232, 230, 224, 255) if not dim else (150, 148, 144, 200)
    d.rounded_rectangle([0, 0, w, h], radius=10, fill=bg)
    color = SUIT_COLOR["heart"] if suit in ("heart", "diamond") else (28, 28, 32)
    f_rank = _font(FONT_BOLD, max(16, int(h * 0.28)))
    f_suit = _font(FONT_BOLD, max(18, int(h * 0.32)))
    d.text((8, 6), rank, font=f_rank, fill=color)
    icon = SUIT_ICONS.get(suit, "?")
    try:
        sw = d.textlength(icon, font=f_suit)
    except Exception:
        sw = w * 0.3
    d.text((w / 2 - sw / 2, h / 2 - h * 0.16), icon, font=f_suit, fill=color)
    img.alpha_composite(layer, (int(x), int(y)))
def _radial_bg(w, h):
    img = Image.new("RGB", (w, h))
    cx, cy = w * 0.5, h * 0.42
    import math
    maxd = math.hypot(max(cx, w - cx), max(cy, h - cy))
    top, edge = (10, 12, 13), (2, 2, 3)
    px = img.load()
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            d = min(1.0, math.hypot(x - cx, y - cy) / maxd)
            r = int(top[0] + (edge[0] - top[0]) * d)
            g = int(top[1] + (edge[1] - top[1]) * d)
            b = int(top[2] + (edge[2] - top[2]) * d)
            for yy in (y, y + 1):
                for xx in (x, x + 1):
                    if xx < w and yy < h:
                        px[xx, yy] = (r, g, b)
    return img.convert("RGBA")
def _noise_layer(w, h, alpha=10, seed=None):
    rnd = random.Random(seed)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = layer.load()
    for y in range(0, h, 3):
        for x in range(0, w, 3):
            v = rnd.randint(-alpha, alpha)
            if v == 0:
                continue
            a = min(255, abs(v) * 6)
            c = (255, 255, 255, a) if v > 0 else (0, 0, 0, a)
            px[x, y] = c
    return layer
def _draw_felt(fw, fh):
    import math
    felt = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    fd = ImageDraw.Draw(felt)
    fcx = fw / 2.0
    top_color = (26, 64, 46)
    bottom_color = (5, 5, 6)
    glow_center = (fcx, fh * 0.34)
    glow_color = (108, 92, 54)
    glow_radius = max(fw, fh) * 0.55
    for y in range(0, fh, 3):
        t_vert = min(1.0, y / (fh * 0.62))
        base_r = top_color[0] + (bottom_color[0] - top_color[0]) * t_vert
        base_g = top_color[1] + (bottom_color[1] - top_color[1]) * t_vert
        base_b = top_color[2] + (bottom_color[2] - top_color[2]) * t_vert
        for x in range(0, fw, 3):
            d = math.hypot(x - glow_center[0], y - glow_center[1]) / glow_radius
            glow_t = max(0.0, 1.0 - d) ** 2.2
            r = base_r + (glow_color[0] - base_r) * glow_t * 0.55
            g = base_g + (glow_color[1] - base_g) * glow_t * 0.55
            b = base_b + (glow_color[2] - base_b) * glow_t * 0.55
            fd.rectangle([x, y, x + 3, y + 3], fill=(int(r), int(g), int(b), 255))
    mask = Image.new("L", (fw, fh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, fw, fh), radius=90, fill=255)
    felt.putalpha(mask)
    grain = _noise_layer(fw, fh, alpha=7)
    grain.putalpha(Image.composite(grain.split()[3], Image.new("L", (fw, fh), 0), mask))
    felt.alpha_composite(grain)
    return felt
def render_tlmb_table(t, out_path, avatars=None, center_mode="lobby", message=""):
    avatars = avatars or {}
    img = _radial_bg(W, H)
    _draw_corner_suit(img, "spade", 130, 145, 250, alpha=26)
    _draw_corner_suit(img, "heart", W - 130, 135, 240, alpha=24)
    _draw_corner_suit(img, "club", 130, H - 135, 240, alpha=26)
    _draw_corner_suit(img, "diamond", W - 128, H - 128, 235, alpha=24)
    draw = ImageDraw.Draw(img)
    title_size = TL_FONT_SIZE.get(str(t.get("thread_id", "")), 44)
    f_title = _font(FONT_BOLD, title_size)
    title_text = "TIẾN LÊN MIỀN BẮC"
    title_w = draw.textlength(title_text, font=f_title)
    cx = W / 2
    draw.text((cx - title_w / 2, 26), title_text, font=f_title, fill=(232, 226, 210))
    f_icon = _font(FONT_BOLD, max(20, int(title_size * 0.5)))
    draw.text((cx - title_w / 2 - 78, 32), "♥", font=f_icon, fill=SUIT_COLOR["heart"])
    draw.text((cx - title_w / 2 - 44, 32), "♠", font=f_icon, fill=(210, 210, 210))
    draw.text((cx + title_w / 2 + 16, 32), "♣", font=f_icon, fill=(210, 210, 210))
    draw.text((cx + title_w / 2 + 50, 32), "♦", font=f_icon, fill=SUIT_COLOR["diamond"])
    host = t["host"]
    for i, box in enumerate(SEAT_BOXES):
        compact = i in (1, 2)
        uid = t["seats"][i] if i < len(t["seats"]) else None
        if uid:
            is_host = uid == host
            tag = "Chủ phòng" if is_host else None
            cards_left = None
            if t["status"] == "playing":
                cards_left = len(t["hands"].get(uid, []))
            _draw_occupied_seat(img, box, t["names"].get(uid, uid), is_host,
                                 avatars.get(uid), tag, cards_left, compact=compact)
        else:
            _draw_empty_seat(img, box, compact=compact)
    table_box = (330, 244, 1190, 744)
    tx0, ty0, tx1, ty1 = table_box
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((tx0 - 6, ty0 + 14, tx1 + 6, ty1 + 26), radius=96, fill=(0, 0, 0, 130))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    img.alpha_composite(shadow)
    felt = _draw_felt(tx1 - tx0, ty1 - ty0)
    img.paste(felt, (tx0, ty0), felt)
    draw = ImageDraw.Draw(img)
    center_y = (ty0 + ty1) / 2
    if center_mode == "lobby":
        f_msg = _font(FONT_BOLD, 38)
        f_sub = _font(FONT_REG, 22)
        left, right = "Thả ", " để vào bàn"
        w_left = draw.textlength(left, font=f_msg)
        w_right = draw.textlength(right, font=f_msg)
        gap = 34
        total_w = w_left + gap + w_right
        x, y = cx - total_w / 2, center_y - 36
        draw.text((x, y), left, font=f_msg, fill=(226, 186, 96))
        _draw_small_heart(draw, x + w_left + gap / 2, y + 20, 26, color=(220, 78, 92, 255))
        draw.text((x + w_left + gap, y), right, font=f_msg, fill=(226, 186, 96))
        _text_center(draw, cx, center_y + 20, f"{len(t['seats'])}/{MAX_PLAYERS} đã vào", f_sub, (200, 204, 200))
        btn_txt = f"CƯỢC {_format_stack(t['base_bet'])}"
        f_btn = _font(FONT_BOLD, 26)
        bw = draw.textlength(btn_txt, font=f_btn) + 60
        bx0, by0 = cx - bw / 2, center_y + 68
        draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + 56], radius=28,
                                fill=(28, 22, 14, 255), outline=(196, 156, 90), width=2)
        _text_center(draw, cx, by0 + 14, btn_txt, f_btn, (226, 186, 96))
    else:
        combo = t.get("table_combo")
        f_turn = _font(FONT_BOLD, 24)
        cur = _current_uid(t)
        if cur:
            _text_center(draw, cx, ty0 + 18, f"Đến lượt: {t['names'].get(cur, cur)}", f_turn, (226, 186, 96))
        if combo:
            cards = combo["cards"]
            card_w, card_h, gap = 78, 108, 12
            total_w = len(cards) * card_w + (len(cards) - 1) * gap
            start_x = cx - total_w / 2
            for i, card in enumerate(cards):
                _paste_card(img, card, start_x + i * (card_w + gap), center_y - card_h / 2 + 10, card_w, card_h)
            owner_name = t["names"].get(combo.get("owner"), "?")
            draw = ImageDraw.Draw(img)
            _text_center(draw, cx, center_y + card_h / 2 + 22, f"Của {owner_name}", _font(FONT_REG, 20), (200, 204, 200))
        else:
            f_empty = _font(FONT_REG, 26)
            _text_center(draw, cx, center_y - 14, "Chưa ai đánh — ra bài bất kỳ", f_empty, (180, 184, 180))
        if message:
            draw = ImageDraw.Draw(img)
            _text_center(draw, cx, ty1 - 40, message, _font(FONT_BOLD, 20), (220, 220, 214))
    img.convert("RGB").save(out_path, "JPEG", quality=93)
    return out_path
def _fetch_avatar(self, uid):
    uid = str(uid)
    urls = []
    for fn_name in ("_get_user_avatar", "getUserAvatar", "get_avatar", "fetchAvatar", "getAvatar"):
        try:
            fn = getattr(self, fn_name, None) or globals().get(fn_name)
            if callable(fn):
                try:
                    u = fn(uid)
                except TypeError:
                    u = None
                if isinstance(u, dict):
                    u = u.get("avatar") or u.get("bk_full_avatar") or u.get("thumbSrc")
                if u and isinstance(u, str) and u.startswith("http"):
                    urls.append(u)
        except Exception:
            pass
    try:
        info = self.fetchUserInfo(uid)
        profiles = getattr(info, "changed_profiles", None) or {}
        if isinstance(info, dict):
            profiles = info.get("changed_profiles") or info.get("data") or info
        profile = {}
        if isinstance(profiles, dict):
            profile = profiles.get(uid) or {}
            if not profile and len(profiles) == 1:
                profile = next(iter(profiles.values()))
        if not isinstance(profile, dict):
            profile = getattr(profile, "__dict__", {}) or {}
        for key in ("avatar", "avatarUrl", "avatarURL", "thumb", "thumbUrl", "fullAvatar", "photo"):
            v = profile.get(key) if isinstance(profile, dict) else getattr(profile, key, None)
            if v and isinstance(v, str) and v.startswith("http"):
                urls.append(v)
    except Exception:
        pass
    for url in urls:
        try:
            resp = requests.get(url, timeout=8)
            if resp.status_code == 200 and resp.content:
                img = Image.open(BytesIO(resp.content))
                img.load()
                return img.convert("RGBA")
        except Exception:
            continue
    return None
def _fetch_name(self, uid):
    try:
        info = self.fetchUserInfo(str(uid))
        profiles = getattr(info, "changed_profiles", {}) or {}
        profile = profiles.get(str(uid)) or {}
        return profile.get("displayName") or profile.get("zaloName") or str(uid)
    except Exception:
        return str(uid)
def _render_and_get_path(self, t, center_mode="lobby", message=""):
    avatars = {uid: _fetch_avatar(self, uid) for uid in t["seats"]}
    out_path = os.path.join(TL_CACHE_DIR, f"table_{t['thread_id']}_{int(time.time()*1000)}.jpg")
    render_tlmb_table(t, out_path, avatars=avatars, center_mode=center_mode, message=message)
    return out_path
def _send_bold_black(self, text, data, threadId, type):
    try:
        style_json = json.dumps({"styles": [{"start": 0, "len": len(text), "st": "b,c_000000"}], "ver": 0})
        msg = Message(text=text)
        msg.style = style_json
        self.replyMessage(msg, data, threadId, type, ttl=0)
    except Exception as e:
        logger.error(f"[tlmb] _send_bold_black lỗi, fallback: {e}")
        try:
            self.replyMessage(Message(text=text), data, threadId, type, ttl=0)
        except Exception as e2:
            logger.error(f"[tlmb] fallback cũng lỗi: {e2}")
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def _send_bold_black_no_reply(self, text, threadId, type, mention_uids=None):
    try:
        mention_obj = None
        if mention_uids:
            mention_list = []
            for m_uid in mention_uids[:10]:
                name = _fetch_name(self, m_uid)
                tag = f"@{name}"
                text = text + " "
                pos = _dem_utf16(text)
                text = text + tag
                mention_list.append({"uid": str(m_uid), "pos": pos, "len": _dem_utf16(tag)})
            mention_obj = Mention(mention_list, auto_format=True)
        style_json = json.dumps({"styles": [{"start": 0, "len": len(text), "st": "b,c_000000"}], "ver": 0})
        msg = Message(text=text, mention=mention_obj)
        msg.style = style_json
        self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[tlmb] _send_bold_black_no_reply lỗi, fallback: {e}")
        try:
            self.sendMessage(Message(text=text), threadId, type)
        except Exception as e2:
            logger.error(f"[tlmb] fallback cũng lỗi: {e2}")
def _send_table_image(self, t, data, threadId, type, center_mode="lobby", message=""):
    try:
        path = _render_and_get_path(self, t, center_mode=center_mode, message=message)
        with Image.open(path) as _im:
            iw, ih = _im.width, _im.height
        _sent = False
        for _fn in [
            lambda: self.sendLocalImage(path, threadId=threadId, thread_type=type, width=iw, height=ih, ttl=0),
            lambda: self.sendLocalImage(path, threadId, type, iw, ih, 0),
            lambda: self.sendLocalImage(path, threadId=threadId, width=iw, height=ih, ttl=0),
            lambda: self.sendLocalImage(path, threadId, type),
            lambda: self.sendLocalImage(path, threadId=threadId),
        ]:
            try:
                _fn()
                _sent = True
                break
            except TypeError:
                continue
        if not _sent:
            raise RuntimeError("Tất cả cách gọi sendLocalImage đều thất bại")
        t["last_table_img"] = path
    except Exception as e:
        logger.error(f"[tlmb] Lỗi gửi ảnh bàn: {e}")
        try:
            self.replyMessageStyle(f"⚠️ Lỗi vẽ/gửi ảnh bàn: {e}", data, threadId, type, ttl=0, color="yl", title="WARNING", userId=None)
        except Exception:
            pass
def _send_private_hand(self, t, uid):
    hand = t["hands"].get(uid)
    if not hand:
        return
    hand_sorted = sorted(hand, key=lambda c: (RANK_VALUE[c[0]], SUIT_ORDER[c[1]]))
    cards_txt = " ".join(f"{r}{SUIT_ICONS[s]}" for r, s in hand_sorted)
    combo = t.get("table_combo")
    table_txt = combo_to_text(combo) if combo else "(trống — được đánh bất kỳ)"
    try:
        self.replyMessage(
            Message(text=f"🎴 Bài của bạn ({len(hand)} lá): {cards_txt}\n"
                         f"🀄 Bàn đang có: {table_txt}\n"
                         f"Gõ bộ bài theo hạng để đánh (vd: 3456 / 44 / 2), \"bo\" để bỏ lượt."),
            None, uid, ThreadType.USER, ttl=0,
        )
    except Exception as e:
        logger.error(f"[tlmb] Không gửi được bài riêng cho {uid}: {e}")
def _start_hand(t):
    deck = new_deck_tl()
    n = len(t["seats"])
    hands = {uid: [] for uid in t["seats"]}
    for i, card in enumerate(deck):
        hands[t["seats"][i % n]].append(card)
    starter = None
    for uid, cards in hands.items():
        if ("3", "spade") in cards:
            starter = uid
            break
    if starter is None:
        starter = t["seats"][0]
    t["hands"] = hands
    start_idx = t["seats"].index(starter)
    t["turn_order"] = [t["seats"][(start_idx + i) % n] for i in range(n)]
    t["turn_idx"] = 0
    t["table_combo"] = None
    t["last_play_uid"] = None
    t["passed_this_trick"] = set()
    t["finish_order"] = []
    t["bonus_log"] = []
    t["starter_uid"] = starter
    t["first_trick"] = True
def _current_uid(t):
    order = t["turn_order"]
    if not order:
        return None
    n = len(order)
    for _ in range(n):
        uid = order[t["turn_idx"] % n]
        if uid in order:
            return uid
        t["turn_idx"] += 1
    return None
def _advance_turn(t):
    t["turn_idx"] = (t["turn_idx"] + 1) % max(1, len(t["turn_order"]))
def _remove_from_rotation(t, uid):
    if uid not in t["turn_order"]:
        return
    idx = t["turn_order"].index(uid)
    t["turn_order"].remove(uid)
    if not t["turn_order"]:
        return
    if idx < t["turn_idx"]:
        t["turn_idx"] -= 1
    t["turn_idx"] %= len(t["turn_order"])
def _apply_bonus(t, from_uid, to_uid, times, reason):
    amount = int(times) * int(t["base_bet"])
    if amount <= 0 or from_uid == to_uid:
        return
    add_balance(from_uid, -amount)
    add_balance(to_uid, amount)
    t["bonus_log"].append((from_uid, to_uid, amount, reason))
def _process_play(self, t, uid, raw_text, data, threadId, type):
    text = raw_text.strip().lower()
    if text in ("bo", "bỏ", "pass", "qua"):
        if t["table_combo"] is None:
            return False, "Bàn đang trống, bạn phải đánh 1 bộ bài, không bỏ được lượt đầu.", False
        t["passed_this_trick"].add(uid)
        _advance_turn(t)
        return _resolve_after_pass_or_play(self, t, f"{t['names'].get(uid, uid)} bỏ lượt.", data, threadId, type)
    tokens = _tokenize_ranks(text)
    hand = t["hands"].get(uid, [])
    picked = pick_cards_from_hand(hand, tokens)
    if picked is None:
        return False, "Bạn không có đủ những lá đó trên tay (hoặc gõ sai cú pháp).", False
    chosen, remain = picked
    combo = classify_combo(chosen)
    if combo is None:
        return False, "Bộ bài không hợp lệ (không phải đơn/đôi/sám/sảnh/tứ quý/đôi thông đúng luật).", False
    if t["first_trick"] and uid == t["starter_uid"]:
        if ("3", "spade") not in chosen:
            return False, "Lượt đầu tiên của ván PHẢI đánh ra kèm con 3♠ (Ba Bích).", False
    table_combo = t["table_combo"]
    if not can_beat(combo, table_combo):
        return False, f"Bộ này không đè được bài trên bàn ({combo_to_text(table_combo) if table_combo else '(trống)'}).", False
    bonus_note = ""
    if combo["is_bomb"] and table_combo is not None:
        if is_all_twos(table_combo):
            times = _HEO_CHOP_PAIR if table_combo["type"] == "pair" else _HEO_CHOP_SINGLE
            owner = t.get("last_play_uid")
            if owner:
                _apply_bonus(t, owner, uid, times, "chặt heo")
                bonus_note = f"\n💥 {t['names'].get(uid, uid)} CHẶT HEO của {t['names'].get(owner, owner)}! (+{times}× cược)"
        elif table_combo["is_bomb"]:
            old_tier = _BOM_TIER.get(table_combo.get("bomb_tier"), 1)
            new_tier = _BOM_TIER.get(combo.get("bomb_tier"), 1)
            times = 1 if old_tier == new_tier else abs(new_tier - old_tier)
            owner = t.get("last_play_uid")
            if owner:
                _apply_bonus(t, owner, uid, times, "chặt bom")
                bonus_note = f"\n💣 {t['names'].get(uid, uid)} CHẶT BOM của {t['names'].get(owner, owner)}! (+{times}× cược)"
    t["hands"][uid] = remain
    combo["owner"] = uid
    t["table_combo"] = combo
    t["last_play_uid"] = uid
    t["passed_this_trick"] = set()
    t["first_trick"] = False
    action_msg = f"{t['names'].get(uid, uid)} đánh {combo_to_text(combo)}." + bonus_note
    if not remain:
        t["finish_order"].append(uid)
        _remove_from_rotation(t, uid)
        remaining_players = [s for s in t["seats"] if s not in t["finish_order"]]
        if len(remaining_players) <= 1:
            if remaining_players:
                t["finish_order"].append(remaining_players[0])
            return _settle_game(self, t, action_msg + f"\n🏁 {t['names'].get(uid, uid)} về NHẤT!", data, threadId, type)
        action_msg += f"\n🎉 {t['names'].get(uid, uid)} đã hết bài — về thứ {len(t['finish_order'])}!"
        return _resolve_after_pass_or_play(self, t, action_msg, data, threadId, type, just_played=True)
    _advance_turn(t)
    return _resolve_after_pass_or_play(self, t, action_msg, data, threadId, type, just_played=True)
def _resolve_after_pass_or_play(self, t, action_msg, data, threadId, type, just_played=False):
    active = [s for s in t["seats"] if s not in t["finish_order"]]
    others_passed = all(
        (uid == t["last_play_uid"] or uid in t["passed_this_trick"])
        for uid in active
    )
    if t["table_combo"] is not None and others_passed and len(active) > 1:
        winner = t["last_play_uid"]
        t["table_combo"] = None
        t["passed_this_trick"] = set()
        if winner in t["turn_order"]:
            t["turn_idx"] = t["turn_order"].index(winner)
        action_msg += f"\n👑 {t['names'].get(winner, winner)} thắng lượt, được ra bài mới (bàn trống)."
    cur = _current_uid(t)
    if cur is None:
        return _settle_game(self, t, action_msg, data, threadId, type)
    _send_table_image(self, t, data, threadId, type, center_mode="playing",
                       message=f"Đến lượt: {t['names'].get(cur, cur)}")
    _send_bold_black(self, action_msg + f"\n➡️ Đến lượt {t['names'].get(cur, cur)}.", data, threadId, type)
    return True, action_msg, False
def _card_penalty_multiplier(n_left):
    if n_left >= 13:
        return 3
    if n_left >= 10:
        return 2
    if n_left >= 5:
        return 1
    return 0
def _settle_game(self, t, action_msg, data, threadId, type):
    finish = t["finish_order"]
    base = t["base_bet"]
    nhat = finish[0] if finish else None
    lines = [action_msg, "", "🏁 VÁN KẾT THÚC!"]
    rank_names = ["Nhất", "Nhì", "Ba", "Bét"]
    for idx, uid in enumerate(finish):
        if idx == 0 or uid is None:
            continue
        mult = idx
        cards_left = len(t["hands"].get(uid, []))
        penalty = _card_penalty_multiplier(cards_left)
        heo_count = sum(1 for c in t["hands"].get(uid, []) if c[0] == "2")
        total_times = mult + penalty + heo_count
        amount = total_times * base
        if amount > 0 and nhat:
            add_balance(uid, -amount)
            add_balance(nhat, amount)
        rank_label = rank_names[idx] if idx < len(rank_names) else f"Hạng {idx+1}"
        extra = []
        if penalty:
            extra.append(f"phạt {cards_left} lá còn +{penalty}×")
        if heo_count:
            extra.append(f"thối {heo_count} heo +{heo_count}×")
        extra_txt = f" ({', '.join(extra)})" if extra else ""
        lines.append(f"• {rank_label}: {t['names'].get(uid, uid)} — trả {_format_num(amount)}{extra_txt}")
    if nhat:
        lines.append(f"\n👑 NHẤT: {t['names'].get(nhat, nhat)}!")
    if t["bonus_log"]:
        lines.append("\n📜 Chặt heo/chặt bom trong ván:")
        for f_uid, to_uid, amt, reason in t["bonus_log"]:
            lines.append(f"  • {t['names'].get(to_uid, to_uid)} {reason} {t['names'].get(f_uid, f_uid)}: +{_format_num(amt)}")
    _send_table_image(self, t, data, threadId, type, center_mode="playing", message="Ván kết thúc!")
    _send_bold_black(self, "\n".join(lines), data, threadId, type)
    t["status"] = "waiting"
    t["hands"] = {}
    t["table_combo"] = None
    _send_table_image(self, t, data, threadId, type, center_mode="lobby")
    return True, "settled", True
HELP_TEXT = (
    "🎉 HƯỚNG DẪN TIẾN LÊN MIỀN BẮC 🎉\n\n"
    "💰 CƯỢC mặc định 10 Nghìn. Thêm hậu tố k/m/b, vd: \".tlmb tao 10b\"\n\n"
    "📌 MỞ VÁN:\n"
    "• .tlmb tao [mức] — Mở phòng 2-4 người (thả ❤️ / gõ \"vào\")\n"
    "• .tlmb tao [mức] @tên — Mở phòng và tag người muốn rủ\n"
    "• .tlmb choi — Chủ phòng chia bài, bắt đầu · .tlmb huy — Huỷ bàn\n\n"
    "📌 TRONG VÁN (gõ thẳng theo HẠNG bài, không cần chỉ chất):\n"
    "• 3456 = sảnh · 44 = đôi 4 · 2 = 1 lá heo · 3333 = tứ quý 3\n"
    "• 334455 = đôi thông 3 đôi (3-4-5) · qka = sảnh Q-K-A\n"
    "• bo / pass — bỏ lượt · bai — xem lại bài (gửi riêng)\n\n"
    "📌 LUẬT NHANH:\n"
    "• Ai có 3♠ đi trước, lượt đầu bắt buộc có 3♠ trong bộ đánh ra\n"
    "• Sảnh ≥3 lá không được có con 2 · Đôi thông ≥3 đôi liên tiếp\n"
    "• Tứ quý / đôi thông là bomb, đè được mọi bộ thường\n"
    "• Về nhất không trả gì · Nhì/Ba/Bét trả theo hạng + phạt lá + thối heo"
)
def _cmd_size(self, data, userId, threadId, type, args):
    if not args or not args[0].strip().isdigit():
        _send_bold_black(self, "❌ Cú pháp: .tlmb size <số nguyên> (vd: .tlmb size 40)", data, threadId, type)
        return
    size = max(8, min(300, int(args[0].strip())))
    TL_FONT_SIZE[str(threadId)] = size
    _save_font_size_map(TL_FONT_SIZE)
    _send_bold_black(self, "✅ success done /-ok /-ok", data, threadId, type)
def _cmd_tao(self, data, userId, threadId, type, args):
    with _TABLES_LOCK:
        if _get_table(threadId):
            _send_bold_black(self, "⚠️ Nhóm này đã có 1 bàn Tiến Lên đang mở/diễn ra rồi!", data, threadId, type)
            return
        base_bet = DEFAULT_BASE_BET
        if args:
            parsed = _parse_amount(args[0])
            if parsed and parsed > 0:
                base_bet = parsed
        balance = get_balance(userId)
        if balance < base_bet:
            _send_bold_black(self, f"❌ Bạn không đủ tiền mở bàn mức {_format_num(base_bet)} VNĐ "
                                    f"(đang có {_format_num(balance)} VNĐ).", data, threadId, type)
            return
        host_name = _fetch_name(self, userId)
        t = _new_table(userId, host_name, threadId, base_bet)
        TL_TABLES[str(threadId)] = t
    mentions = extractUids(data)
    _send_table_image(self, t, data, threadId, type, center_mode="lobby")
    body = (f"@{host_name} vừa mở phòng Tiến Lên Miền Bắc!\n"
            f"💰 Mức cược: {_format_num(base_bet)} VNĐ\n"
            f"👤 1/{MAX_PLAYERS} người · thả ❤️ hoặc gõ \"vào\" để tham gia\n"
            f"▶️ Chủ gõ \".tlmb choi\" khi đủ người · \"huy\" để đóng phòng.")
    if mentions:
        body += "\n\n📣"
    _send_bold_black_no_reply(self, body, threadId, type, mention_uids=mentions)
def _cmd_choi(self, data, userId, threadId, type):
    t = _get_table(threadId)
    if not t:
        _send_bold_black(self, "❌ Nhóm này chưa có bàn Tiến Lên nào. Dùng '.tlmb tao [mức]' để mở.", data, threadId, type)
        return
    if str(userId) != t["host"]:
        _send_bold_black(self, "🚫 Chỉ Chủ phòng mới được bắt đầu ván!", data, threadId, type)
        return
    if t["status"] == "playing":
        _send_bold_black(self, "⚠️ Ván đang diễn ra rồi!", data, threadId, type)
        return
    if len(t["seats"]) < MIN_PLAYERS:
        _send_bold_black(self, f"❌ Cần ít nhất {MIN_PLAYERS} người ({len(t['seats'])}/{MIN_PLAYERS}).", data, threadId, type)
        return
    t["status"] = "playing"
    _start_hand(t)
    for uid in t["seats"]:
        _send_private_hand(self, t, uid)
    cur = _current_uid(t)
    _send_table_image(self, t, data, threadId, type, center_mode="playing",
                       message=f"Đến lượt: {t['names'].get(cur,'?')}")
    _send_bold_black(self, f"🎲 Ván mới bắt đầu! Đã chia bài riêng qua tin nhắn cho mỗi người.\n"
                            f"➡️ {t['names'].get(t['starter_uid'], '?')} có 3♠, phải đánh trước "
                            f"(bắt buộc có 3♠ trong bộ đầu tiên).", data, threadId, type)
def _cmd_huy(self, data, userId, threadId, type):
    t = _get_table(threadId)
    if not t:
        _send_bold_black(self, "❌ Nhóm này chưa có bàn Tiến Lên nào để huỷ.", data, threadId, type)
        return
    if str(userId) != t["host"]:
        _send_bold_black(self, "🚫 Chỉ Chủ phòng mới được huỷ bàn!", data, threadId, type)
        return
    if t["status"] == "playing":
        _send_bold_black(self, "⚠️ Ván đang diễn ra, không huỷ giữa chừng được — chơi cho xong đã.", data, threadId, type)
        return
    with _TABLES_LOCK:
        TL_TABLES.pop(str(threadId), None)
    _send_bold_black(self, "🛑 Đã huỷ bàn Tiến Lên.", data, threadId, type)
def tlmbCommand(self, message, data, userId, threadId, type):
    try:
        _install_hook(self)
    except Exception as e:
        try:
            logger.error(f"[tlmb] install hook trong tlmbCommand lỗi: {e}")
        except Exception:
            pass
    text = getattr(message, "text", None)
    if text is None:
        text = str(message)
    args = text.split()[1:]
    if not args or args[0].lower() == "help":
        _send_bold_black(self, HELP_TEXT, data, threadId, type)
        return
    sub = args[0].lower()
    rest = args[1:]
    if sub in ("tao", "tạo"):
        _cmd_tao(self, data, userId, threadId, type, rest)
    elif sub in ("choi", "chơi"):
        _cmd_choi(self, data, userId, threadId, type)
    elif sub in ("huy", "huỷ", "hủy"):
        _cmd_huy(self, data, userId, threadId, type)
    elif sub == "size":
        _cmd_size(self, data, userId, threadId, type, rest)
    else:
        _send_bold_black(self, "❓ Lệnh không hợp lệ. Gõ '.tlmb help' để xem hướng dẫn.", data, threadId, type)
JOIN_WORDS = {"vào", "vao"}
def _is_heart_reaction(icon):
    if icon is None:
        return False
    s = str(icon).strip().lower()
    if not s:
        return False
    hearts = ("❤", "❤️", "♥", "♥️", "💕", "💗", "💓", "💖", "💘", "💝",
              "heart", "like", "/-heart", "/-ok", "emoji_like", "react_heart")
    if s in hearts or any(h in s for h in hearts):
        return True
    return s in ("1", "75", "3")
def _extract_reaction_icon_and_target(data):
    try:
        candidates = []
        if data is not None:
            candidates.append(data)
            for attr in ("content", "msg", "message", "data", "react", "reaction"):
                try:
                    v = getattr(data, attr, None)
                    if v is not None:
                        candidates.append(v)
                except Exception:
                    pass
                if isinstance(data, dict) and attr in data:
                    candidates.append(data[attr])
        icon, rmsg = None, None
        for c in candidates:
            if c is None:
                continue
            if isinstance(c, str):
                try:
                    c = json.loads(c)
                except Exception:
                    if _is_heart_reaction(c):
                        return c, None
                    continue
            if not isinstance(c, dict):
                try:
                    c = {k: getattr(c, k) for k in dir(c) if not k.startswith("_")}
                except Exception:
                    continue
            if not isinstance(c, dict):
                continue
            for k in ("rIcon", "icon", "r_icon", "reactIcon", "reaction", "emoji", "rType", "type"):
                if k in c and c[k] is not None:
                    icon = c[k]
                    break
            if icon is not None:
                return icon, rmsg
        return icon, rmsg
    except Exception:
        return None, None
def _try_join(self, t, uid, data, threadId, type):
    uid = str(uid)
    if uid in t["seats"]:
        return
    if t["status"] != "waiting":
        _send_bold_black(self, "⚠️ Ván đang diễn ra, đợi ván sau hãy vào nhé!", data, threadId, type)
        return
    if len(t["seats"]) >= MAX_PLAYERS:
        _send_bold_black(self, f"⚠️ Bàn đã đủ người ({MAX_PLAYERS}/{MAX_PLAYERS})!", data, threadId, type)
        return
    balance = get_balance(uid)
    if balance < t["base_bet"]:
        name = _fetch_name(self, uid)
        _send_bold_black(self, f"@{name} không đủ tiền tham gia (cần {_format_num(t['base_bet'])} VNĐ, "
                                f"đang có {_format_num(balance)} VNĐ).", data, threadId, type)
        return
    name = _fetch_name(self, uid)
    t["seats"].append(uid)
    t["names"][uid] = name
    _send_table_image(self, t, data, threadId, type, center_mode="lobby")
    _send_bold_black(self, f"✅ @{name} đã vào bàn ({len(t['seats'])}/{MAX_PLAYERS}).", data, threadId, type)
def _handle_ingame_text(self, t, uid, data, threadId, type, raw_text):
    uid = str(uid)
    text_s = raw_text.strip().lower()
    if not text_s:
        return False
    if text_s in ("bai", "bài"):
        if uid not in t["seats"] or t["status"] != "playing":
            return False
        _send_private_hand(self, t, uid)
        return True
    if t["status"] != "playing":
        return False
    if _current_uid(t) != uid:
        return False
    if text_s not in ("bo", "bỏ", "pass", "qua") and not _tokenize_ranks(text_s):
        return False
    ok, msg, _ = _process_play(self, t, uid, text_s, data, threadId, type)
    if not ok:
        _send_bold_black(self, f"❌ {msg}", data, threadId, type)
    return True
def _tlmb_message_hook(self, mid, userId, message, data, threadId, type):
    try:
        t = _get_table(threadId)
        if not t:
            return False
        text = message if isinstance(message, str) else getattr(message, "text", "") or ""
        text_s = (text or "").strip().lower()
        if text_s in JOIN_WORDS:
            _try_join(self, t, userId, data, threadId, type)
            return True
        prefix = getattr(self, "prefix", None) or "/"
        if text and not str(text).startswith(prefix):
            if _handle_ingame_text(self, t, userId, data, threadId, type, text):
                return True
        if t.get("status") == "waiting":
            msg_type_real = str(getattr(data, "msgType", "") or "")
            if msg_type_real == "chat.reaction":
                ric = getattr(message, "rIcon", None)
                if ric is None and isinstance(message, dict):
                    ric = message.get("rIcon")
                if _is_heart_reaction(ric):
                    _try_join(self, t, userId, data, threadId, type)
                    return True
            icon, _target = _extract_reaction_icon_and_target(data)
            msg_type = getattr(data, "msgType", None) or getattr(data, "type", None)
            if _is_heart_reaction(icon) or (not text_s and str(msg_type) in ("612", "reaction", "react", "chat.reaction")):
                _try_join(self, t, userId, data, threadId, type)
                return True
            raw = getattr(data, "content", None)
            if isinstance(raw, str) and _is_heart_reaction(raw):
                _try_join(self, t, userId, data, threadId, type)
                return True
        return False
    except Exception as e:
        logger.error(f"[tlmb] Lỗi trong message hook: {e}")
        return False
def _tlmb_intercept(self, message, data, userId, threadId, type):
    try:
        return bool(_tlmb_message_hook(self, None, userId, message, data, threadId, type))
    except Exception as e:
        logger.error(f"[tlmb] intercept lỗi: {e}")
        return False
def _install_hook(self):
    current = getattr(self, "onMessage", None)
    if current is not None:
        if getattr(current, "_is_tlmb_hook", False):
            return
        original_on = getattr(current, "_tlmb_true_original", current)
        def wrapped_on(mid=None, userId=None, message=None, data=None, threadId=None, type=ThreadType.USER):
            try:
                _tlmb_message_hook(self, mid, userId, message, data, threadId, type)
            except Exception as e:
                logger.error(f"[tlmb] wrapped onMessage lỗi: {e}")
            return original_on(mid=mid, userId=userId, message=message, data=data, threadId=threadId, type=type)
        wrapped_on._is_tlmb_hook = True
        wrapped_on._tlmb_true_original = original_on
        self.onMessage = wrapped_on
        self._tlmbHookInstalled = True
        logger.info("[tlmb] Đã gắn hook qua onMessage (vào/đánh bài/bo/bai + reaction tim).")
        return
    ml = getattr(self, "messageListener", None)
    if ml is None:
        logger.error("[tlmb] Không tìm thấy onMessage lẫn messageListener trên bot — hook không gắn được")
        return
    if getattr(ml, "_is_tlmb_hook", False):
        return
    original_messageListener = ml
    def wrapped_messageListener(mid=None, userId=None, message=None, data=None, threadId=None, type=ThreadType.USER):
        try:
            _tlmb_message_hook(self, mid, userId, message, data, threadId, type)
        except Exception as e:
            logger.error(f"[tlmb] wrapped_messageListener lỗi: {e}")
        return original_messageListener(mid=mid, userId=userId, message=message, data=data, threadId=threadId, type=type)
    wrapped_messageListener._is_tlmb_hook = True
    self.messageListener = wrapped_messageListener
    self._tlmbHookInstalled = True
    logger.info("[tlmb] Đã gắn hook messageListener (fallback) (vào/đánh bài/bo/bai + reaction tim).")
dependencies = {
    "name": "tlmb",
    "permission": 0,
    "cooldown": 2,
    "description": "Tiến Lên Miền Bắc - thả tim vào bàn, đánh bài theo lượt",
    "alias": ["tienlen"],
    "onLoad": _install_hook,
    "intercept": _tlmb_intercept,
    "main": tlmbCommand,
}