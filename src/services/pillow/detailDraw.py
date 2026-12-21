from __future__ import annotations
import os
import sys
import math
import time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops
BASE_W, BASE_H = 1600, 960
COLOR_OBSIDIAN_BASE   = (7, 8, 11)
COLOR_GRAPHITE_TOP    = (16, 20, 28)
COLOR_GRAPHITE_MID    = (10, 12, 17)
COLOR_GRAPHITE_BOT    = (5, 6, 8)
COLOR_PANEL_BG        = (12, 15, 22, 235)
COLOR_BORDER_METALLIC = (255, 255, 255, 22)
COLOR_HAIRLINE_DIV    = (255, 255, 255, 12)
COLOR_TEXT_PURE_WHITE = (250, 252, 255)
COLOR_TEXT_SILVER     = (212, 220, 234)
COLOR_TEXT_SLATE      = (136, 146, 166)
COLOR_TEXT_DIM        = (84, 92, 108)
COLOR_ICE_BLUE_CORE   = (65, 195, 255)
COLOR_ICE_BLUE_GLOW   = (30, 140, 230)
COLOR_VIOLET_CORE     = (168, 138, 255)
COLOR_EMERALD_CORE    = (45, 225, 140)
COLOR_AMBER_CORE      = (255, 180, 45)
COLOR_CORAL_CORE      = (255, 75, 85)
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
_FONT_PATHS = {
    "bold": [
        "data/assets/fonts/BeVietnamPro-Bold.ttf",
        "assets/font/Opensans/static/Opensans/OpenSans-Bold.ttf",
        "assets/font/BeVietnamPro/BeVietnamPro-Bold.ttf",
        "assets/font/Sarabun/Sarabun-Bold.ttf",
        "assets/font/Nunito/static/Nunito-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/system/fonts/Roboto-Bold.ttf",
    ],
    "regular": [
        "data/assets/fonts/BeVietnamPro-Medium.ttf",
        "assets/font/Opensans/static/Opensans/OpenSans-Regular.ttf",
        "assets/font/BeVietnamPro/BeVietnamPro-Regular.ttf",
        "assets/font/Sarabun/Sarabun-Regular.ttf",
        "assets/font/Nunito/static/Nunito-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/system/fonts/Roboto-Regular.ttf",
    ],
}
def _font(kind: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for p in _FONT_PATHS.get(kind, _FONT_PATHS["regular"]):
        try:
            if os.path.isabs(p) and os.path.isfile(p):
                f = ImageFont.truetype(p, size)
                _FONT_CACHE[key] = f
                return f
            rel = os.path.join(os.getcwd(), p)
            if os.path.isfile(rel):
                f = ImageFont.truetype(rel, size)
                _FONT_CACHE[key] = f
                return f
        except Exception:
            continue
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f
def _twh(draw: ImageDraw.ImageDraw, txt: str, f: ImageFont.ImageFont) -> tuple[float, float]:
    try:
        b = draw.textbbox((0, 0), txt, font=f)
        return b[2] - b[0], b[3] - b[1]
    except Exception:
        try:
            return draw.textlength(txt, font=f), f.size
        except Exception:
            return len(txt) * 8.0, 16.0
def _rgba(w: int, h: int, color=(0, 0, 0, 0)) -> Image.Image:
    return Image.new("RGBA", (w, h), color)
def _blur(layer: Image.Image, radius: float) -> Image.Image:
    if radius <= 0.1:
        return layer
    return layer.filter(ImageFilter.GaussianBlur(radius))
def _screen(base: Image.Image, layer: Image.Image) -> Image.Image:
    base_rgb = base.convert("RGB")
    layer_rgb = Image.new("RGB", base.size, (0, 0, 0))
    layer_rgb.paste(layer.convert("RGB"), (0, 0), layer.split()[3])
    out = ImageChops.screen(base_rgb, layer_rgb)
    return out.convert("RGBA")
def _create_graphite_substrate(w: int, h: int) -> Image.Image:
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        gbg = make_global_bg_canvas(w, h, blur=5, dark_alpha=164)
        if gbg is not None:
            return gbg
    except Exception:
        pass
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.45:
            tt = t / 0.45
            r = int(COLOR_GRAPHITE_TOP[0] * (1 - tt) + COLOR_GRAPHITE_MID[0] * tt)
            g = int(COLOR_GRAPHITE_TOP[1] * (1 - tt) + COLOR_GRAPHITE_MID[1] * tt)
            b = int(COLOR_GRAPHITE_TOP[2] * (1 - tt) + COLOR_GRAPHITE_MID[2] * tt)
        else:
            tt = (t - 0.45) / 0.55
            r = int(COLOR_GRAPHITE_MID[0] * (1 - tt) + COLOR_GRAPHITE_BOT[0] * tt)
            g = int(COLOR_GRAPHITE_MID[1] * (1 - tt) + COLOR_GRAPHITE_BOT[1] * tt)
            b = int(COLOR_GRAPHITE_MID[2] * (1 - tt) + COLOR_GRAPHITE_BOT[2] * tt)
        d.line([(0, y), (w, y)], fill=(r, g, b))
    img = img.convert("RGBA")
    amb = _rgba(w, h)
    ad = ImageDraw.Draw(amb)
    ad.ellipse([int(w * 0.04), int(h * 0.12), int(w * 0.50), int(h * 0.68)], fill=(*COLOR_ICE_BLUE_GLOW, 45))
    ad.ellipse([int(w * 0.52), int(h * 0.15), int(w * 0.96), int(h * 0.65)], fill=(*COLOR_VIOLET_CORE, 28))
    ad.ellipse([int(w * 0.20), int(h * 0.55), int(w * 0.85), int(h * 0.95)], fill=(*COLOR_EMERALD_CORE, 25))
    amb = _blur(amb, w * 0.08)
    img = _screen(img, amb)
    try:
        import numpy as np
        xs = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
        dist = np.sqrt(xs ** 2 + ys ** 2)
        vignette = np.clip(1.0 - (dist - 0.48) * 0.45, 0.62, 1.0)[:, :, None]
        arr = np.array(img.convert("RGB"), dtype=np.float32)
        arr = arr * vignette
        noise = np.random.randint(-3, 4, arr.shape, dtype=np.int16)
        arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr, "RGB").convert("RGBA")
    except Exception:
        pass
    return img
