import os
import math
from io import BytesIO
from pathlib import Path
from functools import lru_cache
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H = 1200, 1500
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
C_WHITE_90 = (240, 240, 248, 230)
C_SILVER = (210, 210, 222, 255)
C_MUTED = (155, 155, 170, 255)
C_CARD_BG = (255, 255, 255, 16)
C_CARD_BORDER = (255, 255, 255, 45)
_mask_cache: dict = {}
def _circle_mask(size: int, aa: int = 4) -> Image.Image:
    key = ("circle", size)
    if key not in _mask_cache:
        md = size * aa
        m = Image.new("L", (md, md), 0)
        ImageDraw.Draw(m).ellipse((0, 0, md - 1, md - 1), fill=255)
        _mask_cache[key] = m.resize((size, size), Image.LANCZOS)
    return _mask_cache[key]
def _rounded_mask(w: int, h: int, r: int = 24, aa: int = 3) -> Image.Image:
    key = ("round", w, h, r)
    if key not in _mask_cache:
        mw, mh = w * aa, h * aa
        mr = int(min(r, w // 2, h // 2) * aa)
        m = Image.new("L", (mw, mh), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, mw - 1, mh - 1), mr, fill=255)
        _mask_cache[key] = m.resize((w, h), Image.LANCZOS)
    return _mask_cache[key]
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
def _fetch_avatar(url: str, size: int) -> Image.Image:
    blank = Image.new("RGBA", (size, size), (30, 30, 36, 255))
    if not url or not str(url).startswith("http"):
        return blank
    try:
        r = requests.get(url, timeout=7, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            img = Image.open(BytesIO(r.content)).convert("RGBA")
            iw, ih = img.size
            s = min(iw, ih)
            img = img.crop(((iw - s) // 2, (ih - s) // 2, (iw + s) // 2, (ih + s) // 2))
            return img.resize((size, size), Image.LANCZOS)
    except Exception:
        pass
    return blank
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
        r = int(18 * (1 - t * 0.5) + 9 * (t * 0.5))
        g = int(19 * (1 - t * 0.5) + 9 * (t * 0.5))
        b = int(24 * (1 - t * 0.5) + 12 * (t * 0.5))
        draw.line([(0, y), (w, y)], fill=(r, g, b), width=2)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse((w // 2 - 350, 60, w // 2 + 350, 760), fill=(255, 255, 255, 18))
    gdraw.ellipse((w // 2 - 200, 150, w // 2 + 200, 550), fill=(255, 255, 255, 22))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    out = bg.convert("RGBA")
    out.alpha_composite(glow)
    grid = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gr_draw = ImageDraw.Draw(grid)
    step = 75
    for x in range(0, w, step):
        gr_draw.line([(x, 0), (x, h)], fill=(255, 255, 255, 3))
    for y in range(0, h, step):
        gr_draw.line([(0, y), (w, y)], fill=(255, 255, 255, 3))
    out.alpha_composite(grid)
    return out
def draw_tiktok_profile_card(info: dict, out_path: str):
    user = info.get("user") or {}
    stats = info.get("stats") or info.get("stat") or {}
    nickname = (user.get("nickname") or "").strip() or "TikTok User"
    unique_id = (user.get("uniqueId") or user.get("unique_id") or "").strip()
    signature = (user.get("signature") or user.get("bio") or "").strip()
    verified = bool(user.get("verified"))
    private = bool(user.get("privateAccount") or user.get("private_account"))
    avatar_url = (
        user.get("avatarLarger")
        or user.get("avatarMedium")
        or user.get("avatarThumb")
        or user.get("avatar")
        or ""
    )
    followers = stats.get("followerCount", stats.get("followers", 0))
    following = stats.get("followingCount", stats.get("following", 0))
    likes = stats.get("heartCount", stats.get("diggCount", stats.get("likes", 0)))
    videos = stats.get("videoCount", stats.get("videos", 0))
    friends = stats.get("friendCount", stats.get("friends", 0))
    canvas = _make_luxury_bg(W, H)
    draw = ImageDraw.Draw(canvas, "RGBA")
    f_badge = _get_font(20, "bold")
    header_pill = Image.new("RGBA", (220, 38), (0, 0, 0, 0))
    ImageDraw.Draw(header_pill).rounded_rectangle(
        (0, 0, 219, 37), radius=19, fill=(255, 255, 255, 22), outline=(255, 255, 255, 65), width=1
    )
    canvas.alpha_composite(header_pill, ((W - 220) // 2, 45))
    hw = int(draw.textlength("• TIKTOK PROFILE", font=f_badge))
    draw.text(((W - hw) // 2, 53), "• TIKTOK PROFILE", font=f_badge, fill=C_WHITE)
    AV = 260
    ax, ay = (W - AV) // 2, 115
    shadow = Image.new("RGBA", (AV + 50, AV + 50), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((25, 25, AV + 25, AV + 25), fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(shadow, (ax - 25, ay - 15))
    ring = Image.new("RGBA", (AV + 18, AV + 18), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse(
        (0, 0, AV + 17, AV + 17), fill=(255, 255, 255, 40), outline=(255, 255, 255, 220), width=3
    )
    canvas.alpha_composite(ring, (ax - 9, ay - 9))
    av_img = _fetch_avatar(avatar_url, AV)
    canvas.paste(av_img, (ax, ay), _circle_mask(AV))
    if verified:
        bd = 56
        bx, by = ax + AV - bd + 8, ay + AV - bd + 8
        badge = Image.new("RGBA", (bd, bd), (0, 0, 0, 0))
        bdraw = ImageDraw.Draw(badge)
        bdraw.ellipse((0, 0, bd - 1, bd - 1), fill=(30, 144, 255, 255), outline=(255, 255, 255, 255), width=4)
        bdraw.line((bd * 0.28, bd * 0.52, bd * 0.44, bd * 0.68), fill=(255, 255, 255, 255), width=5)
        bdraw.line((bd * 0.44, bd * 0.68, bd * 0.74, bd * 0.32), fill=(255, 255, 255, 255), width=5)
        canvas.alpha_composite(badge, (bx, by))
    cur_y = ay + AV + 32
    fn_name = _get_font(52, "bold")
    fn_handle = _get_font(28, "semi")
    fn_bio = _get_font(26, "reg")
    fn_stat_num = _get_font(48, "bold")
    fn_stat_lbl = _get_font(24, "med")
    fn_footer = _get_font(22, "reg")
    def center_text(text: str, font, y: int, fill=C_WHITE):
        tw = int(draw.textlength(text, font=font))
        draw.text(((W - tw) // 2, y), text, font=font, fill=fill)
    center_text(nickname, fn_name, cur_y, C_WHITE)
    cur_y += 66
    handle_txt = f"@{unique_id}" if unique_id else "@tiktok"
    if private:
        handle_txt += "   [Private]"
    h_w = int(draw.textlength(handle_txt, font=fn_handle))
    h_box_w = h_w + 36
    h_pill = Image.new("RGBA", (h_box_w, 42), (0, 0, 0, 0))
    ImageDraw.Draw(h_pill).rounded_rectangle(
        (0, 0, h_box_w - 1, 41), radius=21, fill=(255, 255, 255, 18), outline=(255, 255, 255, 55), width=1
    )
    canvas.alpha_composite(h_pill, ((W - h_box_w) // 2, cur_y))
    center_text(handle_txt, fn_handle, cur_y + 6, C_WHITE_90)
    cur_y += 60
    if signature:
        max_bio_w = W - 280
        words = signature.replace("\n", " ").split()
        lines, cur = [], ""
        for w_ in words:
            test = (cur + " " + w_).strip()
            if draw.textlength(test, font=fn_bio) <= max_bio_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = w_
                if len(lines) == 3:
                    break
        if cur and len(lines) < 3:
            lines.append(cur)
        lines = lines[:3]
        bio_h = len(lines) * 36 + 28
        bio_box = Image.new("RGBA", (W - 200, bio_h), (0, 0, 0, 0))
        bb_draw = ImageDraw.Draw(bio_box)
        bb_draw.rounded_rectangle(
            (0, 0, W - 201, bio_h - 1), radius=20, fill=(255, 255, 255, 14), outline=(255, 255, 255, 35), width=1
        )
        canvas.alpha_composite(bio_box, (100, cur_y))
        bio_text_y = cur_y + 14
        for ln in lines:
            center_text(ln, fn_bio, bio_text_y, C_SILVER)
            bio_text_y += 36
        cur_y += bio_h + 30
    else:
        cur_y += 15
    stat_items = [
        ("Followers", followers, "Người theo dõi"),
        ("Following", following, "Đang theo dõi"),
        ("Likes", likes, "Lượt thích"),
        ("Videos", videos, "Video đã đăng"),
    ]
    GRID_X = 90
    GRID_W = W - GRID_X * 2
    GAP = 24
    BOX_W = (GRID_W - GAP) // 2
    BOX_H = 155
    for idx, (label_en, val, label_vn) in enumerate(stat_items):
        col = idx % 2
        row = idx // 2
        bx = GRID_X + col * (BOX_W + GAP)
        by = cur_y + row * (BOX_H + GAP)
        box = Image.new("RGBA", (BOX_W, BOX_H), (0, 0, 0, 0))
        bdraw = ImageDraw.Draw(box)
        bdraw.rounded_rectangle(
            (0, 0, BOX_W - 1, BOX_H - 1),
            radius=24,
            fill=C_CARD_BG,
            outline=C_CARD_BORDER,
            width=2,
        )
        canvas.alpha_composite(box, (bx, by))
        val_s = _fmt_num(val)
        vw = int(draw.textlength(val_s, font=fn_stat_num))
        draw.text((bx + (BOX_W - vw) // 2, by + 28), val_s, font=fn_stat_num, fill=C_WHITE)
        lbl_s = f"{label_en} • {label_vn}"
        lw = int(draw.textlength(lbl_s, font=fn_stat_lbl))
        draw.text((bx + (BOX_W - lw) // 2, by + 98), lbl_s, font=fn_stat_lbl, fill=C_MUTED)
    footer_text = f"tiktok.com/@{unique_id}" if unique_id else "tiktok.com"
    fw = int(draw.textlength(footer_text, font=fn_footer))
    foot_pill = Image.new("RGBA", (fw + 40, 36), (0, 0, 0, 0))
    ImageDraw.Draw(foot_pill).rounded_rectangle(
        (0, 0, fw + 39, 35), radius=18, fill=(255, 255, 255, 12), outline=(255, 255, 255, 30), width=1
    )
    canvas.alpha_composite(foot_pill, ((W - fw - 40) // 2, H - 75))
    center_text(footer_text, fn_footer, H - 68, C_MUTED)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas.convert("RGB").save(out_path, "JPEG", quality=94, optimize=True)
    return out_path