import os
import math
from io import BytesIO
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H = 2560, 1440
_BASE_DIR = Path(__file__).resolve().parents[3]
_ASSET_FONT = _BASE_DIR / "assets" / "font"
_ASSET_FONTS = _BASE_DIR / "assets" / "fonts"
def _resolve_fonts():
    bold_candidates = [
        _ASSET_FONT / "BeVietnamPro" / "BeVietnamPro-Bold.ttf",
        _ASSET_FONT / "Opensans" / "static" / "Opensans" / "OpenSans-Bold.ttf",
        _ASSET_FONT / "Sarabun" / "Sarabun-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    semi_candidates = [
        _ASSET_FONT / "Opensans" / "static" / "Opensans" / "OpenSans-SemiBold.ttf",
        _ASSET_FONT / "BeVietnamPro" / "BeVietnamPro-Bold.ttf",
        _ASSET_FONT / "Sarabun" / "Sarabun-SemiBold.ttf",
        _ASSET_FONT / "Opensans" / "static" / "Opensans" / "OpenSans-Bold.ttf",
    ]
    reg_candidates = [
        _ASSET_FONT / "BeVietnamPro" / "BeVietnamPro-Regular.ttf",
        _ASSET_FONT / "Opensans" / "static" / "Opensans" / "OpenSans-Regular.ttf",
        _ASSET_FONT / "Sarabun" / "Sarabun-Regular.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    med_candidates = [
        _ASSET_FONT / "Opensans" / "static" / "Opensans" / "OpenSans-Medium.ttf",
        _ASSET_FONT / "BeVietnamPro" / "BeVietnamPro-Regular.ttf",
        _ASSET_FONT / "Sarabun" / "Sarabun-Medium.ttf",
        _ASSET_FONT / "Opensans" / "static" / "Opensans" / "OpenSans-Regular.ttf",
    ]
    def _first(cands):
        for p in cands:
            if p.exists():
                return str(p)
        return ""
    return {
        "bold": _first(bold_candidates),
        "semi": _first(semi_candidates),
        "reg": _first(reg_candidates),
        "med": _first(med_candidates),
    }
_FONTS = _resolve_fonts()
@lru_cache(maxsize=128)
def _get_font(size: int, weight: str = "reg"):
    path = _FONTS.get(weight) or _FONTS.get("reg") or ""
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default()
    except Exception:
        return None
