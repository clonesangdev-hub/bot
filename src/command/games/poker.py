import os
import re
import json
import time
import random
import threading
from io import BytesIO
from collections import Counter
from itertools import combinations
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from app.core.index import *
MONEY_FILE = "data/money/money.json"
POKER_CACHE_DIR = "modules/cache/poker"
DEFAULT_BASE_BET = 10_000
MIN_BALANCE_TO_PLAY = 1_000_000
MIN_PLAYERS = 2
MAX_PLAYERS = 6
os.makedirs(POKER_CACHE_DIR, exist_ok=True)
_money_lock = threading.Lock()
def _load_money():
    with _money_lock:
        try:
            if os.path.exists(MONEY_FILE):
                with open(MONEY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"[poker] Lỗi đọc {MONEY_FILE}: {e}")
        return {}
def _save_money(data):
    with _money_lock:
        try:
            os.makedirs(os.path.dirname(MONEY_FILE), exist_ok=True)
            with open(MONEY_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"[poker] Lỗi ghi {MONEY_FILE}: {e}")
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
        s = f"{v:.2f}".rstrip("0").rstrip(".")
        return f"{s}nT"
    if n >= 1_000_000_000:
        v = n / 1_000_000_000
        s = f"{v:.2f}".rstrip("0").rstrip(".")
        return f"{s}T"
    if n >= 1_000_000:
        v = n / 1_000_000
        s = f"{v:.1f}".rstrip("0").rstrip(".")
        return f"{s}M"
    if n >= 1_000:
        v = n / 1_000
        s = f"{v:.1f}".rstrip("0").rstrip(".")
        return f"{s}K"
    return str(n)
def _parse_amount(text):
    text = text.strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)([kmb]?)$", text)
    if not m:
        return None
    num = float(m.group(1))
    suf = m.group(2)
    mult = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000, "": 1}[suf]
    return int(num * mult)
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}
SUITS = ["spade", "heart", "club", "diamond"]
SUIT_ICONS = {"spade": "♠", "heart": "♥", "club": "♣", "diamond": "♦"}
SUIT_COLOR = {"spade": (235, 235, 235), "club": (235, 235, 235),
              "heart": (235, 90, 100), "diamond": (235, 90, 100)}
HAND_NAMES = {
    8: "Thùng phá sảnh", 7: "Tứ quý", 6: "Cù lũ", 5: "Thùng",
    4: "Sảnh", 3: "Sám cô", 2: "Thú đôi", 1: "Một đôi", 0: "Mậu thầu",
}
def new_deck():
    deck = [(r, s) for r in RANKS for s in SUITS]
    random.shuffle(deck)
    return deck
def _evaluate_5(cards):
    ranks = sorted([RANK_VALUE[c[0]] for c in cards], reverse=True)
    suits = [c[1] for c in cards]
    is_flush = len(set(suits)) == 1
    uniq = sorted(set(ranks), reverse=True)
    is_straight = False
    straight_high = None
    if len(uniq) == 5 and uniq[0] - uniq[4] == 4:
        is_straight = True
        straight_high = uniq[0]
    elif set([14, 2, 3, 4, 5]).issubset(set(ranks)):
        is_straight = True
        straight_high = 5
    cnt = Counter(ranks)
    groups = sorted(cnt.items(), key=lambda x: (x[1], x[0]), reverse=True)
    counts = [g[1] for g in groups]
    ordered_ranks = [g[0] for g in groups]
    if is_straight and is_flush:
        return (8, straight_high)
    if counts[0] == 4:
        return (7, ordered_ranks[0], ordered_ranks[1])
    if counts[0] == 3 and counts[1] == 2:
        return (6, ordered_ranks[0], ordered_ranks[1])
    if is_flush:
        return (5,) + tuple(ranks)
    if is_straight:
        return (4, straight_high)
    if counts[0] == 3:
        return (3, ordered_ranks[0]) + tuple(ordered_ranks[1:])
    if counts[0] == 2 and counts[1] == 2:
        return (2, ordered_ranks[0], ordered_ranks[1], ordered_ranks[2])
    if counts[0] == 2:
        return (1, ordered_ranks[0]) + tuple(ordered_ranks[1:])
    return (0,) + tuple(ranks)
def best_hand(cards):
    best_val, best_combo = None, None
    for combo in combinations(cards, 5):
        val = _evaluate_5(list(combo))
        if best_val is None or val > best_val:
            best_val, best_combo = val, combo
    return best_val, best_combo
def hand_name(value_tuple):
    return HAND_NAMES.get(value_tuple[0], "?")
def compute_side_pots(committed, folded):
    levels = sorted(set(v for v in committed.values() if v > 0))
    pots = []
    prev = 0
    for level in levels:
        contributors = [uid for uid, amt in committed.items() if amt >= level]
        layer = (level - prev) * len(contributors)
        if layer > 0:
            eligible = [uid for uid in contributors if uid not in folded]
            pots.append((layer, eligible))
        prev = level
    return pots
def distribute_pots(pots, hand_values, seat_order):
    payouts = {}
    for amount, eligible in pots:
        if not eligible:
            continue
        best = max(hand_values[uid] for uid in eligible)
        winners = [uid for uid in eligible if hand_values[uid] == best]
        share = amount // len(winners)
        remainder = amount - share * len(winners)
        winners_sorted = [u for u in seat_order if u in winners]
        for i, uid in enumerate(winners_sorted):
            payouts[uid] = payouts.get(uid, 0) + share + (remainder if i == 0 else 0)
    return payouts
POKER_TABLES = {}
_TABLES_LOCK = threading.RLock()
POKER_FONT_SIZE_FILE = "data/poker/font_size.json"
def _load_font_size_map():
    try:
        if os.path.exists(POKER_FONT_SIZE_FILE):
            with open(POKER_FONT_SIZE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"[poker] Lỗi đọc {POKER_FONT_SIZE_FILE}: {e}")
    return {}
