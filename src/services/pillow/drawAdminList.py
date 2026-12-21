import os
import math
import random
import threading
import requests
from io import BytesIO
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, PAD = 1080, 1400, 56
BG_TL     = (10, 14, 18)
BG_BR     = (8,  12, 14)
GLOW_COLOR = (118, 92, 48)
GLOW_TINT  = (28,  46, 32)
BG_TOP    = BG_TL
BG_BOTTOM = BG_BR
C_TITLE = (245, 245, 245, 255)
C_SUB   = (150, 150, 155, 255)
C_NAME  = (240, 240, 240, 255)
C_META  = (168, 168, 172, 255)
C_IDX   = (120, 120, 124, 255)
C_GOLD  = (222, 180, 92, 255)
CARD_FILL       = (0, 0, 0, 28)
CARD_BORDER     = (0, 0, 0, 0)
CARD_BORDER_TOP = (210, 170, 80, 140)
FONT_DIR = Path("assets/font")
_fcache: dict = {}
_OSANS_STATIC = FONT_DIR / "Opensans" / "static"
_FONT_BOLD_CANDIDATES = [
    _OSANS_STATIC / "OpenSans_Condensed-Bold.ttf",
    FONT_DIR / "BeVietnamPro" / "BeVietnamPro-Bold.ttf",
    FONT_DIR / "Be Vietnam Pro" / "BeVietnamPro-Bold.ttf",
    Path("/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Bold.ttf"),
    FONT_DIR / "Nunito" / "Nunito-Bold.ttf",
    FONT_DIR / "Nunito" / "static" / "Nunito-Bold.ttf",
    Path("/usr/share/fonts/SlidesCarnival/google/Nunito/static/Nunito-Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/system/fonts/Roboto-Bold.ttf"),
]
_FONT_REG_CANDIDATES = [
    _OSANS_STATIC / "OpenSans_Condensed-Regular.ttf",
    FONT_DIR / "BeVietnamPro" / "BeVietnamPro-Regular.ttf",
    FONT_DIR / "Be Vietnam Pro" / "BeVietnamPro-Regular.ttf",
    Path("/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Regular.ttf"),
    FONT_DIR / "Nunito" / "Nunito-Regular.ttf",
    FONT_DIR / "Nunito" / "static" / "Nunito-Regular.ttf",
    Path("/usr/share/fonts/SlidesCarnival/google/Nunito/static/Nunito-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/system/fonts/Roboto-Regular.ttf"),
]
_FONT_SCAN_DIRS = ["/system/fonts/", "/usr/share/fonts/",
                   "/data/data/com.termux/files/usr/share/fonts/"]
_font_scan_cache = {}
def _scan_system_font(bold=False):
    cache_key = "bold" if bold else "regular"
    if cache_key in _font_scan_cache:
        return _font_scan_cache[cache_key]
    found = None
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base):
            for fn in files:
                low = fn.lower()
                if not low.endswith((".ttf", ".otf")):
                    continue
                is_bold_name = "bold" in low and "italic" not in low and "oblique" not in low
                if bold and is_bold_name:
                    found = os.path.join(root, fn)
                    break
                if not bold and not is_bold_name:
                    found = os.path.join(root, fn)
                    break
            if found:
                break
        if found:
            break
    _font_scan_cache[cache_key] = found
    return found
def _font(size, bold=False):
    key = (size, bold)
    if key in _fcache:
        return _fcache[key]
    for p in (_FONT_BOLD_CANDIDATES if bold else _FONT_REG_CANDIDATES):
        try:
            if Path(p).is_file():
                f = ImageFont.truetype(str(p), size)
                _fcache[key] = f
                return f
        except Exception:
            continue
    sysfont = _scan_system_font(bold=bold)
    if sysfont:
        try:
            f = ImageFont.truetype(sysfont, size)
            _fcache[key] = f
            return f
        except Exception:
            pass
    try:
        f = ImageFont.load_default(size=size)
    except TypeError:
        f = ImageFont.load_default()
    _fcache[key] = f
    return f
