from app.core.index import *
from src.services.data.chatCounter import (
    get_top_group, get_top_global, reset_data,
)
from src.services.data.chatDayWeekMonth import (
    topChatListener, get_dwm_top,
)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import requests, os, time, math, re, unicodedata, random
CACHE_DIR = "data/assets/cache/image"
try:
    _hq_url
except NameError:
    def _hq_url(url: str) -> str:
        if not url or not isinstance(url, str):
            return url or ""
        u = url.strip()
        u = re.sub(r"/avatars/\d+(x\d+)?/", "/avatars/large/", u)
        u = re.sub(r"([?&])(w|h|width|height|size)=\d+", "", u)
        u = re.sub(r"[?&]$", "", u)
        return u
def _with_retry(fn, attempts=3, base_delay=0.5, retry_exceptions=(Exception,)):
    last_err = None
    for i in range(attempts):
        try:
            return fn()
        except retry_exceptions as e:
            last_err = e
            if i < attempts - 1:
                time.sleep(base_delay * (i + 1))
    raise last_err
RANK_DIR = Path("data/assets/rank")
RANK_TIERS = [
    "dong", "bac", "vang", "bachkim",
    "kimcuong", "caothu", "tinhanh", "chientuong",
]
W = 1200
PAD = 34
White = (248, 250, 255)
Sub   = (165, 178, 205)
Dim   = (118, 132, 160)
Gold  = (250, 204, 21)
Silver = (203, 213, 225)
Bronze = (251, 146, 60)
Cyan   = (56, 189, 248)
FONT_SEARCH_DIRS = [
    Path("assets/font/BeVietnamPro"),
    Path("assets/font"),
    Path("assets/fonts/BeVietnamPro"),
    Path("assets/fonts"),
    Path("data/assets/font/BeVietnamPro"),
    Path("data/assets/font"),
    Path("fonts/BeVietnamPro"),
    Path("fonts"),
]
FONT_BOLD_NAMES = [
    "BeVietnamPro-Bold.ttf", "BeVietnamPro-SemiBold.ttf", "BeVietnamPro-ExtraBold.ttf",
    "BeVietnamPro-Black.ttf", "bevietnampro-bold.ttf", "BeVietnamProBold.ttf",
]
FONT_REGULAR_NAMES = [
    "BeVietnamPro-Regular.ttf", "BeVietnamPro-Medium.ttf", "BeVietnamPro-Light.ttf",
    "bevietnampro-regular.ttf", "BeVietnamProRegular.ttf",
]
_fcache: dict = {}
_font_path_cache: dict = {}
def _find_font_file(bold: bool) -> str:
    key = "bold" if bold else "regular"
    if key in _font_path_cache:
        return _font_path_cache[key]
    names = FONT_BOLD_NAMES if bold else FONT_REGULAR_NAMES
    for d in FONT_SEARCH_DIRS:
        if not d.exists():
            continue
        for name in names:
            p = d / name
            if p.exists():
                _font_path_cache[key] = str(p)
                return str(p)
    keyword = "bold" if bold else None
    fallback_any = None
    for d in FONT_SEARCH_DIRS:
        if not d.exists():
            continue
        for ext in ("*.ttf", "*.otf", "*.TTF", "*.OTF"):
            for p in sorted(d.rglob(ext)):
                fallback_any = fallback_any or str(p)
                low = p.name.lower()
                if "bevietnam" in low:
                    if bold and ("bold" in low or "semibold" in low or "black" in low):
                        _font_path_cache[key] = str(p)
                        return str(p)
                    if not bold and ("regular" in low or "medium" in low):
                        _font_path_cache[key] = str(p)
                        return str(p)
    if fallback_any:
        _font_path_cache[key] = fallback_any
        return fallback_any
    _font_path_cache[key] = ""
    return ""
