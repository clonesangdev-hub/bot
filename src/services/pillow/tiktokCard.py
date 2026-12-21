import os
import math
from io import BytesIO
from pathlib import Path
from functools import lru_cache
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H = 1360, 480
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
C_BOX_BG = (255, 255, 255, 16)
C_BOX_BORDER = (255, 255, 255, 45)
_mask_cache: dict = {}
def _rounded_mask(w: int, h: int, r: int = 24, aa: int = 3):
    key = ("round", w, h, r)
    if key not in _mask_cache:
        mw, mh = w * aa, h * aa
        mr = int(min(r, w // 2, h // 2) * aa)
        m = Image.new("L", (mw, mh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, mw - 1, mh - 1), mr, fill=255)
        _mask_cache[key] = m.resize((w, h), Image.LANCZOS)
    return _mask_cache[key]
def _fetch_img(url: str, size: tuple) -> Image.Image:
    tw, th = size
    blank = Image.new("RGBA", size, (20, 20, 24, 255))
    if not url or not str(url).startswith("http"):
        return blank
    try:
        r = requests.get(url, timeout=7, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            img = Image.open(BytesIO(r.content)).convert("RGBA")
            iw, ih = img.size
            target_ratio = tw / th
            src_ratio = iw / ih
            if src_ratio > target_ratio:
                new_w = int(ih * target_ratio)
                img = img.crop(((iw - new_w) // 2, 0, (iw + new_w) // 2, ih))
            else:
                new_h = int(iw / target_ratio)
                img = img.crop((0, (ih - new_h) // 2, iw, (ih + new_h) // 2))
            return img.resize(size, Image.LANCZOS)
    except Exception:
        pass
    return blank
def _fmt_ms(ms) -> str:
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
def draw_tiktok_card(info: dict, out_path: str):
    PAD = 30
    COV_H = H - PAD * 2
    COV_W = int(COV_H * 0.62)
    cover_url = (
        (info.get("video") or {}).get("cover")
        or info.get("cover")
        or (info.get("video") or {}).get("origin_cover")
        or ""
    )
    cov_img = _fetch_img(cover_url, (COV_W, COV_H))
    canvas = None
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        canvas = make_global_bg_canvas(W, H, blur=5, dark_alpha=162)
    except Exception:
        canvas = None
    if canvas is None:
        bg_base = Image.new("RGB", (W, H), (11, 11, 14))
        blur_bg = cov_img.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius=50))
        dark_overlay = Image.new("RGBA", (W, H), (10, 10, 13, 220))
        canvas = bg_base.convert("RGBA")
        canvas.paste(blur_bg, (0, 0))
        canvas.alpha_composite(dark_overlay)
    light_grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lg_draw = ImageDraw.Draw(light_grad)
    for xi in range(W):
        t = xi / W
        alpha = int(25 * (1 - t * 0.7))
        lg_draw.line([(xi, 0), (xi, H)], fill=(255, 255, 255, alpha))
    canvas.alpha_composite(light_grad)
    draw = ImageDraw.Draw(canvas, "RGBA")
    cx, cy = PAD, PAD
    shadow = Image.new("RGBA", (COV_W + 30, COV_H + 30), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((10, 10, COV_W + 20, COV_H + 20), radius=26, fill=(0, 0, 0, 160))
    shadow = shadow.filter(ImageFilter.GaussianBlur(15))
    canvas.alpha_composite(shadow, (cx - 10, cy - 6))
    mask = _rounded_mask(COV_W, COV_H, r=22)
    canvas.paste(cov_img, (cx, cy), mask)
    draw.rounded_rectangle(
        (cx, cy, cx + COV_W - 1, cy + COV_H - 1),
        radius=22,
        outline=(255, 255, 255, 65),
        width=2,
    )
    vid = info.get("video") or {}
    dur_ms = vid.get("duration") or info.get("duration") or 0
    dur_s = _fmt_ms(dur_ms)
    f_dur = _get_font(20, "bold")
    dw = int(draw.textlength(dur_s, font=f_dur))
    dur_pill = Image.new("RGBA", (dw + 26, 32), (0, 0, 0, 0))
    ImageDraw.Draw(dur_pill).rounded_rectangle(
        (0, 0, dw + 25, 31), radius=16, fill=(10, 10, 12, 220), outline=(255, 255, 255, 80), width=1
    )
    canvas.alpha_composite(dur_pill, (cx + COV_W - dw - 36, cy + COV_H - 42))
    draw.text((cx + COV_W - dw - 23, cy + COV_H - 37), dur_s, font=f_dur, fill=C_WHITE)
    TX = cx + COV_W + 34
    TW = W - TX - PAD
    fn_badge = _get_font(19, "bold")
    fn_title = _get_font(36, "bold")
    fn_author = _get_font(26, "bold")
    fn_handle = _get_font(21, "reg")
    fn_stat_val = _get_font(26, "bold")
    fn_stat_lbl = _get_font(17, "med")
    fn_music = _get_font(21, "reg")
    def trunc(text, font, max_w):
        text = (text or "").strip()
        if draw.textlength(text, font=font) <= max_w:
            return text
        ell = "..."
        room = max_w - draw.textlength(ell, font=font)
        out = ""
        for ch in text:
            if draw.textlength(out + ch, font=font) > room:
                break
            out += ch
        return out.rstrip() + ell
    badge_lbl = "• TIKTOK HD"
    bl_w = int(draw.textlength(badge_lbl, font=fn_badge))
    tag_w = max(bl_w + 36, 160)
    tag_pill = Image.new("RGBA", (tag_w, 34), (0, 0, 0, 0))
    ImageDraw.Draw(tag_pill).rounded_rectangle(
        (0, 0, tag_w - 1, 33), radius=17, fill=(255, 255, 255, 24), outline=(255, 255, 255, 70), width=1
    )
    desc = info.get("desc") or info.get("title") or "TikTok Video"
    words = desc.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fn_title) <= TW:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) == 2:
                break
    if cur and len(lines) < 2:
        lines.append(cur)
    lines = lines[:2]
    has_music = bool((info.get("music") or {}).get("title") or info.get("music_title"))
    est_h = 52 + len(lines) * 44 + (8 if len(lines) == 1 else 6) + 46 + 74 + (62 if has_music else 0)
    top_y = max(cy + 4, (H - est_h) // 2)
    canvas.alpha_composite(tag_pill, (TX, top_y))
    draw.text((TX + (tag_w - bl_w) // 2, top_y + 6), badge_lbl, font=fn_badge, fill=C_WHITE)
    draw.text((TX + tag_w + 18, top_y + 6), "No Watermark • Original Audio", font=fn_handle, fill=C_MUTED)
    cur_y = top_y + 48
    for li in lines:
        draw.text((TX, cur_y), trunc(li, fn_title, TW), font=fn_title, fill=C_WHITE)
        cur_y += 44
    if len(lines) == 1:
        cur_y += 8
    else:
        cur_y += 6
    author_d = info.get("author") or {}
    nickname = (author_d.get("nickname") or "").strip()
    uid = (author_d.get("unique_id") or author_d.get("uniqueId") or "").strip()
    name_main = nickname or (f"@{uid}" if uid else "TikTok Creator")
    draw.text((TX, cur_y), trunc(name_main, fn_author, TW), font=fn_author, fill=C_WHITE)
    if uid and nickname:
        nw = int(draw.textlength(name_main, font=fn_author))
        handle_txt = f"@{uid}"
        if TX + nw + 16 + int(draw.textlength(handle_txt, font=fn_handle)) <= TX + TW:
            draw.text((TX + nw + 16, cur_y + 4), handle_txt, font=fn_handle, fill=C_SILVER)
    cur_y += 46
    stat = info.get("stat") or {}
    plays = stat.get("playCount") or info.get("play_count") or 0
    likes = stat.get("diggCount") or info.get("digg_count") or 0
    cmts = stat.get("commentCount") or info.get("comment_count") or 0
    shares = stat.get("shareCount") or info.get("share_count") or 0
    stat_items = [
        ("Views", plays, ""),
        ("Likes", likes, ""),
        ("Comments", cmts, ""),
        ("Shares", shares, ""),
    ]
    BOX_W = int((TW - 3 * 16) / 4)
    BOX_H = 74
    bx = TX
    for label, val, icon in stat_items:
        box = Image.new("RGBA", (BOX_W, BOX_H), (0, 0, 0, 0))
        bdraw = ImageDraw.Draw(box)
        bdraw.rounded_rectangle(
            (0, 0, BOX_W - 1, BOX_H - 1),
            radius=16,
            fill=C_BOX_BG,
            outline=C_BOX_BORDER,
            width=1,
        )
        canvas.alpha_composite(box, (bx, cur_y))
        val_s = f"{icon} {_fmt_num(val)}" if icon else _fmt_num(val)
        bdraw_main = ImageDraw.Draw(canvas, "RGBA")
        bdraw_main.text((bx + 16, cur_y + 12), val_s, font=fn_stat_val, fill=C_WHITE)
        bdraw_main.text((bx + 18, cur_y + 45), label, font=fn_stat_lbl, fill=C_MUTED)
        bx += BOX_W + 16
    cur_y = min(H - PAD - 46, cur_y + BOX_H + 18)
    music = info.get("music") or {}
    music_title = music.get("title") or info.get("music_title") or ""
    music_auth = music.get("author") or info.get("music_author") or ""
    if music_title:
        ml = f"Nhạc: {music_title}" + (f"  —  {music_auth}" if music_auth else "")
        ml_trunc = trunc(ml, fn_music, TW - 40)
        music_bar = Image.new("RGBA", (TW, 44), (0, 0, 0, 0))
        mb_draw = ImageDraw.Draw(music_bar)
        mb_draw.rounded_rectangle(
            (0, 0, TW - 1, 43),
            radius=14,
            fill=(255, 255, 255, 12),
            outline=(255, 255, 255, 30),
            width=1,
        )
        canvas.alpha_composite(music_bar, (TX, cur_y))
        draw.text((TX + 18, cur_y + 10), ml_trunc, font=fn_music, fill=C_SILVER)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas.convert("RGB").save(out_path, "JPEG", quality=94, optimize=True)
    return out_path