def _glow_text(
    canvas: Image.Image,
    xy: tuple[float, float],
    txt: str,
    f: ImageFont.ImageFont,
    fill: tuple,
    glow_color: tuple,
    base_blur: float = 6.0,
    alpha: int = 240,
    center: bool = False,
    right: bool = False,
):
    d0 = ImageDraw.Draw(canvas)
    x, y = xy
    w, h = _twh(d0, txt, f)
    if center:
        x = x - w / 2
    elif right:
        x = x - w
    l_broad = _rgba(*canvas.size)
    ImageDraw.Draw(l_broad).text((x, y), txt, font=f, fill=(*glow_color, int(alpha * 0.40)))
    l_broad = _blur(l_broad, base_blur * 3.2)
    canvas.paste(_screen(canvas, l_broad), (0, 0))
    l_mid = _rgba(*canvas.size)
    ImageDraw.Draw(l_mid).text((x, y), txt, font=f, fill=(*glow_color, int(alpha * 0.75)))
    l_mid = _blur(l_mid, max(1.0, base_blur * 1.3))
    canvas.paste(_screen(canvas, l_mid), (0, 0))
    ImageDraw.Draw(canvas).text((x, y), txt, font=f, fill=fill)
    return w, h
def _draw_corner_brackets(
    draw: ImageDraw.ImageDraw,
    box: list[int | float],
    color: tuple,
    length: int = 18,
    width: int = 2,
    alpha: int = 230,
):
    x0, y0, x1, y1 = box
    segs = [
        [(x0, y0 + length), (x0, y0), (x0 + length, y0)],
        [(x1 - length, y0), (x1, y0), (x1, y0 + length)],
        [(x0, y1 - length), (x0, y1), (x0 + length, y1)],
        [(x1 - length, y1), (x1, y1), (x1, y1 - length)],
    ]
    for seg in segs:
        draw.line(seg, fill=(*color, alpha), width=width, joint="curve")
def _metallic_graphite_panel(
    base_img: Image.Image,
    box: list[int | float],
    radius: int = 20,
    accent_color: tuple | None = None,
    brackets: bool = False,
    bracket_len: int = 18,
    shadow: bool = True,
    blur_r: float = 16.0,
):
    w, h = base_img.size
    x0, y0, x1, y1 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    bw, bh = x1 - x0, y1 - y0
    if shadow:
        pad1 = 26
        sh1 = _rgba(bw + pad1 * 2, bh + pad1 * 2)
        ImageDraw.Draw(sh1).rounded_rectangle([pad1, pad1 + 6, pad1 + bw, pad1 + bh + 6], radius=radius, fill=(0, 0, 0, 110))
        sh1_blur = _blur(sh1, 18.0)
        base_img.alpha_composite(sh1_blur, (x0 - pad1, y0 - pad1))
    region = base_img.crop((x0, y0, x1, y1)).convert("RGB")
    region = region.filter(ImageFilter.GaussianBlur(blur_r))
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw, bh], radius=radius, fill=255)
    tint = Image.new("RGB", (bw, bh), (11, 14, 21))
    glass = Image.blend(region, tint, 0.78).convert("RGBA")
    glass.putalpha(mask.point(lambda a: int(a * 0.90)))
    base_img.alpha_composite(glass, (x0, y0))
    border_layer = _rgba(bw, bh)
    bd = ImageDraw.Draw(border_layer)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, outline=COLOR_BORDER_METALLIC, width=1)
    bd.line([radius, 1, bw - radius, 1], fill=(255, 255, 255, 55), width=1)
    base_img.alpha_composite(border_layer, (x0, y0))
    if brackets and accent_color:
        _draw_corner_brackets(ImageDraw.Draw(base_img), [x0, y0, x1, y1], accent_color, length=bracket_len, width=2)