def _save_font_size_map(m):
    try:
        os.makedirs(os.path.dirname(POKER_FONT_SIZE_FILE), exist_ok=True)
        with open(POKER_FONT_SIZE_FILE, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error(f"[poker] Lỗi ghi {POKER_FONT_SIZE_FILE}: {e}")
POKER_FONT_SIZE = _load_font_size_map()
def _new_table(host_uid, host_name, thread_id, base_bet):
    return {
        "host": str(host_uid),
        "thread_id": str(thread_id),
        "base_bet": int(base_bet),
        "status": "waiting",
        "seats": [str(host_uid)],
        "names": {str(host_uid): host_name},
        "stacks": {str(host_uid): int(base_bet)},
        "created_at": time.time(),
        "deck": [], "hole": {}, "community": [],
        "committed": {}, "total_committed": {}, "folded": set(), "all_in": set(),
        "current_bet": 0, "pot": 0,
        "turn_idx": 0, "turn_order": [], "stage": None,
        "last_raiser": None, "acted": set(),
        "dealer_idx": 0,
        "last_table_img": None,
        "last_table_msg": None,
    }
def _get_table(thread_id):
    with _TABLES_LOCK:
        return POKER_TABLES.get(str(thread_id))
def _seat_label(t, uid, host_uid):
    return {
        "name": t["names"].get(uid, uid),
        "stack_text": _format_stack(t["stacks"].get(uid, 0)),
        "is_host": uid == host_uid,
        "tag": "Chủ phòng" if uid == host_uid else None,
    }
FONT_BOLD = "assets/fonts/BeVietnamPro-Bold.ttf"
FONT_REG = "assets/fonts/BeVietnamPro-Regular.ttf"
W, H = 1520, 976
SEAT_BOXES = [
    (230, 118, 610, 236),
    (910, 118, 1290, 236),
    (14, 445, 262, 540),
    (1258, 445, 1506, 540),
    (230, 820, 610, 940),
    (910, 820, 1290, 940),
]
def _poker_font_dirs():
    dirs = ["assets/fonts"]
    try:
        import os as _os
        _here = _os.path.dirname(_os.path.abspath(__file__))
        dirs += [
            _os.path.join(_here, "..", "..", "assets", "fonts"),
            _os.path.join(_here, "assets", "fonts"),
        ]
    except Exception:
        pass
    dirs += [
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu",
        "/data/data/com.termux/files/usr/share/fonts/truetype",
        "/system/fonts",
        "/system/product/fonts",
        "/data/fonts/files",
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/freefont",
        "/usr/share/fonts/truetype/liberation",
        "/usr/share/fonts/truetype/google-fonts",
        "/usr/share/fonts/truetype",
    ]
    return dirs
_POKER_FONT_DIRS = _poker_font_dirs()
_POKER_FONT_CACHE = {}
_POKER_BOLD_NAMES = [
    "BeVietnamPro-Bold.ttf", "BeVietnamPro-SemiBold.ttf",
    "DejaVuSans-Bold.ttf",
    "Roboto-Bold.ttf", "Roboto-Medium.ttf",
    "NotoSans-Bold.ttf", "DroidSans-Bold.ttf",
    "FreeSansBold.ttf", "LiberationSans-Bold.ttf",
]
_POKER_REG_NAMES = [
    "BeVietnamPro-Regular.ttf", "BeVietnamPro-Light.ttf",
    "DejaVuSans.ttf",
    "Roboto-Regular.ttf", "NotoSans-Regular.ttf", "DroidSans.ttf",
    "FreeSans.ttf", "LiberationSans-Regular.ttf",
]
def _scan_poker_font(names):
    for d in _POKER_FONT_DIRS:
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
_PK_RESOLVED_BOLD = _scan_poker_font(_POKER_BOLD_NAMES)
_PK_RESOLVED_REG  = _scan_poker_font(_POKER_REG_NAMES)
if _PK_RESOLVED_BOLD:
    FONT_BOLD = _PK_RESOLVED_BOLD
if _PK_RESOLVED_REG:
    FONT_REG = _PK_RESOLVED_REG
def _font(path, size):
    key = (path, size)
    if key in _POKER_FONT_CACHE:
        return _POKER_FONT_CACHE[key]
    if path and os.path.isfile(path):
        try:
            f = ImageFont.truetype(path, size)
            _POKER_FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    fname = os.path.basename(path) if path else ""
    if fname:
        for d in _POKER_FONT_DIRS:
            try:
                p = os.path.join(d, fname)
                if os.path.isfile(p):
                    f = ImageFont.truetype(p, size)
                    _POKER_FONT_CACHE[key] = f
                    return f
            except Exception:
                continue
    fb = _PK_RESOLVED_BOLD if "bold" in (path or "").lower() else _PK_RESOLVED_REG
    if fb and os.path.isfile(fb):
        try:
            f = ImageFont.truetype(fb, size)
            _POKER_FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    try:
        f = ImageFont.load_default(size=size)
        _POKER_FONT_CACHE[key] = f
        return f
    except TypeError:
        pass
    f = ImageFont.load_default()
    _POKER_FONT_CACHE[key] = f
    return f
def _text_center(draw, cx, y, text, font_obj, fill):
    bbox = draw.textbbox((0, 0), text, font=font_obj)
    w = bbox[2] - bbox[0]
    draw.text((cx - w / 2, y), text, font=font_obj, fill=fill)
    return w
def _radial_bg(w, h):
    import math
    try:
        import numpy as np
        cx, cy = w * 0.5, h * 0.42
        maxd = math.hypot(max(cx, w - cx), max(cy, h - cy))
        xs = np.arange(w, dtype=np.float32)
        ys = np.arange(h, dtype=np.float32)
        XX, YY = np.meshgrid(xs, ys)
        d = np.minimum(1.0, np.hypot(XX - cx, YY - cy) / maxd)
        top  = np.array([22, 42, 30], dtype=np.float32)
        edge = np.array([10, 18, 14], dtype=np.float32)
        base = (top + (edge - top) * d[:, :, None]).astype(np.float32)
        rng  = np.random.default_rng(7)
        noise = rng.integers(-6, 7, size=(h, w, 1), dtype=np.int16)
        arr = np.clip(base + noise, 0, 255).astype(np.uint8)
        return Image.fromarray(arr, "RGB").convert("RGBA")
    except ImportError:
        img = Image.new("RGB", (w, h))
        cx2, cy2 = w * 0.5, h * 0.42
        maxd2 = math.hypot(max(cx2, w - cx2), max(cy2, h - cy2))
        top2, edge2 = (22, 42, 30), (10, 18, 14)
        px = img.load()
        for yb in range(0, h, 4):
            for xb in range(0, w, 4):
                d2 = min(1.0, math.hypot(xb - cx2, yb - cy2) / maxd2)
                c = tuple(int(top2[i] + (edge2[i] - top2[i]) * d2) for i in range(3))
                for yy in range(yb, min(yb + 4, h)):
                    for xx in range(xb, min(xb + 4, w)):
                        px[xx, yy] = c
        return img.convert("RGBA")
def _draw_suit_shape(draw, suit, cx, cy, size, color):
    import math
    s = float(size) / 2.0
    if suit == "heart":
        r = s * 0.52
        draw.ellipse([cx - s * 0.02 - 2 * r, cy - s * 0.55,
                      cx - s * 0.02, cy - s * 0.55 + 2 * r], fill=color)
        draw.ellipse([cx + s * 0.02, cy - s * 0.55,
                      cx + s * 0.02 + 2 * r, cy - s * 0.55 + 2 * r], fill=color)
        draw.polygon([
            (cx - s * 0.98, cy - s * 0.08),
            (cx + s * 0.98, cy - s * 0.08),
            (cx, cy + s * 1.05),
        ], fill=color)
    elif suit == "diamond":
        draw.polygon([
            (cx, cy - s * 1.12),
            (cx + s * 0.68, cy),
            (cx, cy + s * 1.12),
            (cx - s * 0.68, cy),
        ], fill=color)
    elif suit == "spade":
        r = s * 0.50
        draw.ellipse([cx - s * 0.98, cy - s * 0.15,
                      cx - s * 0.98 + 2 * r, cy - s * 0.15 + 2 * r], fill=color)
        draw.ellipse([cx + s * 0.98 - 2 * r, cy - s * 0.15,
                      cx + s * 0.98, cy - s * 0.15 + 2 * r], fill=color)
        draw.polygon([
            (cx - s * 0.98, cy + s * 0.30),
            (cx + s * 0.98, cy + s * 0.30),
            (cx, cy - s * 1.10),
        ], fill=color)
        draw.polygon([
            (cx - s * 0.12, cy + s * 0.25),
            (cx + s * 0.12, cy + s * 0.25),
            (cx + s * 0.38, cy + s * 1.08),
            (cx - s * 0.38, cy + s * 1.08),
        ], fill=color)
    elif suit == "club":
        r = s * 0.38
        positions = (
            (0.0, -s * 0.52),
            (-s * 0.50, s * 0.18),
            (s * 0.50, s * 0.18),
        )
        for ox, oy in positions:
            draw.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r], fill=color)
        draw.ellipse([cx - r * 0.45, cy - r * 0.05, cx + r * 0.45, cy + r * 0.95], fill=color)
        draw.polygon([
            (cx - s * 0.11, cy + s * 0.22),
            (cx + s * 0.11, cy + s * 0.22),
            (cx + s * 0.36, cy + s * 1.08),
            (cx - s * 0.36, cy + s * 1.08),
        ], fill=color)
def _draw_corner_suit(img, suit, cx, cy, size, alpha=85):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if suit in ("spade", "club"):
        color = (50, 58, 54, alpha)
    else:
        color = (115, 32, 40, alpha)
    _draw_suit_shape(d, suit, cx, cy, int(size), color)
    img.alpha_composite(layer)
def _draw_crown(draw, cx, cy, size, color=(216, 168, 76, 255)):
    s = size / 2.0
    draw.polygon([
        (cx - s, cy + s * 0.55),
        (cx + s, cy + s * 0.55),
        (cx + s * 0.85, cy + s * 0.15),
        (cx - s * 0.85, cy + s * 0.15),
    ], fill=color)
    draw.polygon([(cx - s * 0.85, cy + s * 0.15), (cx - s * 0.55, cy - s * 0.7), (cx - s * 0.25, cy + s * 0.15)], fill=color)
    draw.polygon([(cx - s * 0.30, cy + s * 0.15), (cx, cy - s * 0.95), (cx + s * 0.30, cy + s * 0.15)], fill=color)
    draw.polygon([(cx + s * 0.25, cy + s * 0.15), (cx + s * 0.55, cy - s * 0.7), (cx + s * 0.85, cy + s * 0.15)], fill=color)
    draw.ellipse([cx - s * 0.12, cy - s * 1.05, cx + s * 0.12, cy - s * 0.80], fill=color)