@lru_cache(maxsize=64)
def _round_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), r, fill=255)
    return m
def _fit(d, text, font, max_w):
    text = str(text or "")
    if d.textlength(text, font=font) <= max_w:
        return text
    ell = "…"
    room = max_w - d.textlength(ell, font=font)
    out = ""
    for ch in text:
        if d.textlength(out + ch, font=font) > room:
            break
        out += ch
    return out + ell
def _load_image(url, size):
    wd, hd = int(size[0]), int(size[1])
    blank = Image.new("RGBA", (wd, hd), (40, 40, 44, 255))
    if not url or not str(url).startswith("http"):
        return blank
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        img = Image.open(BytesIO(r.content)).convert("RGBA")
        return img.resize((wd, hd), Image.LANCZOS)
    except Exception:
        return blank
def _fetch_avatars(items, size=160):
    out = [None] * len(items)
    def _one(i, url, sz):
        out[i] = _load_image(url, sz)
    threads = []
    for i, a in enumerate(items):
        url = a.get("avatar") or a.get("avatarUrl") or a.get("thumb") or ""
        t = threading.Thread(target=_one, args=(i, url, (size, size)), daemon=True)
        threads.append(t)
        t.start()
    for t in threads:
        t.join(timeout=10)
    return out
def _make_bg(glow_xy_ratio=(0.50, 0.28), glow_radius_ratio=0.80, grain_alpha=0):
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        gbg = make_global_bg_canvas(W, H, blur=5, dark_alpha=162)
        if gbg is not None:
            return gbg
    except Exception:
        pass
    import numpy as np
    xs = np.linspace(0, 1, W, dtype=np.float32)
    ys = np.linspace(0, 1, H, dtype=np.float32)
    XX, YY = np.meshgrid(xs, ys)
    tl = np.array(BG_TL, dtype=np.float32)
    tr = np.array((11, 15, 17), dtype=np.float32)
    bl = np.array((9,  12, 14), dtype=np.float32)
    br = np.array(BG_BR, dtype=np.float32)
    base = (
        tl[None, None, :] * ((1 - XX) * (1 - YY))[:, :, None]
        + tr[None, None, :] * (XX * (1 - YY))[:, :, None]
        + bl[None, None, :] * ((1 - XX) * YY)[:, :, None]
        + br[None, None, :] * (XX * YY)[:, :, None]
    )
    gx = W * glow_xy_ratio[0]
    gy = H * glow_xy_ratio[1]
    g_radius = max(W, H) * glow_radius_ratio
    GX = np.arange(W, dtype=np.float32)[None, :]
    GY = np.arange(H, dtype=np.float32)[:, None]
    dist = np.sqrt((GX - gx) ** 2 + (GY - gy) ** 2) / g_radius
    core_t = np.clip(1.0 - dist * 1.20, 0, 1) ** 2.8
    moss_t = np.clip(1.0 - dist * 0.78, 0, 1) ** 1.7
    fade_t = np.clip(1.0 - dist * 0.42, 0, 1) ** 1.15
    gc = np.array(GLOW_COLOR, dtype=np.float32)
    gt = np.array(GLOW_TINT, dtype=np.float32)
    arr = base + (gt[None, None, :] - base) * moss_t[:, :, None] * 0.32
    arr = arr + (gc[None, None, :] - arr) * core_t[:, :, None] * 0.58
    arr = arr * (0.42 + 0.58 * fade_t)[:, :, None]
    rng = np.random.default_rng(11)
    side_blobs = [
        (0.12, 0.38, 0.28, (55, 48, 32), 0.18),
        (0.88, 0.45, 0.25, (48, 52, 40), 0.15),
        (0.18, 0.72, 0.22, (42, 40, 30), 0.12),
        (0.82, 0.68, 0.20, (50, 45, 35), 0.14),
        (0.08, 0.55, 0.18, (38, 44, 36), 0.10),
        (0.92, 0.30, 0.20, (45, 40, 28), 0.11),
    ]
    for cx_r, cy_r, rad_r, col, strength in side_blobs:
        cx, cy = cx_r * W, cy_r * H
        rad = rad_r * max(W, H)
        d2 = ((GX - cx) ** 2 + (GY - cy) ** 2) / (rad ** 2)
        blob = np.exp(-d2 * 2.2) * strength
        c = np.array(col, dtype=np.float32)
        arr = arr + (c[None, None, :] - arr) * blob[:, :, None]
    vig = 1.0 - 0.42 * np.clip(
        ((XX - 0.5) * 1.6) ** 2 + ((YY - 0.45) * 1.4) ** 2, 0, 1.4
    )
    arr = arr * vig[:, :, None]
    noise = rng.normal(0, 2.0, size=arr.shape).astype(np.float32)
    arr = arr + noise
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")
def _card(img, box, radius=26, highlight=False):
    x1, y1, x2, y2 = map(int, box)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    fill = (*CARD_FILL[:3], CARD_FILL[3])
    if highlight:
        border = CARD_BORDER_TOP
        ld.rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=fill,
                              outline=border, width=2)
    else:
        ld.rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=fill)
    img.alpha_composite(layer)