def _draw_vector_icon(canvas: Image.Image, icon_type: str, cx: int, cy: int, size: int, color: tuple):
    layer = _rgba(*canvas.size)
    d = ImageDraw.Draw(layer)
    r = size // 2
    x0, y0, x1, y1 = cx - r, cy - r, cx + r, cy + r
    glow_l = _rgba(*canvas.size)
    gd = ImageDraw.Draw(glow_l)
    if icon_type == "cpu":
        chip_pad = int(size * 0.22)
        d.rounded_rectangle([x0 + chip_pad, y0 + chip_pad, x1 - chip_pad, y1 - chip_pad], radius=3, outline=(*color, 255), width=2)
        gd.rounded_rectangle([x0 + chip_pad, y0 + chip_pad, x1 - chip_pad, y1 - chip_pad], radius=3, fill=(*color, 90))
        core_pad = int(size * 0.36)
        d.rounded_rectangle([x0 + core_pad, y0 + core_pad, x1 - core_pad, y1 - core_pad], radius=1, fill=(*color, 240))
        pin_len = int(size * 0.16)
        for offset in [-int(size * 0.12), int(size * 0.12)]:
            d.line([(cx + offset, y0 + chip_pad), (cx + offset, y0 + chip_pad - pin_len)], fill=(*color, 220), width=2)
            d.line([(cx + offset, y1 - chip_pad), (cx + offset, y1 - chip_pad + pin_len)], fill=(*color, 220), width=2)
            d.line([(x0 + chip_pad, cy + offset), (x0 + chip_pad - pin_len, cy + offset)], fill=(*color, 220), width=2)
            d.line([(x1 - chip_pad, cy + offset), (x1 - chip_pad + pin_len, cy + offset)], fill=(*color, 220), width=2)
    elif icon_type == "ram":
        w_stick = int(size * 0.82)
        h_stick = int(size * 0.44)
        sx0, sy0 = cx - w_stick // 2, cy - h_stick // 2
        sx1, sy1 = sx0 + w_stick, sy0 + h_stick
        d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=3, outline=(*color, 255), width=2)
        gd.rounded_rectangle([sx0, sy0, sx1, sy1], radius=3, fill=(*color, 80))
        ic_w, ic_h = int(w_stick * 0.20), int(h_stick * 0.50)
        ic_y = sy0 + int(h_stick * 0.25)
        for i in range(3):
            ix = sx0 + int(w_stick * 0.15) + i * int(w_stick * 0.28)
            d.rounded_rectangle([ix, ic_y, ix + ic_w, ic_y + ic_h], radius=1, fill=(*color, 220))
        for px in range(sx0 + 4, sx1 - 4, 5):
            d.line([(px, sy1), (px, sy1 + 3)], fill=(*color, 240), width=1)
    elif icon_type == "disk":
        d.rounded_rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], radius=4, outline=(*color, 255), width=2)
        gd.rounded_rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], radius=4, fill=(*color, 75))
        d.ellipse([cx - int(size * 0.28), cy - int(size * 0.28), cx + int(size * 0.28), cy + int(size * 0.28)], outline=(*color, 230), width=2)
        d.ellipse([cx - int(size * 0.10), cy - int(size * 0.10), cx + int(size * 0.10), cy + int(size * 0.10)], fill=(*color, 255))
        d.line([(cx + int(size * 0.22), y0 + int(size * 0.22)), (cx + 2, cy + 2)], fill=(*color, 240), width=2)
    elif icon_type == "process":
        top_y = cy - int(size * 0.25)
        bot_y = cy + int(size * 0.25)
        d.ellipse([cx - 4, top_y - 4, cx + 4, top_y + 4], fill=(*color, 255))
        gd.ellipse([cx - 7, top_y - 7, cx + 7, top_y + 7], fill=(*color, 120))
        for bx in [cx - int(size * 0.30), cx, cx + int(size * 0.30)]:
            d.ellipse([bx - 3, bot_y - 3, bx + 3, bot_y + 3], fill=(*color, 255))
            d.line([(cx, top_y + 4), (bx, bot_y - 3)], fill=(*color, 200), width=2)
    elif icon_type == "python":
        s2 = int(size * 0.36)
        d.arc([cx - s2, cy - s2, cx + s2, cy + s2], 45, 225, fill=(*color, 255), width=2)
        d.arc([cx - s2, cy - s2, cx + s2, cy + s2], 225, 45, fill=(*COLOR_ICE_BLUE_CORE, 255), width=2)
        d.ellipse([cx - 3, cy - int(s2 * 0.6), cx + 3, cy - int(s2 * 0.6) + 6], fill=(*color, 255))
        d.ellipse([cx - 3, cy + int(s2 * 0.6) - 6, cx + 3, cy + int(s2 * 0.6)], fill=(*COLOR_ICE_BLUE_CORE, 255))
    elif icon_type == "os":
        d.rounded_rectangle([x0 + 4, y0 + 5, x1 - 4, y1 - 5], radius=4, outline=(*color, 255), width=2)
        gd.rounded_rectangle([x0 + 4, y0 + 5, x1 - 4, y1 - 5], radius=4, fill=(*color, 75))
        d.line([(cx - 7, cy - 5), (cx - 2, cy), (cx - 7, cy + 5)], fill=(*color, 255), width=2)
        d.line([(cx + 2, cy + 5), (cx + 8, cy + 5)], fill=(*color, 255), width=2)
    elif icon_type == "uptime":
        d.ellipse([x0 + 5, y0 + 5, x1 - 5, y1 - 5], outline=(*color, 255), width=2)
        gd.ellipse([x0 + 5, y0 + 5, x1 - 5, y1 - 5], fill=(*color, 85))
        d.line([(cx - 3, y0 + 2), (cx + 3, y0 + 2)], fill=(*color, 255), width=2)
        d.line([(cx, cy), (cx, cy - int(size * 0.26))], fill=(*color, 255), width=2)
        d.line([(cx, cy), (cx + int(size * 0.18), cy)], fill=(*color, 255), width=2)
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(255, 255, 255, 255))
    elif icon_type == "commands":
        d.rounded_rectangle([x0 + 4, y0 + 8, x1 - 4, y1 - 4], radius=3, outline=(*color, 255), width=2)
        d.line([(x0 + 7, y0 + 4), (x1 - 7, y0 + 4)], fill=(*color, 180), width=2)
        d.line([(cx - 4, cy + 3), (cx + 4, cy - 3)], fill=(*color, 255), width=2)
    elif icon_type == "status":
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(*color, 255))
        d.arc([cx - int(size * 0.28), cy - int(size * 0.28), cx + int(size * 0.28), cy + int(size * 0.28)], 210, 330, fill=(*color, 240), width=2)
        d.arc([cx - int(size * 0.42), cy - int(size * 0.42), cx + int(size * 0.42), cy + int(size * 0.42)], 210, 330, fill=(*color, 180), width=2)
    glow_blurred = _blur(glow_l, 6.0)
    canvas.paste(_screen(canvas, glow_blurred), (0, 0))
    canvas.alpha_composite(layer)
def _draw_real_bot_avatar(
    canvas: Image.Image,
    avatar_img: Image.Image | None,
    cx: int,
    cy: int,
    size: int,
    halo_color: tuple = COLOR_EMERALD_CORE,
):
    r = size // 2
    halo = _rgba(*canvas.size)
    ImageDraw.Draw(halo).ellipse([cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8], fill=(*halo_color, 75))
    halo = _blur(halo, 10.0)
    canvas.paste(_screen(canvas, halo), (0, 0))
    av_layer = _rgba(size, size)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    if avatar_img is not None:
        try:
            av_resized = ImageOps.fit(avatar_img, (size, size), Image.LANCZOS).convert("RGBA")
            av_layer.paste(av_resized, (0, 0), mask)
        except Exception:
            avatar_img = None
    if avatar_img is None:
        ImageDraw.Draw(av_layer).ellipse([0, 0, size - 1, size - 1], fill=(20, 26, 38, 255))
        d_av = ImageDraw.Draw(av_layer)
        f_av = _font("bold", int(size * 0.45))
        d_av.text((size // 2, size // 2 - int(size * 0.25)), "BOT", font=f_av, fill=COLOR_TEXT_PURE_WHITE, anchor="mm")
    canvas.alpha_composite(av_layer, (cx - r, cy - r))
    ring = _rgba(*canvas.size)
    ImageDraw.Draw(ring).ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 180), width=2)
    canvas.alpha_composite(ring)
