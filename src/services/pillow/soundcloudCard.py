import os
import math
import random
import requests
from io import BytesIO
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H = 1280, 440
PAD = 30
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
SC_ACCENT       = (255,  85,   0)
SC_ACCENT_LIGHT = (255, 155,  75)
SC_GLOW         = (255,  85,   0, 65)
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
def _get_circle_mask(d: int, aa: int = 4) -> Image.Image:
    key = ("circle", d)
    if key not in _mask_cache:
        md = d * aa
        m = Image.new("L", (md, md), 0)
        ImageDraw.Draw(m).ellipse((0, 0, md - 1, md - 1), fill=255)
        _mask_cache[key] = m.resize((d, d), Image.LANCZOS)
    return _mask_cache[key]
def _create_studio_bg(w: int, h: int, glow_center: tuple = None) -> Image.Image:
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        gbg = make_global_bg_canvas(w, h, blur=5, dark_alpha=164, accent=(255, 85, 0), accent_alpha=18)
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
    gx, gy = glow_center if glow_center else (int(w * 0.22), int(h * 0.5))
    gr = int(min(w, h) * 0.55)
    s_draw.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=(*SC_ACCENT, 28))
    s_draw.ellipse((gx - gr // 2, gy - gr // 2, gx + gr // 2, gy + gr // 2), fill=(*SC_ACCENT, 45))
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
def _generate_vinyl_disc(
    cover_img: Image.Image,
    disc_size: int,
    angle: float = 0.0,
    specular_angle: float = 45.0,
) -> Image.Image:
    disc = Image.new("RGBA", (disc_size, disc_size), (0, 0, 0, 0))
    d_draw = ImageDraw.Draw(disc)
    cx, cy = disc_size / 2.0, disc_size / 2.0
    r_disc = (disc_size - 4) / 2.0
    r_label = r_disc * 0.38
    r_hole = r_disc * 0.075
    d_draw.ellipse(
        (cx - r_disc, cy - r_disc, cx + r_disc, cy + r_disc),
        fill=(12, 12, 14, 255),
        outline=(35, 35, 40, 255),
        width=2,
    )
    groove_count = 36
    r_step = (r_disc * 0.96 - r_label * 1.08) / groove_count
    for i in range(groove_count):
        rg = r_label * 1.08 + i * r_step
        alpha = int(12 + 16 * abs(math.sin(i * 0.85 + 0.3)))
        d_draw.ellipse(
            (cx - rg, cy - rg, cx + rg, cy + rg),
            outline=(255, 255, 255, alpha),
            width=1,
        )
    for i in range(3):
        rg_in = r_label + 4 + i * 5
        d_draw.ellipse(
            (cx - rg_in, cy - rg_in, cx + rg_in, cy + rg_in),
            outline=(255, 255, 255, 35),
            width=1,
        )
    sheen = Image.new("RGBA", (disc_size, disc_size), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(sheen)
    sheen_span = 38
    rad1 = math.radians(specular_angle)
    rad2 = math.radians(specular_angle + 180)
    for base_rad in (rad1, rad2):
        for deg_off in range(-sheen_span, sheen_span + 1, 2):
            cur_rad = base_rad + math.radians(deg_off)
            intensity = 1.0 - abs(deg_off) / float(sheen_span)
            alpha_val = int(32 * (intensity ** 2.2))
            x1 = cx + (r_label + 4) * math.cos(cur_rad)
            y1 = cy + (r_label + 4) * math.sin(cur_rad)
            x2 = cx + (r_disc - 3) * math.cos(cur_rad)
            y2 = cy + (r_disc - 3) * math.sin(cur_rad)
            s_draw.line((x1, y1, x2, y2), fill=(255, 255, 255, alpha_val), width=3)
    sheen = sheen.filter(ImageFilter.GaussianBlur(6))
    disc.alpha_composite(sheen)
    label_diam = int(r_label * 2)
    label_resized = cover_img.resize((label_diam, label_diam), Image.LANCZOS)
    if abs(angle) > 0.01:
        label_resized = label_resized.rotate(angle, resample=Image.BICUBIC)
    label_mask = _get_circle_mask(label_diam)
    label_circular = Image.new("RGBA", (label_diam, label_diam), (0, 0, 0, 0))
    label_circular.paste(label_resized, (0, 0), label_mask)
    disc.paste(label_circular, (int(cx - r_label), int(cy - r_label)), label_mask)
    disc_overlay = Image.new("RGBA", (disc_size, disc_size), (0, 0, 0, 0))
    do_draw = ImageDraw.Draw(disc_overlay)
    do_draw.ellipse(
        (cx - r_label, cy - r_label, cx + r_label, cy + r_label),
        outline=(*SC_ACCENT, 180),
        width=2,
    )
    do_draw.ellipse(
        (cx - r_label - 2, cy - r_label - 2, cx + r_label + 2, cy + r_label + 2),
        outline=(255, 255, 255, 50),
        width=1,
    )
    do_draw.ellipse(
        (cx - r_hole, cy - r_hole, cx + r_hole, cy + r_hole),
        fill=(6, 6, 8, 255),
        outline=(180, 180, 190, 200),
        width=2,
    )
    r_hole_inner = r_hole * 0.6
    do_draw.ellipse(
        (cx - r_hole_inner, cy - r_hole_inner, cx + r_hole_inner, cy + r_hole_inner),
        fill=(10, 10, 12, 255),
    )
    disc.alpha_composite(disc_overlay)
    return disc
def _draw_visualizer(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    bars_count: int = 36,
    frame_offset: float = 0.0,
    seed: int = 42,
    accent: tuple = None,
    accent_light: tuple = None,
):
    acc = accent or SC_ACCENT
    acc_l = accent_light or SC_ACCENT_LIGHT
    gap = 4
    bar_w = max(4, (w - gap * (bars_count - 1)) // bars_count)
    total_w = bars_count * bar_w + gap * (bars_count - 1)
    x_start = x + (w - total_w) // 2
    for i in range(bars_count):
        t = i / float(bars_count - 1)
        wave = abs(math.sin(t * math.pi * 3.0 + frame_offset * 1.5))
        wave2 = abs(math.cos(t * math.pi * 5.0 - frame_offset * 2.0))
        h_factor = 0.25 + 0.55 * wave + 0.20 * wave2
        bh = max(6, int(h * h_factor))
        bx1 = x_start + i * (bar_w + gap)
        bx2 = bx1 + bar_w
        by1 = y + (h - bh) // 2
        by2 = y + (h + bh) // 2
        r = int(acc[0] + (acc_l[0] - acc[0]) * t)
        g = int(acc[1] + (acc_l[1] - acc[1]) * t)
        b = int(acc[2] + (acc_l[2] - acc[2]) * t)
        alpha = int(180 + 75 * math.sin(t * math.pi))
        draw.rounded_rectangle(
            (bx1, by1, bx2, by2),
            radius=bar_w // 2,
            fill=(r, g, b, alpha),
        )
def _draw_progress_bar(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    progress: float,
    cur_time: str,
    total_time: str,
    font_size: int = 19,
    accent: tuple = None,
):
    acc = accent or SC_ACCENT
    d = ImageDraw.Draw(canvas, "RGBA")
    f_time = _get_font(font_size, weight="med")
    d.text((x, y - font_size - 8), cur_time, font=f_time, fill=(210, 215, 228))
    tw = int(d.textlength(total_time, font=f_time))
    d.text((x + w - tw, y - font_size - 8), total_time, font=f_time, fill=(175, 180, 195))
    _draw_pill_alpha(canvas, (x, y, x + w, y + h), h // 2, (255, 255, 255, 45))
    filled_w = max(h, int(w * progress))
    d.rounded_rectangle((x, y, x + filled_w, y + h), radius=h // 2, fill=(*acc, 240))
    head_cx = x + filled_w
    head_cy = y + h // 2
    head_r = h + 2
    glow_layer = Image.new("RGBA", (canvas.width, canvas.height), (0, 0, 0, 0))
    ImageDraw.Draw(glow_layer).ellipse(
        (head_cx - head_r * 2, head_cy - head_r * 2, head_cx + head_r * 2, head_cy + head_r * 2),
        fill=(*acc, 90),
    )
    canvas.alpha_composite(glow_layer.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(canvas, "RGBA")
    d.ellipse(
        (head_cx - head_r, head_cy - head_r, head_cx + head_r, head_cy + head_r),
        fill=(255, 255, 255, 255),
        outline=acc,
        width=2,
    )
def _draw_pill_alpha(canvas: Image.Image, box: tuple, radius: int, fill: tuple, outline: tuple = None, width: int = 1):
    x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    pw, ph = max(1, x2 - x1), max(1, y2 - y1)
    layer = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=radius, fill=fill, outline=outline, width=width)
    canvas.alpha_composite(layer, (x1, y1))
def _draw_platform_card(
    song: dict,
    out_path: str,
    badge_text: str,
    pills_prefix: list,
    accent: tuple,
    accent_light: tuple,
) -> str:
    disc_diam = H - PAD * 2
    disc_center_x = PAD + disc_diam // 2
    canvas = _create_studio_bg(W, H, glow_center=(disc_center_x, H // 2))
    cover_url = song.get("cover") or song.get("thumb") or song.get("thumb2") or song.get("image") or ""
    cover_img = _load_cover(cover_url, (int(disc_diam * 0.4), int(disc_diam * 0.4)))
    vinyl_img = _generate_vinyl_disc(cover_img, disc_diam, angle=0.0, specular_angle=45.0)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    sx1 = PAD + 8
    sy1 = PAD + 10
    s_draw.ellipse((sx1, sy1, sx1 + disc_diam, sy1 + disc_diam), fill=(0, 0, 0, 160))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)))
    canvas.alpha_composite(vinyl_img, (PAD, PAD))
    tx = PAD + disc_diam + 36
    max_w = W - tx - PAD
    d = ImageDraw.Draw(canvas, "RGBA")
    title_str = song.get("title") or "Unknown Track"
    artist_str = song.get("artist") or "Unknown Artist"
    dur_str = _fmt_dur(song.get("duration", 0))
    f_badge = _get_font(19, weight="bold")
    bw = int(d.textlength(badge_text, font=f_badge)) + 26
    bh = 34
    by = 34
    _draw_pill_alpha(canvas, (tx, by, tx + bw, by + bh), 17, (*accent, 55), (*accent, 185), 1)
    d.text((tx + 13, by + 6), badge_text, font=f_badge, fill=accent_light)
    f_title = _get_font(40, weight="bold")
    title_y = 82
    title_fitted = _fit_text(d, title_str, f_title, max_w)
    t_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(t_glow).text((tx + 2, title_y + 2), title_fitted, font=f_title, fill=(*accent, 42))
    canvas.alpha_composite(t_glow.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(canvas, "RGBA")
    d.text((tx, title_y), title_fitted, font=f_title, fill=(255, 255, 255))
    f_artist = _get_font(25, weight="med")
    artist_y = 136
    artist_fitted = _fit_text(d, f"By {artist_str}", f_artist, max_w)
    d.text((tx, artist_y), artist_fitted, font=f_artist, fill=(215, 220, 232))
    wave_y = 180
    wave_h = 60
    _draw_visualizer(d, tx, wave_y, max_w, wave_h, bars_count=36, seed=hash(title_str) & 0xFFFF, accent=accent, accent_light=accent_light)
    prog_y = 286
    _draw_progress_bar(canvas, tx, prog_y, max_w, 8, progress=0.38, cur_time="01:18", total_time=dur_str, font_size=19, accent=accent)
    f_pill = _get_font(19, weight="semi")
    pill_y = 344
    pills = list(pills_prefix) + [f"{dur_str}"]
    px = tx
    d = ImageDraw.Draw(canvas, "RGBA")
    for p_text in pills:
        pw = int(d.textlength(p_text, font=f_pill)) + 24
        ph = 34
        _draw_pill_alpha(canvas, (px, pill_y, px + pw, pill_y + ph), 9, (255, 255, 255, 24), (255, 255, 255, 58), 1)
        d.text((px + 12, pill_y + 6), p_text, font=f_pill, fill=(205, 210, 222))
        px += pw + 12
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas.convert("RGB").save(out_path, quality=94, optimize=True)
    return out_path
def _draw_platform_gif(
    song: dict,
    out_path: str,
    badge_text: str,
    accent: tuple,
    accent_light: tuple,
    frames_count: int = 16,
    fps: int = 12,
) -> str:
    W_g, H_g = 960, 340
    PAD_g = 22
    disc_diam = H_g - PAD_g * 2
    cover_url = song.get("cover") or song.get("thumb") or song.get("thumb2") or song.get("image") or ""
    cover_img = _load_cover(cover_url, (int(disc_diam * 0.4), int(disc_diam * 0.4)))
    disc_center_x = PAD_g + disc_diam // 2
    base_bg = _create_studio_bg(W_g, H_g, glow_center=(disc_center_x, H_g // 2))
    shadow = Image.new("RGBA", (W_g, H_g), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.ellipse((PAD_g + 6, PAD_g + 8, PAD_g + 6 + disc_diam, PAD_g + 8 + disc_diam), fill=(0, 0, 0, 160))
    base_bg.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)))
    tx = PAD_g + disc_diam + 26
    max_w = W_g - tx - PAD_g
    d_base = ImageDraw.Draw(base_bg, "RGBA")
    title_str = song.get("title") or "Unknown Track"
    artist_str = song.get("artist") or "Unknown Artist"
    dur_str = _fmt_dur(song.get("duration", 0))
    f_badge = _get_font(15, weight="bold")
    bw = int(d_base.textlength(badge_text, font=f_badge)) + 18
    bh = 26
    by = PAD_g + 6
    _draw_pill_alpha(base_bg, (tx, by, tx + bw, by + bh), 13, (*accent, 55), (*accent, 185), 1)
    d_base.text((tx + 9, by + 5), badge_text, font=f_badge, fill=accent_light)
    f_title = _get_font(30, weight="bold")
    title_y = by + bh + 12
    title_fitted = _fit_text(d_base, title_str, f_title, max_w)
    d_base.text((tx, title_y), title_fitted, font=f_title, fill=(255, 255, 255))
    f_artist = _get_font(20, weight="med")
    artist_y = title_y + 40
    artist_fitted = _fit_text(d_base, f"By {artist_str}", f_artist, max_w)
    d_base.text((tx, artist_y), artist_fitted, font=f_artist, fill=(208, 214, 226))
    prog_y = H_g - PAD_g - 32
    _draw_progress_bar(base_bg, tx, prog_y, max_w, 6, progress=0.38, cur_time="01:18", total_time=dur_str, font_size=15, accent=accent)
    frames = []
    angle_step = 360.0 / frames_count
    wave_y = artist_y + 34
    wave_h = 44
    for i in range(frames_count):
        cur_angle = -(i * angle_step)
        specular_angle = 45.0 + (i * (360.0 / frames_count) * 0.3)
        frame = base_bg.copy()
        vinyl_frame = _generate_vinyl_disc(
            cover_img,
            disc_diam,
            angle=cur_angle,
            specular_angle=specular_angle,
        )
        frame.alpha_composite(vinyl_frame, (PAD_g, PAD_g))
        d_frame = ImageDraw.Draw(frame)
        _draw_visualizer(
            d_frame,
            tx,
            wave_y,
            max_w,
            wave_h,
            bars_count=32,
            frame_offset=i * (2.0 * math.pi / frames_count),
            seed=hash(title_str) & 0xFFFF,
            accent=accent,
            accent_light=accent_light,
        )
        p_frame = frame.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=256)
        frames.append(p_frame)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    frames[0].save(
        out_path,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=int(1000 / fps),
        loop=0,
        optimize=True,
    )
    return out_path
def draw_soundcloud_card(song: dict, out_path: str) -> str:
    return _draw_platform_card(song, out_path, "• SOUNDCLOUD HQ • NOW PLAYING", ["HQ AUDIO", "STEREO 24-BIT"], SC_ACCENT, SC_ACCENT_LIGHT)
def draw_soundcloud_gif(song: dict, out_path: str, frames_count: int = 16, fps: int = 12) -> str:
    return _draw_platform_gif(song, out_path, "• SOUNDCLOUD HQ • LIVE", SC_ACCENT, SC_ACCENT_LIGHT, frames_count=frames_count, fps=fps)
NCT_ACCENT       = (  0, 168, 255)
NCT_ACCENT_LIGHT = ( 56, 189, 248)
def draw_nct_card(song: dict, out_path: str) -> str:
    return _draw_platform_card(song, out_path, "• NCT LOSSLESS • NOW PLAYING", ["NCT FLAC", "STEREO 320K"], NCT_ACCENT, NCT_ACCENT_LIGHT)
def draw_nct_gif(song: dict, out_path: str, frames_count: int = 16, fps: int = 12) -> str:
    return _draw_platform_gif(song, out_path, "• NCT LOSSLESS • LIVE", NCT_ACCENT, NCT_ACCENT_LIGHT, frames_count=frames_count, fps=fps)
AM_ACCENT       = (245, 158,  11)
AM_ACCENT_LIGHT = (252, 211,  77)
def draw_audiomack_card(song: dict, out_path: str) -> str:
    return _draw_platform_card(song, out_path, "• AUDIOMACK PRO • NOW PLAYING", ["AUDIOMACK HQ", "STUDIO MASTER"], AM_ACCENT, AM_ACCENT_LIGHT)
def draw_audiomack_gif(song: dict, out_path: str, frames_count: int = 16, fps: int = 12) -> str:
    return _draw_platform_gif(song, out_path, "• AUDIOMACK PRO • LIVE", AM_ACCENT, AM_ACCENT_LIGHT, frames_count=frames_count, fps=fps)