def _draw_coin(draw, cx, cy, size, color=(216, 168, 76, 255)):
    r = size / 2.0
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    inner = (max(0, color[0] - 40), max(0, color[1] - 40), max(0, color[2] - 30), color[3] if len(color) > 3 else 255)
    draw.ellipse([cx - r * 0.65, cy - r * 0.65, cx + r * 0.65, cy + r * 0.65], outline=inner, width=max(1, int(r * 0.15)))
def _draw_small_heart(draw, cx, cy, size, color=(235, 70, 90)):
    s = size / 2.0
    r = s * 0.55
    draw.ellipse([cx - s * 0.95, cy - s * 0.55, cx - s * 0.95 + 2 * r, cy - s * 0.55 + 2 * r], fill=color)
    draw.ellipse([cx + s * 0.95 - 2 * r, cy - s * 0.55, cx + s * 0.95, cy - s * 0.55 + 2 * r], fill=color)
    draw.polygon([
        (cx - s * 0.95, cy - s * 0.05),
        (cx + s * 0.95, cy - s * 0.05),
        (cx, cy + s * 0.95),
    ], fill=color)
def _dashed_rounded_rect(draw, box, radius=18, dash=10, gap=7, color=(90, 100, 95, 160), width=2):
    import math
    x0, y0, x1, y1 = box
    segs = [((x0 + radius, y0), (x1 - radius, y0)), ((x1, y0 + radius), (x1, y1 - radius)),
            ((x1 - radius, y1), (x0 + radius, y1)), ((x0, y1 - radius), (x0, y0 + radius))]
    for (sx, sy), (ex, ey) in segs:
        length = math.hypot(ex - sx, ey - sy)
        n = max(1, int(length // (dash + gap))) if length else 0
        for i in range(n + 1):
            t0 = i * (dash + gap) / length if length else 0
            if t0 >= 1.0:
                break
            t1 = min(1.0, t0 + dash / length if length else 0)
            draw.line([(sx + (ex - sx) * t0, sy + (ey - sy) * t0),
                       (sx + (ex - sx) * t1, sy + (ey - sy) * t1)], fill=color, width=width)
    draw.arc([x0, y0, x0 + radius * 2, y0 + radius * 2], 180, 270, fill=color, width=width)
    draw.arc([x1 - radius * 2, y0, x1, y0 + radius * 2], 270, 360, fill=color, width=width)
    draw.arc([x1 - radius * 2, y1 - radius * 2, x1, y1], 0, 90, fill=color, width=width)
    draw.arc([x0, y1 - radius * 2, x0 + radius * 2, y1], 90, 180, fill=color, width=width)
def _circle_avatar(avatar_img, size):
    if avatar_img is None:
        av = Image.new("RGBA", (size, size), (60, 65, 70, 255))
    else:
        av = avatar_img.convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(av, (0, 0), mask)
    return out, mask
def _draw_empty_seat(img, box, compact=False):
    draw = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    _dashed_rounded_rect(draw, box, radius=20, color=(100, 110, 105, 150), width=2)
    r = 24 if compact else 34
    ccx, ccy = x0 + 22 + r, (y0 + y1) / 2
    draw.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], outline=(110, 120, 115, 180), width=2)
    f_label = _font(FONT_BOLD, 15 if compact else 20)
    label = "Trống · thả tim"
    tx = ccx + r + (10 if compact else 18)
    draw.text((tx, ccy), label, font=f_label, fill=(150, 158, 152), anchor="lm")
def _draw_occupied_seat(img, box, name, stack_text, is_host, avatar_img=None, tag=None, compact=False):
    x0, y0, x1, y1 = box
    gold = (216, 168, 76)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(box, radius=20, fill=(30, 24, 12, 235), outline=gold + (255,), width=2)
    img.alpha_composite(layer)
    draw = ImageDraw.Draw(img)
    r = 24 if compact else 34
    ccx, ccy = x0 + 22 + r, (y0 + y1) / 2
    av, mask = _circle_avatar(avatar_img, r * 2)
    img.paste(av, (int(ccx - r), int(ccy - r)), mask)
    draw.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], outline=gold, width=3)
    f_name = _font(FONT_BOLD, 18 if compact else 26)
    f_tag = _font(FONT_BOLD, 15 if compact else 20)
    tx = ccx + r + (12 if compact else 22)
    max_chars = 10 if compact else 16
    name_disp = name if len(name) <= max_chars else name[:max_chars - 1] + "…"
    name_y = y0 + (16 if compact else 28)
    if is_host:
        _draw_crown(draw, tx + 10, name_y + (10 if compact else 14), 16 if compact else 20)
        draw.text((tx + (26 if compact else 32), name_y), name_disp, font=f_name, fill=(255, 236, 200))
    else:
        draw.text((tx, name_y), name_disp, font=f_name, fill=(255, 236, 200))
    pill_y = y0 + (46 if compact else 66)
    ph = 26 if compact else 34
    try:
        num_w = draw.textlength(stack_text, font=f_tag)
    except Exception:
        num_w = len(stack_text) * 10
    coin_r = 7 if compact else 9
    pad_x = 10 if compact else 14
    stack_w = pad_x + coin_r * 2 + 6 + num_w + pad_x
    draw.rounded_rectangle([tx, pill_y, tx + stack_w, pill_y + ph], radius=ph // 2,
                            fill=(50, 40, 18, 255), outline=gold, width=1)
    _draw_coin(draw, tx + pad_x + coin_r, pill_y + ph / 2, coin_r * 2, color=gold + (255,))
    draw.text((tx + pad_x + coin_r * 2 + 6, pill_y + ph / 2), stack_text, font=f_tag, fill=gold, anchor="lm")
    if tag and not compact:
        tag_x = tx + stack_w + 12
        tag_w = draw.textlength(tag, font=f_tag) + 36
        draw.rounded_rectangle([tag_x, pill_y, tag_x + tag_w, pill_y + ph], radius=ph // 2,
                                fill=(50, 40, 18, 255), outline=gold, width=1)
        draw.text((tag_x + 18, pill_y + ph / 2), tag, font=f_tag, fill=gold, anchor="lm")
def _paste_card(img, card, x, y, w, h):
    rank, suit = card
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, w, h], radius=10, fill=(250, 250, 248, 255))
    color = SUIT_COLOR["heart"] if suit in ("heart", "diamond") else (30, 30, 34)
    f_rank = _font(FONT_BOLD, 26)
    d.text((8, 6), rank, font=f_rank, fill=color)
    _draw_suit_shape(d, suit, w / 2, h / 2 + 4, min(w, h) * 0.55, color)
    img.alpha_composite(layer, (int(x), int(y)))
