import os
from io import BytesIO
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

CARD_W = 1200
CARD_H = 700

_BOLD_FONTS = [
    "assets/font/cache/15abd4dec264fb43-BeVietnamPro-Bold.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Bold.ttf",
    "assets/font/Goldman/Goldman-Bold.ttf",
]
_SEMIBOLD_FONTS = [
    "assets/font/Opensans/static/Opensans/OpenSans-SemiBold.ttf",
    "assets/font/cache/15abd4dec264fb43-BeVietnamPro-Bold.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Bold.ttf",
]
_REGULAR_FONTS = [
    "assets/font/cache/9dbfa4a1d4860ffe-BeVietnamPro-Regular.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Regular.ttf",
]


def _load_font(candidates: list[str], size: int):
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _resolve_media_url(raw_url, api_base: str) -> str | None:
    if not raw_url:
        return None
    s = str(raw_url).strip()
    if not s:
        return None
    if s.startswith("http://") or s.startswith("https://"):
        return s
    base = str(api_base or "https://sangdev.online").rstrip("/")
    if s.startswith("/"):
        return f"{base}{s}"
    return f"{base}/{s}"


def _fetch_image(url: str | None, headers: dict | None = None, timeout: int = 10) -> Image.Image | None:
    if not url:
        return None
    req_headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/135.0.0.0 Safari/537.36"
        ),
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    }
    if headers:
        for k in ("Referer", "Origin", "User-Agent"):
            if headers.get(k):
                req_headers[k] = headers[k]
    try:
        resp = requests.get(url, headers=req_headers, timeout=timeout)
        if resp.status_code != 200 or not resp.content:
            return None
        img = Image.open(BytesIO(resp.content)).convert("RGBA")
        return img
    except Exception:
        return None


def _format_vnd(amount) -> str:
    try:
        return f"{int(round(float(amount))):,}đ".replace(",", ".")
    except Exception:
        return f"{amount}đ"


def _text_width(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    return max(0, bbox[2] - bbox[0])


def _text_height(draw: ImageDraw.ImageDraw, text: str, font) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    return max(0, bbox[3] - bbox[1])


def _truncate_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> str:
    if _text_width(draw, text, font) <= max_w:
        return text
    ell = "..."
    s = text
    while s and _text_width(draw, s + ell, font) > max_w:
        s = s[:-1]
    return (s.rstrip() + ell) if s else ell


def _fit_font(draw: ImageDraw.ImageDraw, text: str, candidates: list[str], start: int, min_size: int, max_w: int):
    for sz in range(start, min_size - 1, -2):
        f = _load_font(candidates, sz)
        if _text_width(draw, text, f) <= max_w:
            return f, text
    f = _load_font(candidates, min_size)
    return f, _truncate_text(draw, text, f, max_w)


def _wrap_lines(draw: ImageDraw.ImageDraw, text: str, font, max_w: int, max_lines: int = 2) -> list[str]:
    clean = " ".join(str(text or "").split())
    if not clean:
        return []
    words = clean.split(" ")
    lines: list[str] = []
    cur = ""
    i = 0
    while i < len(words):
        w = words[i]
        cand = f"{cur} {w}".strip() if cur else w
        if _text_width(draw, cand, font) <= max_w:
            cur = cand
            i += 1
        else:
            if cur:
                lines.append(cur)
                cur = ""
                if len(lines) == max_lines - 1:
                    rest = " ".join(words[i:])
                    lines.append(_truncate_text(draw, rest, font, max_w))
                    return lines
            else:
                lines.append(_truncate_text(draw, w, font, max_w))
                i += 1
                if len(lines) == max_lines:
                    return lines
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def _make_background() -> Image.Image:
    # Vertical gradient (#090f1d -> #0f172a -> #111c33)
    top = (9, 15, 29)
    mid = (15, 23, 42)
    bot = (17, 28, 51)
    grad = Image.new("RGBA", (CARD_W, CARD_H))
    px = grad.load()
    for y in range(CARD_H):
        if y < CARD_H // 2:
            t = y / (CARD_H / 2)
            r = int(top[0] + (mid[0] - top[0]) * t)
            g = int(top[1] + (mid[1] - top[1]) * t)
            b = int(top[2] + (mid[2] - top[2]) * t)
        else:
            t = (y - CARD_H / 2) / (CARD_H / 2)
            r = int(mid[0] + (bot[0] - mid[0]) * t)
            g = int(mid[1] + (bot[1] - mid[1]) * t)
            b = int(mid[2] + (bot[2] - mid[2]) * t)
        for x in range(CARD_W):
            px[x, y] = (r, g, b, 255)

    # Subtle ambient glow blobs
    glow = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-80, 120, 420, 560), fill=(14, 165, 233, 42))
    gd.ellipse((760, 260, 1280, 740), fill=(99, 102, 241, 36))
    gd.ellipse((350, 420, 820, 780), fill=(16, 185, 129, 20))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=90))
    grad = Image.alpha_composite(grad, glow)
    return grad