def _title_block(img, title, subtitle=""):
    d = ImageDraw.Draw(img)
    f_title = _font(64, bold=True)
    tw = d.textlength(title, font=f_title)
    d.text(((W - tw) / 2, 64), title, font=f_title, fill=C_TITLE)
    y = 64 + 78
    if subtitle:
        f_sub = _font(30)
        sw = d.textlength(subtitle, font=f_sub)
        d.text(((W - sw) / 2, y), subtitle, font=f_sub, fill=C_SUB)
        y += 48
    return y + 24
def draw_key_list(entries, out_path, group_name="", title="Danh sách Key"):
    entries = [e for e in list(entries or []) if isinstance(e, dict)]
    row_h = 118
    gap = 20
    header_h = 64 + 78 + (48 if group_name else 0) + 24
    height = header_h + len(entries) * (row_h + gap) + PAD
    base = _make_bg()
    img = Image.new("RGBA", (W, max(height, H)), (0, 0, 0, 0))
    img.paste(base.resize((W, max(height, H))), (0, 0))
    header_bottom = _title_block(img, title, group_name)
    d = ImageDraw.Draw(img)
    avatars = _fetch_avatars(entries, size=76)
    f_name = _font(38, bold=True)
    f_meta = _font(24)
    f_idx = _font(28)
    av_size = 76
    mask = _round_mask(av_size, av_size, 20)
    y = header_bottom
    for i, e in enumerate(entries):
        x1, x2 = PAD, W - PAD
        y1, y2 = y, y + row_h
        _card(img, (x1, y1, x2, y2), radius=26, highlight=(i == 0))
        d = ImageDraw.Draw(img)
        ax = x1 + 22
        ay = y1 + (row_h - av_size) // 2
        if avatars[i]:
            img.paste(avatars[i], (ax, ay), mask)
        tx = ax + av_size + 24
        max_w = x2 - tx - 90
        name = e.get("name", "Unknown")
        role_label = e.get("role_label", "")
        d.text((tx, y1 + 24), _fit(d, name, f_name, max_w), font=f_name,
               fill=C_GOLD if i == 0 else C_NAME)
        d.text((tx, y1 + 24 + 44), _fit(d, role_label, f_meta, max_w), font=f_meta, fill=C_META)
        idx_str = str(i + 1)
        iw = d.textlength(idx_str, font=f_idx)
        d.text((x2 - 28 - iw, y1 + row_h / 2 - 16), idx_str, font=f_idx, fill=C_IDX)
        y += row_h + gap
    img = img.crop((0, 0, W, min(img.height, y + PAD)))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img.convert("RGB").save(out_path, "PNG")
    return out_path, img.width, img.height