def _font(sz: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    key = (sz, bold)
    if key in _fcache:
        return _fcache[key]
    path = _find_font_file(bold)
    if path:
        try:
            f = ImageFont.truetype(path, sz)
            _fcache[key] = f
            return f
        except Exception:
            pass
    f = ImageFont.load_default()
    _fcache[key] = f
    return f
def _alpha_rrect(canvas: Image.Image, box, radius: int, fill=None, outline=None, width: int = 1):
    x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    bw, bh = max(1, x2 - x1), max(1, y2 - y1)
    layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        (0, 0, bw - 1, bh - 1), radius=radius, fill=fill, outline=outline, width=width
    )
    canvas.alpha_composite(layer, (x1, y1))
def _studio_gradient(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / max(1, w - 1)
    yn = yy / max(1, h - 1)
    top = np.array([10.0, 14.0, 28.0], dtype=np.float32)
    mid = np.array([16.0, 18.0, 36.0], dtype=np.float32)
    bot = np.array([9.0, 11.0, 22.0], dtype=np.float32)
    t1 = np.clip(yn * 2.0, 0.0, 1.0)[..., None]
    t2 = np.clip((yn - 0.5) * 2.0, 0.0, 1.0)[..., None]
    rgb = np.where(yn[..., None] < 0.5, top + (mid - top) * t1, mid + (bot - mid) * t2)
    # Subtle ambient radial spotlights (violet top-left, cyan top-right, indigo center-bottom)
    g1 = np.exp(-(((xn - 0.14) / 0.34) ** 2 + ((yn - 0.12) / 0.32) ** 2))[..., None]
    g2 = np.exp(-(((xn - 0.88) / 0.36) ** 2 + ((yn - 0.10) / 0.30) ** 2))[..., None]
    g3 = np.exp(-(((xn - 0.50) / 0.42) ** 2 + ((yn - 0.88) / 0.34) ** 2))[..., None]
    rgb = rgb + g1 * np.array([62.0, 34.0, 108.0], dtype=np.float32) * 0.48
    rgb = rgb + g2 * np.array([22.0, 74.0, 112.0], dtype=np.float32) * 0.42
    rgb = rgb + g3 * np.array([42.0, 30.0, 88.0], dtype=np.float32) * 0.32
    # Gentle vignette
    dist = np.sqrt(((xn - 0.5) * 1.15) ** 2 + ((yn - 0.46) * 1.08) ** 2)
    vig = np.clip(1.0 - (dist ** 2) * 0.42, 0.62, 1.0)[..., None]
    rgb = np.clip(rgb * vig, 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB").convert("RGBA")
def make_background(w: int, h: int) -> Image.Image:
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        gbg = make_global_bg_canvas(w, h, blur=5, dark_alpha=156)
        if gbg is not None:
            return gbg
    except Exception:
        pass
    return _studio_gradient(w, h)
def round_mask(w, h, radius, aa=4):
    s = aa
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w*s-1, h*s-1), radius * s, fill=255)
    return m.resize((w, h), Image.LANCZOS)
def circle_mask(size, aa=4):
    s = size * aa
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).ellipse((0, 0, s, s), fill=255)
    return m.resize((size, size), Image.LANCZOS)
def glass(canvas, box, radius=24, alpha=(255, 255, 255, 24), blur=8):
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    blur_img = canvas.crop(box).filter(ImageFilter.GaussianBlur(blur))
    layer = Image.alpha_composite(blur_img, Image.new("RGBA", (bw, bh), alpha))
    mask = round_mask(bw, bh, radius)
    canvas.paste(layer, box, mask)
    bp = 5
    bl = Image.new("RGBA", (bw + bp * 2, bh + bp * 2), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bl)
    bd.rounded_rectangle((bp, bp, bw + bp, bh + bp), radius, outline=(255, 255, 255, 10), width=1)
    bl = bl.filter(ImageFilter.GaussianBlur(0.4))
    canvas.alpha_composite(bl, (x1 - bp, y1 - bp))
def load_avatar(url, size):
    def blank():
        return Image.new("RGBA", (size, size), (30, 33, 48, 255))
    if not url or not isinstance(url, str) or not url.strip():
        return blank()
    url = url.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return blank()
    def _get():
        r = requests.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        if not r.content:
            raise ValueError("empty avatar response")
        return r.content
    try:
        content = _with_retry(
            _get, attempts=2, base_delay=0.3,
            retry_exceptions=(
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
                requests.exceptions.ChunkedEncodingError,
                ConnectionResetError,
            ),
        )
        im = Image.open(BytesIO(content)).convert("RGBA")
        return im.resize((size, size), Image.LANCZOS)
    except Exception:
        return blank()