def render_poker_table(t, out_path, avatars=None, center_mode="lobby", message=""):
    avatars = avatars or {}
    img = _radial_bg(W, H)
    _draw_corner_suit(img, "spade",   140, 150, 260, alpha=38)
    _draw_corner_suit(img, "heart",   W - 140, 140, 250, alpha=36)
    _draw_corner_suit(img, "club",    140, H - 140, 250, alpha=38)
    _draw_corner_suit(img, "diamond", W - 135, H - 135, 245, alpha=36)
    draw = ImageDraw.Draw(img)
    _title_size = POKER_FONT_SIZE.get(str(t.get("thread_id", "")), 46)
    f_title = _font(FONT_BOLD, _title_size)
    _icon_size = max(20, int(_title_size * 0.65))
    f_icon = _font(FONT_BOLD, _icon_size)
    title_text = "POKER XÌ TỐ"
    title_w = draw.textlength(title_text, font=f_title)
    cx = W / 2
    draw.text((cx - title_w / 2, 30), title_text, font=f_title, fill=(245, 240, 225))
    _isz = max(22, int(_title_size * 0.52))
    _iy  = int(36 + _title_size * 0.38)
    _lx  = int(cx - title_w / 2)
    _rx  = int(cx + title_w / 2)
    _draw_corner_suit(img, "heart",   _lx - 72, _iy, _isz, alpha=220)
    _draw_corner_suit(img, "spade",   _lx - 38, _iy, _isz, alpha=220)
    _draw_corner_suit(img, "club",    _rx + 22, _iy, _isz, alpha=220)
    _draw_corner_suit(img, "diamond", _rx + 55, _iy, _isz, alpha=220)
    host = t["host"]
    for i, box in enumerate(SEAT_BOXES):
        compact = i in (2, 3)
        uid = t["seats"][i] if i < len(t["seats"]) else None
        if uid:
            info = _seat_label(t, uid, host)
            _draw_occupied_seat(img, box, info["name"], info["stack_text"], info["is_host"],
                                 avatars.get(uid), info["tag"], compact=compact)
        else:
            _draw_empty_seat(img, box, compact=compact)
    table_box = (295, 258, 1225, 730)
    tx0, ty0, tx1, ty1 = table_box
    import math
    for i, off in enumerate([18, 12, 7, 3]):
        alpha = [35, 55, 75, 95][i]
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle(
            (tx0 - 24 + off, ty0 - 24 + off, tx1 + 24 + off, ty1 + 24 + off),
            radius=112, fill=(0, 0, 0, alpha))
        shadow = shadow.filter(ImageFilter.GaussianBlur(off * 1.5))
        img.alpha_composite(shadow)
    outer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(outer)
    od.rounded_rectangle((tx0 - 24, ty0 - 24, tx1 + 24, ty1 + 24), radius=110,
                          fill=(12, 18, 15, 240))
    img.alpha_composite(outer)
    fw, fh = tx1 - tx0, ty1 - ty0
    fcx, fcy = fw / 2, fh / 2
    maxd_f = math.hypot(fcx, fcy)
    try:
        import numpy as np
        xs_f = np.arange(fw, dtype=np.float32)
        ys_f = np.arange(fh, dtype=np.float32)
        XX_f, YY_f = np.meshgrid(xs_f, ys_f)
        d_f = np.minimum(1.0, np.hypot(XX_f - fcx, YY_f - fcy) / maxd_f)
        ft = np.array([38, 105, 68], dtype=np.float32)
        fe = np.array([14,  48, 32], dtype=np.float32)
        base_f = (ft + (fe - ft) * d_f[:, :, None]).astype(np.float32)
        rng_f  = np.random.default_rng(13)
        noise_f = rng_f.integers(-8, 9, size=(fh, fw, 1), dtype=np.int16)
        arr_f = np.clip(base_f + noise_f, 0, 255).astype(np.uint8)
        felt = Image.fromarray(arr_f, "RGB").convert("RGBA")
    except ImportError:
        felt = Image.new("RGBA", (fw, fh), (38, 105, 68, 255))
    fmask = Image.new("L", (fw, fh), 0)
    ImageDraw.Draw(fmask).rounded_rectangle((0, 0, fw, fh), radius=90, fill=255)
    felt.putalpha(fmask)
    img.paste(felt, (tx0, ty0), felt)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(table_box, radius=90, outline=(60, 85, 70, 80), width=2)
    center_y = (ty0 + ty1) / 2
    if center_mode == "lobby":
        f_msg = _font(FONT_BOLD, 40)
        f_sub = _font(FONT_REG, 24)
        left, right = "Thả ", " để vào bàn"
        w_left = draw.textlength(left, font=f_msg)
        w_right = draw.textlength(right, font=f_msg)
        heart_gap = 36
        total_w = w_left + heart_gap + w_right
        x = cx - total_w / 2
        y = center_y - 40
        draw.text((x, y), left, font=f_msg, fill=(245, 200, 90))
        _draw_small_heart(draw, x + w_left + heart_gap / 2, y + 22, 28, color=(235, 70, 90, 255))
        draw.text((x + w_left + heart_gap, y), right, font=f_msg, fill=(245, 200, 90))
        joined = len(t["seats"])
        _text_center(draw, cx, center_y + 18, f"{joined}/{MAX_PLAYERS} đã vào", f_sub, (210, 214, 208))
    else:
        cards = t.get("community", [])
        f_pot = _font(FONT_BOLD, 30)
        _text_center(draw, cx, ty0 + 24, f"Pot: {_format_stack(t.get('pot', 0))}", f_pot, (255, 224, 130))
        card_w, card_h, gap = 78, 108, 14
        total_w = 5 * card_w + 4 * gap
        start_x = cx - total_w / 2
        for i in range(5):
            cxp = start_x + i * (card_w + gap)
            cyp = center_y - card_h / 2 + 15
            if i < len(cards):
                _paste_card(img, cards[i], cxp, cyp, card_w, card_h)
            else:
                d2 = ImageDraw.Draw(img)
                d2.rounded_rectangle([cxp, cyp, cxp + card_w, cyp + card_h], radius=10,
                                      outline=(120, 130, 124, 140), width=2)
        draw = ImageDraw.Draw(img)
        if message:
            f_msg2 = _font(FONT_BOLD, 22)
            _text_center(draw, cx, ty1 - 46, message, f_msg2, (230, 230, 220))
    img.convert("RGB").save(out_path, "JPEG", quality=93)
    return out_path
def _fetch_avatar(self, uid):
    uid = str(uid)
    urls = []
    try:
        avatar_info = self.getAvatar(uid, avatarSize=1200)
        if isinstance(avatar_info, dict):
            for key in ("bk_full_avatar", "avatar", "thumbSrc"):
                v = avatar_info.get(key)
                if v and isinstance(v, str) and v.startswith("http"):
                    urls.append(v)
    except Exception as e:
        try:
            logger.error(f"[poker] getAvatar lỗi {uid}: {e}")
        except Exception:
            pass
    try:
        info = self.fetchUserInfo(uid)
        profile = {}
        if info is not None:
            if hasattr(info, "changed_profiles"):
                profile = info.changed_profiles.get(uid, {}) or {}
            elif isinstance(info, dict):
                profile = info.get(uid, {}) or {}
        if isinstance(profile, dict):
            for key in ("avatar", "bgavatar", "cover"):
                v = profile.get(key)
                if v and isinstance(v, str) and v.startswith("http"):
                    urls.append(v)
    except Exception as e:
        try:
            logger.error(f"[poker] fetchUserInfo avatar lỗi {uid}: {e}")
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
    out_path = os.path.join(POKER_CACHE_DIR, f"table_{t['thread_id']}_{int(time.time()*1000)}.jpg")
    render_poker_table(t, out_path, avatars=avatars, center_mode=center_mode, message=message)
    return out_path
def _send_bold_black(self, text, data, threadId, type):
    try:
        if not isinstance(getattr(data, "content", None), str):
            try:
                data.content = getattr(data, "text", "") or ""
            except Exception:
                pass
        def _u16(s):
            return len(s.encode("utf-16-le")) // 2
        styles = []
        segments = []
        remainder = text
        for m in re.finditer(r"@\S+", text):
            pass
        parts = re.split(r"(@\S+)", text)
        for part in parts:
            if part.startswith("@"):
                segments.append((part, True))
            elif part:
                segments.append((part, False))
        pos = 0
        for chunk, is_mention in segments:
            clen = _u16(chunk)
            if not is_mention and chunk.strip():
                styles.append({"start": pos, "len": clen, "st": "b,c_000000"})
            pos += clen
        if not styles:
            styles.append({"start": 0, "len": _u16(text), "st": "b,c_000000"})
        style_json = json.dumps({"styles": styles, "ver": 0})
        msg = Message(text=text)
        msg.style = style_json
        self.replyMessage(msg, data, threadId, type, ttl=0)
    except Exception as e:
        logger.error(f"[poker] _send_bold_black lỗi, fallback text thường: {e}")
        try:
            self.replyMessage(Message(text=text), data, threadId, type, ttl=0)
        except Exception as e2:
            logger.error(f"[poker] fallback cũng lỗi: {e2}")
            try:
                self.sendMessage(Message(text=text), threadId, type)
            except Exception as e3:
                logger.error(f"[poker] fallback gửi thường (không reply) cũng lỗi: {e3}")
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def _send_bold_black_no_reply(self, text, threadId, type, mention_uids=None):
    try:
        def _u16(s):
            return len(s.encode("utf-16-le")) // 2
        mention_objs = []
        prefix = ""
        if mention_uids:
            tags = []
            for m_uid in mention_uids[:10]:
                name = _fetch_name(self, m_uid)
                tags.append((str(m_uid), f"@{name}"))
            prefix = " ".join(tag for _, tag in tags) + "\n"
            cursor = 0
            for uid, tag in tags:
                mention_objs.append(Mention(uid, offset=cursor, length=_u16(tag), auto_format=False))
                cursor += _u16(tag) + 1
        full_text = prefix + text
        styles = []
        body_offset = _u16(prefix)
        if text:
            styles.append({"start": body_offset, "len": _u16(text), "st": "b,c_000000"})
        mention_field = None
        if mention_objs:
            mention_field = MultiMention(mention_objs) if len(mention_objs) > 1 else mention_objs[0]
        style_json = json.dumps({"styles": styles, "ver": 0})
        msg = Message(text=full_text, mention=mention_field)
        msg.style = style_json
        self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[poker] _send_bold_black_no_reply lỗi, fallback text thường: {e}")
        try:
            self.sendMessage(Message(text=text), threadId, type)
        except Exception as e2:
            logger.error(f"[poker] fallback cũng lỗi: {e2}")