def _make_cover(canvas: Image.Image, cover_img: Image.Image | None) -> Image.Image:
    banner_h = 250
    if cover_img is not None:
        fitted = ImageOps.fit(cover_img, (CARD_W, banner_h + 10), method=Image.Resampling.LANCZOS)
        # Subtle dark scrim so top pills stay legible
        scrim = Image.new("RGBA", fitted.size, (8, 13, 25, 95))
        fitted = Image.alpha_composite(fitted, scrim)
    else:
        # Fallback stylish gradient banner
        fitted = Image.new("RGBA", (CARD_W, banner_h + 10), (14, 26, 52, 255))
        fd = ImageDraw.Draw(fitted)
        fd.ellipse((-100, -120, 550, 320), fill=(14, 165, 233, 75))
        fd.ellipse((650, -90, 1300, 340), fill=(124, 58, 237, 70))
        fitted = fitted.filter(ImageFilter.GaussianBlur(radius=45))

    # Smooth bottom fade alpha mask
    mask = Image.new("L", fitted.size, 255)
    md = ImageDraw.Draw(mask)
    fade_start = 95
    total_h = fitted.size[1]
    for y in range(fade_start, total_h):
        t = (y - fade_start) / max(1, (total_h - fade_start))
        # Ease-in-out fade to transparent
        alpha = int(255 * (1.0 - t) ** 1.6)
        md.line((0, y, CARD_W, y), fill=max(0, min(255, alpha)))
    fitted.putalpha(mask)
    canvas.alpha_composite(fitted, (0, 0))
    return canvas


def _initials(name: str) -> str:
    import re
    cleaned = re.sub(r"\([^)]*\)", " ", str(name or ""))
    words = ["".join(ch for ch in p if ch.isalnum()) for p in cleaned.split()]
    words = [w for w in words if w]
    if not words:
        words = ["".join(ch for ch in p if ch.isalnum()) for p in str(name or "").split()]
        words = [w for w in words if w]
    if not words:
        return "U"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[-1][0]).upper()