def _draw_hero_cpu_arc_reactor(
    canvas: Image.Image,
    cx: int,
    cy: int,
    radius: int,
    cpu_pct: float,
    cpu_col: tuple,
):
    bleed = _rgba(*canvas.size)
    ImageDraw.Draw(bleed).ellipse([cx - radius * 1.3, cy - radius * 1.3, cx + radius * 1.3, cy + radius * 1.3], fill=(*cpu_col, 45))
    bleed = _blur(bleed, 34.0)
    canvas.paste(_screen(canvas, bleed), (0, 0))
    track = _rgba(*canvas.size)
    td = ImageDraw.Draw(track)
    start_deg, sweep_deg = 135, 270
    td.arc([cx - radius, cy - radius, cx + radius, cy + radius], start_deg, start_deg + sweep_deg, fill=(35, 42, 58, 180), width=12)
    n_ticks = 32
    for i in range(n_ticks + 1):
        ang = math.radians(start_deg + (sweep_deg / n_ticks) * i)
        t_in = radius + 8
        t_out = radius + (18 if i % 4 == 0 else 12)
        x1, y1 = cx + math.cos(ang) * t_in, cy + math.sin(ang) * t_in
        x2, y2 = cx + math.cos(ang) * t_out, cy + math.sin(ang) * t_out
        td.line([(x1, y1), (x2, y2)], fill=(255, 255, 255, 90 if i % 4 == 0 else 35), width=2 if i % 4 == 0 else 1)
    canvas.alpha_composite(track)
    cpu_sweep = sweep_deg * (max(0.0, min(100.0, cpu_pct)) / 100.0)
    if cpu_sweep > 0:
        glow_arc = _rgba(*canvas.size)
        ImageDraw.Draw(glow_arc).arc([cx - radius, cy - radius, cx + radius, cy + radius], start_deg, start_deg + cpu_sweep, fill=(*cpu_col, 245), width=14)
        glow_blur = _blur(glow_arc, 8.0)
        canvas.paste(_screen(canvas, glow_blur), (0, 0))
        core_arc = _rgba(*canvas.size)
        cd = ImageDraw.Draw(core_arc)
        cd.arc([cx - radius, cy - radius, cx + radius, cy + radius], start_deg, start_deg + cpu_sweep, fill=(*cpu_col, 255), width=12)
        tip_ang = math.radians(start_deg + cpu_sweep)
        tx, ty = cx + math.cos(tip_ang) * radius, cy + math.sin(tip_ang) * radius
        cd.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(255, 255, 255, 255))
        canvas.alpha_composite(core_arc)
def _draw_per_core_spectrum(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    per_cpu_list: list[float],
    SS: int = 2,
):
    d = ImageDraw.Draw(canvas)
    n_cores = max(1, min(len(per_cpu_list), 16))
    gap = 8 * SS
    bar_w = (w - (n_cores - 1) * gap) / n_cores
    for i in range(n_cores):
        core_pct = max(0.0, min(100.0, float(per_cpu_list[i])))
        bx0 = int(x + i * (bar_w + gap))
        bx1 = int(bx0 + bar_w)
        f_lbl = _font("bold", 9 * SS)
        d.text((bx0 + 2 * SS, y), f"C{i+1:02d}", font=f_lbl, fill=COLOR_TEXT_DIM)
        bar_y0 = y + 16 * SS
        bar_y1 = bar_y0 + 42 * SS
        meter_h = bar_y1 - bar_y0
        d.rounded_rectangle([bx0, bar_y0, bx1, bar_y1], radius=2 * SS, fill=(18, 22, 32, 230), outline=(255, 255, 255, 10), width=1 * SS)
        fill_h = int(meter_h * (core_pct / 100.0))
        if fill_h > 0:
            c_col = _get_metric_accent(core_pct)
            fy0 = bar_y1 - fill_h
            d.rounded_rectangle([bx0, fy0, bx1, bar_y1], radius=2 * SS, fill=(*c_col, 240))
            d.line([bx0 + 1 * SS, fy0, bx1 - 1 * SS, fy0], fill=(255, 255, 255, 160), width=1 * SS)
        f_val = _font("regular", 9 * SS)
        d.text((bx0, bar_y1 + 4 * SS), f"{core_pct:.0f}%", font=f_val, fill=COLOR_TEXT_SILVER)
def _draw_photonic_progress_bar(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    pct: float,
    accent_color: tuple,
    segments: int = 16,
):
    pct_c = max(0.0, min(100.0, float(pct)))
    track = _rgba(w, h)
    ImageDraw.Draw(track).rounded_rectangle([0, 0, w - 1, h - 1], radius=4, fill=(16, 20, 29, 240), outline=(255, 255, 255, 14), width=1)
    canvas.alpha_composite(track, (x, y))
    fill_w = int(w * (pct_c / 100.0))
    if fill_w <= 2:
        return
    gpad = 10
    glow = _rgba(fill_w + gpad * 2, h + gpad * 2)
    ImageDraw.Draw(glow).rounded_rectangle([gpad, gpad, gpad + fill_w, gpad + h], radius=4, fill=(*accent_color, 85))
    glow_blur = _blur(glow, 6.0)
    canvas.paste(_screen(canvas, glow_blur), (x - gpad, y - gpad))
    bar = _rgba(fill_w, h)
    bd = ImageDraw.Draw(bar)
    bd.rounded_rectangle([0, 0, fill_w - 1, h - 1], radius=4, fill=(*accent_color, 245))
    bd.line([2, 1, fill_w - 2, 1], fill=(255, 255, 255, 110), width=1)
    seg_w = w / segments
    for i in range(1, segments):
        sx = int(i * seg_w)
        if sx < fill_w:
            bd.line([(sx, 0), (sx, h - 1)], fill=(9, 11, 17, 210), width=2)
    canvas.alpha_composite(bar, (x, y))