def _delete_old_table_msg(self, t, threadId, type):
    old = t.get("last_table_msg")
    if not old or not old.get("msgId"):
        return
    try:
        self.undoMessage(old["msgId"], old.get("cliMsgId"), threadId, type)
    except Exception as e:
        logger.error(f"[poker] Không xoá được ảnh sảnh cũ (bỏ qua): {e}")
def _send_table_image(self, t, data, threadId, type, center_mode="lobby", message="",
                       delete_old=False, caption=None):
    try:
        if delete_old:
            _delete_old_table_msg(self, t, threadId, type)
        path = _render_and_get_path(self, t, center_mode=center_mode, message=message)
        with Image.open(path) as _im:
            iw, ih = _im.width, _im.height
        cap_msg = Message(text=caption) if caption else None
        result = self.sendLocalImage(path, threadId, type, width=iw, height=ih,
                                     message=cap_msg, ttl=0)
        t["last_table_img"] = path
        t["last_table_msg"] = {
            "msgId": getattr(result, "msgId", None) or getattr(result, "msg_id", None),
            "cliMsgId": getattr(result, "cliMsgId", None) or getattr(result, "cliMsgID", None),
        }
    except Exception as e:
        logger.error(f"[poker] Lỗi gửi ảnh bàn: {e}")
        try:
            if not isinstance(getattr(data, "content", None), str):
                try:
                    data.content = getattr(data, "text", "") or ""
                except Exception:
                    pass
            self.replyMessageStyle(f"⚠️ Lỗi vẽ/gửi ảnh bàn: {e}", data, threadId, type, ttl=0, color="yl", title="WARNING", userId=None)
        except Exception:
            try:
                self.sendMessage(Message(text=f"⚠️ Lỗi vẽ/gửi ảnh bàn: {e}"), threadId, type)
            except Exception:
                pass