def fit_text(d, text, font, max_w):
    t = str(text or "")
    if not t:
        return ""
    while t and d.textbbox((0, 0), t, font=font)[2] > max_w:
        t = t[:-1]
    if len(t) < len(str(text or "")):
        t = t[:-3] + "..." if len(t) > 3 else t
    return t
_rank_img_cache: dict = {}
def _rank_tier_name(rank: int, total: int) -> str:
    n_tiers = len(RANK_TIERS)
    total   = max(total, 1)
    idx = math.ceil(rank / total * n_tiers) - 1
    idx = min(max(idx, 0), n_tiers - 1)
    return RANK_TIERS[n_tiers - 1 - idx]
def _load_rank_icon(tier: str, size: int) -> "Image.Image | None":
    key = (tier, size)
    if key in _rank_img_cache:
        return _rank_img_cache[key]
    icon = None
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = RANK_DIR / f"{tier}{ext}"
        if p.exists():
            try:
                raw = Image.open(p).convert("RGBA")
                icon = raw.resize((size, size), Image.LANCZOS)
                break
            except Exception:
                icon = None
    _rank_img_cache[key] = icon
    return icon
def draw_rank_icon(canvas: Image.Image, cx: int, cy: int, rank: int,
                   total: int, size: int):
    tier = _rank_tier_name(rank, total)
    icon = _load_rank_icon(tier, size)
    if icon is None:
        return
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(
        (cx - size//2 - 4, cy - size//2 - 4, cx + size//2 + 4, cy + size//2 + 4),
        fill=(255, 255, 255, 30)
    )
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(6)))
    canvas.alpha_composite(icon, (cx - size // 2, cy - size // 2))
def _make_initial_avatar(name: str, size: int, accent: tuple) -> Image.Image:
    im = Image.new("RGBA", (size, size), (28, 34, 54, 255))
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((0, 0, size - 1, size - 1), fill=(*accent, 42))
    initial = (str(name or "?").strip()[:1] or "?").upper()
    fn = _font(max(18, int(size * 0.44)), bold=True)
    bb = d.textbbox((0, 0), initial, font=fn)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((size - tw) // 2 - bb[0], (size - th) // 2 - bb[1]), initial, font=fn, fill=(242, 246, 255, 255))
    return im
def _draw_avatar_ring(canvas: Image.Image, av: Image.Image, cx: int, cy: int, size: int, ring_color: tuple, ring_w: int = 3):
    r_outer = size // 2 + ring_w + 2
    glow = Image.new("RGBA", (r_outer * 2 + 24, r_outer * 2 + 24), (0, 0, 0, 0))
    gc = r_outer + 12
    ImageDraw.Draw(glow).ellipse(
        (gc - r_outer - 2, gc - r_outer - 2, gc + r_outer + 2, gc + r_outer + 2),
        fill=(*ring_color, 85),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(7))
    canvas.alpha_composite(glow, (cx - gc, cy - gc))
    d = ImageDraw.Draw(canvas, "RGBA")
    d.ellipse((cx - size // 2 - ring_w, cy - size // 2 - ring_w, cx + size // 2 + ring_w, cy + size // 2 + ring_w), fill=(*ring_color, 235))
    mask = circle_mask(size)
    canvas.paste(av, (cx - size // 2, cy - size // 2), mask)
def draw_topchat(ranked, group_name, group_avatar_url=None, out_path=None, subtitle=None):
    ranked = list(ranked or [])[:15]
    n = len(ranked)
    total = max(n, 1)
    top3 = ranked[:3]
    rest = ranked[3:]
    total_msgs = sum(int(c or 0) for _, c in ranked)
    max_cnt = max((int(c or 0) for _, c in ranked), default=1) or 1
    content_w = W - PAD * 2
    HEADER_H = 104
    PODIUM_H = 292 if top3 else 0
    PODIUM_GAP = 26 if (top3 and rest) else 0
    COLS = 2 if len(rest) >= 2 else 1
    COL_GAP = 16
    ROW_GAP = 12
    ROW_H = 88
    rows_n = math.ceil(len(rest) / COLS) if rest else 0
    GRID_H = (rows_n * ROW_H + max(0, rows_n - 1) * ROW_GAP) if rows_n else 0
    FOOTER_H = 48
    H = PAD + HEADER_H + PODIUM_H + PODIUM_GAP + GRID_H + FOOTER_H + 12
    if n == 0:
        H = 260
    img = make_background(W, H)
    # Fetch avatars in parallel
    av_tasks = {}
    def _fetch_av(url, sz, name, accent):
        if url and isinstance(url, str) and url.strip().startswith(("http://", "https://")):
            im = load_avatar(url, sz)
            # detect blank fallback
            if im.getpixel((sz // 2, sz // 2))[:3] != (30, 33, 48):
                return im
        return _make_initial_avatar(name, sz, accent)
    accents_top = {1: Gold, 2: Silver, 3: Bronze}
    with ThreadPoolExecutor(max_workers=8) as ex:
        if group_avatar_url:
            av_tasks["group"] = ex.submit(_fetch_av, group_avatar_url, 64, group_name, Cyan)
        for i, (u, _) in enumerate(ranked):
            rank = i + 1
            sz = 92 if rank == 1 else (80 if rank <= 3 else 58)
            acc = accents_top.get(rank, (129, 140, 248))
            av_tasks[i] = ex.submit(_fetch_av, u.get("avatar", ""), sz, u.get("name", "?"), acc)
        avatars = {k: fut.result() for k, fut in av_tasks.items()}
    d = ImageDraw.Draw(img, "RGBA")
    # === Header ===
    hy = PAD
    hx = PAD
    f_total = _font(19, bold=True)
    tot_txt = f"Tổng: {total_msgs:,} tin nhắn"
    tot_w = int(d.textlength(tot_txt, font=f_total)) + 34
    tot_x = W - PAD - tot_w
    _alpha_rrect(img, (tot_x, hy + 16, tot_x + tot_w, hy + 60), 22, (56, 189, 248, 28), (56, 189, 248, 120), 1)
    d.text((tot_x + 17, hy + 26), tot_txt, font=f_total, fill=(212, 244, 255))
    if "group" in avatars:
        _draw_avatar_ring(img, avatars["group"], hx + 34, hy + 38, 64, Cyan, ring_w=2)
        tx = hx + 84
    else:
        tx = hx
    max_title_w = max(200, tot_x - tx - 24)
    f_title = _font(32, bold=True)
    f_sub = _font(17, bold=False)
    g_title = fit_text(d, (group_name or "TOP CHAT NHÓM").upper(), f_title, max_title_w)
    d.text((tx, hy + 10), g_title, font=f_title, fill=White)
    sub_lbl = subtitle or "BẢNG XẾP HẠNG TƯƠNG TÁC NHÓM"
    sub_txt = f"{sub_lbl.upper()}  •  {n} THÀNH VIÊN"
    d.text((tx, hy + 52), fit_text(d, sub_txt, f_sub, max_title_w), font=f_sub, fill=Sub)
    # Gradient divider line
    div_y = PAD + 88
    for xi in range(PAD, W - PAD, 2):
        t = (xi - PAD) / max(1, content_w)
        a = int(95 * math.sin(t * math.pi))
        d.line((xi, div_y, xi + 1, div_y), fill=(148, 163, 255, a), width=1)
    if not ranked:
        f_empty = _font(24, bold=False)
        et = "Chưa có dữ liệu tin nhắn."
        ew = d.textlength(et, font=f_empty)
        d.text(((W - ew) // 2, div_y + 52), et, font=f_empty, fill=Sub)
        if out_path is None:
            out_path = f"data/cache/topchat_{int(time.time())}_{random.randint(100,999)}.jpg"
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        img.convert("RGB").save(out_path, "JPEG", quality=93, optimize=True)
        return out_path, W, H
    # === Top 3 Podium ===
    py_base = PAD + HEADER_H
    if len(top3) == 3:
        order = [(1, 2), (0, 1), (2, 3)]  # (#2 left, #1 center, #3 right)
    else:
        order = [(i, i + 1) for i in range(len(top3))]
    p_gap = 18
    p_cnt = len(order)
    if p_cnt == 3:
        card_w = (content_w - p_gap * 2) // 3
        start_x = PAD
    else:
        card_w = min(400, (content_w - p_gap * max(0, p_cnt - 1)) // p_cnt)
        total_pw = p_cnt * card_w + max(0, p_cnt - 1) * p_gap
        start_x = (W - total_pw) // 2
    f_p_rank = _font(19, bold=True)
    f_p_name = _font(24, bold=True)
    f_p_cnt  = _font(21, bold=True)
    f_p_pct  = _font(16, bold=False)
    for slot, (idx, rank) in enumerate(order):
        u, ct = ranked[idx]
        ct = int(ct or 0)
        accent = accents_top.get(rank, Silver)
        ch = PODIUM_H if rank == 1 else PODIUM_H - 18
        cx1 = start_x + slot * (card_w + p_gap)
        cy1 = py_base + (0 if rank == 1 else 18)
        cx2 = cx1 + card_w
        cy2 = cy1 + ch
        fill_a = 30 if rank == 1 else 20
        _alpha_rrect(
            img, (cx1, cy1, cx2, cy2), 24,
            fill=(*accent, fill_a) if rank == 1 else (255, 255, 255, 16),
            outline=(*accent, 175 if rank == 1 else 95),
            width=2 if rank == 1 else 1,
        )
        # Top subtle accent bar
        _alpha_rrect(img, (cx1 + 26, cy1 + 1, cx2 - 26, cy1 + 5), 2, (*accent, 210))
        # Rank pill (top-left)
        rp_txt = f"#{rank}"
        rp_w = int(d.textlength(rp_txt, font=f_p_rank)) + 26
        _alpha_rrect(img, (cx1 + 18, cy1 + 16, cx1 + 18 + rp_w, cy1 + 48), 16, (*accent, 44), (*accent, 160), 1)
        d.text((cx1 + 31, cy1 + 21), rp_txt, font=f_p_rank, fill=accent)
        # Rank emblem (top-right)
        draw_rank_icon(img, cx2 - 38, cy1 + 34, rank=rank, total=total, size=44)
        # Centered avatar with ring
        av_sz = 92 if rank == 1 else 80
        av_cy = cy1 + (98 if rank == 1 else 90)
        _draw_avatar_ring(img, avatars[idx], (cx1 + cx2) // 2, av_cy, av_sz, accent, ring_w=3 if rank == 1 else 2)
        # Name
        name_txt = fit_text(d, u.get("name", "Unknown"), f_p_name, card_w - 36)
        nw = d.textlength(name_txt, font=f_p_name)
        ny = av_cy + av_sz // 2 + 18
        d.text(((cx1 + cx2 - nw) // 2, ny), name_txt, font=f_p_name, fill=White)
        # Count
        cnt_txt = f"{ct:,} tin nhắn"
        cw = d.textlength(cnt_txt, font=f_p_cnt)
        d.text(((cx1 + cx2 - cw) // 2, ny + 34), cnt_txt, font=f_p_cnt, fill=accent)
        # Share %
        pct = (ct / total_msgs * 100.0) if total_msgs > 0 else 0.0
        pct_txt = f"{pct:.1f}% tổng tin nhóm"
        pw = d.textlength(pct_txt, font=f_p_pct)
        d.text(((cx1 + cx2 - pw) // 2, ny + 64), pct_txt, font=f_p_pct, fill=Sub)
    # === Rank #4 - #15 Grid ===
    if rest:
        gy = py_base + PODIUM_H + PODIUM_GAP
        col_w = (content_w - COL_GAP * (COLS - 1)) // COLS
        f_r_num  = _font(20, bold=True)
        f_r_name = _font(21, bold=True)
        f_r_cnt  = _font(17, bold=False)
        for j, (u, ct) in enumerate(rest):
            idx = j + 3
            rank = idx + 1
            ct = int(ct or 0)
            col = j % COLS
            row = j // COLS
            rx1 = PAD + col * (col_w + COL_GAP)
            ry1 = gy + row * (ROW_H + ROW_GAP)
            rx2 = rx1 + col_w
            ry2 = ry1 + ROW_H
            _alpha_rrect(
                img, (rx1, ry1, rx2, ry2), 18,
                fill=(255, 255, 255, 14),
                outline=(148, 163, 255, 50),
                width=1,
            )
            # Rank badge
            rb_txt = f"#{rank:02d}"
            rb_w = 56
            _alpha_rrect(img, (rx1 + 14, ry1 + (ROW_H - 36) // 2, rx1 + 14 + rb_w, ry1 + (ROW_H + 36) // 2), 12, (99, 102, 241, 38), (129, 140, 248, 110), 1)
            rtw = d.textlength(rb_txt, font=f_r_num)
            d.text((rx1 + 14 + (rb_w - rtw) // 2, ry1 + (ROW_H - 24) // 2), rb_txt, font=f_r_num, fill=(199, 210, 254))
            # Avatar
            av_sz = 58
            av_cx = rx1 + 14 + rb_w + 16 + av_sz // 2
            av_cy = ry1 + ROW_H // 2
            _draw_avatar_ring(img, avatars[idx], av_cx, av_cy, av_sz, (148, 163, 255), ring_w=2)
            # Rank icon on right
            rk_sz = 46
            rk_cx = rx2 - 16 - rk_sz // 2
            draw_rank_icon(img, rk_cx, av_cy, rank=rank, total=total, size=rk_sz)
            # Name + count + progress bar
            tx_i = av_cx + av_sz // 2 + 16
            avail_w = max(80, rk_cx - rk_sz // 2 - 14 - tx_i)
            name_i = fit_text(d, u.get("name", "Unknown"), f_r_name, avail_w)
            d.text((tx_i, ry1 + 14), name_i, font=f_r_name, fill=White)
            cnt_i = f"{ct:,} tin nhắn"
            d.text((tx_i, ry1 + 43), cnt_i, font=f_r_cnt, fill=Sub)
            # Compact proportional progress bar
            bar_x = tx_i
            bar_y = ry1 + 70
            bar_w = avail_w
            bar_h = 6
            _alpha_rrect(img, (bar_x, bar_y, bar_x + bar_w, bar_y + bar_h), 3, (255, 255, 255, 24))
            fill_w = max(6, int(bar_w * (ct / max_cnt)))
            _alpha_rrect(img, (bar_x, bar_y, bar_x + fill_w, bar_y + bar_h), 3, (129, 140, 248, 220))
    # Footer
    f_foot = _font(15, bold=False)
    foot_txt = "Dùng ,chat day | week | month để xem theo ngày / tuần / tháng"
    fw = d.textlength(foot_txt, font=f_foot)
    d.text(((W - fw) // 2, H - 34), foot_txt, font=f_foot, fill=Dim)
    if out_path is None:
        out_path = f"data/cache/topchat_{int(time.time())}_{random.randint(100,999)}.jpg"
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img.convert("RGB").save(out_path, "JPEG", quality=93, optimize=True)
    return out_path, W, H
def _fetch_user_info(self, uid: str) -> tuple:
    name = ""
    try:
        name = self.userName(uid) or ""
    except Exception:
        name = ""
    avatar = ""
    try:
        info = _with_retry(lambda: self.fetchUserInfo(str(uid)), attempts=3, base_delay=0.5)
        profiles = getattr(info, "changed_profiles", {}) or {}
        profile  = profiles.get(str(uid)) or {}
        if not name:
            name = (
                profile.get("displayName") or profile.get("name") or
                profile.get("zaloName") or profile.get("username") or ""
            )
        url = (
            profile.get("avatar")    or profile.get("avt") or
            profile.get("fullAvt")   or profile.get("avatarUrl") or
            profile.get("bgavatar")  or ""
        )
        if url:
            avatar = _hq_url(url)
    except Exception as e:
        logger.errorw(f"fetch user info error ({uid}): {e}")
    return (name or str(uid)), avatar
def _fetch_group_info(self, thread_id: str) -> tuple:
    try:
        info = _with_retry(lambda: self.fetchGroupInfo(str(thread_id)), attempts=3, base_delay=0.5)
        gdata = getattr(info, "gridInfoMap", {}) or {}
        g     = gdata.get(str(thread_id)) or {}
        name  = g.get("name") or ""
        avatar = (
            g.get("avt")       or
            g.get("avatar")    or
            g.get("fullAvt")   or
            g.get("avatarUrl") or
            ""
        )
        if avatar:
            avatar = _hq_url(avatar)
        return name, avatar
    except Exception as e:
        logger.errorw(f"fetch group info error ({thread_id}): {e}")
        return "", ""
def _send_card(self, entries, title, data, userId, threadId, type,
               group_name=None, group_avatar=None):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        out = os.path.join(CACHE_DIR, f"topchat_{threadId}_{int(time.time())}.jpg")
        ranked = [({"name": e.get("name", "?"), "avatar": e.get("avatar", "")}, e["count"])
                  for e in entries]
        _, w, h = draw_topchat(
            ranked,
            group_name or title,
            group_avatar_url=group_avatar,
            out_path=out,
            subtitle=title,
        )
        name    = self.userName(userId)
        mention = Mention(userId, offset=0, length=len(name))
        caption = Message(
            text=f"{name}\n{title}",
            mention=mention,
        )
        _with_retry(
            lambda: self.sendLocalImage(out, threadId, type, width=w, height=h, message=caption),
            attempts=3, base_delay=0.8,
        )
        try:
            os.remove(out)
        except Exception:
            pass
    except Exception as e:
        logger.errorw(f"topchat draw error: {e}")
        self.replyMessageStyle(
            f"Lỗi vẽ card: {e}", data, threadId, type,
            color="r", title="ERROR", userId=userId,
        )
def _format_text(entries: list, title: str) -> str:
    lines  = [f"🏆 {title}\n"]
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    for e in entries:
        icon = medals.get(e["rank"], f"#{e['rank']}")
        lines.append(f"{icon} {e['name']}  —  {e['count']:,} tin nhắn")
    return "\n".join(lines)
def _enrich_user_entries(self, entries: list) -> list:
    out = []
    for e in entries:
        uid = e.get("userId", "")
        name, avatar = _fetch_user_info(self, uid)
        out.append({**e, "name": name, "avatar": avatar})
    return out
def _enrich_group_entries(self, entries: list) -> list:
    out = []
    for e in entries:
        gid = e.get("groupId", "")
        name, avatar = _fetch_group_info(self, gid)
        out.append({**e, "name": name or gid, "avatar": avatar})
    return out
def topChatCommand(self, message, data, userId, threadId, type):
    msg_text = (getattr(message, "text", None) or str(message) or "").strip().lower()
    tokens   = msg_text.split()
    is_global = "global" in tokens
    is_text   = "text"   in tokens
    if is_global:
        raw          = get_top_global(self.uid, n=15)
        entries      = _enrich_group_entries(self, raw)
        title        = "TOP NHÓM NHẮN TIN NHIỀU NHẤT"
        group_name   = self.userName(self.uid) or title
        group_avatar = None
    else:
        raw          = get_top_group(self.uid, threadId, n=15)
        entries      = _enrich_user_entries(self, raw)
        title        = "TOP CHAT NHÓM"
        group_name, group_avatar = _fetch_group_info(self, threadId)
        group_name   = group_name or title
    if not entries:
        return self.replyMessageStyle(
            "Chưa có dữ liệu tin nhắn nào được ghi nhận.",
            data, threadId, type,
            color="yl", title="THÔNG BÁO", userId=userId,
        )
    if is_text:
        self.replyMessageStyle(
            _format_text(entries, title),
            data, threadId, type,
            color="gr", title=title, userId=userId,
        )
    else:
        _send_card(self, entries, title, data, userId, threadId, type,
                  group_name=group_name, group_avatar=group_avatar)
    self.sendReaction(data, "👌", threadId, type, 100000000)
DWM_PERIODS = {
    "day":   ("daily",   "TOP CHAT NGÀY"),
    "week":  ("weekly",  "TOP CHAT TUẦN"),
    "month": ("monthly", "TOP CHAT THÁNG"),
}
def dwmTopChatCommand(self, message, data, userId, threadId, type, period_kw):
    is_text = "text" in (getattr(message, "text", None) or "").strip().lower().split()
    period, title = DWM_PERIODS[period_kw]
    raw     = get_dwm_top(self.uid, threadId, period, n=15)
    entries = _enrich_user_entries(self, raw)
    if not entries:
        return self.replyMessageStyle(
            "Chưa có dữ liệu tin nhắn nào được ghi nhận cho mốc thời gian này.",
            data, threadId, type,
            color="yl", title="THÔNG BÁO", userId=userId,
        )
    if is_text:
        self.replyMessageStyle(
            _format_text(entries, title),
            data, threadId, type,
            color="gr", title=title, userId=userId,
        )
    else:
        group_name, group_avatar = _fetch_group_info(self, threadId)
        _send_card(self, entries, title, data, userId, threadId, type,
                  group_name=group_name or title, group_avatar=group_avatar)
    self.sendReaction(data, "👌", threadId, type, 100000000)
def resetDataCommand(self, message, data, userId, threadId, type):
    from app.module.commandLoader import PermissionLevel
    settings = read_settings(self.uid)
    dev_list = settings.get("developerAdmin", [])
    if str(userId) not in dev_list:
        return self.replyMessageStyle(
            "Lệnh này chỉ dành cho Developer.",
            data, threadId, type,
            color="r", title="PERMISSION DENIED", userId=userId,
        )
    msg_text = (getattr(message, "text", None) or "").strip()
    tokens   = msg_text.split()
    rest     = tokens[3:] if len(tokens) > 3 else []
    from app.helpers.methods import extractUids
    mentioned_uids = extractUids(data)
    if rest and rest[0].lower() == "all":
        deleted = reset_data(bot_uid=None)
        return self.replyMessageStyle(
            f"Đã xoá toàn bộ data chat của tất cả bot.\n"
            f"Tổng file đã xoá: {deleted}",
            data, threadId, type,
            color="r", title="RESET ALL", userId=userId,
        )
    if mentioned_uids:
        lines = []
        for uid in mentioned_uids:
            deleted = reset_data(bot_uid=str(uid))
            name    = self.userName(uid)
            lines.append(f"Bot {name} ({uid}): đã xoá {deleted} file")
        return self.replyMessageStyle(
            "\n".join(lines),
            data, threadId, type,
            color="yl", title="RESET BOT", userId=userId,
        )
    deleted = reset_data(bot_uid=str(self.uid))
    return self.replyMessageStyle(
        f"Đã xoá data chat của bot này ({self.uid}).\n"
        f"Tổng file đã xoá: {deleted}",
        data, threadId, type,
        color="yl", title="RESET SELF", userId=userId,
    )
def alysCommand(self, message, data, userId, threadId, type):
    msg_text = (getattr(message, "text", None) or "").strip().lower()
    tokens   = msg_text.split()
    if len(tokens) >= 3 and tokens[1] == "reset" and tokens[2] == "data":
        return resetDataCommand(self, message, data, userId, threadId, type)
    if len(tokens) >= 2 and tokens[1] in DWM_PERIODS:
        return dwmTopChatCommand(self, message, data, userId, threadId, type, tokens[1])
    return topChatCommand(self, message, data, userId, threadId, type)
dependencies = {
    "name":        "chat",
    "permission":  0,
    "cooldown":    10,
    "description": "Xem top nhắn tin nhiều nhất kèm rank Liên Quân. alys day/week/month để xem theo ngày/tuần/tháng. alys reset data để xoá data (Developer only).",
    "main":        alysCommand,
}