def _draw_avatar_and_frame(
    canvas: Image.Image,
    avatar_img: Image.Image | None,
    frame_img: Image.Image | None,
    full_name: str,
    accent_rgb: tuple[int, int, int] = (56, 189, 248),
):
    cx, cy = 165, 245
    av_size = 172
    av_r = av_size // 2

    # Soft outer glow
    glow_layer = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gr = 104
    gd.ellipse((cx - gr, cy - gr, cx + gr, cy + gr), fill=(*accent_rgb, 110))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=22))
    canvas.alpha_composite(glow_layer)

    # Outer crisp rings
    ring_layer = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring_layer)
    rd.ellipse((cx - av_r - 8, cy - av_r - 8, cx + av_r + 8, cy + av_r + 8), fill=(15, 23, 42, 255))
    rd.ellipse(
        (cx - av_r - 4, cy - av_r - 4, cx + av_r + 4, cy + av_r + 4),
        outline=(*accent_rgb, 235),
        width=3,
    )
    canvas.alpha_composite(ring_layer)

    # Avatar content
    if avatar_img is not None:
        av = ImageOps.fit(avatar_img, (av_size, av_size), method=Image.Resampling.LANCZOS)
    else:
        av = Image.new("RGBA", (av_size, av_size), (15, 23, 42, 255))
        ad = ImageDraw.Draw(av)
        ad.ellipse((-30, -30, av_size - 10, av_size - 10), fill=(37, 99, 235, 210))
        ad.ellipse((45, 45, av_size + 40, av_size + 40), fill=(14, 165, 233, 185))
        av = av.filter(ImageFilter.GaussianBlur(radius=28))
        ad = ImageDraw.Draw(av)
        init_text = _initials(full_name)
        f_init = _load_font(_BOLD_FONTS, 62)
        ib = ad.textbbox((0, 0), init_text, font=f_init)
        tw, th = ib[2] - ib[0], ib[3] - ib[1]
        ad.text(((av_size - tw) // 2 - ib[0], (av_size - th) // 2 - ib[1]), init_text, font=f_init, fill=(248, 250, 252, 255))

    # Supersampled circular mask for smooth antialiasing
    scale = 4
    big_mask = Image.new("L", (av_size * scale, av_size * scale), 0)
    ImageDraw.Draw(big_mask).ellipse((0, 0, av_size * scale - 1, av_size * scale - 1), fill=255)
    circ_mask = big_mask.resize((av_size, av_size), Image.Resampling.LANCZOS)
    av.putalpha(circ_mask)
    canvas.alpha_composite(av, (cx - av_r, cy - av_r))

    # Optional decorative frame overlay
    if frame_img is not None:
        frame_size = 224
        fr = frame_img.resize((frame_size, frame_size), Image.Resampling.LANCZOS)
        canvas.alpha_composite(fr, (cx - frame_size // 2, cy - frame_size // 2))


def _draw_verified_badge(draw: ImageDraw.ImageDraw, x: int, y: int, radius: int = 16):
    # Blue circle + crisp white checkmark polyline
    draw.ellipse((x, y, x + radius * 2, y + radius * 2), fill=(14, 165, 233, 255), outline=(224, 242, 254, 190), width=2)
    cx = x + radius
    cy = y + radius
    pts = [
        (cx - radius * 0.42, cy + radius * 0.02),
        (cx - radius * 0.12, cy + radius * 0.34),
        (cx + radius * 0.46, cy - radius * 0.30),
    ]
    draw.line(pts, fill=(255, 255, 255, 255), width=max(3, radius // 4), joint="curve")


def _draw_pill(
    canvas: Image.Image,
    x: int,
    y: int,
    text: str,
    font,
    bg_rgba: tuple[int, int, int, int],
    border_rgba: tuple[int, int, int, int],
    text_rgba: tuple[int, int, int, int],
    dot_rgba: tuple[int, int, int, int] | None = None,
    pad_x: int = 16,
    height: int = 34,
) -> int:
    tmp_draw = ImageDraw.Draw(canvas)
    tw = _text_width(tmp_draw, text, font)
    dot_space = 18 if dot_rgba else 0
    pill_w = tw + pad_x * 2 + dot_space
    overlay = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle(
        (x, y, x + pill_w, y + height),
        radius=height // 2,
        fill=bg_rgba,
        outline=border_rgba,
        width=2,
    )
    tx = x + pad_x
    if dot_rgba:
        dy = y + height // 2
        od.ellipse((tx, dy - 5, tx + 10, dy + 5), fill=dot_rgba)
        tx += dot_space
    bbox = od.textbbox((0, 0), text, font=font)
    th = bbox[3] - bbox[1]
    ty = y + (height - th) // 2 - bbox[1]
    od.text((tx, ty), text, font=font, fill=text_rgba)
    canvas.alpha_composite(overlay)
    return pill_w


def _draw_stat_card(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    label: str,
    value: str,
    sub: str,
    accent_rgb: tuple[int, int, int],
):
    overlay = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    od.rounded_rectangle(
        (x, y, x + w, y + h),
        radius=20,
        fill=(24, 34, 54, 185),
        outline=(148, 163, 184, 58),
        width=2,
    )
    # Top accent bar
    od.rounded_rectangle(
        (x + 22, y + 18, x + 76, y + 24),
        radius=3,
        fill=(*accent_rgb, 240),
    )

    f_label = _load_font(_SEMIBOLD_FONTS, 15)
    od.text((x + 22, y + 36), label, font=f_label, fill=(148, 163, 184, 255))

    val_font, val_text = _fit_font(od, value, _BOLD_FONTS, 30, 20, w - 44)
    vb = od.textbbox((0, 0), val_text, font=val_font)
    od.text((x + 22, y + 69 - vb[1] + (30 - (vb[3] - vb[1])) // 2), val_text, font=val_font, fill=(248, 250, 252, 255))

    f_sub = _load_font(_REGULAR_FONTS, 15)
    sub_text = _truncate_text(od, sub, f_sub, w - 44)
    od.text((x + 22, y + 116), sub_text, font=f_sub, fill=(148, 163, 184, 230))

    canvas.alpha_composite(overlay)


def render_web_profile_card(
    out_path: str,
    user: dict,
    *,
    api_base: str = "https://sangdev.online",
    headers: dict | None = None,
    checkin_stat: dict | None = None,
    violation_stat: dict | None = None,
    custom_bg_path: str | None = None,
    prefix: str = ",",
) -> tuple[int, int]:
    user = user if isinstance(user, dict) else {}
    web_id = user.get("id", "?")
    full_name = str(user.get("full_name") or f"User #{web_id}").strip()
    raw_role = str(user.get("role") or "user").lower()
    raw_status = str(user.get("status") or "active").lower()
    is_verified = bool(user.get("is_verified"))
    name_effect = str(user.get("name_effect") or "").lower()
    gender = str(user.get("gender") or "").lower()
    bio = str(user.get("bio") or "").strip()
    last_login = str(user.get("last_login") or "").strip()
    balance = user.get("balance")
    stats = user.get("stats") if isinstance(user.get("stats"), dict) else {}
    posts_count = int(stats.get("posts") or 0)
    products_count = int(stats.get("products") or 0)

    # Fetch remote media safely
    avatar_img = _fetch_image(_resolve_media_url(user.get("avatar"), api_base), headers=headers)
    frame_img = _fetch_image(_resolve_media_url(user.get("frame_url"), api_base), headers=headers)

    custom_bg_loaded = None
    if custom_bg_path and os.path.exists(custom_bg_path):
        try:
            raw_bg = Image.open(custom_bg_path).convert("RGBA")
            fitted_bg = ImageOps.fit(raw_bg, (CARD_W, CARD_H), method=Image.Resampling.LANCZOS)
            fitted_bg = fitted_bg.filter(ImageFilter.GaussianBlur(radius=2))
            scrim = Image.new("RGBA", (CARD_W, CARD_H), (9, 15, 29, 155))
            custom_bg_loaded = Image.alpha_composite(fitted_bg, scrim)
        except Exception:
            custom_bg_loaded = None

    if custom_bg_loaded is None:
        try:
            from src.services.pillow.globalBg import make_global_bg_canvas
            custom_bg_loaded = make_global_bg_canvas(CARD_W, CARD_H, blur=4, dark_alpha=152)
        except Exception:
            custom_bg_loaded = None

    if custom_bg_loaded is not None:
        canvas = custom_bg_loaded
    else:
        cover_img = _fetch_image(_resolve_media_url(user.get("cover_image"), api_base), headers=headers)
        canvas = _make_background()
        canvas = _make_cover(canvas, cover_img)

    # Top-right brand pill
    brand_font = _load_font(_BOLD_FONTS, 15)
    brand_text = f"SANGDEV.ONLINE  •  ID #{web_id}"
    tmp_draw = ImageDraw.Draw(canvas)
    brand_w = _text_width(tmp_draw, brand_text, brand_font) + 36
    _draw_pill(
        canvas,
        CARD_W - 48 - brand_w,
        28,
        brand_text,
        brand_font,
        bg_rgba=(9, 15, 29, 200),
        border_rgba=(56, 189, 248, 170),
        text_rgba=(224, 242, 254, 255),
        pad_x=18,
        height=38,
    )

    # Avatar accent color based on name_effect / role
    if "cyber" in name_effect or "blue" in name_effect:
        av_accent = (56, 189, 248)
        name_fill = (224, 242, 254, 255)
    elif raw_role in ("super_admin", "admin"):
        av_accent = (244, 63, 94)
        name_fill = (248, 250, 252, 255)
    else:
        av_accent = (56, 189, 248)
        name_fill = (248, 250, 252, 255)

    _draw_avatar_and_frame(canvas, avatar_img, frame_img, full_name, accent_rgb=av_accent)

    # Identity block (x=305..1152)
    draw = ImageDraw.Draw(canvas)
    id_x = 305
    max_name_w = (1152 - id_x) - (46 if is_verified else 0)
    name_font, name_text = _fit_font(draw, full_name, _BOLD_FONTS, 42, 28, max_name_w)
    name_y = 206
    nb = draw.textbbox((0, 0), name_text, font=name_font)
    # Soft shadow for legibility over cover fade
    draw.text((id_x, name_y + 2), name_text, font=name_font, fill=(0, 0, 0, 170))
    if "cyber" in name_effect:
        draw.text((id_x, name_y), name_text, font=name_font, fill=(56, 189, 248, 95))
    draw.text((id_x, name_y), name_text, font=name_font, fill=name_fill)
    if is_verified:
        nw = nb[2] - nb[0]
        nh = nb[3] - nb[1]
        bx = id_x + nw + 12
        by = name_y + nb[1] + max(0, (nh - 30) // 2)
        _draw_verified_badge(draw, bx, by, radius=15)

    # Badge row (y=272)
    badge_font = _load_font(_BOLD_FONTS, 14)
    bx = id_x
    by = 274
    role_styles = {
        "super_admin": ("SUPER ADMIN", (120, 53, 15, 190), (245, 158, 11, 210), (253, 230, 138, 255)),
        "admin": ("ADMIN", (136, 19, 55, 190), (244, 63, 94, 210), (254, 205, 211, 255)),
        "seller": ("SELLER", (124, 45, 18, 190), (249, 115, 22, 210), (254, 215, 170, 255)),
        "user": ("THÀNH VIÊN", (12, 74, 110, 190), (56, 189, 248, 200), (186, 230, 253, 255)),
    }
    r_label, r_bg, r_bd, r_tx = role_styles.get(
        raw_role, (raw_role.upper() or "USER", (30, 41, 59, 190), (148, 163, 184, 180), (226, 232, 240, 255))
    )
    bx += _draw_pill(canvas, bx, by, r_label, badge_font, r_bg, r_bd, r_tx, pad_x=15, height=32) + 12

    if raw_status == "banned":
        bx += _draw_pill(
            canvas, bx, by, "Bị khóa", badge_font,
            bg_rgba=(127, 29, 29, 185), border_rgba=(239, 68, 68, 200),
            text_rgba=(254, 202, 202, 255), dot_rgba=(239, 68, 68, 255),
            pad_x=14, height=32,
        ) + 12
    else:
        bx += _draw_pill(
            canvas, bx, by, "Hoạt động", badge_font,
            bg_rgba=(6, 78, 59, 185), border_rgba=(34, 197, 94, 200),
            text_rgba=(187, 247, 208, 255), dot_rgba=(34, 197, 94, 255),
            pad_x=14, height=32,
        ) + 12

    if is_verified:
        _draw_pill(
            canvas, bx, by, "Đã xác minh", badge_font,
            bg_rgba=(8, 51, 68, 190), border_rgba=(6, 182, 212, 200),
            text_rgba=(165, 243, 252, 255), dot_rgba=(34, 211, 238, 255),
            pad_x=14, height=32,
        )

    # Bio (max 2 lines)
    draw = ImageDraw.Draw(canvas)
    bio_font = _load_font(_REGULAR_FONTS, 21)
    bio_max_w = 1152 - id_x
    if bio:
        bio_lines = _wrap_lines(draw, bio, bio_font, bio_max_w, max_lines=2)
        bio_color = (203, 213, 225, 255)
    else:
        bio_lines = ["Chưa có tiểu sử"]
        bio_color = (100, 116, 139, 255)
    ly = 326
    for line in bio_lines:
        draw.text((id_x, ly), line, font=bio_font, fill=bio_color)
        ly += 31

    # 4 Glassmorphism stat cards
    cards_y = 425
    cards_h = 155
    margin_x = 48
    gap = 22
    card_w = (CARD_W - margin_x * 2 - gap * 3) // 4

    bal_val = _format_vnd(balance) if balance is not None else "Ẩn"
    dd_days = int((checkin_stat or {}).get("total_days") or 0)
    dd_streak = int((checkin_stat or {}).get("streak") or 0)
    dd_sub = f"Chuỗi: {dd_streak} ngày" if dd_days > 0 else "Chưa điểm danh"

    if violation_stat is None:
        v_accent = (100, 116, 139)
        v_val = "Chưa gắn"
        v_sub = "Chưa liên kết Zalo"
    else:
        v_today = int(violation_stat.get("today_count") or 0)
        v_ban = int(violation_stat.get("ban_limit") or 7)
        if violation_stat.get("is_banned"):
            v_accent = (239, 68, 68)
            v_val = f"{v_today} / {v_ban}"
            v_sub = "Đã CHẶN & XÓA nhóm"
        elif violation_stat.get("is_muted"):
            v_accent = (249, 115, 22)
            v_val = f"{v_today} / {v_ban}"
            v_sub = "Đang MUTE hôm nay"
        elif v_today > 0:
            v_accent = (245, 158, 11)
            v_val = f"{v_today} / {v_ban}"
            v_sub = "Cảnh báo (5 mute • 7 ban)"
        else:
            v_accent = (56, 189, 248)
            v_val = f"0 / {v_ban}"
            v_sub = "An toàn (5 mute • 7 ban)"

    stat_defs = [
        ("SỐ DƯ", bal_val, "Ví sangdev.online", (251, 191, 36)),
        ("CỬA HÀNG", f"{products_count:,}".replace(",", ".") + " SP", f"{posts_count:,}".replace(",", ".") + " bài đăng", (56, 189, 248)),
        ("ĐIỂM DANH ZALO", f"{dd_days} ngày", dd_sub, (52, 211, 153)),
        ("VI PHẠM NHÓM", v_val, v_sub, v_accent),
    ]
    for i, (lbl, val, sub, acc) in enumerate(stat_defs):
        cx_card = margin_x + i * (card_w + gap)
        _draw_stat_card(canvas, cx_card, cards_y, card_w, cards_h, lbl, val, sub, acc)

    # Footer bar
    draw = ImageDraw.Draw(canvas)
    draw.line((margin_x, 614, CARD_W - margin_x, 614), fill=(148, 163, 184, 48), width=1)
    f_foot = _load_font(_REGULAR_FONTS, 16)
    left_parts = [f"Đăng nhập cuối: {last_login or 'Chưa cập nhật'}"]
    if gender == "male":
        left_parts.append("Giới tính: Nam")
    elif gender == "female":
        left_parts.append("Giới tính: Nữ")
    left_text = "  •  ".join(left_parts)
    draw.text((margin_x, 636), left_text, font=f_foot, fill=(148, 163, 184, 240))

    right_text = f"Dùng {prefix}diemdanh để nhận thưởng mỗi ngày"
    rw = _text_width(draw, right_text, f_foot)
    draw.text((CARD_W - margin_x - rw, 636), right_text, font=f_foot, fill=(148, 163, 184, 240))

    # Subtle outer frame border
    border = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    ImageDraw.Draw(border).rectangle((1, 1, CARD_W - 2, CARD_H - 2), outline=(148, 163, 184, 38), width=2)
    canvas.alpha_composite(border)

    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    if out_path.lower().endswith((".jpg", ".jpeg")):
        canvas.convert("RGB").save(out_path, format="JPEG", quality=95)
    else:
        canvas.save(out_path, format="PNG")
    return CARD_W, CARD_H