def _start_hand(t):
    t["deck"] = new_deck()
    t["hole"] = {}
    t["community"] = []
    t["committed"] = {uid: 0 for uid in t["seats"]}
    t["total_committed"] = {uid: 0 for uid in t["seats"]}
    t["folded"] = set()
    t["all_in"] = set()
    t["pot"] = 0
    t["stage"] = "preflop"
    t["acted"] = set()
    for uid in t["seats"]:
        t["hole"][uid] = [t["deck"].pop(), t["deck"].pop()]
    n = len(t["seats"])
    t["dealer_idx"] = t["dealer_idx"] % n
    sb_idx = (t["dealer_idx"] + 1) % n
    bb_idx = (t["dealer_idx"] + 2) % n if n > 2 else t["dealer_idx"]
    sb_uid, bb_uid = t["seats"][sb_idx], t["seats"][bb_idx]
    small_blind = max(1, t["base_bet"] // 100)
    big_blind = small_blind * 2
    def _post(uid, amt):
        amt = min(amt, t["stacks"][uid])
        t["stacks"][uid] -= amt
        t["committed"][uid] += amt
        t["total_committed"][uid] += amt
        t["pot"] += amt
        if t["stacks"][uid] == 0:
            t["all_in"].add(uid)
    _post(sb_uid, small_blind)
    _post(bb_uid, big_blind)
    t["current_bet"] = big_blind
    start_idx = (bb_idx + 1) % n
    t["turn_order"] = [t["seats"][(start_idx + i) % n] for i in range(n)]
    t["turn_idx"] = 0
    t["last_raiser"] = bb_uid
def _active_players(t):
    return [uid for uid in t["seats"] if uid not in t["folded"]]
def _players_can_act(t):
    return [uid for uid in _active_players(t) if uid not in t["all_in"]]
def _current_uid(t):
    order = t["turn_order"]
    if not order:
        return None
    n = len(order)
    for _ in range(n):
        uid = order[t["turn_idx"] % n]
        if uid not in t["folded"] and uid not in t["all_in"]:
            return uid
        t["turn_idx"] += 1
    return None
def _advance_turn(t):
    t["turn_idx"] += 1
def _round_complete(t):
    can_act = _players_can_act(t)
    if len(_active_players(t)) <= 1:
        return True
    if not can_act:
        return True
    for uid in can_act:
        if uid not in t["acted"] or t["committed"][uid] != t["current_bet"]:
            return False
    return True
def _deal_next_stage(t):
    if t["stage"] == "preflop":
        t["deck"].pop()
        t["community"] += [t["deck"].pop() for _ in range(3)]
        t["stage"] = "flop"
    elif t["stage"] == "flop":
        t["deck"].pop()
        t["community"].append(t["deck"].pop())
        t["stage"] = "turn"
    elif t["stage"] == "turn":
        t["deck"].pop()
        t["community"].append(t["deck"].pop())
        t["stage"] = "river"
    elif t["stage"] == "river":
        t["stage"] = "showdown"
        return True
    t["current_bet"] = 0
    t["acted"] = set()
    for uid in t["committed"]:
        t["committed"][uid] = 0
    n = len(t["seats"])
    start_idx = (t["dealer_idx"] + 1) % n
    t["turn_order"] = [t["seats"][(start_idx + i) % n] for i in range(n)]
    t["turn_idx"] = 0
    return False
def _showdown_and_payout(t):
    active = _active_players(t)
    if len(active) == 1:
        winner = active[0]
        amount = t["pot"]
        t["stacks"][winner] = t["stacks"].get(winner, 0) + amount
        return {winner: amount}, {}
    hand_values = {}
    best_combos = {}
    for uid in active:
        val, combo = best_hand(t["hole"][uid] + t["community"])
        hand_values[uid] = val
        best_combos[uid] = (val, combo)
    pots = compute_side_pots(t["total_committed"], t["folded"])
    payouts = distribute_pots(pots, hand_values, t["seats"])
    for uid, amt in payouts.items():
        t["stacks"][uid] = t["stacks"].get(uid, 0) + amt
    return payouts, best_combos
def _process_action(t, uid, action, raise_amt=0):
    if action == "xem":
        if t["committed"][uid] != t["current_bet"]:
            return False, "Không thể 'xem' vì đang có mức cược cao hơn — dùng 'theo' hoặc 'to'."
        t["acted"].add(uid)
        return True, f"{t['names'].get(uid, uid)} xem."
    if action == "theo":
        need = t["current_bet"] - t["committed"][uid]
        if need <= 0:
            t["acted"].add(uid)
            return True, f"{t['names'].get(uid, uid)} xem."
        pay = min(need, t["stacks"][uid])
        t["stacks"][uid] -= pay
        t["committed"][uid] += pay
        t["total_committed"][uid] += pay
        t["pot"] += pay
        if t["stacks"][uid] == 0:
            t["all_in"].add(uid)
        t["acted"].add(uid)
        return True, f"{t['names'].get(uid, uid)} theo {_format_num(pay)}."
    if action == "to":
        if raise_amt <= 0:
            return False, "Cú pháp: to <số tiền muốn tố thêm>."
        need = (t["current_bet"] - t["committed"][uid]) + raise_amt
        if need > t["stacks"][uid]:
            return False, f"Không đủ tiền — bạn còn {_format_num(t['stacks'][uid])}, cần {_format_num(need)}. Dùng 'allin' nếu muốn cược hết."
        t["stacks"][uid] -= need
        t["committed"][uid] += need
        t["total_committed"][uid] += need
        t["pot"] += need
        t["current_bet"] = t["committed"][uid]
        if t["stacks"][uid] == 0:
            t["all_in"].add(uid)
        t["acted"] = {uid}
        t["last_raiser"] = uid
        return True, f"{t['names'].get(uid, uid)} tố thêm {_format_num(raise_amt)} (tổng cược {_format_num(t['committed'][uid])})."
    if action == "allin":
        amt = t["stacks"][uid]
        if amt <= 0:
            return False, "Bạn không còn tiền để all-in."
        t["stacks"][uid] = 0
        t["committed"][uid] += amt
        t["total_committed"][uid] += amt
        t["pot"] += amt
        t["all_in"].add(uid)
        if t["committed"][uid] > t["current_bet"]:
            t["current_bet"] = t["committed"][uid]
            t["acted"] = {uid}
            t["last_raiser"] = uid
        else:
            t["acted"].add(uid)
        return True, f"{t['names'].get(uid, uid)} ALL-IN {_format_num(amt)}!"
    if action == "xa":
        t["folded"].add(uid)
        t["acted"].add(uid)
        return True, f"{t['names'].get(uid, uid)} bỏ bài."
    return False, "Hành động không hợp lệ."
def _start_turn_timer(self, t, data, threadId, type, timeout_sec=60):
    t["turn_token"] = t.get("turn_token", 0) + 1
    token = t["turn_token"]
    uid = _current_uid(t)
    if uid is None:
        return
    def _timeout_fold():
        time.sleep(timeout_sec)
        cur_t = _get_table(threadId)
        if not cur_t or cur_t is not t:
            return
        if cur_t.get("status") != "playing":
            return
        if cur_t.get("turn_token") != token:
            return
        if _current_uid(cur_t) != uid:
            return
        ok, msg = _process_action(cur_t, uid, "xa")
        if ok:
            _run_after_action(self, cur_t, data, threadId, type, f"⏱ Hết 60 giây không hành động, {msg}")
    threading.Thread(target=_timeout_fold, daemon=True).start()
def _run_after_action(self, t, data, threadId, type, action_msg):
    if len(_active_players(t)) <= 1:
        _finish_hand(self, t, data, threadId, type, action_msg)
        return
    if _round_complete(t):
        is_showdown = _deal_next_stage(t)
        if is_showdown or t["stage"] == "showdown":
            _finish_hand(self, t, data, threadId, type, action_msg)
            return
        next_uid = _current_uid(t)
        stage_name = {"flop": "FLOP", "turn": "TURN", "river": "RIVER"}.get(t["stage"], t["stage"])
        next_name = t["names"].get(next_uid, next_uid) if next_uid else "?"
        msg = f"{action_msg}\n\n📢 Vòng {stage_name}! Đến lượt {next_name}."
        _send_table_image(self, t, data, threadId, type, center_mode="playing",
                           message=f"Đến lượt: {next_name} — xem/theo/to [số]/allin/xa")
        _send_bold_black(self, msg, data, threadId, type)
        _start_turn_timer(self, t, data, threadId, type)
        return
    _advance_turn(t)
    next_uid = _current_uid(t)
    if next_uid is None:
        _finish_hand(self, t, data, threadId, type, action_msg)
        return
    next_name = t["names"].get(next_uid, next_uid)
    _send_bold_black(self, f"{action_msg}\n\n➡️ Đến lượt {next_name} "
                            f"(xem/theo/to [số]/allin/xa).", data, threadId, type)
    _start_turn_timer(self, t, data, threadId, type)
def _finish_hand(self, t, data, threadId, type, action_msg):
    payouts, combos = _showdown_and_payout(t)
    lines = [action_msg, "", "🏁 KẾT THÚC VÁN!"]
    if combos:
        lines.append("")
        for uid in _active_players(t):
            val, combo = combos.get(uid, (None, None))
            if val:
                cards_txt = " ".join(f"{r}{SUIT_ICONS[s]}" for r, s in combo)
                lines.append(f"• {t['names'].get(uid, uid)}: {hand_name(val)} ({cards_txt})")
    lines.append("")
    for uid, amt in payouts.items():
        lines.append(f"🏆 {t['names'].get(uid, uid)} thắng {_format_num(amt)}!")
    _send_table_image(self, t, data, threadId, type, center_mode="playing", message="Ván kết thúc!")
    _send_bold_black(self, "\n".join(lines), data, threadId, type)
    t["seats"] = [uid for uid in t["seats"] if t["stacks"].get(uid, 0) > 0]
    t["dealer_idx"] += 1
    t["status"] = "waiting"
    if len(t["seats"]) < MIN_PLAYERS:
        _send_bold_black(self, f"⚠️ Không đủ người còn tiền để chơi tiếp ({len(t['seats'])}/{MIN_PLAYERS}). "
                                f"Bàn quay về chế độ chờ — mời thêm người hoặc host gõ '.poker huy' để đóng bàn.",
                          data, threadId, type)
    _send_table_image(self, t, data, threadId, type, center_mode="lobby")
HELP_TEXT = (
    "🎉 HƯỚNG DẪN POKER XÌ TỐ 🎉\n\n"
    "💰 CƯỢC: stack = mức cược (mặc định 10 Nghìn VNĐ). Thêm hậu tố sau lệnh: k/m/b\n"
    "   vd: \".poker tao 10b\"\n\n"
    "📌 MỞ VÁN:\n"
    "• .poker tao [mức] — Mở phòng 2-6 người (thả ❤️ / gõ \"vào\")\n"
    "• .poker tao [mức] @tên — Mở phòng và tag người bạn muốn rủ\n"
    "• .poker choi — Chủ phòng bắt đầu\n"
    "• .poker huy — Huỷ ván (hoàn tiền) · .poker help — Hướng dẫn\n\n"
    "📌 TRONG VÁN (chat trực tiếp, không cần lệnh):\n"
    "• xem — Không tố thêm (check)\n"
    "• theo — Theo cược hiện tại (call)\n"
    "• to [số] — Tố thêm (raise), vd: to 50000\n"
    "• allin — All-in\n"
    "• xa — Bỏ bài (fold)\n"
    "• bai — Xem bàn + bài tẩy của bạn (gửi riêng)\n\n"
    "📌 LUẬT NHANH:\n"
    "• Mỗi người 2 lá tẩy + 5 lá chung (Flop 3 → Turn 1 → River 1)\n"
    "• Thắng pot khi còn 1 người không fold, hoặc showdown mạnh nhất"
)
def _cmd_size(self, data, userId, threadId, type, args):
    if not args:
        _send_bold_black(self, "❌ Cú pháp: .poker size <số>  (vd: .poker size 36)", data, threadId, type)
        return
    raw = args[0].strip()
    if not raw.isdigit():
        _send_bold_black(self, "❌ Cú pháp: .poker size <số nguyên>  (vd: .poker size 46)", data, threadId, type)
        return
    size = max(8, min(300, int(raw)))
    POKER_FONT_SIZE[str(threadId)] = size
    _save_font_size_map(POKER_FONT_SIZE)
    _send_bold_black(self, "✅ success done /-ok /-ok", data, threadId, type)
def _cmd_tao(self, data, userId, threadId, type, args):
    with _TABLES_LOCK:
        if _get_table(threadId):
            _send_bold_black(self, "⚠️ Nhóm này đã có 1 bàn Poker đang mở/diễn ra rồi!", data, threadId, type)
            return
        base_bet = DEFAULT_BASE_BET
        if args:
            parsed = _parse_amount(args[0])
            if parsed and parsed > 0:
                base_bet = parsed
        balance = get_balance(userId)
        if balance < MIN_BALANCE_TO_PLAY:
            _send_bold_black(
                self,
                f"❌ Cần có tối thiểu {_format_num(MIN_BALANCE_TO_PLAY)} VNĐ mới được mở bàn Poker.\n"
                f"Hiện đang có: {_format_num(balance)} VNĐ",
                data, threadId, type,
            )
            return
        if balance < base_bet:
            _send_bold_black(
                self,
                f"❌ Bạn không đủ tiền để mở bàn mức {_format_num(base_bet)} VNĐ.\n"
                f"Hiện đang có: {_format_num(balance)} VNĐ\n"
                f"Cần thêm: {_format_num(base_bet - balance)} VNĐ",
                data, threadId, type,
            )
            return
        add_balance(userId, -base_bet)
        host_name = _fetch_name(self, userId)
        t = _new_table(userId, host_name, threadId, base_bet)
        POKER_TABLES[str(threadId)] = t
    mentions = extractUids(data)
    _send_table_image(self, t, data, threadId, type, center_mode="lobby")
    body = (
        f"@{host_name} vừa mở phòng Poker Xì Tố!\n"
        f"💰 Mức cược: {_format_num(base_bet)} VNĐ\n"
        f"👤 1/{MAX_PLAYERS} người · thả ❤️ hoặc gõ \"vào\" để tham gia\n"
        f"▶️ Chủ gõ \".poker choi\" hoặc \"choi\" khi đủ người · \"huy\" để đóng phòng."
    )
    if mentions:
        body += "\n\n📣"
    _send_bold_black_no_reply(self, body, threadId, type, mention_uids=mentions)
def _cmd_choi(self, data, userId, threadId, type):
    t = _get_table(threadId)
    if not t:
        _send_bold_black(self, "❌ Nhóm này chưa có bàn Poker nào. Dùng '.poker tao [mức]' để mở.", data, threadId, type)
        return
    if str(userId) != t["host"]:
        _send_bold_black(self, "🚫 Chỉ Chủ phòng mới được bắt đầu ván!", data, threadId, type)
        return
    if t["status"] == "playing":
        _send_bold_black(self, "⚠️ Ván đang diễn ra rồi!", data, threadId, type)
        return
    if len(t["seats"]) < MIN_PLAYERS:
        _send_bold_black(self, f"❌ Cần ít nhất {MIN_PLAYERS} người mới bắt đầu được ({len(t['seats'])}/{MIN_PLAYERS}).",
                          data, threadId, type)
        return
    t["status"] = "playing"
    _start_hand(t)
    cur = _current_uid(t)
    _send_table_image(self, t, data, threadId, type, center_mode="playing",
                       message=f"Đến lượt: {t['names'].get(cur,'?')} — xem/theo/to [số]/allin/xa")
    _send_bold_black(
        self,
        f"🎲 Ván mới bắt đầu! Đã chia 2 lá tẩy cho mỗi người (gõ \"bai\" để xem riêng bài của bạn).\n"
        f"➡️ Đến lượt {t['names'].get(cur, cur)} (xem/theo/to [số]/allin/xa).",
        data, threadId, type,
    )
    _start_turn_timer(self, t, data, threadId, type)
def _cmd_huy(self, data, userId, threadId, type):
    t = _get_table(threadId)
    if not t:
        _send_bold_black(self, "❌ Nhóm này chưa có bàn Poker nào để huỷ.", data, threadId, type)
        return
    if str(userId) != t["host"]:
        _send_bold_black(self, "🚫 Chỉ Chủ phòng mới được huỷ bàn!", data, threadId, type)
        return
    for uid, stack in t["stacks"].items():
        if stack > 0:
            add_balance(uid, stack)
    with _TABLES_LOCK:
        POKER_TABLES.pop(str(threadId), None)
    _send_bold_black(self, "🛑 Đã huỷ bàn Poker, hoàn tiền lại cho tất cả người chơi.", data, threadId, type)
def pokerCommand(self, message, data, userId, threadId, type):
    try:
        _install_hook(self)
    except Exception as e:
        _log_hook_failure_diagnostics(self, e)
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
    elif sub in ("vao", "vào"):
        t = _get_table(threadId)
        if not t:
            _send_bold_black(self, "❌ Nhóm này chưa có bàn Poker nào. Dùng '.poker tao [mức]' để mở.", data, threadId, type)
            return
        _try_join(self, t, userId, data, threadId, type)
    elif sub == "size":
        _cmd_size(self, data, userId, threadId, type, rest)
    else:
        _send_bold_black(self, f"❓ Lệnh không hợp lệ. Gõ '.poker help' để xem hướng dẫn.", data, threadId, type)
JOIN_WORDS = {"vào", "vao"}
ACTION_WORDS = {"xem", "theo", "allin", "xa", "bai", "bài"}
def _try_join(self, t, uid, data, threadId, type):
    uid = str(uid)
    if uid in t["seats"]:
        return
    if t["status"] != "waiting":
        _send_bold_black(self, "⚠️ Ván đang diễn ra, đợi ván sau hãy vào nhé!", data, threadId, type)
        return
    if len(t["seats"]) >= MAX_PLAYERS:
        _send_bold_black(self, "⚠️ Bàn đã đủ người (6/6)!", data, threadId, type)
        return
    balance = get_balance(uid)
    if balance < MIN_BALANCE_TO_PLAY:
        name = _fetch_name(self, uid)
        _send_bold_black(
            self,
            f"@{name} cần có tối thiểu {_format_num(MIN_BALANCE_TO_PLAY)} VNĐ mới được vào bàn Poker.\n"
            f"Hiện đang có: {_format_num(balance)} VNĐ",
            data, threadId, type,
        )
        return
    if balance < t["base_bet"]:
        name = _fetch_name(self, uid)
        _send_bold_black(
            self,
            f"@{name} không đủ tiền để tham gia bàn này.\n\n"
            f"Yêu cầu: {_format_num(t['base_bet'])} VNĐ\n"
            f"Hiện đang có: {_format_num(balance)} VNĐ\n"
            f"Cần thêm: {_format_num(t['base_bet'] - balance)} VNĐ",
            data, threadId, type,
        )
        return
    add_balance(uid, -t["base_bet"])
    name = _fetch_name(self, uid)
    t["seats"].append(uid)
    t["names"][uid] = name
    t["stacks"][uid] = t["base_bet"]
    join_caption = f"✅ @{name} đã vào bàn ({len(t['seats'])}/{MAX_PLAYERS})."
    _send_table_image(self, t, data, threadId, type, center_mode="lobby",
                      delete_old=True, caption=join_caption)
def _render_private_hand_image(self, t, uid):
    avatars = {u: _fetch_avatar(self, u) for u in t["seats"]}
    out_path = os.path.join(POKER_CACHE_DIR, f"hand_{uid}_{int(time.time()*1000)}.jpg")
    render_poker_table(t, out_path, avatars=avatars, center_mode="lobby", message="")
    hole = t["hole"].get(uid) or []
    if hole:
        img = Image.open(out_path).convert("RGB")
        draw = ImageDraw.Draw(img)
        f = _font(FONT_BOLD, 46)
        gap = 24
        parts = [f"{r}{SUIT_ICONS[s]}" for r, s in hole]
        widths = [draw.textlength(p, font=f) for p in parts]
        total_w = sum(widths) + gap * (len(parts) - 1)
        x = (img.width - total_w) / 2
        y = 96
        pad = 16
        draw.rounded_rectangle(
            (x - pad, y - pad, x + total_w + pad, y + 58 + pad),
            radius=18, fill=(0, 0, 0),
        )
        for (r, s), p, w in zip(hole, parts, widths):
            draw.text((x, y), p, font=f, fill=SUIT_COLOR.get(s, (235, 235, 235)))
            x += w + gap
        img.save(out_path, quality=95)
    return out_path
def _send_private_hand(self, t, uid):
    hole = t["hole"].get(uid)
    if not hole:
        return
    cards_txt = " ".join(f"{r}{SUIT_ICONS[s]}" for r, s in hole)
    community_txt = " ".join(f"{r}{SUIT_ICONS[s]}" for r, s in t["community"]) or "(chưa chia)"
    caption = (f"🎴 Bài tẩy của bạn: {cards_txt}\n🃏 Bài chung: {community_txt}\n"
               f"💰 Pot hiện tại: {_format_num(t['pot'])} VNĐ")
    try:
        img_path = _render_private_hand_image(self, t, uid)
        with Image.open(img_path) as _im:
            iw, ih = _im.size
        self.sendLocalImage(img_path, uid, ThreadType.USER, width=iw, height=ih, message=Message(text=caption))
    except Exception as e:
        logger.error(f"[poker] Không gửi được ảnh bài riêng cho {uid}, fallback text: {e}")
        try:
            self.sendMessage(Message(text=caption), uid, ThreadType.USER)
        except Exception as e2:
            logger.error(f"[poker] Fallback text cũng lỗi cho {uid}: {e2}")
def _handle_ingame_text(self, t, uid, data, threadId, type, raw_text):
    uid = str(uid)
    words = raw_text.strip().lower().split()
    if not words:
        return False
    word = words[0]
    if word in ("bai", "bài"):
        if uid not in t["seats"] or t["status"] != "playing":
            return False
        _send_private_hand(self, t, uid)
        return True
    if t["status"] != "playing":
        return False
    if uid not in t["seats"]:
        return False
    if _current_uid(t) != uid:
        return False
    if word == "xem":
        ok, msg = _process_action(t, uid, "xem")
    elif word == "theo":
        ok, msg = _process_action(t, uid, "theo")
    elif word == "allin":
        ok, msg = _process_action(t, uid, "allin")
    elif word == "xa":
        ok, msg = _process_action(t, uid, "xa")
    elif word == "to" and len(words) >= 2:
        amt = _parse_amount(words[1])
        if amt is None:
            _send_bold_black(self, "Cú pháp: to <số tiền> (vd: to 50000, to 1m).", data, threadId, type)
            return True
        ok, msg = _process_action(t, uid, "to", raise_amt=amt)
    else:
        return False
    if not ok:
        _send_bold_black(self, f"❌ {msg}", data, threadId, type)
        return True
    _run_after_action(self, t, data, threadId, type, msg)
    return True
def _is_heart_reaction(icon):
    if icon is None:
        return False
    s = str(icon).strip().lower()
    if not s:
        return False
    hearts = (
        "❤", "❤️", "♥", "♥️",
        "💕", "💗", "💓", "💖", "💘", "💝", "🩷", "🤍",
        "heart", "/-heart", "react_heart",
    )
    for h in hearts:
        if h in s:
            return True
    return False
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
                    d = {k: getattr(c, k) for k in dir(c) if not k.startswith("_")}
                    c = d
                except Exception:
                    continue
            if not isinstance(c, dict):
                continue
            for k in ("rIcon", "icon", "r_icon", "reactIcon", "reaction", "emoji", "rType", "type"):
                if k in c and c[k] is not None:
                    icon = c[k]
                    break
            for k in ("rMsg", "gMsgID", "msgId", "msgID", "cliMsgId", "cMsgID"):
                if k in c and c[k] is not None:
                    rmsg = c[k]
                    break
            if isinstance(rmsg, list) and rmsg:
                first = rmsg[0]
                if isinstance(first, dict):
                    rmsg = first.get("gMsgID") or first.get("msgId") or first
                else:
                    rmsg = first
            if icon is not None:
                return icon, rmsg
        return icon, rmsg
    except Exception:
        return None, None
_SKIP_MSG_TYPES = frozenset({
    "chat.sticker", "sticker",
    "chat.gif", "gif",
    "chat.photo", "chat.photo.original", "photo",
    "chat.file", "file",
    "chat.voice", "voice", "audio",
    "chat.video", "video",
    "chat.link", "link",
    "chat.location", "location",
    "chat.contact", "contact",
})
def _reaction_target_is_table(message, t):
    table_msg_id = (t.get("last_table_msg") or {}).get("msgId")
    if not table_msg_id:
        return True
    try:
        rmsg = getattr(message, "rMsg", None)
        if isinstance(rmsg, list) and rmsg:
            first = rmsg[0]
            if isinstance(first, dict):
                tid = first.get("gMsgID") or first.get("msgId") or first.get("cMsgID")
            else:
                tid = getattr(first, "gMsgID", None) or getattr(first, "msgId", None)
            if tid and str(tid) != str(table_msg_id):
                print(f"[poker-hook] React vào tin khác ({tid} != {table_msg_id}), bỏ qua")
                return False
    except Exception:
        pass
    return True
def _poker_message_hook(self, mid, userId, message, data, threadId, type):
    try:
        t = _get_table(threadId)
        if not t:
            return
        msg_type_real = str(getattr(data, "msgType", "") or getattr(data, "type", "") or "").lower().strip()
        if msg_type_real in _SKIP_MSG_TYPES:
            print(f"[poker-hook] Bỏ qua: msgType={msg_type_real!r} (sticker/media/file)")
            return
        raw_content = str(getattr(data, "content", "") or "").strip()
        if raw_content.startswith("[-") and "]" in raw_content:
            print(f"[poker-hook] Bỏ qua: sticker content pattern")
            return
        text = message if isinstance(message, str) else getattr(message, "text", "") or ""
        text_s = (text or "").strip().lower()
        print(f"[poker-hook] START threadId={threadId} userId={userId} "
              f"status={t.get('status')} msgType={msg_type_real!r} text_s={text_s!r}")
        prefix = getattr(self, "prefix", None) or "/"
        if text and not text.startswith(prefix):
            handled = _handle_ingame_text(self, t, userId, data, threadId, type, text)
            if handled:
                return
        if t.get("status") == "waiting":
            if msg_type_real == "chat.reaction":
                ric = getattr(message, "rIcon", None)
                print(f"[poker-hook] chat.reaction: rIcon={ric!r} is_heart={_is_heart_reaction(ric)}")
                if _is_heart_reaction(ric) and _reaction_target_is_table(message, t):
                    print("[poker-hook] → HEART (chính), gọi _try_join")
                    _try_join(self, t, userId, data, threadId, type)
                return
            icon, _ = _extract_reaction_icon_and_target(data)
            if _is_heart_reaction(icon):
                print(f"[poker-hook] → HEART (fallback icon={icon!r}), gọi _try_join")
                if _reaction_target_is_table(message, t):
                    _try_join(self, t, userId, data, threadId, type)
                return
            print("[poker-hook] → không nhận diện là tim, bỏ qua")
    except Exception as e:
        import traceback
        print(f"[poker-hook] EXCEPTION: {e}")
        traceback.print_exc()
        logger.error(f"[poker] Lỗi trong message hook: {e}")
def _log_hook_failure_diagnostics(self, e):
    try:
        cls_name = type(self).__name__
        all_attrs = dir(self)
        interesting = [a for a in all_attrs if any(
            kw in a.lower() for kw in ("message", "listen", "handle", "event", "dispatch", "onmsg", "socket")
        )]
        print(f"[poker-hook] LOI CAI HOOK: {e}")
        print(f"[poker-hook] type(self).__name__ = {cls_name!r}")
        print(f"[poker-hook] Cac attribute lien quan tim thay tren self ({len(interesting)}): {interesting}")
        print(f"[poker-hook] Neu list rong, self co the la wrapper han che — thu kiem tra "
              f"self.bot / self.client / self._client / self.zalo neu co, hoac gui list nay "
              f"cho Claude de xac dinh dung attribute can hook.")
        also_check = [a for a in ("bot", "client", "_client", "zalo", "_bot", "core") if hasattr(self, a)]
        if also_check:
            print(f"[poker-hook] self co cac attribute co ve la 'object goc' long ben trong: {also_check}")
    except Exception as diag_e:
        print(f"[poker-hook] Ngay ca log chan doan cung loi: {diag_e}")
    try:
        logger.error(f"[poker] Cai hook that bai (khong chan lenh chinh): {e}")
    except Exception:
        pass
def _install_hook(self):
    current = self.onMessage
    original_onMessage = getattr(current, "_poker_true_original", current)
    was_wrapped_before = getattr(current, "_is_poker_hook", False)
    print(f"[poker-hook] _install_hook: (re)cai hook — da_tung_wrap_truoc={was_wrapped_before}, "
          f"luon thay bang closure MOI nhat tu lan '_cmd load' nay.")
    def wrapped_onMessage(mid=None, userId=None, message=None, data=None, threadId=None, type=ThreadType.USER):
        print(f"[poker-hook] wrapped_onMessage DUOC GOI mid={mid} userId={userId} threadId={threadId}")
        try:
            _poker_message_hook(self, mid, userId, message, data, threadId, type)
        except Exception as e:
            print(f"[poker-hook] wrapped_onMessage EXCEPTION: {e}")
            logger.error(f"[poker] wrapped_onMessage lỗi: {e}")
        return original_onMessage(mid=mid, userId=userId, message=message, data=data, threadId=threadId, type=type)
    wrapped_onMessage._is_poker_hook = True
    wrapped_onMessage._poker_true_original = original_onMessage
    self.onMessage = wrapped_onMessage
    print("[poker-hook] _install_hook: XONG, da gan self.onMessage = wrapped_onMessage (ban MOI)")
    logger.info("[poker] Đã (re)gắn hook onMessage bản mới nhất.")
dependencies = {
    "name":        "poker",
    "permission":  0,
    "cooldown":    2,
    "description": "Poker Xì Tố (Texas Hold'em) - thả tim vào bàn, cược theo lượt",
    "alias":       ["pk", "xito"],
    "main":        pokerCommand,
}