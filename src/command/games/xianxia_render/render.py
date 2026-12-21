from __future__ import annotations
import os
import sys
import math
import time
import random
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops
try:
    from . import config
except ImportError:
    import config
BASE_W = config.CANVAS_WIDTH
BASE_H = config.CANVAS_HEIGHT
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
COLOR_TEXT_SLATE = (160, 175, 195)
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
_FONT_CANDIDATES = {
    "bold": [
        os.path.join(ASSETS_DIR, "font", "DotPha", "BricolageGrotesque-Bold.ttf"),
        os.path.join(ASSETS_DIR, "font", "bold.ttf"),
        "assets/font/DotPha/BricolageGrotesque-Bold.ttf",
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
        os.path.join(ASSETS_DIR, "font", "DotPha", "Outfit-Regular.ttf"),
        os.path.join(ASSETS_DIR, "font", "normal.ttf"),
        "assets/font/DotPha/Outfit-Regular.ttf",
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
    "title": [
        os.path.join(ASSETS_DIR, "font", "DotPha", "BricolageGrotesque-Bold.ttf"),
        os.path.join(ASSETS_DIR, "font", "title.ttf"),
        "assets/font/DotPha/BricolageGrotesque-Bold.ttf",
        "data/assets/fonts/BeVietnamPro-Bold.ttf",
        "assets/font/Opensans/static/Opensans/OpenSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/system/fonts/Roboto-Bold.ttf",
    ],
}
def _font(kind: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for cand in _FONT_CANDIDATES.get(kind, _FONT_CANDIDATES["regular"]):
        try:
            if os.path.isabs(cand) and os.path.isfile(cand):
                f = ImageFont.truetype(cand, size)
                _FONT_CACHE[key] = f
                return f
            rel = os.path.join(os.getcwd(), cand)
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
    if radius <= 6:
        return layer.filter(ImageFilter.GaussianBlur(radius))
    w, h = layer.size
    scale = max(0.12, min(1.0, 10.0 / radius))
    if scale >= 0.98:
        return layer.filter(ImageFilter.GaussianBlur(radius))
    small_w = max(1, round(w * scale))
    small_h = max(1, round(h * scale))
    small = layer.resize((small_w, small_h), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(radius * scale))
    return small.resize((w, h), Image.BILINEAR)
def _paste_local_glow(canvas: Image.Image, glow_layer: Image.Image, x: int, y: int) -> None:
    cw, ch = canvas.size
    gw, gh = glow_layer.size
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(cw, x + gw), min(ch, y + gh)
    if x1 <= x0 or y1 <= y0:
        return
    region = canvas.crop((x0, y0, x1, y1))
    glow_crop = glow_layer.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    blended = _screen(region, glow_crop)
    canvas.paste(blended, (x0, y0))
def _screen(base: Image.Image, layer: Image.Image) -> Image.Image:
    base_rgb = base.convert("RGB")
    layer_rgb = Image.new("RGB", base.size, (0, 0, 0))
    layer_rgb.paste(layer.convert("RGB"), (0, 0), layer.split()[3])
    out = ImageChops.screen(base_rgb, layer_rgb)
    return out.convert("RGBA")
def _glow_text(
    canvas: Image.Image,
    xy: tuple[float, float],
    txt: str,
    f: ImageFont.ImageFont,
    fill: tuple,
    glow_color: tuple,
    base_blur: float = 5.0,
    alpha: int = 220,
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
    pad = int(max(base_blur * 2.8, base_blur * 1.1) * 3) + 12
    bx0 = max(0, int(x - pad))
    by0 = max(0, int(y - pad))
    bx1 = min(canvas.width, int(x + w + pad) + 1)
    by1 = min(canvas.height, int(y + h + pad) + 1)
    bw, bh = max(1, bx1 - bx0), max(1, by1 - by0)
    local_x, local_y = x - bx0, y - by0
    region = canvas.crop((bx0, by0, bx1, by1))
    l_broad = _rgba(bw, bh)
    ImageDraw.Draw(l_broad).text((local_x, local_y), txt, font=f, fill=(*glow_color, int(alpha * 0.40)))
    l_broad = _blur(l_broad, base_blur * 2.8)
    region = _screen(region, l_broad)
    l_mid = _rgba(bw, bh)
    ImageDraw.Draw(l_mid).text((local_x, local_y), txt, font=f, fill=(*glow_color, int(alpha * 0.75)))
    l_mid = _blur(l_mid, max(1.0, base_blur * 1.1))
    region = _screen(region, l_mid)
    canvas.paste(region, (bx0, by0))
    ImageDraw.Draw(canvas).text((x, y), txt, font=f, fill=fill)
    return w, h
def _create_xianxia_background(w: int, h: int, theme: config.DaoTheme) -> Image.Image:
    bg_img = None
    for fname in [f"bg_{theme.name}.png", f"bg_{theme.name[:2]}.png", "bg_chinh.png", "bg_ma.png", "bg_yeu.png", "nhanvat_bg.png"]:
        p = os.path.join(ASSETS_DIR, "background", fname)
        if os.path.isfile(p):
            try:
                im = Image.open(p).convert("RGB")
                scale = max(w / im.width, h / im.height)
                nw, nh = round(im.width * scale), round(im.height * scale)
                im = im.resize((nw, nh), Image.LANCZOS)
                left = (nw - w) // 2
                top = (nh - h) // 2
                bg_img = im.crop((left, top, left + w, top + h)).convert("RGBA")
                break
            except Exception:
                bg_img = None
    if bg_img is None:
        bg_img = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(bg_img)
        top_c = (14, 11, 20)
        mid_c = (8, 9, 15)
        bot_c = (4, 4, 7)
        for y in range(h):
            t = y / max(1, h - 1)
            if t < 0.5:
                tt = t / 0.5
                r = int(top_c[0] * (1 - tt) + mid_c[0] * tt)
                g = int(top_c[1] * (1 - tt) + mid_c[1] * tt)
                b = int(top_c[2] * (1 - tt) + mid_c[2] * tt)
            else:
                tt = (t - 0.5) / 0.5
                r = int(mid_c[0] * (1 - tt) + bot_c[0] * tt)
                g = int(mid_c[1] * (1 - tt) + bot_c[1] * tt)
                b = int(mid_c[2] * (1 - tt) + bot_c[2] * tt)
            d.line([(0, y), (w, y)], fill=(r, g, b))
        bg_img = bg_img.convert("RGBA")
    aura = _rgba(w, h)
    ad = ImageDraw.Draw(aura)
    ad.ellipse([int(w * 0.15), int(h * 0.22), int(w * 0.85), int(h * 0.72)], fill=(*theme.aura_color, 60))
    ad.ellipse([int(w * 0.28), int(h * 0.32), int(w * 0.72), int(h * 0.62)], fill=(255, 235, 170, 45))
    aura = _blur(aura, w * 0.12)
    bg_img = _screen(bg_img, aura)
    try:
        import numpy as np
        xs = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
        dist = np.sqrt(xs ** 2 + ys ** 2)
        vignette = np.clip(1.0 - (dist - 0.50) * 0.50, 0.55, 1.0)[:, :, None]
        arr = np.array(bg_img.convert("RGB"), dtype=np.float32)
        arr = arr * vignette
        arr = np.clip(arr, 0, 255).astype(np.uint8)
        bg_img = Image.fromarray(arr, "RGB").convert("RGBA")
    except Exception:
        pass
    return bg_img
def _draw_celestial_magic_circle(
    canvas: Image.Image,
    cx: int,
    cy: int,
    rx: int,
    ry: int,
    color: tuple,
    SS: int = 2,
):
    floor_glow = _rgba(*canvas.size)
    ImageDraw.Draw(floor_glow).ellipse([cx - rx * 1.2, cy - ry * 1.2, cx + rx * 1.2, cy + ry * 1.2], fill=(*color, 65))
    floor_glow = _blur(floor_glow, 22.0 * SS)
    canvas.paste(_screen(canvas, floor_glow), (0, 0))
    layer = _rgba(*canvas.size)
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(*color, 240), width=2 * SS)
    d.ellipse([cx - int(rx * 0.88), cy - int(ry * 0.88), cx + int(rx * 0.88), cy + int(ry * 0.88)], outline=(*color, 160), width=1 * SS)
    d.ellipse([cx - int(rx * 0.65), cy - int(ry * 0.65), cx + int(rx * 0.65), cy + int(ry * 0.65)], outline=(*color, 200), width=2 * SS)
    d.ellipse([cx - int(rx * 0.35), cy - int(ry * 0.35), cx + int(rx * 0.35), cy + int(ry * 0.35)], outline=(*color, 130), width=1 * SS)
    n_ticks = 36
    for i in range(n_ticks):
        ang = (2 * math.pi / n_ticks) * i
        is_major = (i % 4 == 0)
        r_in = rx * (0.88 if is_major else 0.93)
        r_out = rx * 1.0
        x1 = cx + math.cos(ang) * r_in
        y1 = cy + math.sin(ang) * (r_in * (ry / rx))
        x2 = cx + math.cos(ang) * r_out
        y2 = cy + math.sin(ang) * (r_out * (ry / rx))
        d.line([(x1, y1), (x2, y2)], fill=(*color, 255 if is_major else 140), width=(2 if is_major else 1) * SS)
    n_nodes = 8
    nodes = []
    for i in range(n_nodes):
        ang = (2 * math.pi / n_nodes) * i
        nx = cx + math.cos(ang) * (rx * 0.65)
        ny = cy + math.sin(ang) * (ry * 0.65)
        nodes.append((nx, ny))
        s = 4 * SS
        d.polygon([(nx, ny - s), (nx + s, ny), (nx, ny + s), (nx - s, ny)], fill=(255, 255, 255, 255))
    for i in range(n_nodes):
        target_idx = (i + 3) % n_nodes
        d.line([nodes[i], nodes[target_idx]], fill=(*color, 110), width=1 * SS)
    glow_l = _blur(layer, 6.0 * SS)
    canvas.paste(_screen(canvas, glow_l), (0, 0))
    canvas.alpha_composite(layer)
def _draw_character_model(
    canvas: Image.Image,
    player: config.PlayerConfig,
    cx: int,
    cy: int,
    max_w: int,
    max_h: int,
    SS: int = 2,
):
    model_img = None
    for fname in config.resolve_model_filename(player):
        p = os.path.join(ASSETS_DIR, "character", fname)
        if os.path.isfile(p):
            try:
                model_img = Image.open(p).convert("RGBA")
                break
            except Exception:
                model_img = None
    if model_img is not None:
        scale = min(max_w / model_img.width, max_h / model_img.height)
        nw = max(1, round(model_img.width * scale))
        nh = max(1, round(model_img.height * scale))
        model_scaled = model_img.resize((nw, nh), Image.LANCZOS)
        mx0 = cx - nw // 2
        my0 = cy - nh // 2
        sh = _rgba(nw, nh)
        sh.paste((0, 0, 0, 160), (0, 0), model_scaled.split()[3])
        sh_blur = _blur(sh, 14.0 * SS)
        canvas.alpha_composite(sh_blur, (mx0, my0 + 12 * SS))
        canvas.alpha_composite(model_scaled, (mx0, my0))
def _draw_stat_panel_box(
    canvas: Image.Image,
    box: list[int | float],
    label: str,
    value: str,
    color_dict: dict,
    SS: int = 2,
):
    x0, y0, x1, y1 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    bw, bh = x1 - x0, y1 - y0
    radius = 8 * SS
    c_title = color_dict.get("title", (69, 210, 255))
    c_border = color_dict.get("border", (36, 182, 232))
    sh = _rgba(bw + 16 * SS, bh + 16 * SS)
    ImageDraw.Draw(sh).rounded_rectangle([8 * SS, 8 * SS + 3 * SS, 8 * SS + bw, 8 * SS + bh + 3 * SS], radius=radius, fill=(0, 0, 0, 100))
    sh_blur = _blur(sh, 10.0 * SS)
    canvas.alpha_composite(sh_blur, (x0 - 8 * SS, y0 - 8 * SS))
    p_layer = _rgba(bw, bh)
    pd = ImageDraw.Draw(p_layer)
    pd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=(10, 13, 20, 235), outline=(255, 255, 255, 16), width=1 * SS)
    blen = int(bh * 0.38)
    pd.line([(0, blen), (0, 0), (blen, 0)], fill=(*c_border, 255), width=2 * SS)
    pd.line([(bw - 1 - blen, bh - 1), (bw - 1, bh - 1), (bw - 1, bh - 1 - blen)], fill=(*c_border, 255), width=2 * SS)
    pd.line([radius, 1 * SS, bw - radius, 1 * SS], fill=(255, 255, 255, 45), width=1 * SS)
    canvas.alpha_composite(p_layer, (x0, y0))
    g_layer = _rgba(*canvas.size)
    gd = ImageDraw.Draw(g_layer)
    gd.line([(x0, y0 + blen), (x0, y0), (x0 + blen, y0)], fill=(*c_border, 200), width=3 * SS)
    gd.line([(x1 - blen, y1), (x1, y1), (x1, y1 - blen)], fill=(*c_border, 200), width=3 * SS)
    g_blur = _blur(g_layer, 5.0 * SS)
    canvas.paste(_screen(canvas, g_blur), (0, 0))
    cx = (x0 + x1) // 2
    f_lbl = _font("bold", 11 * SS)
    _glow_text(canvas, (cx, y0 + 10 * SS), label, f_lbl, fill=c_title, glow_color=c_border, base_blur=3.0 * SS, center=True)
    f_val_size = 13 * SS
    f_val = _font("bold", f_val_size)
    d_test = ImageDraw.Draw(canvas)
    tw, _ = _twh(d_test, value, f_val)
    while tw > (bw - 16 * SS) and f_val_size > 8 * SS:
        f_val_size -= 1
        f_val = _font("bold", f_val_size)
        tw, _ = _twh(d_test, value, f_val)
    _glow_text(canvas, (cx, y0 + 26 * SS), value, f_val, fill=(255, 255, 255, 255), glow_color=c_border, base_blur=3.5 * SS, center=True)
def _draw_equipment_slot_box(
    canvas: Image.Image,
    box: list[int | float],
    slot_type: str,
    name: str,
    color_dict: dict,
    SS: int = 2,
):
    x0, y0, x1, y1 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    bw, bh = x1 - x0, y1 - y0
    radius = 6 * SS
    c_title = color_dict.get("title", (255, 92, 117))
    c_border = color_dict.get("border", (255, 59, 86))
    p_layer = _rgba(bw, bh)
    pd = ImageDraw.Draw(p_layer)
    pd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=(9, 12, 18, 240), outline=(255, 255, 255, 14), width=1 * SS)
    blen = int(bh * 0.35)
    pd.line([(0, blen), (0, 0), (blen, 0)], fill=(*c_border, 240), width=2 * SS)
    pd.line([(bw - 1 - blen, bh - 1), (bw - 1, bh - 1), (bw - 1, bh - 1 - blen)], fill=(*c_border, 240), width=2 * SS)
    canvas.alpha_composite(p_layer, (x0, y0))
    cx = (x0 + x1) // 2
    f_lbl = _font("bold", 11 * SS)
    _glow_text(canvas, (cx, y0 + 10 * SS), slot_type, f_lbl, fill=c_title, glow_color=c_border, base_blur=3.0 * SS, center=True)
    f_val = _font("bold", 12 * SS)
    _glow_text(canvas, (cx, y0 + 26 * SS), name, f_val, fill=(255, 255, 255, 255), glow_color=c_border, base_blur=3.0 * SS, center=True)