def draw_role_humans(entries, out_path, title="Role Humans"):
    entries = [e for e in list(entries or []) if isinstance(e, dict)]
    cols = 2
    rows = math.ceil(len(entries) / cols) if entries else 1
    row_h = 118
    cgap, rgap = 24, 20
    col_w = (W - 2 * PAD - (cols - 1) * cgap) // cols
    header_h = 64 + 78 + 24
    height = header_h + rows * (row_h + rgap) + PAD
    base = _make_bg()
    img = Image.new("RGBA", (W, max(height, H)), (0, 0, 0, 0))
    img.paste(base.resize((W, max(height, H))), (0, 0))
    header_bottom = _title_block(img, title)
    d = ImageDraw.Draw(img)
    avatars = _fetch_avatars(entries, size=70)
    f_name = _font(32, bold=True)
    f_meta = _font(22)
    f_idx = _font(24)
    av_size = 70
    mask = _round_mask(av_size, av_size, 18)
    for i, e in enumerate(entries):
        c = i % cols
        r = i // cols
        x1 = PAD + c * (col_w + cgap)
        y1 = header_bottom + r * (row_h + rgap)
        x2 = x1 + col_w
        y2 = y1 + row_h
        _card(img, (x1, y1, x2, y2), radius=24)
        d = ImageDraw.Draw(img)
        ax = x1 + 20
        ay = y1 + (row_h - av_size) // 2
        if avatars[i]:
            img.paste(avatars[i], (ax, ay), mask)
        tx = ax + av_size + 22
        max_w = x2 - tx - 70
        d.text((tx, y1 + 24), _fit(d, e.get("name", "Unknown"), f_name, max_w), font=f_name, fill=C_NAME)
        d.text((tx, y1 + 24 + 38), _fit(d, e.get("role_label", ""), f_meta, max_w), font=f_meta, fill=C_META)
        idx_str = str(i + 1)
        iw = d.textlength(idx_str, font=f_idx)
        d.text((x2 - 24 - iw, y1 + row_h / 2 - 14), idx_str, font=f_idx, fill=C_IDX)
    total_h = header_bottom + rows * (row_h + rgap) + PAD
    img = img.crop((0, 0, W, min(img.height, total_h)))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img.convert("RGB").save(out_path, "PNG")
    return out_path, img.width, img.height
