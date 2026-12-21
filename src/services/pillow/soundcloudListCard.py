import os
import math
import threading
import requests
from io import BytesIO
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W = 1600
PAD = 32
HEADER_H = 66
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
        "reg":  _first(reg_candidates),
        "med":  _first(med_candidates),
    }
_FONTS = _resolve_fonts()
@lru_cache(maxsize=128)
def _get_font(size: int, weight: str = "reg") -> ImageFont.FreeTypeFont:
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
SC_ORANGE       = (255,  85,   0)
SC_ORANGE_LIGHT = (255, 155,  75)
BG_TL           = ( 14,  12,  12)
BG_BR           = (  8,   7,   7)
_mask_cache: dict = {}
def _get_rounded_mask(w: int, h: int, r: int, aa: int = 4) -> Image.Image:
    key = ("round", w, h, r)
    if key not in _mask_cache:
        mw, mh = w * aa, h * aa
        mr = int(min(r, w // 2, h // 2) * aa)
        m = Image.new("L", (mw, mh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, mw - 1, mh - 1), mr, fill=255)
        _mask_cache[key] = m.resize((w, h), Image.LANCZOS)
    return _mask_cache[key]
def _create_studio_bg(w: int, h: int, accent: tuple = None) -> Image.Image:
    acc = accent or SC_ORANGE
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        gbg = make_global_bg_canvas(w, h, blur=5, dark_alpha=162, accent=acc, accent_alpha=18)
        if gbg is not None:
            return gbg
    except Exception:
        pass
    c = Image.new("RGB", (2, 2))
    c.putpixel((0, 0), BG_TL)
    c.putpixel((1, 0), (10, 10, 14))
    c.putpixel((0, 1), (8, 8, 10))
    c.putpixel((1, 1), BG_BR)
    bg = c.resize((w, h), Image.BILINEAR).convert("RGBA")
    spot = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(spot)
    gx, gy = int(PAD + 220), int(h * 0.5)
    gr = int(min(w, h) * 0.55)
    s_draw.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=(*acc, 24))
    s_draw.ellipse((gx - gr // 2, gy - gr // 2, gx + gr // 2, gy + gr // 2), fill=(*acc, 40))
    spot = spot.filter(ImageFilter.GaussianBlur(int(gr * 0.45)))
    bg.alpha_composite(spot)
    vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    v_draw = ImageDraw.Draw(vignette)
    v_draw.rectangle((0, 0, w, h), outline=(0, 0, 0, 120), width=int(w * 0.04))
    vignette = vignette.filter(ImageFilter.GaussianBlur(int(w * 0.03)))
    bg.alpha_composite(vignette)
    return bg
def _load_cover(url_or_path: str, size: tuple) -> Image.Image:
    blank = Image.new("RGBA", size, (25, 20, 18, 255))
    b_draw = ImageDraw.Draw(blank)
    b_draw.ellipse((size[0]//4, size[1]//4, size[0]*3//4, size[1]*3//4), outline=(70, 50, 40), width=4)
    if not url_or_path:
        return blank
    img = None
    if isinstance(url_or_path, str) and url_or_path.startswith("http"):
        try:
            r = requests.get(url_or_path, timeout=8)
            if r.status_code == 200:
                img = Image.open(BytesIO(r.content)).convert("RGBA")
        except Exception:
            return blank
    elif isinstance(url_or_path, str) and os.path.exists(url_or_path):
        try:
            img = Image.open(url_or_path).convert("RGBA")
        except Exception:
            return blank
    if img is None:
        return blank
    w0, h0 = img.size
    s = min(w0, h0)
    img = img.crop(((w0 - s) // 2, (h0 - s) // 2, (w0 + s) // 2, (h0 + s) // 2))
    return img.resize(size, Image.LANCZOS)
def _fit_text(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> str:
    text = str(text or "").strip()
    if not text:
        return ""
    if draw.textlength(text, font=fnt) <= max_w:
        return text
    ell = "..."
    room = max_w - draw.textlength(ell, font=fnt)
    out = ""
    for ch in text:
        if draw.textlength(out + ch, font=fnt) > room:
            break
        out += ch
    return out.strip() + ell
def _fmt_dur(t) -> str:
    if isinstance(t, str) and ":" in t:
        return t
    t = int(t or 0)
    if t > 86400:
        t //= 1000
    m, s = divmod(t, 60)
    return f"{m:02d}:{s:02d}"
def _draw_glass_card(
    canvas: Image.Image,
    box: tuple,
    radius: int = 24,
    fill_color: tuple = (255, 255, 255, 14),
    border_color: tuple = (255, 255, 255, 40),
    border_width: int = 1,
    glow_color: tuple = None,
):
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    if glow_color:
        sh = Image.new("RGBA", (canvas.width, canvas.height), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(
            (x1 + 4, y1 + 6, x2 + 4, y2 + 6),
            radius,
            fill=glow_color,
        )
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    mask = _get_rounded_mask(bw, bh, radius)
    fill_img = Image.new("RGBA", (bw, bh), fill_color)
    layer.paste(fill_img, (0, 0), mask)
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(
        (0, 0, bw - 1, bh - 1),
        radius,
        outline=border_color,
        width=border_width,
    )
    canvas.alpha_composite(layer, (x1, y1))
def _draw_pill_alpha(canvas: Image.Image, box: tuple, radius: int, fill: tuple, outline: tuple = None, width: int = 1):
    x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    pw, ph = max(1, x2 - x1), max(1, y2 - y1)
    layer = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=radius, fill=fill, outline=outline, width=width)
    canvas.alpha_composite(layer, (x1, y1))
def _wrap_2lines(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont, max_w: int) -> tuple[str, str]:
    text = str(text or "").strip()
    if not text:
        return "", ""
    if draw.textlength(text, font=fnt) <= max_w:
        return text, ""
    words = text.split()
    l1, l2 = "", ""
    i = 0
    while i < len(words):
        cand = (l1 + " " + words[i]).strip()
        if draw.textlength(cand, font=fnt) <= max_w:
            l1 = cand
            i += 1
        else:
            break
    if not l1:
        return _fit_text(draw, text, fnt, max_w), ""
    rem = " ".join(words[i:]).strip()
    if rem:
        l2 = _fit_text(draw, rem, fnt, max_w)
    return l1, l2
def _draw_music_list(
    songs: list,
    out_path: str,
    keyword: str,
    brand_text: str,
    accent: tuple,
    accent_light: tuple,
) -> str:
    songs = (songs or [])[:10]
    n = len(songs)
    if n == 0:
        return out_path
    rest = max(0, n - 1)
    FEAT_CARD_W = 430
    FEAT_PAD = 24
    FEAT_COVER_SZ = FEAT_CARD_W - FEAT_PAD * 2
    FEAT_MIN_H = 660
    GRID_X = PAD + FEAT_CARD_W + 26
    GRID_W = W - GRID_X - PAD
    CARD_GAP = 14
    if rest <= 5:
        COLS = 1
        COL_GAP = 0
        COL_W = GRID_W
        ROWS = max(1, rest)
        ROW_H = min(156, max(124, (FEAT_MIN_H - CARD_GAP * (ROWS - 1)) // ROWS)) if rest >= 4 else 144
    else:
        COLS = 2
        COL_GAP = 18
        COL_W = (GRID_W - COL_GAP) // 2
        ROWS = math.ceil(rest / 2)
        ROW_H = 132
    GRID_H = max(FEAT_MIN_H, ROWS * ROW_H + max(0, ROWS - 1) * CARD_GAP)
    canvas_w = W
    canvas_h = PAD + HEADER_H + GRID_H + PAD
    GRID_THUMB_SZ = min(104, ROW_H - 28)
    canvas = _create_studio_bg(canvas_w, canvas_h, accent=accent)
    d = ImageDraw.Draw(canvas, "RGBA")
    f_brand = _get_font(24, weight="bold")
    bw = int(d.textlength(brand_text, font=f_brand)) + 30
    bh = 44
    by = PAD
    _draw_pill_alpha(canvas, (PAD, by, PAD + bw, by + bh), 22, (*accent, 55), (*accent, 190), 1)
    d.text((PAD + 15, by + 9), brand_text, font=f_brand, fill=accent_light)
    f_guide = _get_font(21, weight="med")
    guide_text = "Chọn số để phát  •  Reply 0 để huỷ"
    gw = int(d.textlength(guide_text, font=f_guide)) + 28
    gx = canvas_w - PAD - gw
    _draw_pill_alpha(canvas, (gx, by, gx + gw, by + bh), 22, (255, 255, 255, 22), (255, 255, 255, 55), 1)
    d.text((gx + 14, by + 10), guide_text, font=f_guide, fill=(205, 210, 220))
    if keyword:
        f_kw = _get_font(23, weight="med")
        kw_x = PAD + bw + 20
        kw_max_w = max(80, gx - kw_x - 20)
        kw_text = _fit_text(d, f'"{keyword}"', f_kw, kw_max_w)
        d.text((kw_x, by + 9), kw_text, font=f_kw, fill=(210, 214, 224))
    covers = [None] * n
    def _fetch_cover(idx, url, sz):
        covers[idx] = _load_cover(url, (sz, sz))
    threads = []
    for i, s in enumerate(songs):
        url = s.get("cover") or s.get("thumb") or s.get("thumb2") or s.get("image") or ""
        sz = FEAT_COVER_SZ if i == 0 else GRID_THUMB_SZ
        t = threading.Thread(target=_fetch_cover, args=(i, url, sz), daemon=True)
        threads.append(t)
        t.start()
    for t in threads:
        t.join(timeout=10)
    fx1 = PAD
    fy1 = PAD + HEADER_H
    fx2 = PAD + FEAT_CARD_W
    fy2 = fy1 + GRID_H
    _draw_glass_card(
        canvas,
        (fx1, fy1, fx2, fy2),
        radius=28,
        fill_color=(18, 18, 24, 232),
        border_color=(*accent, 115),
        border_width=2,
        glow_color=(*accent, 38),
    )
    fcov_x = fx1 + FEAT_PAD
    f_feat_badge = _get_font(19, weight="bold")
    badge_lbl = "#1 FEATURED"
    d = ImageDraw.Draw(canvas, "RGBA")
    fb_w = int(d.textlength(badge_lbl, font=f_feat_badge)) + 26
    _draw_pill_alpha(canvas, (fcov_x, fy1 + 20, fcov_x + fb_w, fy1 + 52), 16, (*accent, 55), (*accent, 190), 1)
    d.text((fcov_x + 13, fy1 + 26), badge_lbl, font=f_feat_badge, fill=accent_light)
    fcov_y = fy1 + 66
    cov_img_0 = covers[0] if covers[0] else _load_cover("", (FEAT_COVER_SZ, FEAT_COVER_SZ))
    cov_sh = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ImageDraw.Draw(cov_sh).rounded_rectangle(
        (fcov_x + 5, fcov_y + 7, fcov_x + FEAT_COVER_SZ + 5, fcov_y + FEAT_COVER_SZ + 7),
        radius=20,
        fill=(0, 0, 0, 140),
    )
    canvas.alpha_composite(cov_sh.filter(ImageFilter.GaussianBlur(14)))
    cov_mask_0 = _get_rounded_mask(FEAT_COVER_SZ, FEAT_COVER_SZ, 20)
    canvas.paste(cov_img_0, (fcov_x, fcov_y), cov_mask_0)
    cov_border = Image.new("RGBA", (FEAT_COVER_SZ, FEAT_COVER_SZ), (0, 0, 0, 0))
    ImageDraw.Draw(cov_border).rounded_rectangle(
        (0, 0, FEAT_COVER_SZ - 1, FEAT_COVER_SZ - 1),
        radius=20,
        outline=(255, 255, 255, 60),
        width=2,
    )
    canvas.alpha_composite(cov_border, (fcov_x, fcov_y))
    d = ImageDraw.Draw(canvas, "RGBA")
    s0 = songs[0] if songs else {}
    title_0 = s0.get("title") or "Unknown Track"
    artist_0 = s0.get("artist") or "Unknown Artist"
    dur_0 = _fmt_dur(s0.get("duration", 0))
    f_f0_title = _get_font(30, weight="bold")
    f_f0_artist = _get_font(23, weight="med")
    f_f0_dur = _get_font(21, weight="semi")
    mw_feat = FEAT_CARD_W - FEAT_PAD * 2
    ty_f0_title = fcov_y + FEAT_COVER_SZ + 18
    t0_l1, t0_l2 = _wrap_2lines(d, title_0, f_f0_title, mw_feat)
    d.text((fcov_x, ty_f0_title), t0_l1, font=f_f0_title, fill=(255, 255, 255))
    if t0_l2:
        d.text((fcov_x, ty_f0_title + 38), t0_l2, font=f_f0_title, fill=(255, 255, 255))
        ty_f0_artist = ty_f0_title + 78
    else:
        ty_f0_artist = ty_f0_title + 42
    artist_0_fitted = _fit_text(d, artist_0, f_f0_artist, mw_feat)
    d.text((fcov_x, ty_f0_artist), artist_0_fitted, font=f_f0_artist, fill=accent_light)
    dur_pill_y = min(fy2 - 58, ty_f0_artist + 40)
    dp_w = int(d.textlength(dur_0, font=f_f0_dur)) + 28
    _draw_pill_alpha(canvas, (fcov_x, dur_pill_y, fcov_x + dp_w, dur_pill_y + 36), 10, (255, 255, 255, 24), (255, 255, 255, 58), 1)
    d.text((fcov_x + 14, dur_pill_y + 6), dur_0, font=f_f0_dur, fill=(225, 230, 240))
    f_grid_num = _get_font(28, weight="bold")
    f_grid_title = _get_font(27 if COLS == 1 else 25, weight="bold")
    f_grid_artist = _get_font(22 if COLS == 1 else 20, weight="med")
    f_grid_dur = _get_font(20, weight="semi")
    for idx in range(1, n):
        col = (idx - 1) % COLS
        row = (idx - 1) // COLS
        cx1 = GRID_X + col * (COL_W + COL_GAP)
        cy1 = fy1 + row * (ROW_H + CARD_GAP)
        cx2 = cx1 + COL_W
        cy2 = cy1 + ROW_H
        _draw_glass_card(
            canvas,
            (cx1, cy1, cx2, cy2),
            radius=18,
            fill_color=(20, 20, 28, 195),
            border_color=(255, 255, 255, 34),
            border_width=1,
        )
        d = ImageDraw.Draw(canvas, "RGBA")
        num_str = f"{idx + 1:02d}"
        num_pad_x = cx1 + 20
        num_y = cy1 + (ROW_H - 32) // 2
        d.text((num_pad_x, num_y), num_str, font=f_grid_num, fill=accent)
        thumb_x = num_pad_x + 54
        thumb_y = cy1 + (ROW_H - GRID_THUMB_SZ) // 2
        cur_thumb = covers[idx] if covers[idx] else _load_cover("", (GRID_THUMB_SZ, GRID_THUMB_SZ))
        thumb_mask = _get_rounded_mask(GRID_THUMB_SZ, GRID_THUMB_SZ, 14)
        canvas.paste(cur_thumb, (thumb_x, thumb_y), thumb_mask)
        tb_border = Image.new("RGBA", (GRID_THUMB_SZ, GRID_THUMB_SZ), (0, 0, 0, 0))
        ImageDraw.Draw(tb_border).rounded_rectangle(
            (0, 0, GRID_THUMB_SZ - 1, GRID_THUMB_SZ - 1),
            radius=14,
            outline=(255, 255, 255, 45),
            width=1,
        )
        canvas.alpha_composite(tb_border, (thumb_x, thumb_y))
        d = ImageDraw.Draw(canvas, "RGBA")
        s_cur = songs[idx]
        title_cur = s_cur.get("title") or "Unknown Track"
        artist_cur = s_cur.get("artist") or "Unknown Artist"
        dur_cur = _fmt_dur(s_cur.get("duration", 0))
        dur_badge_w = int(d.textlength(dur_cur, font=f_grid_dur)) + 22
        dur_badge_x = cx2 - dur_badge_w - 20
        dur_badge_y = cy1 + (ROW_H - 32) // 2
        info_x = thumb_x + GRID_THUMB_SZ + 20
        info_max_w = max(80, dur_badge_x - info_x - 16)
        block_h = 34 + 28
        t_y = cy1 + (ROW_H - block_h) // 2
        title_cur_fit = _fit_text(d, title_cur, f_grid_title, info_max_w)
        d.text((info_x, t_y), title_cur_fit, font=f_grid_title, fill=(248, 248, 252))
        a_y = t_y + 34
        artist_cur_fit = _fit_text(d, artist_cur, f_grid_artist, info_max_w)
        d.text((info_x, a_y), artist_cur_fit, font=f_grid_artist, fill=accent_light)
        _draw_pill_alpha(canvas, (dur_badge_x, dur_badge_y, dur_badge_x + dur_badge_w, dur_badge_y + 32), 8, (255, 255, 255, 22), (255, 255, 255, 55), 1)
        d.text((dur_badge_x + 11, dur_badge_y + 5), dur_cur, font=f_grid_dur, fill=(210, 215, 225))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas.convert("RGB").save(out_path, quality=94, optimize=True)
    return out_path
def draw_soundcloud_list(songs: list, out_path: str, keyword: str = "") -> str:
    return _draw_music_list(songs, out_path, keyword, "• SOUNDCLOUD PLAYER", SC_ORANGE, SC_ORANGE_LIGHT)
NCT_ACCENT       = (  0, 168, 255)
NCT_ACCENT_LIGHT = ( 56, 189, 248)
def draw_nct_list(songs: list, out_path: str, keyword: str = "") -> str:
    return _draw_music_list(songs, out_path, keyword, "• NHACCUATUI PLAYER", NCT_ACCENT, NCT_ACCENT_LIGHT)
AM_ACCENT       = (245, 158,  11)
AM_ACCENT_LIGHT = (252, 211,  77)
def draw_audiomack_list(songs: list, out_path: str, keyword: str = "") -> str:
    return _draw_music_list(songs, out_path, keyword, "• AUDIOMACK PLAYER", AM_ACCENT, AM_ACCENT_LIGHT)