C_WHITE = (255, 255, 255, 255)
C_WHITE_90 = (240, 240, 245, 230)
C_SILVER = (210, 210, 222, 255)
C_MUTED = (150, 150, 165, 255)
C_DARK_BG = (12, 12, 15)
C_CARD_BG = (22, 22, 27, 215)
C_CARD_BORDER = (255, 255, 255, 42)
C_BADGE_BG = (35, 35, 44, 230)
C_PILL_BORDER = (255, 255, 255, 60)
_mask_cache: dict = {}
def _rounded_mask(w: int, h: int, r: int, aa: int = 3):
    key = ("round", w, h, r)
    if key not in _mask_cache:
        mw, mh = w * aa, h * aa
        mr = int(min(r, w // 2, h // 2) * aa)
        m = Image.new("L", (mw, mh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, mw - 1, mh - 1), mr, fill=255)
        _mask_cache[key] = m.resize((w, h), Image.LANCZOS)
    return _mask_cache[key]
def _make_luxury_bg(w: int, h: int) -> Image.Image:
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        gbg = make_global_bg_canvas(w, h, blur=5, dark_alpha=160)
        if gbg is not None:
            return gbg
    except Exception:
        pass
    bg = Image.new("RGB", (w, h), (10, 10, 13))
    draw = ImageDraw.Draw(bg)
    for y in range(0, h, 2):
        t = y / h
        r = int(18 * (1 - t * 0.6) + 8 * (t * 0.6))
        g = int(19 * (1 - t * 0.6) + 8 * (t * 0.6))
        b = int(24 * (1 - t * 0.6) + 11 * (t * 0.6))
        draw.line([(0, y), (w, y)], fill=(r, g, b), width=2)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse((-150, -150, 900, 650), fill=(255, 255, 255, 14))
    gdraw.ellipse((w - 850, h - 550, w + 200, h + 200), fill=(255, 255, 255, 10))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    out = bg.convert("RGBA")
    out.alpha_composite(glow)
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gr_draw = ImageDraw.Draw(grid)
    step = 80
    for x in range(0, w, step):
        gr_draw.line([(x, 0), (x, h)], fill=(255, 255, 255, 3))
    for y in range(0, h, step):
        gr_draw.line([(0, y), (w, y)], fill=(255, 255, 255, 3))
    out.alpha_composite(grid)
    return out
def _load_cover(url: str, size: tuple) -> Image.Image:
    w, h = size
    blank = Image.new("RGBA", size, (25, 25, 30, 255))
    if not url or not str(url).startswith("http"):
        return blank
    try:
        r = requests.get(url, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            img = Image.open(BytesIO(r.content)).convert("RGBA")
            iw, ih = img.size
            target_ratio = w / h
            src_ratio = iw / ih
            if src_ratio > target_ratio:
                new_w = int(ih * target_ratio)
                img = img.crop(((iw - new_w) // 2, 0, (iw + new_w) // 2, ih))
            else:
                new_h = int(iw / target_ratio)
                img = img.crop((0, (ih - new_h) // 2, iw, (ih + new_h) // 2))
            return img.resize((w, h), Image.LANCZOS)
    except Exception:
        pass
    return blank
def _fit(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.ImageFont, max_w: int) -> str:
    text = str(text or "").strip()
    if draw.textlength(text, font=fnt) <= max_w:
        return text
    ell = "..."
    room = max_w - draw.textlength(ell, font=fnt)
    out = ""
    for ch in text:
        if draw.textlength(out + ch, font=fnt) > room:
            break
        out += ch
    return out.rstrip() + ell
def _wrap2(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.ImageFont, max_w: int) -> tuple:
    text = str(text or "").strip()
    words = text.split()
    if not words:
        return "", ""
    line1, line2 = [], []
    for w in words:
        trial = " ".join(line1 + [w])
        if draw.textlength(trial, font=fnt) <= max_w:
            line1.append(w)
        else:
            line2.append(w)
    l1 = " ".join(line1)
    l2 = " ".join(line2)
    if l2:
        l2 = _fit(draw, l2, fnt, max_w)
    return l1, l2
def _fmt_dur(ms) -> str:
    if isinstance(ms, str) and ":" in ms:
        return ms
    try:
        ms = int(ms or 0)
    except Exception:
        return "00:00"
    sec = ms if ms < 10000 else ms // 1000
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
def _fmt_num(n) -> str:
    try:
        n = int(n)
    except Exception:
        return "0"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)
def _extract(item: dict) -> tuple:
    author = item.get("author") or {}
    name = (
        author.get("nickname")
        or author.get("unique_id")
        or author.get("uniqueId")
        or "TikTok User"
    )
    handle = author.get("unique_id") or author.get("uniqueId") or ""
    vid = item.get("video") or {}
    cover = vid.get("cover") or item.get("cover") or item.get("origin_cover") or ""
    dur = vid.get("duration") or item.get("duration") or 0
    title = item.get("desc") or item.get("title") or "TikTok Video"
    stat = item.get("stat") or {}
    plays = stat.get("playCount") or item.get("play_count") or 0
    likes = stat.get("diggCount") or item.get("digg_count") or 0
    music = (item.get("music") or {}).get("title") or ""
    return title, name, handle, dur, cover, plays, likes, music
W = 1600
def draw_tiktok_list(items: list, out_path: str, keyword: str = ""):
    items = (items or [])[:9]
    n = len(items)
    if n == 0:
        n = 1
        items = [{}]
    COLS = 2 if n <= 4 else 3
    ROWS = max(1, math.ceil(n / COLS))
    PAD_X = 36
    PAD_Y = 108
    GAP_X = 22
    GAP_Y = 20
    CARD_H = 264 if COLS == 2 else 236
    canvas_w = W
    canvas_h = PAD_Y + ROWS * CARD_H + (ROWS - 1) * GAP_Y + 36
    CARD_W = (canvas_w - PAD_X * 2 - GAP_X * (COLS - 1)) // COLS
    THUMB_H = CARD_H - 24
    THUMB_W = min(int(THUMB_H * 0.66), int(CARD_W * 0.34))
    canvas = _make_luxury_bg(canvas_w, canvas_h)
    d = ImageDraw.Draw(canvas, "RGBA")
    f_badge = _get_font(22, "bold")
    f_keyword = _get_font(24, "semi")
    f_guide = _get_font(21, "med")
    brand_txt = "• TIKTOK SEARCH"
    bt_w = int(d.textlength(brand_txt, font=f_badge))
    brand_w = max(bt_w + 40, 210)
    brand_pill = Image.new("RGBA", (brand_w, 44), (0, 0, 0, 0))
    ImageDraw.Draw(brand_pill).rounded_rectangle(
        (0, 0, brand_w - 1, 43), radius=22, fill=(255, 255, 255, 26), outline=(255, 255, 255, 75), width=2
    )
    canvas.alpha_composite(brand_pill, (PAD_X, 34))
    d.text((PAD_X + (brand_w - bt_w) // 2, 44), brand_txt, font=f_badge, fill=C_WHITE)
    guide_txt = "Reply [ 1 - 9 ] để tải video  •  Reply [ 0 ] để huỷ"
    gw = int(d.textlength(guide_txt, font=f_guide))
    guide_x = canvas_w - PAD_X - gw
    d.text((guide_x, 45), guide_txt, font=f_guide, fill=C_SILVER)
    if keyword:
        kw_x = PAD_X + brand_w + 16
        kw_avail = max(120, guide_x - kw_x - 24)
        kw_display = _fit(d, f'"{keyword}"', f_keyword, kw_avail - 32)
        kw_w = int(d.textlength(kw_display, font=f_keyword))
        kw_box_w = min(kw_avail, max(kw_w + 32, 120))
        kw_pill = Image.new("RGBA", (kw_box_w, 44), (0, 0, 0, 0))
        ImageDraw.Draw(kw_pill).rounded_rectangle(
            (0, 0, kw_box_w - 1, 43), radius=22, fill=(255, 255, 255, 16), outline=(255, 255, 255, 45), width=1
        )
        canvas.alpha_composite(kw_pill, (kw_x, 34))
        d.text((kw_x + 16, 43), kw_display, font=f_keyword, fill=C_WHITE)
    div_y = 90
    for xi in range(PAD_X, canvas_w - PAD_X):
        t = (xi - PAD_X) / max(1, canvas_w - PAD_X * 2)
        alpha = int(70 * math.sin(t * math.pi))
        d.point((xi, div_y), fill=(255, 255, 255, alpha))
    f_title = _get_font(24 if COLS == 2 else 22, "bold")
    f_author = _get_font(20, "semi")
    f_handle = _get_font(18, "reg")
    f_stat = _get_font(18, "med")
    f_dur = _get_font(17, "bold")
    f_num = _get_font(19, "bold")
    covers = [None] * n
    def _fetch_one(idx):
        _, _, _, _, url, _, _, _ = _extract(items[idx])
        covers[idx] = _load_cover(url, (THUMB_W, THUMB_H))
    with ThreadPoolExecutor(max_workers=min(n, 12)) as ex:
        list(ex.map(_fetch_one, range(n)))
    for i in range(n):
        col = i % COLS
        row = i // COLS
        cx = PAD_X + col * (CARD_W + GAP_X)
        cy = PAD_Y + row * (CARD_H + GAP_Y)
        card_layer = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
        c_draw = ImageDraw.Draw(card_layer)
        c_draw.rounded_rectangle(
            (0, 0, CARD_W - 1, CARD_H - 1),
            radius=20,
            fill=C_CARD_BG,
            outline=C_CARD_BORDER,
            width=2,
        )
        canvas.alpha_composite(card_layer, (cx, cy))
        tx = cx + 12
        ty = cy + 12
        cov = covers[i]
        if cov:
            canvas.paste(cov, (tx, ty), _rounded_mask(THUMB_W, THUMB_H, 14))
            d.rounded_rectangle(
                (tx, ty, tx + THUMB_W - 1, ty + THUMB_H - 1),
                radius=14,
                outline=(255, 255, 255, 45),
                width=1,
            )
        num_str = f"0{i + 1}" if (i + 1) < 10 else str(i + 1)
        num_pill = Image.new("RGBA", (50, 28), (0, 0, 0, 0))
        np_draw = ImageDraw.Draw(num_pill)
        np_draw.rounded_rectangle(
            (0, 0, 49, 27), radius=14, fill=(15, 15, 18, 225), outline=(255, 255, 255, 130), width=1
        )
        canvas.alpha_composite(num_pill, (tx + 8, ty + 8))
        d.text((tx + 20, ty + 12), num_str, font=f_num, fill=C_WHITE)
        title, name, handle, dur, _, plays, likes, music = _extract(items[i])
        dur_str = _fmt_dur(dur)
        dw = int(d.textlength(dur_str, font=f_dur))
        dur_pill = Image.new("RGBA", (dw + 18, 26), (0, 0, 0, 0))
        dp_draw = ImageDraw.Draw(dur_pill)
        dp_draw.rounded_rectangle(
            (0, 0, dw + 17, 25), radius=13, fill=(10, 10, 12, 210), outline=(255, 255, 255, 60), width=1
        )
        dp_x = max(tx + 6, tx + THUMB_W - dw - 24)
        canvas.alpha_composite(dur_pill, (dp_x, ty + THUMB_H - 34))
        d.text((dp_x + 9, ty + THUMB_H - 30), dur_str, font=f_dur, fill=C_WHITE)
        info_x = tx + THUMB_W + 18
        info_w = max(80, cx + CARD_W - info_x - 16)
        cur_y = cy + 20
        l1, l2 = _wrap2(d, title, f_title, info_w)
        d.text((info_x, cur_y), l1 or "TikTok Video", font=f_title, fill=C_WHITE)
        cur_y += 30 if COLS == 2 else 27
        if l2:
            d.text((info_x, cur_y), l2, font=f_title, fill=C_WHITE)
            cur_y += 34 if COLS == 2 else 30
        else:
            cur_y += 8
        author_display = _fit(d, f"@{handle}" if handle else name, f_author, info_w)
        d.text((info_x, cur_y), author_display, font=f_author, fill=C_SILVER)
        cur_y += 32
        plays_s = f"Views: {_fmt_num(plays)}"
        likes_s = f"Likes: {_fmt_num(likes)}"
        stat_combined = _fit(d, f"{plays_s}  •  {likes_s}", f_stat, info_w - 22)
        stat_w = min(info_w, int(d.textlength(stat_combined, font=f_stat)) + 22)
        stat_pill = Image.new("RGBA", (stat_w, 30), (0, 0, 0, 0))
        sp_draw = ImageDraw.Draw(stat_pill)
        sp_draw.rounded_rectangle(
            (0, 0, stat_w - 1, 29), radius=15, fill=(255, 255, 255, 16), outline=(255, 255, 255, 38), width=1
        )
        canvas.alpha_composite(stat_pill, (info_x, cur_y))
        d.text((info_x + 11, cur_y + 5), stat_combined, font=f_stat, fill=C_WHITE_90)
        cur_y += 40
        if music and cur_y + 24 < cy + CARD_H - 12:
            music_s = _fit(d, f"Nhạc: {music}", f_handle, info_w)
            d.text((info_x, cur_y), music_s, font=f_handle, fill=C_MUTED)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas.convert("RGB").save(out_path, "JPEG", quality=93, optimize=True)
    return out_path