def _get_metric_accent(pct: float) -> tuple[int, int, int]:
    if pct >= 85.0:
        return COLOR_CORAL_CORE
    if pct >= 70.0:
        return COLOR_AMBER_CORE
    return COLOR_ICE_BLUE_CORE
def render_system_detail_canvas(data: dict, out_path: str, supersample: int = 2) -> tuple[str, int, int]:
    SS = max(1, int(supersample))
    W, H = BASE_W * SS, BASE_H * SS
    canvas = _create_graphite_substrate(W, H)
    outer_pad = 24 * SS
    _metallic_graphite_panel(
        canvas,
        [outer_pad, outer_pad, W - outer_pad, H - outer_pad],
        radius=26 * SS,
        accent_color=COLOR_ICE_BLUE_CORE,
        brackets=True,
        bracket_len=26 * SS,
        shadow=False,
    )
    d_head = ImageDraw.Draw(canvas)
    avatar_img = data.get("avatar_img")
    av_cx, av_cy, av_size = 72 * SS, 78 * SS, 56 * SS
    _draw_real_bot_avatar(canvas, avatar_img, av_cx, av_cy, av_size, halo_color=COLOR_EMERALD_CORE)
    bot_name = str(data.get("bot_name") or "Zalo Bot")
    bot_uid  = str(data.get("bot_uid") or "N/A")
    _draw_vector_icon(canvas, "status", cx=120 * SS, cy=64 * SS, size=18 * SS, color=COLOR_EMERALD_CORE)
    d_head.text((134 * SS, 54 * SS), "ONLINE TELEMETRY DECK", font=_font("bold", 11 * SS), fill=COLOR_EMERALD_CORE)
    _glow_text(
        canvas,
        (116 * SS, 72 * SS),
        "BOT SYSTEM DASHBOARD",
        _font("bold", 28 * SS),
        fill=COLOR_TEXT_PURE_WHITE,
        glow_color=COLOR_ICE_BLUE_CORE,
        base_blur=5.0 * SS,
        alpha=190,
    )
    d_head.text((116 * SS, 104 * SS), f"BOT: {bot_name}  •  UID: {bot_uid}", font=_font("regular", 12 * SS), fill=COLOR_TEXT_SLATE)
    ts_now   = str(data.get("timestamp") or time.strftime("%Y-%m-%d %H:%M:%S"))
    host_os  = str(data.get("os_name") or "Linux System")
    cpu_arch = str(data.get("cpu_arch") or "x86_64")
    right_x = W - 54 * SS
    _glow_text(
        canvas,
        (right_x, 62 * SS),
        f"REALTIME SYNC: {ts_now}",
        _font("bold", 13 * SS),
        fill=COLOR_TEXT_SILVER,
        glow_color=COLOR_ICE_BLUE_CORE,
        base_blur=4.0 * SS,
        alpha=130,
        right=True,
    )
    meta_sub = f"HOST: {host_os}  •  ARCH: {cpu_arch}  •  64-BIT CORE"
    d_head.text((right_x - _twh(d_head, meta_sub, _font("regular", 12 * SS))[0], 88 * SS), meta_sub, font=_font("regular", 12 * SS), fill=COLOR_TEXT_SLATE)
    d_head.line([(54 * SS, 126 * SS), (W - 54 * SS, 126 * SS)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    cpu_x0, cpu_x1 = 54 * SS, 780 * SS
    row1_y0, row1_y1 = 142 * SS, 552 * SS
    _metallic_graphite_panel(
        canvas,
        [cpu_x0, row1_y0, cpu_x1, row1_y1],
        radius=22 * SS,
        accent_color=COLOR_ICE_BLUE_CORE,
        brackets=True,
        bracket_len=20 * SS,
    )
    _draw_vector_icon(canvas, "cpu", cx=cpu_x0 + 38 * SS, cy=row1_y0 + 28 * SS, size=22 * SS, color=COLOR_ICE_BLUE_CORE)
    d_cpu = ImageDraw.Draw(canvas)
    d_cpu.text((cpu_x0 + 58 * SS, row1_y0 + 20 * SS), "HERO COMPUTING ENGINE // CPU WORKLOAD", font=_font("bold", 12 * SS), fill=COLOR_ICE_BLUE_CORE)
    cpu_pct = float(data.get("cpu_percent", 0.0))
    cpu_col = _get_metric_accent(cpu_pct)
    per_cpu_list = data.get("per_cpu", [cpu_pct])
    arc_cx = cpu_x0 + 130 * SS
    arc_cy = row1_y0 + 155 * SS
    arc_r  = 88 * SS
    _draw_hero_cpu_arc_reactor(canvas, arc_cx, arc_cy, arc_r, cpu_pct, cpu_col)
    _glow_text(canvas, (arc_cx, arc_cy - 18 * SS), f"{cpu_pct:.1f}%", _font("bold", 30 * SS), fill=COLOR_TEXT_PURE_WHITE, glow_color=cpu_col, base_blur=4 * SS, center=True)
    _glow_text(canvas, (arc_cx, arc_cy + 16 * SS), "TOTAL CPU", _font("bold", 10 * SS), fill=COLOR_TEXT_SLATE, glow_color=cpu_col, base_blur=2 * SS, center=True)
    spec_x = cpu_x0 + 250 * SS
    spec_y = row1_y0 + 58 * SS
    spec_w = (cpu_x1 - spec_x) - 24 * SS
    _draw_per_core_spectrum(canvas, spec_x, spec_y, spec_w, 75 * SS, per_cpu_list, SS=SS)
    cpu_cores_l = str(data.get("cpu_cores", "N/A"))
    cpu_cores_p = str(data.get("cpu_physical_cores", "N/A"))
    cpu_freq    = str(data.get("cpu_freq", "Dynamic"))
    load_1      = str(data.get("load_1", "N/A"))
    load_5      = str(data.get("load_5", "N/A"))
    load_15     = str(data.get("load_15", "N/A"))
    specs_y0 = row1_y0 + 265 * SS
    d_cpu.line([(cpu_x0 + 26 * SS, specs_y0), (cpu_x1 - 26 * SS, specs_y0)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    cpu_specs_data = [
        ("LOGICAL / PHYSICAL CORES", f"{cpu_cores_l} Threads / {cpu_cores_p} Physical Cores"),
        ("CLOCK FREQUENCY & ARCH", f"{cpu_freq}  •  {cpu_arch}"),
        ("LOAD AVERAGE (1m / 5m / 15m)", f"1m: {load_1}  •  5m: {load_5}  •  15m: {load_15}"),
    ]
    cur_spec_y = specs_y0 + 16 * SS
    for s_label, s_val in cpu_specs_data:
        d_cpu.text((cpu_x0 + 26 * SS, cur_spec_y), s_label, font=_font("bold", 10 * SS), fill=COLOR_TEXT_DIM)
        d_cpu.text((cpu_x0 + 26 * SS, cur_spec_y + 16 * SS), s_val, font=_font("bold", 13 * SS), fill=COLOR_TEXT_SILVER)
        cur_spec_y += 42 * SS
    right_x0, right_x1 = 804 * SS, (W - 54 * SS)
    ram_y0, ram_y1 = row1_y0, row1_y0 + 195 * SS
    _metallic_graphite_panel(canvas, [right_x0, ram_y0, right_x1, ram_y1], radius=18 * SS, accent_color=COLOR_ICE_BLUE_CORE, brackets=True, bracket_len=16 * SS)
    _draw_vector_icon(canvas, "ram", cx=right_x0 + 36 * SS, cy=ram_y0 + 26 * SS, size=20 * SS, color=COLOR_ICE_BLUE_CORE)
    ram_pct   = float(data.get("ram_percent", 0.0))
    ram_used  = str(data.get("ram_used", "N/A"))
    ram_total = str(data.get("ram_total", "N/A"))
    ram_avail = str(data.get("ram_available", "N/A"))
    ram_free  = str(data.get("ram_free", "N/A"))
    ram_col   = _get_metric_accent(ram_pct)
    bot_rss   = str(data.get("bot_ram_rss", "N/A"))
    bot_share = str(data.get("bot_ram_pct", "N/A"))
    dr1 = ImageDraw.Draw(canvas)
    dr1.text((right_x0 + 56 * SS, ram_y0 + 18 * SS), "SYSTEM RAM ALLOCATION & BOT FOOTPRINT", font=_font("bold", 11 * SS), fill=COLOR_TEXT_SLATE)
    _glow_text(canvas, (right_x0 + 24 * SS, ram_y0 + 36 * SS), f"{ram_pct:.1f}%", _font("bold", 24 * SS), fill=COLOR_TEXT_PURE_WHITE, glow_color=ram_col, base_blur=3 * SS)
    dr1.text((right_x0 + 140 * SS, ram_y0 + 42 * SS), f"Used: {ram_used} / Total: {ram_total}  •  Available: {ram_avail} (Free: {ram_free})", font=_font("regular", 12 * SS), fill=COLOR_TEXT_SLATE)
    _draw_photonic_progress_bar(canvas, right_x0 + 24 * SS, ram_y0 + 72 * SS, (right_x1 - right_x0) - 48 * SS, 11 * SS, ram_pct, ram_col)
    dr1.line([(right_x0 + 24 * SS, ram_y0 + 104 * SS), (right_x1 - 24 * SS, ram_y0 + 104 * SS)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    dr1.text((right_x0 + 24 * SS, ram_y0 + 118 * SS), "BOT PROCESS RSS ALLOCATION", font=_font("bold", 10 * SS), fill=COLOR_TEXT_DIM)
    _glow_text(canvas, (right_x0 + 24 * SS, ram_y0 + 134 * SS), f"{bot_rss} (Footprint)", _font("bold", 18 * SS), fill=COLOR_TEXT_PURE_WHITE, glow_color=COLOR_ICE_BLUE_CORE, base_blur=3 * SS)
    dr1.text((right_x0 + 260 * SS, ram_y0 + 138 * SS), f"Process Share: ~{bot_share} of Host Physical Memory", font=_font("regular", 11 * SS), fill=COLOR_TEXT_SLATE)
    disk_y0, disk_y1 = ram_y1 + 16 * SS, row1_y1
    _metallic_graphite_panel(canvas, [right_x0, disk_y0, right_x1, disk_y1], radius=18 * SS, accent_color=COLOR_AMBER_CORE, brackets=True, bracket_len=16 * SS)
    _draw_vector_icon(canvas, "disk", cx=right_x0 + 36 * SS, cy=disk_y0 + 26 * SS, size=20 * SS, color=COLOR_AMBER_CORE)
    disk_pct   = float(data.get("disk_percent", 0.0))
    disk_used  = str(data.get("disk_used", "N/A"))
    disk_total = str(data.get("disk_total", "N/A"))
    disk_free  = str(data.get("disk_free", "N/A"))
    disk_fs    = str(data.get("disk_filesystem", "ext4 / flash"))
    disk_col   = _get_metric_accent(disk_pct)
    dr2 = ImageDraw.Draw(canvas)
    dr2.text((right_x0 + 56 * SS, disk_y0 + 18 * SS), "NVME STORAGE & FILESYSTEM STATUS", font=_font("bold", 11 * SS), fill=COLOR_TEXT_SLATE)
    _glow_text(canvas, (right_x0 + 24 * SS, disk_y0 + 36 * SS), f"{disk_pct:.1f}%", _font("bold", 24 * SS), fill=COLOR_TEXT_PURE_WHITE, glow_color=disk_col, base_blur=3 * SS)
    dr2.text((right_x0 + 140 * SS, disk_y0 + 42 * SS), f"Used: {disk_used} / Total: {disk_total}  •  Free Space: {disk_free}", font=_font("regular", 12 * SS), fill=COLOR_TEXT_SLATE)
    _draw_photonic_progress_bar(canvas, right_x0 + 24 * SS, disk_y0 + 72 * SS, (right_x1 - right_x0) - 48 * SS, 11 * SS, disk_pct, disk_col)
    dr2.line([(right_x0 + 24 * SS, disk_y0 + 104 * SS), (right_x1 - 24 * SS, disk_y0 + 104 * SS)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    dr2.text((right_x0 + 24 * SS, disk_y0 + 118 * SS), "FILESYSTEM SPECIFICATION", font=_font("bold", 10 * SS), fill=COLOR_TEXT_DIM)
    dr2.text((right_x0 + 24 * SS, disk_y0 + 134 * SS), f"FS: {disk_fs}  •  Mount: /  •  Status: Read/Write Optimal", font=_font("bold", 13 * SS), fill=COLOR_TEXT_SILVER)
    bay_y0 = row1_y1 + 18 * SS
    bay_y1 = 896 * SS
    bay_total_w = (W - 54 * SS) - 54 * SS
    bay_gap = 18 * SS
    bay_w = (bay_total_w - bay_gap * 2) // 3
    bays_x = [
        (54 * SS, 54 * SS + bay_w),
        (54 * SS + bay_w + bay_gap, 54 * SS + bay_w * 2 + bay_gap),
        (54 * SS + bay_w * 2 + bay_gap * 2, W - 54 * SS),
    ]
    bx0, bx1 = bays_x[0]
    _metallic_graphite_panel(canvas, [bx0, bay_y0, bx1, bay_y1], radius=16 * SS, accent_color=COLOR_VIOLET_CORE, brackets=True, bracket_len=14 * SS)
    _draw_vector_icon(canvas, "process", cx=bx0 + 34 * SS, cy=bay_y0 + 26 * SS, size=20 * SS, color=COLOR_VIOLET_CORE)
    bot_threads = str(data.get("bot_threads") or "N/A")
    bot_pid     = str(data.get("bot_pid") or "N/A")
    bot_ppid    = str(data.get("bot_ppid") or "N/A")
    da = ImageDraw.Draw(canvas)
    da.text((bx0 + 52 * SS, bay_y0 + 18 * SS), "// 01 · PROCESS & THREAD POOL", font=_font("bold", 11 * SS), fill=COLOR_VIOLET_CORE)
    _glow_text(canvas, (bx0 + 22 * SS, bay_y0 + 38 * SS), f"{bot_threads} WORKER THREADS", _font("bold", 20 * SS), fill=COLOR_TEXT_PURE_WHITE, glow_color=COLOR_VIOLET_CORE, base_blur=3.0 * SS)
    da.line([(bx0 + 22 * SS, bay_y0 + 74 * SS), (bx1 - 22 * SS, bay_y0 + 74 * SS)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    t_data_a = [
        ("PROCESS PID / PPID", f"{bot_pid} / {bot_ppid}"),
        ("THREAD DISPATCH", "Non-blocking Worker Pool"),
        ("EXECUTION STATE", "Async Event Loop Active"),
    ]
    cur_y = bay_y0 + 88 * SS
    for l_k, l_v in t_data_a:
        da.text((bx0 + 22 * SS, cur_y), l_k, font=_font("bold", 10 * SS), fill=COLOR_TEXT_DIM)
        da.text((bx0 + 22 * SS, cur_y + 16 * SS), l_v, font=_font("bold", 12 * SS), fill=COLOR_TEXT_SILVER)
        cur_y += 42 * SS
    bx0, bx1 = bays_x[1]
    _metallic_graphite_panel(canvas, [bx0, bay_y0, bx1, bay_y1], radius=16 * SS, accent_color=COLOR_ICE_BLUE_CORE, brackets=True, bracket_len=14 * SS)
    _draw_vector_icon(canvas, "python", cx=bx0 + 34 * SS, cy=bay_y0 + 26 * SS, size=20 * SS, color=COLOR_ICE_BLUE_CORE)
    py_ver  = str(data.get("python_ver") or "Python 3.x")
    py_mode = str(data.get("python_mode") or "CPython 64-bit")
    os_env  = str(data.get("os_env") or "Linux Environment")
    db = ImageDraw.Draw(canvas)
    db.text((bx0 + 52 * SS, bay_y0 + 18 * SS), "// 02 · RUNTIME & ENVIRONMENT", font=_font("bold", 11 * SS), fill=COLOR_ICE_BLUE_CORE)
    _glow_text(canvas, (bx0 + 22 * SS, bay_y0 + 38 * SS), py_ver.upper(), _font("bold", 20 * SS), fill=COLOR_TEXT_PURE_WHITE, glow_color=COLOR_ICE_BLUE_CORE, base_blur=3.0 * SS)
    db.line([(bx0 + 22 * SS, bay_y0 + 74 * SS), (bx1 - 22 * SS, bay_y0 + 74 * SS)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    t_data_b = [
        ("ENGINE SPEC", py_mode),
        ("HOST PLATFORM", host_os),
        ("ENVIRONMENT", os_env),
    ]
    cur_y = bay_y0 + 88 * SS
    for l_k, l_v in t_data_b:
        db.text((bx0 + 22 * SS, cur_y), l_k, font=_font("bold", 10 * SS), fill=COLOR_TEXT_DIM)
        db.text((bx0 + 22 * SS, cur_y + 16 * SS), l_v, font=_font("bold", 12 * SS), fill=COLOR_TEXT_SILVER)
        cur_y += 42 * SS
    bx0, bx1 = bays_x[2]
    _metallic_graphite_panel(canvas, [bx0, bay_y0, bx1, bay_y1], radius=16 * SS, accent_color=COLOR_EMERALD_CORE, brackets=True, bracket_len=14 * SS)
    _draw_vector_icon(canvas, "uptime", cx=bx0 + 34 * SS, cy=bay_y0 + 26 * SS, size=20 * SS, color=COLOR_EMERALD_CORE)
    bot_uptime = str(data.get("bot_uptime") or "N/A")
    sys_uptime = str(data.get("sys_uptime") or "N/A")
    bot_pfx    = str(data.get("bot_prefix") or "/")
    bot_cmds   = str(data.get("bot_commands") or "0")
    dc = ImageDraw.Draw(canvas)
    dc.text((bx0 + 52 * SS, bay_y0 + 18 * SS), "// 03 · CHRONOMETER & ACCESS", font=_font("bold", 11 * SS), fill=COLOR_EMERALD_CORE)
    _glow_text(canvas, (bx0 + 22 * SS, bay_y0 + 38 * SS), bot_uptime, _font("bold", 20 * SS), fill=COLOR_EMERALD_CORE, glow_color=COLOR_EMERALD_CORE, base_blur=3.0 * SS)
    dc.line([(bx0 + 22 * SS, bay_y0 + 74 * SS), (bx1 - 22 * SS, bay_y0 + 74 * SS)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    t_data_c = [
        ("HOST OS UPTIME", sys_uptime),
        ("COMMAND REGISTRY", f"Prefix: {bot_pfx}  •  {bot_cmds} Active Modules"),
        ("GATEWAY STATUS", "Zalo Socket Connected & Synced"),
    ]
    cur_y = bay_y0 + 88 * SS
    for l_k, l_v in t_data_c:
        dc.text((bx0 + 22 * SS, cur_y), l_k, font=_font("bold", 10 * SS), fill=COLOR_TEXT_DIM)
        dc.text((bx0 + 22 * SS, cur_y + 16 * SS), l_v, font=_font("bold", 12 * SS), fill=COLOR_TEXT_SILVER)
        cur_y += 42 * SS
    foot_y = H - 44 * SS
    d_foot = ImageDraw.Draw(canvas)
    d_foot.line([(54 * SS, foot_y - 12 * SS), (W - 54 * SS, foot_y - 12 * SS)], fill=COLOR_HAIRLINE_DIV, width=1 * SS)
    _draw_vector_icon(canvas, "status", cx=62 * SS, cy=foot_y + 8 * SS, size=16 * SS, color=COLOR_EMERALD_CORE)
    d_foot.text((76 * SS, foot_y), "STATUS: ONLINE", font=_font("bold", 12 * SS), fill=COLOR_EMERALD_CORE)
    d_foot.text((210 * SS, foot_y + 1 * SS), "• ALL HARDWARE CHANNELS & THREADS NOMINAL", font=_font("regular", 11 * SS), fill=COLOR_TEXT_SLATE)
    foot_center = "DARK TECHNICAL LUXURY // HERO CPU TELEMETRY DASHBOARD"
    fc_w, _ = _twh(d_foot, foot_center, _font("regular", 11 * SS))
    d_foot.text(((W - fc_w) // 2, foot_y + 1 * SS), foot_center, font=_font("regular", 11 * SS), fill=COLOR_TEXT_DIM)
    foot_right = "ZALO BOT FRAMEWORK v2.4"
    fr_w, _ = _twh(d_foot, foot_right, _font("bold", 12 * SS))
    d_foot.text((W - 54 * SS - fr_w, foot_y), foot_right, font=_font("bold", 12 * SS), fill=COLOR_TEXT_SILVER)
    try:
        bright_mask = ImageOps.grayscale(canvas.convert("RGB")).point(lambda p: 255 if p > 175 else 0)
        bloom_src = _rgba(W, H)
        bloom_src.paste(canvas.convert("RGB"), (0, 0), bright_mask)
        bloom1 = _blur(bloom_src, 8.0 * SS)
        canvas = _screen(canvas, bloom1)
        bloom2 = _blur(bloom_src, 30.0 * SS)
        canvas = _screen(canvas, bloom2)
    except Exception:
        pass
    final_img = canvas.convert("RGB")
    if SS > 1:
        final_img = final_img.resize((BASE_W, BASE_H), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    final_img.save(out_path, format="JPEG", quality=95, optimize=True)
    return out_path, BASE_W, BASE_H
def render_fallback_detail_canvas(data: dict, out_path: str) -> tuple[str, int, int]:
    img = Image.new("RGB", (BASE_W, BASE_H), COLOR_OBSIDIAN_BASE)
    d = ImageDraw.Draw(img)
    f_title = _font("bold", 28)
    f_body  = _font("regular", 15)
    d.text((40, 40), "BOT SYSTEM DASHBOARD (FALLBACK)", font=f_title, fill=COLOR_TEXT_PURE_WHITE)
    d.line([(40, 80), (BASE_W - 40, 80)], fill=(255, 255, 255, 30), width=1)
    lines = [
        f"CPU Hero Load: {data.get('cpu_percent', 'N/A')}% (Logical: {data.get('cpu_cores', 'N/A')}, Physical: {data.get('cpu_physical_cores', 'N/A')}, Arch: {data.get('cpu_arch', 'N/A')})",
        f"CPU Load Avg: {data.get('cpu_load', 'N/A')} | Clock: {data.get('cpu_freq', 'N/A')}",
        f"RAM Allocation: {data.get('ram_used', 'N/A')} / {data.get('ram_total', 'N/A')} ({data.get('ram_percent', 'N/A')}%)",
        f"Bot RAM (RSS): {data.get('bot_ram_rss', 'N/A')} (~{data.get('bot_ram_pct', 'N/A')} Host RAM)",
        f"Disk Storage: {data.get('disk_used', 'N/A')} / {data.get('disk_total', 'N/A')} ({data.get('disk_percent', 'N/A')}%) | FS: {data.get('disk_filesystem', 'ext4')}",
        f"Uptime: Bot {data.get('bot_uptime', 'N/A')} | Host OS {data.get('sys_uptime', 'N/A')}",
        f"Environment: {data.get('os_name', 'N/A')} ({data.get('os_env', 'N/A')})",
        f"Python Engine: {data.get('python_ver', 'N/A')} ({data.get('python_mode', 'N/A')})",
        f"Process: PID {data.get('bot_pid', 'N/A')} | Threads: {data.get('bot_threads', 'N/A')}",
        f"Bot Identity: {data.get('bot_name', 'N/A')} | UID: {data.get('bot_uid', 'N/A')}",
    ]
    y = 110
    for line in lines:
        d.text((50, y), f"• {line}", font=f_body, fill=COLOR_TEXT_SILVER)
        y += 42
    d.text((40, BASE_H - 45), "STATUS: ONLINE • ALL SERVICES NORMAL", font=f_body, fill=COLOR_EMERALD_CORE)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img.save(out_path, format="JPEG", quality=90)
    return out_path, BASE_W, BASE_H