GB_BG_TOP    = (59, 130, 246)
GB_BG_BOTTOM = (17, 24, 39)
GB_W         = 820
GB_TITLE_STOPS = [
    (255, 240, 130),
    (170, 255, 190),
    (150, 255, 250),
    (150, 210, 255),
    (255, 240, 130),
]
GB_SUBHDR    = (254, 254, 165)
GB_NAME      = (255, 255, 255, 255)
GB_ROLE      = (254, 254, 165, 255)
GB_AV_RING   = (254, 254, 165, 255)
GB_CARD_FILL = (255, 255, 255, 34)
GB_CARD_BRD  = (255, 255, 255, 55)
GB_IDX       = (200, 220, 245, 160)
def _lerp_color(c1, c2, t):
    return tuple(round(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
def _gradient_color_at(t, stops=GB_TITLE_STOPS):
    t = max(0.0, min(1.0, t))
    n = len(stops) - 1
    seg = min(int(t * n), n - 1)
    local_t = (t * n) - seg
    return _lerp_color(stops[seg], stops[seg + 1], local_t)
def _make_bg_game(w, h):
    import numpy as np
    ys = np.linspace(0, 1, h, dtype=np.float32)
    top = np.array(GB_BG_TOP, dtype=np.float32)
    bot = np.array(GB_BG_BOTTOM, dtype=np.float32)
    col = top[None, :] * (1 - ys)[:, None] + bot[None, :] * ys[:, None]
    arr = np.repeat(col[:, None, :], w, axis=1)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")
def _title_block_game(img, title, subtitle="", width=GB_W):
    d = ImageDraw.Draw(img)
    f_title = _font(50, bold=True)
    total_w = sum(d.textlength(ch, font=f_title) for ch in title) or 1
    x = (width - total_w) / 2
    y = 54
    acc_w = 0.0
    for ch in title:
        cw = d.textlength(ch, font=f_title)
        t = (acc_w + cw / 2) / total_w
        fill = _gradient_color_at(t)
        d.text((x, y), ch, font=f_title, fill=fill)
        x += cw
        acc_w += cw
    y2 = y + 68
    if subtitle:
        f_sub = _font(32, bold=True)
        sw = d.textlength(subtitle, font=f_sub)
        d.text(((width - sw) / 2, y2), subtitle, font=f_sub, fill=GB_SUBHDR)
        y2 += 50
    return y2 + 18
def _card_game(img, box, radius=22):
    x1, y1, x2, y2 = map(int, box)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=GB_CARD_FILL,
                          outline=GB_CARD_BRD, width=2)
    img.alpha_composite(layer)
def draw_role_humans_game_bg(entries, out_path, title="DANH SÁCH QUẢN TRỊ BOT"):
    entries = [e for e in list(entries or []) if isinstance(e, dict)]
    width = GB_W
    pad = 44
    row_h = 96
    gap = 16
    sub_h = 58
    groups = []
    for e in entries:
        label = e.get("role_label", "")
        if groups and groups[-1][0] == label:
            groups[-1][1].append(e)
        else:
            groups.append((label, [e]))
    header_h = 54 + 68 + 18
    n_rows = len(entries)
    n_subs = len(groups)
    height = header_h + n_subs * sub_h + n_rows * (row_h + gap) + pad
    base = _make_bg_game(width, max(height, 600))
    img = Image.new("RGBA", (width, max(height, 600)), (0, 0, 0, 0))
    img.paste(base, (0, 0))
    y = _title_block_game(img, title, width=width)
    d = ImageDraw.Draw(img)
    avatars = _fetch_avatars(entries, size=68)
    f_name = _font(32, bold=True)
    f_role = _font(23, bold=True)
    f_idx = _font(23)
    f_sub = _font(29, bold=True)
    av_size = 68
    mask = _round_mask(av_size, av_size, av_size // 2)
    idx_counter = 0
    ai = 0
    for label, group_entries in groups:
        if label:
            sw = d.textlength(label, font=f_sub)
            d.text(((width - sw) / 2, y + 8), label, font=f_sub, fill=GB_SUBHDR)
        y += sub_h
        for e in group_entries:
            idx_counter += 1
            x1, x2 = pad, width - pad
            y1, y2 = y, y + row_h
            _card_game(img, (x1, y1, x2, y2), radius=22)
            d = ImageDraw.Draw(img)
            ax = x1 + 18
            ay = y1 + (row_h - av_size) // 2
            ring_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            rd = ImageDraw.Draw(ring_layer)
            rd.ellipse((ax - 4, ay - 4, ax + av_size + 4, ay + av_size + 4),
                       outline=GB_AV_RING, width=3)
            img.alpha_composite(ring_layer)
            if avatars[ai]:
                img.paste(avatars[ai], (ax, ay), mask)
            ai += 1
            tx = ax + av_size + 22
            max_w = x2 - tx - 64
            d.text((tx, y1 + 16), _fit(d, e.get("name", "Unknown"), f_name, max_w),
                   font=f_name, fill=GB_NAME)
            d.text((tx, y1 + 16 + 36), _fit(d, e.get("role_label", ""), f_role, max_w),
                   font=f_role, fill=GB_ROLE)
            idx_str = str(idx_counter)
            iw = d.textlength(idx_str, font=f_idx)
            d.text((x2 - 22 - iw, y1 + row_h / 2 - 13), idx_str, font=f_idx, fill=GB_IDX)
            y += row_h + gap
    img = img.crop((0, 0, width, min(img.height, y + pad)))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img.convert("RGB").save(out_path, "PNG")
    return out_path, img.width, img.height
def draw_admin_list(*, owner=None, admins=None, out_path, title="Role Humans",
                     sub_title="", source="Group", items_per_page=10):
    entries = []
    if owner:
        entries.append({**owner, "role_label": owner.get("role", "Chủ nhóm")})
    for a in (admins or []):
        entries.append({**a, "role_label": a.get("role", "Admin")})
    return draw_role_humans(entries[: int(items_per_page or 10) + 1], out_path, title=title)