def _draw_rainbow_tuvi_bar(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    fill_w: int,
    SS: int = 2,
):
    grad_img = Image.new("RGBA", (fill_w, h))
    rainbow_stops = [
        (255, 45, 65),
        (255, 140, 30),
        (255, 225, 40),
        (45, 225, 110),
        (35, 205, 255),
        (85, 115, 255),
        (195, 65, 255),
    ]
    gd = ImageDraw.Draw(grad_img)
    n_stops = len(rainbow_stops)
    for px in range(fill_w):
        t = px / max(1, fill_w - 1)
        segment = t * (n_stops - 1)
        idx = min(int(segment), n_stops - 2)
        local_t = segment - idx
        c1, c2 = rainbow_stops[idx], rainbow_stops[idx + 1]
        r = int(c1[0] * (1 - local_t) + c2[0] * local_t)
        g = int(c1[1] * (1 - local_t) + c2[1] * local_t)
        b = int(c1[2] * (1 - local_t) + c2[2] * local_t)
        gd.line([(px, 0), (px, h - 1)], fill=(r, g, b, 255))
    mask = Image.new("L", (fill_w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, fill_w - 1, h - 1], radius=int(h / 2), fill=255)
    bar_layer = _rgba(fill_w, h)
    bar_layer.paste(grad_img, (0, 0), mask)
    gpad = 12 * SS
    glow_box = _rgba(fill_w + gpad * 2, h + gpad * 2)
    ImageDraw.Draw(glow_box).rounded_rectangle([gpad, gpad, gpad + fill_w, gpad + h], radius=int(h / 2), fill=(255, 215, 75, 110))
    glow_blurred = _blur(glow_box, 8.0 * SS)
    _paste_local_glow(canvas, glow_blurred, x - gpad, y - gpad)
    bd = ImageDraw.Draw(bar_layer)
    bd.line([h // 2, 1 * SS, fill_w - h // 2, 1 * SS], fill=(255, 255, 255, 180), width=1 * SS)
    bd.line([h // 2, 2 * SS, fill_w - h // 2, 2 * SS], fill=(255, 255, 255, 90), width=1 * SS)
    canvas.alpha_composite(bar_layer, (x, y))
def _draw_vitality_bar(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    percent: float,
    color_start: tuple,
    color_end: tuple,
    text_content: str,
    is_rainbow: bool = False,
    SS: int = 2,
):
    track = _rgba(w, h)
    ImageDraw.Draw(track).rounded_rectangle([0, 0, w - 1, h - 1], radius=int(h / 2), fill=(10, 12, 18, 240), outline=(255, 255, 255, 20), width=1 * SS)
    canvas.alpha_composite(track, (x, y))
    fill_w = max(int(h), min(w, int(w * max(0.0, min(1.0, percent)))))
    if is_rainbow:
        _draw_rainbow_tuvi_bar(canvas, x, y, w, h, fill_w, SS=SS)
    else:
        grad = Image.new("RGBA", (fill_w, h))
        gd = ImageDraw.Draw(grad)
        for px in range(fill_w):
            t = px / max(1, fill_w - 1)
            r = int(color_start[0] * (1 - t) + color_end[0] * t)
            g = int(color_start[1] * (1 - t) + color_end[1] * t)
            b = int(color_start[2] * (1 - t) + color_end[2] * t)
            gd.line([(px, 0), (px, h - 1)], fill=(r, g, b, 255))
        mask = Image.new("L", (fill_w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, fill_w - 1, h - 1], radius=int(h / 2), fill=255)
        bar_l = _rgba(fill_w, h)
        bar_l.paste(grad, (0, 0), mask)
        gpad = 10 * SS
        glow_box = _rgba(fill_w + gpad * 2, h + gpad * 2)
        ImageDraw.Draw(glow_box).rounded_rectangle([gpad, gpad, gpad + fill_w, gpad + h], radius=int(h / 2), fill=(*color_start, 95))
        glow_blurred = _blur(glow_box, 6.0 * SS)
        _paste_local_glow(canvas, glow_blurred, x - gpad, y - gpad)
        bd = ImageDraw.Draw(bar_l)
        bd.line([h // 2, 1 * SS, fill_w - h // 2, 1 * SS], fill=(255, 255, 255, 140), width=1 * SS)
        canvas.alpha_composite(bar_l, (x, y))
    f_bar = _font("bold", 12 * SS)
    _glow_text(canvas, (x + w // 2, y + h // 2 - 6 * SS), text_content, f_bar, fill=(255, 255, 255, 255), glow_color=color_start, base_blur=3.0 * SS, center=True)
def render(player: config.PlayerConfig, output_path: str = "output/character_card.png", supersample: int = 1) -> tuple[int, int]:
    SS = max(1, int(supersample))
    W, H = BASE_W * SS, BASE_H * SS
    theme = config.get_theme(player.dao)
    _t0 = time.time()
    def _lap(label):
        print(f"[xianxia_render] {label}: {time.time() - _t0:.2f}s")
    canvas = _create_xianxia_background(W, H, theme)
    _lap("1. background xong")
    circle_cx = W // 2
    circle_cy = int(H * 0.69)
    circle_rx = int(W * 0.28)
    circle_ry = int(H * 0.08)
    _draw_celestial_magic_circle(canvas, circle_cx, circle_cy, circle_rx, circle_ry, theme.circle_color, SS=SS)
    _lap("2. phap tran xong")
    model_cx = W // 2
    model_cy = int(H * 0.49)
    model_max_w = int(W * 0.46)
    model_max_h = int(H * 0.46)
    _draw_character_model(canvas, player, model_cx, model_cy, model_max_w, model_max_h, SS=SS)
    _lap("3. nhan vat xong")
    tb_x0, tb_y0 = 36 * SS, 32 * SS
    tb_x1, tb_y1 = W - 36 * SS, 82 * SS
    tb_w, tb_h = tb_x1 - tb_x0, tb_y1 - tb_y0
    tb_layer = _rgba(tb_w, tb_h)
    tbd = ImageDraw.Draw(tb_layer)
    tbd.rounded_rectangle([0, 0, tb_w - 1, tb_h - 1], radius=10 * SS, fill=(9, 12, 18, 240), outline=(255, 205, 50, 180), width=1 * SS)
    tbd.polygon([(0, 0), (14 * SS, 0), (0, 14 * SS)], fill=(255, 205, 50, 255))
    tbd.polygon([(tb_w - 1, tb_h - 1), (tb_w - 1 - 14 * SS, tb_h - 1), (tb_w - 1, tb_h - 1 - 14 * SS)], fill=(255, 205, 50, 255))
    canvas.alpha_composite(tb_layer, (tb_x0, tb_y0))
    c1_x0, c1_y0 = tb_x0 + 16 * SS, tb_y0 + 8 * SS
    c1_w, c1_h = 190 * SS, tb_h - 16 * SS
    d_c1 = ImageDraw.Draw(canvas)
    d_c1.rounded_rectangle([c1_x0, c1_y0, c1_x0 + c1_w, c1_y0 + c1_h], radius=6 * SS, fill=(14, 20, 30, 240), outline=(65, 210, 255, 160), width=1 * SS)
    d_c1.polygon([(c1_x0 + 14 * SS, c1_y0 + c1_h // 2 - 5 * SS), (c1_x0 + 20 * SS, c1_y0 + c1_h // 2), (c1_x0 + 14 * SS, c1_y0 + c1_h // 2 + 5 * SS), (c1_x0 + 8 * SS, c1_y0 + c1_h // 2)], fill=(65, 210, 255, 255))
    _glow_text(canvas, (c1_x0 + 28 * SS, c1_y0 + 5 * SS), f"{player.linh_thach} L.Thạch", _font("bold", 11 * SS), fill=(255, 255, 255, 255), glow_color=(65, 210, 255), base_blur=3 * SS)
    c2_x0 = c1_x0 + c1_w + 14 * SS
    c2_w = 200 * SS
    d_c2 = ImageDraw.Draw(canvas)
    d_c2.rounded_rectangle([c2_x0, c1_y0, c2_x0 + c2_w, c1_y0 + c1_h], radius=6 * SS, fill=(14, 20, 30, 240), outline=(45, 225, 140, 160), width=1 * SS)
    d_c2.ellipse([c2_x0 + 9 * SS, c1_y0 + c1_h // 2 - 6 * SS, c2_x0 + 21 * SS, c1_y0 + c1_h // 2 + 6 * SS], outline=(45, 225, 140, 255), width=1 * SS)
    d_c2.polygon([(c2_x0 + 16 * SS, c1_y0 + c1_h // 2 - 4 * SS), (c2_x0 + 12 * SS, c1_y0 + c1_h // 2 + 1 * SS), (c2_x0 + 18 * SS, c1_y0 + c1_h // 2 + 1 * SS), (c2_x0 + 14 * SS, c1_y0 + c1_h // 2 + 5 * SS)], fill=(45, 225, 140, 255))
    _glow_text(canvas, (c2_x0 + 28 * SS, c1_y0 + 5 * SS), f"{player.truluc_cur}/{player.truluc_max} T.Lực", _font("bold", 11 * SS), fill=(255, 255, 255, 255), glow_color=(45, 225, 140), base_blur=3 * SS)
    d_head = ImageDraw.Draw(canvas)
    sect_lbl = "Tông Môn: "
    sect_val = player.sect
    sw_lbl, _ = _twh(d_head, sect_lbl, _font("regular", 12 * SS))
    sw_val, _ = _twh(d_head, sect_val, _font("bold", 12 * SS))
    start_tm_x = tb_x1 - (sw_lbl + sw_val) - 24 * SS
    d_head.text((start_tm_x, tb_y0 + 14 * SS), sect_lbl, font=_font("regular", 12 * SS), fill=COLOR_TEXT_SLATE)
    _glow_text(canvas, (start_tm_x + sw_lbl, tb_y0 + 14 * SS), sect_val, _font("bold", 12 * SS), fill=(255, 215, 65, 255), glow_color=(255, 185, 45), base_blur=3 * SS)
    _lap("Zone A xong")
    b_cx = W // 2
    b_cy = 118 * SS
    b_w, b_h = 360 * SS, 42 * SS
    b_layer = _rgba(b_w, b_h)
    bd = ImageDraw.Draw(b_layer)
    cut = int(b_h * 0.45)
    hex_poly = [(cut, 0), (b_w - cut, 0), (b_w, b_h // 2), (b_w - cut, b_h), (cut, b_h), (0, b_h // 2)]
    bd.polygon(hex_poly, fill=(16, 12, 6, 245), outline=(255, 205, 45, 255))
    bd.line([cut, 1 * SS, b_w - cut, 1 * SS], fill=(255, 255, 255, 140), width=1 * SS)
    canvas.alpha_composite(b_layer, (b_cx - b_w // 2, b_cy - b_h // 2))
    _glow_text(canvas, (b_cx, b_cy - 9 * SS), f"⚔  CHIẾN LỰC: {player.combat}", _font("bold", 15 * SS), fill=(255, 230, 90, 255), glow_color=(255, 180, 40), base_blur=4.0 * SS, center=True)
    r_cy = 188 * SS
    r_w, r_h = 420 * SS, 38 * SS
    r_layer = _rgba(r_w, r_h)
    rd = ImageDraw.Draw(r_layer)
    r_cut = int(r_h * 0.40)
    ribbon_poly = [(r_cut, 0), (r_w - r_cut, 0), (r_w, r_h // 2), (r_w - r_cut, r_h), (r_cut, r_h), (0, r_h // 2)]
    rd.polygon(ribbon_poly, fill=(12, 16, 22, 240), outline=(255, 215, 65, 200))
    canvas.alpha_composite(r_layer, (b_cx - r_w // 2, r_cy - r_h // 2))
    _glow_text(canvas, (b_cx, r_cy - 8 * SS), player.realm, _font("bold", 14 * SS), fill=(255, 255, 255, 255), glow_color=(255, 205, 65), base_blur=4.0 * SS, center=True)
    _lap("Zone B xong")
    card_w = 215 * SS
    card_h = 56 * SS
    card_gap_y = 74 * SS
    start_card_y = 270 * SS
    left_card_x0 = 36 * SS
    right_card_x0 = W - 36 * SS - card_w
    for idx, item in enumerate(player.stats_left[:5]):
        if item.label == "—" and item.value == "—":
            continue
        cy = start_card_y + idx * card_gap_y
        box = [left_card_x0, cy, left_card_x0 + card_w, cy + card_h]
        c_dict = config.STAT_COLORS.get(item.label, config.DEFAULT_STAT_COLOR)
        _draw_stat_panel_box(canvas, box, item.label, item.value, c_dict, SS=SS)
    for idx, item in enumerate(player.stats_right[:5]):
        if item.label == "—" and item.value == "—":
            continue
        cy = start_card_y + idx * card_gap_y
        box = [right_card_x0, cy, right_card_x0 + card_w, cy + card_h]
        c_dict = config.STAT_COLORS.get(item.label, config.DEFAULT_STAT_COLOR)
        _draw_stat_panel_box(canvas, box, item.label, item.value, c_dict, SS=SS)
    _lap("Zone C xong")
    bar_h = 24 * SS
    bar_gap = 12 * SS
    eq_h = 56 * SS
    bottom_margin = 40 * SS
    gap_eq_bars = 22 * SS
    st_y0 = H - bottom_margin - bar_h
    tuvi_y0 = st_y0 - bar_gap - bar_h
    hp_y0 = tuvi_y0 - bar_gap - bar_h
    eq_y0 = hp_y0 - gap_eq_bars - eq_h
    eq_total_w = W - 72 * SS
    eq_gap = 20 * SS
    eq_w = (eq_total_w - eq_gap * 2) // 3
    for idx, eq in enumerate(player.equipment[:3]):
        ex0 = 36 * SS + idx * (eq_w + eq_gap)
        box = [ex0, eq_y0, ex0 + eq_w, eq_y0 + eq_h]
        c_dict = config.EQUIP_COLORS.get(eq.slot_type, config.DEFAULT_EQUIP_COLOR)
        _draw_equipment_slot_box(canvas, box, eq.slot_type, eq.name, c_dict, SS=SS)
    _lap("Zone D xong")
    bars_x0 = 36 * SS
    bars_w = W - 72 * SS
    hp_txt = f"Sinh Lực (HP): {player.hp_cur} / {player.hp_max}"
    _draw_vitality_bar(
        canvas,
        bars_x0,
        hp_y0,
        bars_w,
        bar_h,
        player.hp_percent,
        color_start=(255, 45, 65),
        color_end=(165, 15, 30),
        text_content=hp_txt,
        is_rainbow=False,
        SS=SS,
    )
    is_100_percent = (player.linhkhi_percent >= 99.9)
    if is_100_percent:
        tuvi_txt = f"⚡ TU VI ĐẠT ĐỈNH (100%) - CÓ THỂ ĐỘT PHÁ ⚡"
    else:
        tuvi_txt = f"Linh Khí Tu Vi: {player.linhkhi_cur} / {player.linhkhi_max} ({player.linhkhi_percent:.1f}%)"
    _draw_vitality_bar(
        canvas,
        bars_x0,
        tuvi_y0,
        bars_w,
        bar_h,
        player.linhkhi_percent / 100.0,
        color_start=(45, 205, 255),
        color_end=(15, 110, 225),
        text_content=tuvi_txt,
        is_rainbow=is_100_percent,
        SS=SS,
    )
    st_layer = _rgba(bars_w, bar_h)
    std = ImageDraw.Draw(st_layer)
    std.rounded_rectangle([0, 0, bars_w - 1, bar_h - 1], radius=int(bar_h / 2), fill=(10, 14, 20, 240), outline=(255, 255, 255, 18), width=1 * SS)
    canvas.alpha_composite(st_layer, (bars_x0, st_y0))
    st_txt = f"Trạng Thái: {player.status_text}"
    _glow_text(canvas, (W // 2, st_y0 + bar_h // 2 - 6 * SS), st_txt, _font("bold", 12 * SS), fill=(210, 220, 235, 255), glow_color=(65, 195, 255), base_blur=3.0 * SS, center=True)
    _lap("Zone E xong")
    try:
        bright_mask = ImageOps.grayscale(canvas.convert("RGB")).point(lambda p: 255 if p > 185 else 0)
        bloom_src = _rgba(W, H)
        bloom_src.paste(canvas.convert("RGB"), (0, 0), bright_mask)
        bloom1 = _blur(bloom_src, 6.0 * SS)
        canvas = _screen(canvas, bloom1)
        bloom2 = _blur(bloom_src, 24.0 * SS)
        canvas = _screen(canvas, bloom2)
    except Exception:
        pass
    _lap("bloom pass xong")
    final_img = canvas.convert("RGB")
    if SS > 1:
        final_img = final_img.resize((BASE_W, BASE_H), Image.LANCZOS)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    for q in (92, 85, 78, 70):
        final_img.save(output_path, format="JPEG", quality=q, optimize=True)
        if os.path.getsize(output_path) <= 480 * 1024:
            break
    _lap("save xong - TONG THOI GIAN")
    return BASE_W, BASE_H
def _make_shimmer_gif_frames(img: Image.Image, n_frames: int = 8, band_width_ratio: float = 0.35, scale: float = 0.6):
    if scale != 1.0:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)
    w, h = img.size
    band_w = int(w * band_width_ratio)
    total_travel = w + band_w
    frames = []
    for i in range(n_frames):
        frac = i / n_frames
        band_x = int(-band_w + frac * total_travel)
        sweep = Image.new("L", (w, h), 0)
        sd = ImageDraw.Draw(sweep)
        skew = int(h * 0.25)
        sd.polygon(
            [(band_x, 0), (band_x + band_w, 0), (band_x + band_w - skew, h), (band_x - skew, h)],
            fill=255,
        )
        sweep = sweep.filter(ImageFilter.GaussianBlur(band_w * 0.15))
        light_layer = Image.new("RGB", (w, h), (255, 255, 255))
        frame = Image.composite(ImageChops.add(img, light_layer, scale=2.2), img, sweep)
        frames.append(frame.convert("RGB").quantize(colors=128, method=Image.MEDIANCUT))
    return frames
def render_gif(
    player: config.PlayerConfig,
    output_path: str = "output/character_card.gif",
    supersample: int = 1,
    n_frames: int = 8,
) -> tuple[int, int]:
    tmp_path = os.path.join(
        os.path.dirname(output_path) or ".",
        "__tmp_" + os.path.splitext(os.path.basename(output_path))[0] + ".jpg",
    )
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    w, h = render(player, tmp_path, supersample=supersample)
    try:
        base_img = Image.open(tmp_path).convert("RGB")
        frames = _make_shimmer_gif_frames(base_img, n_frames=n_frames)
        frames[0].save(
            output_path, format="GIF", save_all=True, append_images=frames[1:],
            duration=90, loop=0, optimize=True,
        )
        GIF_SIZE_LIMIT = 3 * 1024 * 1024
        if os.path.getsize(output_path) > GIF_SIZE_LIMIT and len(frames) > 4:
            frames_small = frames[::2] or frames[:1]
            frames_small[0].save(
                output_path, format="GIF", save_all=True, append_images=frames_small[1:],
                duration=140, loop=0, optimize=True,
            )
        if os.path.getsize(output_path) > GIF_SIZE_LIMIT:
            frames[0].save(output_path, format="GIF")
    except Exception as e:
        print(f"[xianxia_render] render_gif animation lỗi, fallback GIF tĩnh: {e}")
        img = Image.open(tmp_path).convert("RGB")
        img.save(output_path, format="GIF")
    try:
        os.remove(tmp_path)
    except Exception:
        pass
    return w, h
def render_model_png(
    player: config.PlayerConfig,
    output_path: str = "output/character_model.png",
    canvas_w: int = 900,
    canvas_h: int = 1200,
    supersample: int = 2,
) -> tuple[int, int]:
    SS = max(1, int(supersample))
    W, H = canvas_w * SS, canvas_h * SS
    canvas = _rgba(W, H)
    cx = W // 2
    cy = int(H * 0.52)
    max_w = int(W * 0.86)
    max_h = int(H * 0.86)
    _draw_character_model(canvas, player, cx, cy, max_w, max_h, SS=SS)
    if SS > 1:
        canvas = canvas.resize((canvas_w, canvas_h), Image.LANCZOS)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    canvas.save(output_path, format="PNG")
    return canvas_w, canvas_h