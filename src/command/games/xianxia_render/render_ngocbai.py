from __future__ import annotations
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops
try:
    from . import config
    from ._shared import (
        _font, _twh, _rgba, _blur, _screen, _paste_local_glow, _glow_text,
        ASSETS_DIR,
    )
except ImportError:
    import config
    from _shared import (
        _font, _twh, _rgba, _blur, _screen, _paste_local_glow, _glow_text,
        ASSETS_DIR,
    )
NB_W = 1000
NB_H = 840
DAO_THEMES = {
    "chinh": {
        "primary": (255, 210, 80),
        "primary_light": (255, 240, 160),
        "secondary": (75, 210, 250),
        "glow": (255, 195, 60),
        "panel_top": (18, 28, 48),
        "panel_bot": (10, 16, 30),
        "panel_alpha": 195,
        "frame_border": (250, 205, 95),
        "frame_inner": (75, 185, 245),
        "box_bg": (14, 22, 38, 210),
        "box_border": (65, 95, 135),
        "exp_fill": (255, 210, 75),
        "aura": (255, 210, 90),
        "badge_border": (255, 200, 80),
        "badge_fill": (40, 30, 14, 245),
        "badge_text": (255, 245, 210),
        "thien_menh": (75, 215, 250),
    },
    "tien": {
        "primary": (80, 225, 255),
        "primary_light": (195, 245, 255),
        "secondary": (235, 215, 125),
        "glow": (65, 205, 255),
        "panel_top": (14, 26, 44),
        "panel_bot": (8, 16, 28),
        "panel_alpha": 195,
        "frame_border": (90, 225, 255),
        "frame_inner": (235, 210, 115),
        "box_bg": (12, 22, 36, 210),
        "box_border": (55, 100, 140),
        "exp_fill": (80, 220, 255),
        "aura": (90, 220, 255),
        "badge_border": (100, 225, 255),
        "badge_fill": (15, 34, 50, 245),
        "badge_text": (215, 245, 255),
        "thien_menh": (95, 230, 255),
    },
    "ma": {
        "primary": (255, 65, 85),
        "primary_light": (255, 165, 175),
        "secondary": (210, 95, 255),
        "glow": (245, 50, 80),
        "panel_top": (28, 14, 30),
        "panel_bot": (16, 8, 18),
        "panel_alpha": 200,
        "frame_border": (255, 80, 100),
        "frame_inner": (200, 85, 250),
        "box_bg": (24, 12, 26, 210),
        "box_border": (115, 50, 110),
        "exp_fill": (255, 75, 90),
        "aura": (245, 60, 90),
        "badge_border": (255, 85, 100),
        "badge_fill": (45, 14, 20, 245),
        "badge_text": (255, 230, 235),
        "thien_menh": (230, 90, 255),
    },
    "yeu": {
        "primary": (65, 240, 145),
        "primary_light": (170, 255, 205),
        "secondary": (245, 210, 75),
        "glow": (55, 235, 135),
        "panel_top": (12, 28, 22),
        "panel_bot": (8, 18, 14),
        "panel_alpha": 195,
        "frame_border": (75, 240, 150),
        "frame_inner": (240, 205, 75),
        "box_bg": (12, 26, 18, 210),
        "box_border": (45, 105, 70),
        "exp_fill": (70, 240, 145),
        "aura": (65, 240, 140),
        "badge_border": (75, 240, 150),
        "badge_fill": (15, 38, 24, 245),
        "badge_text": (220, 255, 235),
        "thien_menh": (75, 245, 155),
    },
    "quy": {
        "primary": (75, 225, 235),
        "primary_light": (180, 245, 250),
        "secondary": (155, 175, 255),
        "glow": (65, 215, 230),
        "panel_top": (14, 24, 34),
        "panel_bot": (8, 15, 22),
        "panel_alpha": 200,
        "frame_border": (85, 225, 235),
        "frame_inner": (150, 175, 250),
        "box_bg": (12, 20, 30, 210),
        "box_border": (50, 85, 120),
        "exp_fill": (80, 225, 235),
        "aura": (75, 220, 230),
        "badge_border": (85, 225, 235),
        "badge_fill": (14, 30, 44, 245),
        "badge_text": (225, 250, 255),
        "thien_menh": (85, 230, 240),
    },
    "phat": {
        "primary": (255, 205, 80),
        "primary_light": (255, 235, 160),
        "secondary": (255, 160, 60),
        "glow": (255, 195, 70),
        "panel_top": (28, 22, 16),
        "panel_bot": (18, 14, 10),
        "panel_alpha": 200,
        "frame_border": (255, 205, 85),
        "frame_inner": (255, 165, 65),
        "box_bg": (26, 20, 14, 210),
        "box_border": (120, 90, 50),
        "exp_fill": (255, 200, 80),
        "aura": (255, 200, 85),
        "badge_border": (255, 200, 85),
        "badge_fill": (45, 34, 16, 245),
        "badge_text": (255, 245, 215),
        "thien_menh": (255, 205, 85),
    }
}
def _get_dao_theme(dao_key: str) -> dict:
    k = (dao_key or "chinh").strip().lower()
    return DAO_THEMES.get(k, DAO_THEMES["chinh"])
_BG_CACHE: dict[tuple, Image.Image] = {}
def _get_sharp_scenery_background(dao_key: str, w: int, h: int) -> Image.Image:
    cache_key = (dao_key, w, h)
    if cache_key in _BG_CACHE:
        return _BG_CACHE[cache_key].copy()
    bg_dir = os.path.join(ASSETS_DIR, "background")
    dao_map = {
        "chinh": ["bg_chinh.png", "nhanvat_bg.png"],
        "tien": ["bg_chinh.png", "nhanvat_bg.png"],
        "ma": ["bg_ma.png", "nhanvat_bg.png"],
        "yeu": ["bg_yeu.png", "nhanvat_bg.png"],
        "quy": ["quy.png", "bg_ma.png"],
        "phat": ["nhanvat_bg.png", "bg_chinh.png"],
    }
    candidates = dao_map.get(dao_key, ["bg_chinh.png", "nhanvat_bg.png"])
    bg_file = None
    for c in candidates:
        p = os.path.join(bg_dir, c)
        if os.path.isfile(p):
            bg_file = p
            break
    if bg_file:
        try:
            with Image.open(bg_file) as raw:
                raw_rgb = raw.convert("RGB")
                rw, rh = raw_rgb.size
                scale = max(w / rw, h / rh)
                nw, nh = int(rw * scale), int(rh * scale)
                resized = raw_rgb.resize((nw, nh), Image.LANCZOS)
                x_off = max(0, (nw - w) // 2)
                y_off = max(0, (nh - h) // 2)
                cropped = resized.crop((x_off, y_off, x_off + w, y_off + h))
                vignette = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                vd = ImageDraw.Draw(vignette)
                vd.rectangle([0, 0, w, h], outline=(0, 0, 0, 140), width=int(w * 0.03))
                vignette = _blur(vignette, 16)
                res = Image.alpha_composite(cropped.convert("RGBA"), vignette)
                _BG_CACHE[cache_key] = res
                return res.copy()
        except Exception as e:
            print(f"[render_ngocbai] Lỗi load background {bg_file}: {e}")
    fallback = Image.new("RGBA", (w, h), (10, 15, 26, 255))
    _BG_CACHE[cache_key] = fallback
    return fallback.copy()
def _vgrad(w: int, h: int, top: tuple, bot: tuple) -> Image.Image:
    img = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] * (1 - t) + bot[0] * t)
        g = int(top[1] * (1 - t) + bot[1] * t)
        b = int(top[2] * (1 - t) + bot[2] * t)
        img.putpixel((0, y), (r, g, b))
    return img.resize((w, h))
def _draw_3d_rune_corner(draw: ImageDraw.ImageDraw, x: int, y: int, length: int, flip_x: bool, flip_y: bool, color: tuple, SS: int):
    dx = -1 if flip_x else 1
    dy = -1 if flip_y else 1
    w = 2 * SS
    draw.line([(x + 1 * SS, y + dy * length + 1 * SS), (x + 1 * SS, y + 1 * SS), (x + dx * length + 1 * SS, y + 1 * SS)], fill=(0, 0, 0, 160), width=w)
    draw.line([(x, y + dy * length), (x, y), (x + dx * length, y)], fill=(*color, 255), width=w)
    pad = 6 * SS
    draw.line([(x + dx * pad, y + dy * (length - 4 * SS)), (x + dx * pad, y + dy * pad), (x + dx * (length - 4 * SS), y + dy * pad)], fill=(*color, 170), width=1 * SS)
    draw.ellipse([x - 3 * SS, y - 3 * SS, x + 3 * SS, y + 3 * SS], fill=(255, 250, 210, 255))
    draw.ellipse([x + dx * length - 2 * SS, y - 2 * SS, x + dx * length + 2 * SS, y + 2 * SS], fill=(*color, 220))
    draw.ellipse([x - 2 * SS, y + dy * length - 2 * SS, x + 2 * SS, y + dy * length + 2 * SS], fill=(*color, 220))
def _draw_3d_orb(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, base_color: tuple, highlight_color: tuple):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*base_color, 255))
    hr = r * 0.45
    hx = cx - r * 0.25
    hy = cy - r * 0.25
    draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(*highlight_color, 230))
def _draw_celestial_trigram(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, angle_deg: float, is_broken_list: list[bool], color: tuple, SS: int):
    rad = math.radians(angle_deg)
    dx = math.cos(rad)
    dy = math.sin(rad)
    px = -dy
    py = dx
    bar_len = r * 0.28
    bar_gap = r * 0.08
    w = max(1, 2 * SS)
    for i, broken in enumerate(is_broken_list):
        offset = (i - 1) * bar_gap
        bx = cx + dx * r + dx * offset
        by = cy + dy * r + dy * offset
        if not broken:
            draw.line([(bx - px * bar_len / 2, by - py * bar_len / 2), (bx + px * bar_len / 2, by + py * bar_len / 2)], fill=(*color, 230), width=w)
        else:
            half = bar_len * 0.40
            draw.line([(bx - px * bar_len / 2, by - py * bar_len / 2), (bx - px * (bar_len / 2 - half), by - py * (bar_len / 2 - half))], fill=(*color, 230), width=w)
            draw.line([(bx + px * (bar_len / 2 - half), by + py * (bar_len / 2 - half)), (bx + px * bar_len / 2, by + py * bar_len / 2)], fill=(*color, 230), width=w)
def _draw_rotating_bagua_array(canvas: Image.Image, cx: int, cy: int, r: int, rot_deg: float, color: tuple, SS: int, draw_center: bool = True):
    layer = _rgba(canvas.width, canvas.height)
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(*color, 180), width=2 * SS)
    d.ellipse([cx - r * 0.95, cy - r * 0.95, cx + r * 0.95, cy + r * 0.95], outline=(*color, 120), width=1 * SS)
    n_spokes = 24
    for i in range(n_spokes):
        ang = math.radians(rot_deg + i * (360 / n_spokes))
        x1 = cx + math.cos(ang) * (r * 0.95)
        y1 = cy + math.sin(ang) * (r * 0.95)
        length = r * 0.05 if i % 3 != 0 else r * 0.09
        x2 = cx + math.cos(ang) * (r * 0.95 - length)
        y2 = cy + math.sin(ang) * (r * 0.95 - length)
        d.line([(x1, y1), (x2, y2)], fill=(*color, 170 if i % 3 == 0 else 85), width=1 * SS)
    trigrams = [
        [False, False, False],
        [False, False, True],
        [False, True, False],
        [False, True, True],
        [True, False, False],
        [True, False, True],
        [True, True, False],
        [True, True, True],
    ]
    for idx, tg in enumerate(trigrams):
        ang = rot_deg + idx * 45
        _draw_celestial_trigram(d, cx, cy, r * 0.76, ang, tg, color, SS)
    inner_r = r * 0.58
    d.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r], outline=(*color, 190), width=1 * SS)
    if draw_center:
        center_r = r * 0.38
        _draw_3d_orb(d, cx, cy, center_r, color, (255, 255, 255))
        for ang_idx in range(4):
            a = math.radians(-rot_deg * 1.5 + ang_idx * 90)
            px = cx + math.cos(a) * (center_r * 0.6)
            py = cy + math.sin(a) * (center_r * 0.6)
            d.ellipse([px - 2 * SS, py - 2 * SS, px + 2 * SS, py + 2 * SS], fill=(255, 245, 200, 230))
    canvas.alpha_composite(layer)
def _draw_3d_thien_menh(canvas: Image.Image, cx: int, cy: int, r: int, rot_deg: float, theme: dict, SS: int):
    layer = _rgba(canvas.width, canvas.height)
    d = ImageDraw.Draw(layer)
    col = theme["thien_menh"]
    gold = theme["primary"]
    d.ellipse([cx - r + 2 * SS, cy - r + 3 * SS, cx + r + 2 * SS, cy + r + 3 * SS], fill=(0, 0, 0, 160))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(16, 24, 38, 220), outline=(*gold, 255), width=3 * SS)
    d.ellipse([cx - r + 3 * SS, cy - r + 3 * SS, cx + r - 3 * SS, cy + r - 3 * SS], outline=(*theme["primary_light"], 150), width=1 * SS)
    n_spokes = 24
    for i in range(n_spokes):
        ang = math.radians(rot_deg + i * (360 / n_spokes))
        x1 = cx + math.cos(ang) * (r * 0.92)
        y1 = cy + math.sin(ang) * (r * 0.92)
        length = r * 0.07 if i % 3 != 0 else r * 0.12
        x2 = cx + math.cos(ang) * (r * 0.92 - length)
        y2 = cy + math.sin(ang) * (r * 0.92 - length)
        d.line([(x1, y1), (x2, y2)], fill=(*col, 200 if i % 3 == 0 else 100), width=1 * SS)
    trigrams = [
        [False, False, False], [False, False, True], [False, True, False], [False, True, True],
        [True, False, False], [True, False, True], [True, True, False], [True, True, True],
    ]
    for idx, tg in enumerate(trigrams):
        ang = rot_deg + idx * 45
        _draw_celestial_trigram(d, cx, cy, r * 0.72, ang, tg, col, SS)
    inner_r = r * 0.52
    d.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r], fill=(12, 18, 30, 240), outline=(*col, 230), width=2 * SS)
    core_r = r * 0.36
    _draw_3d_orb(d, cx, cy, core_r, (20, 30, 48), col)
    canvas.alpha_composite(layer)
    f_tm = _font("bold", 12 * SS)
    d2 = ImageDraw.Draw(canvas)
    tw, th_ = _twh(d2, "THIÊN MỆNH", f_tm)
    _glow_text(canvas, (cx - tw / 2, cy - th_ / 2), "THIÊN MỆNH", f_tm, fill=(255, 255, 255, 255), glow_color=col, base_blur=2.5 * SS)
def _draw_3d_exp_bar(canvas: Image.Image, x: int, y: int, w: int, h: int, percent: float, theme: dict, SS: int):
    percent = max(0.0, min(1.0, percent))
    r = h // 2
    track = _rgba(w, h)
    td = ImageDraw.Draw(track)
    td.rounded_rectangle([r, 0, w - r, h - 1], radius=r, fill=(16, 22, 34, 255), outline=(55, 75, 110, 240), width=1 * SS)
    td.rounded_rectangle([r + 1 * SS, 1 * SS, w - r - 1 * SS, h - 2 * SS], radius=r, outline=(10, 14, 22, 255), width=1 * SS)
    canvas.alpha_composite(track, (x, y))
    fill_w = max(h, int((w - h) * percent) + r)
    fill = _rgba(w, h)
    fd = ImageDraw.Draw(fill)
    exp_col = theme["exp_fill"]
    fd.rounded_rectangle([r, 2 * SS, fill_w, h - 3 * SS], radius=r, fill=(*exp_col, 255))
    fd.rounded_rectangle([r + 2 * SS, 3 * SS, fill_w - 2 * SS, 6 * SS], radius=2 * SS, fill=(255, 255, 255, 190))
    canvas.alpha_composite(fill, (x, y))
    ld = ImageDraw.Draw(canvas)
    orb_r = h // 2 + 3 * SS
    ld.ellipse([x + r - orb_r - 2 * SS, y + r - orb_r - 2 * SS, x + r + orb_r + 2 * SS, y + r + orb_r + 2 * SS], fill=(*theme["secondary"], 70))
    _draw_3d_orb(ld, x + r, y + r, orb_r, theme["secondary"], (255, 255, 255))
    ld.ellipse([x + w - r - orb_r - 2 * SS, y + r - orb_r - 2 * SS, x + w - r + orb_r + 2 * SS, y + r + orb_r + 2 * SS], fill=(*theme["primary"], 80))
    _draw_3d_orb(ld, x + w - r, y + r, orb_r, theme["primary"], (255, 255, 255))
def _draw_3d_stat_cell(canvas: Image.Image, box: list[int], icon_char: str, label: str, value: str, trend: str, icon_color: tuple, theme: dict, SS: int):
    x0, y0, x1, y1 = (int(v) for v in box)
    w, h = x1 - x0, y1 - y0
    layer = _rgba(w, h)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=10 * SS, fill=theme["box_bg"], outline=theme["box_border"], width=1 * SS)
    d.line([(10 * SS, 1 * SS), (w - 10 * SS, 1 * SS)], fill=(255, 255, 255, 90), width=1 * SS)
    canvas.alpha_composite(layer, (x0, y0))
    icon_cx = x0 + 22 * SS
    icon_cy = y0 + h // 2
    d2 = ImageDraw.Draw(canvas)
    d2.ellipse([icon_cx - 12 * SS, icon_cy - 12 * SS, icon_cx + 12 * SS, icon_cy + 12 * SS], fill=(20, 28, 44, 255), outline=(*icon_color, 230), width=1 * SS)
    fi = _font("bold", 12 * SS)
    iw, ih = _twh(d2, icon_char, fi)
    d2.text((icon_cx - iw / 2, icon_cy - ih / 2 - 1 * SS), icon_char, font=fi, fill=(*icon_color, 255))
    lbl_x = x0 + 42 * SS
    f_lbl = _font("bold", 11 * SS)
    d2.text((lbl_x, y0 + 10 * SS), label, font=f_lbl, fill=(165, 180, 205, 255))
    f_val = _font("bold", 16 * SS)
    tw, th = _twh(d2, value, f_val)
    trend_w = 0
    f_trend = _font("bold", 11 * SS)
    if trend:
        trend_w, _ = _twh(d2, trend, f_trend)
    total_w = tw + (trend_w + 2 * SS if trend else 0)
    vx = x1 - 12 * SS - total_w
    vy = y0 + h - th - 9 * SS
    d2.text((vx, vy), value, font=f_val, fill=(255, 255, 255, 255))
    if trend:
        d2.text((vx + tw + 2 * SS, vy - 1 * SS), trend, font=f_trend, fill=(85, 240, 140, 255))
    dash_y = y0 + 27 * SS
    dash_x0 = lbl_x
    dash_x1 = x0 + w - 44 * SS
    d2.line([(dash_x0, dash_y), (dash_x1, dash_y)], fill=(50, 70, 100, 160), width=2 * SS)
    d2.line([(dash_x0, dash_y), (dash_x0 + (dash_x1 - dash_x0) * 0.55, dash_y)], fill=(*icon_color, 220), width=2 * SS)
def _draw_3d_equip_cell(canvas: Image.Image, box: list[int], icon_char: str, label: str, value: str, theme: dict, SS: int):
    x0, y0, x1, y1 = (int(v) for v in box)
    w, h = x1 - x0, y1 - y0
    layer = _rgba(w, h)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=10 * SS, fill=theme["box_bg"], outline=theme["box_border"], width=1 * SS)
    d.line([(8 * SS, 1 * SS), (w - 8 * SS, 1 * SS)], fill=(255, 255, 255, 80), width=1 * SS)
    canvas.alpha_composite(layer, (x0, y0))
    icon_cx = x0 + 22 * SS
    icon_cy = y0 + h // 2
    d2 = ImageDraw.Draw(canvas)
    d2.rounded_rectangle([icon_cx - 11 * SS, icon_cy - 11 * SS, icon_cx + 11 * SS, icon_cy + 11 * SS], radius=4 * SS, fill=(28, 38, 58, 255), outline=(*theme["primary"], 220), width=1 * SS)
    fi = _font("bold", 12 * SS)
    iw, ih = _twh(d2, icon_char, fi)
    d2.text((icon_cx - iw / 2, icon_cy - ih / 2), icon_char, font=fi, fill=(*theme["primary"], 255))
    tx = x0 + 40 * SS
    f_lbl = _font("bold", 10 * SS)
    d2.text((tx, y0 + h // 2 - 16 * SS), label, font=f_lbl, fill=(155, 172, 198, 255))
    f_val = _font("bold", 12 * SS)
    d2.text((tx, y0 + h // 2), value, font=f_val, fill=(205, 220, 245, 255))
def _render_static_base(player: "config.PlayerConfig", SS: int) -> Image.Image:
    W, H = NB_W * SS, NB_H * SS
    theme = _get_dao_theme(player.dao)
    canvas = _get_sharp_scenery_background(player.dao, W, H)
    margin = 16 * SS
    cx0, cy0 = margin, margin
    cx1, cy1 = W - margin, H - margin
    card_w, card_h = cx1 - cx0, cy1 - cy0
    radius = 26 * SS
    panel = _rgba(card_w, card_h)
    grad = _vgrad(card_w, card_h, theme["panel_top"], theme["panel_bot"]).convert("RGBA")
    r_ch, g_ch, b_ch, _ = grad.split()
    alpha_ch = Image.new("L", (card_w, card_h), theme["panel_alpha"])
    grad = Image.merge("RGBA", (r_ch, g_ch, b_ch, alpha_ch))
    mask = Image.new("L", (card_w, card_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, card_w - 1, card_h - 1], radius=radius, fill=255)
    panel.paste(grad, (0, 0), mask)
    pd = ImageDraw.Draw(panel)
    pd.rounded_rectangle([0, 0, card_w - 1, card_h - 1], radius=radius, outline=(*theme["frame_border"], 255), width=2 * SS)
    pd.rounded_rectangle([4 * SS, 4 * SS, card_w - 5 * SS, card_h - 5 * SS], radius=radius - 4 * SS, outline=(*theme["frame_inner"], 140), width=1 * SS)
    r_len = 24 * SS
    _draw_3d_rune_corner(pd, 6 * SS, 6 * SS, r_len, False, False, theme["frame_border"], SS)
    _draw_3d_rune_corner(pd, card_w - 7 * SS, 6 * SS, r_len, True, False, theme["frame_border"], SS)
    _draw_3d_rune_corner(pd, 6 * SS, card_h - 7 * SS, r_len, False, True, theme["frame_border"], SS)
    _draw_3d_rune_corner(pd, card_w - 7 * SS, card_h - 7 * SS, r_len, True, True, theme["frame_border"], SS)
    canvas.alpha_composite(panel, (cx0, cy0))
    glow = _rgba(card_w + 24 * SS, card_h + 24 * SS)
    ImageDraw.Draw(glow).rounded_rectangle([12 * SS, 12 * SS, 12 * SS + card_w, 12 * SS + card_h], radius=radius, outline=(*theme["glow"], 140), width=3 * SS)
    glow = _blur(glow, 8 * SS)
    _paste_local_glow(canvas, glow, cx0 - 12 * SS, cy0 - 12 * SS)
    pad = 28 * SS
    ix0, iy0 = cx0 + pad, cy0 + 22 * SS
    ix1 = cx1 - pad
    d = ImageDraw.Draw(canvas)
    f_title = _font("bold", 24 * SS)
    title_txt = "✦ NGỌC BÀI TU SĨ ✦"
    _glow_text(canvas, (ix0, iy0), title_txt, f_title, fill=(255, 255, 255, 255), glow_color=theme["glow"], base_blur=3 * SS)
    _, th_title = _twh(d, title_txt, f_title)
    pid = player.player_id or str(abs(hash(player.name)))[:19].ljust(13, "0")
    sub_y = iy0 + th_title + 6 * SS
    f_sub = _font("bold", 12 * SS)
    d.text((ix0, sub_y), f"ID: {pid}  |  Tông Môn: {player.sect}", font=f_sub, fill=(170, 185, 215, 255))
    _, th_sub = _twh(d, "Tg", f_sub)
    block_y0 = sub_y + th_sub + 18 * SS
    frame_w = 200 * SS
    frame_h = 240 * SS
    mid_x0 = ix0 + frame_w + 28 * SS
    mid_x1 = ix1 - 170 * SS
    name_y = block_y0
    f_name = _font("bold", 28 * SS)
    name_txt = player.title_name or player.name
    _glow_text(canvas, (mid_x0, name_y), name_txt, f_name, fill=(255, 255, 255, 255), glow_color=theme["primary"], base_blur=2.5 * SS)
    _, th_name = _twh(d, name_txt, f_name)
    tier_y = name_y + th_name + 8 * SS
    f_tier = _font("bold", 15 * SS)
    d.text((mid_x0, tier_y), f"Cảnh Giới: {player.tier_label or player.realm}", font=f_tier, fill=(*theme["primary_light"], 255))
    _, th_tier = _twh(d, "Tg", f_tier)
    info_y = tier_y + th_tier + 8 * SS
    f_info = _font("bold", 12 * SS)
    d.text((mid_x0, info_y), player.subline, font=f_info, fill=(165, 182, 210, 255))
    _, th_info = _twh(d, "Tg", f_info)
    exp_label_y = info_y + th_info + 16 * SS
    exp_pct = player.exp_percent
    f_exp = _font("bold", 12 * SS)
    exp_txt = f"Tu Vi: {player.exp_cur} / {player.exp_max} ({exp_pct:.1f}%)"
    d.text((mid_x0, exp_label_y), exp_txt, font=f_exp, fill=(*theme["primary_light"], 255))
    _, th_exp_lbl = _twh(d, "Tg", f_exp)
    exp_bar_y = exp_label_y + th_exp_lbl + 8 * SS
    exp_bar_w = mid_x1 - mid_x0
    exp_bar_h = 20 * SS
    _draw_3d_exp_bar(canvas, mid_x0, exp_bar_y, exp_bar_w, exp_bar_h, exp_pct / 100.0, theme, SS)
    badge_y0 = block_y0 + frame_h + 10 * SS
    badge_h = 36 * SS
    grid_y0 = badge_y0 + badge_h + 20 * SS
    grid_w = ix1 - ix0
    gap = 14 * SS
    cell_w = (grid_w - gap * 2) / 3
    cell_h = 64 * SS
    gs = list(player.grid_stats)
    while len(gs) < 6:
        gs.append(config.GridStatItem("—", "—", ""))
    stat_icons = [
        ("♥", (255, 95, 110)),
        ("⚔", theme["primary"]),
        ("🛡", theme["secondary"]),
        ("⚡", (120, 245, 185)),
        ("☀", (255, 180, 95)),
        ("☯", (195, 140, 255)),
    ]
    for idx in range(6):
        row, col = divmod(idx, 3)
        x0c = int(ix0 + col * (cell_w + gap))
        y0c = int(grid_y0 + row * (cell_h + 10 * SS))
        box = [x0c, y0c, int(x0c + cell_w), int(y0c + cell_h)]
        item = gs[idx]
        ico_char, ico_col = stat_icons[idx]
        _draw_3d_stat_cell(canvas, box, ico_char, item.label, item.value, item.trend, ico_col, theme, SS)
    aux_y = grid_y0 + 2 * cell_h + 10 * SS + 16 * SS
    f_aux_lbl = _font("regular", 11 * SS)
    f_aux_val = _font("bold", 12 * SS)
    ax = ix0
    d3 = ImageDraw.Draw(canvas)
    def _aux_item(x, diamond_color, label, value, value_color):
        r = 5 * SS
        d3.polygon([(x + r, aux_y - r), (x + r * 2, aux_y), (x + r, aux_y + r), (x, aux_y)], fill=(*diamond_color, 255))
        tx = x + r * 2 + 7 * SS
        d3.text((tx, aux_y - 7 * SS), f"{label} ", font=f_aux_lbl, fill=(160, 175, 200, 255))
        lw, _ = _twh(d3, f"{label} ", f_aux_lbl)
        d3.text((tx + lw, aux_y - 7 * SS), str(value), font=f_aux_val, fill=(*value_color, 255))
        vw, _ = _twh(d3, str(value), f_aux_val)
        return tx + lw + vw
    nx = _aux_item(ax, theme["primary"], "Linh Thạch", player.linh_thach_display, theme["primary_light"])
    nx = _aux_item(nx + 28 * SS, theme["secondary"], "Đạo Tâm", player.dao_tam, (220, 235, 255))
    nx = _aux_item(nx + 28 * SS, (255, 90, 100), "Ma Tính", player.ma_tinh, (255, 90, 100))
    tl_txt = f"{player.the_luc_cur}/{player.the_luc_max}"
    tl_lbl = "Thể lực "
    lbl_w, _ = _twh(d3, tl_lbl, f_aux_lbl)
    val_w, _ = _twh(d3, tl_txt, f_aux_val)
    start_tl_x = ix1 - lbl_w - val_w
    d3.text((start_tl_x, aux_y - 7 * SS), tl_lbl, font=f_aux_lbl, fill=(160, 175, 200, 255))
    d3.text((start_tl_x + lbl_w, aux_y - 7 * SS), tl_txt, font=f_aux_val, fill=(85, 240, 140, 255))
    eq_y0 = aux_y + 20 * SS
    eq_h = 50 * SS
    eq_gap = 12 * SS
    eq_w = (grid_w - eq_gap * 2) / 3
    eq_defs = [("⚔", "THẦN BINH", 0), ("🛡", "CHIẾN GIÁP", 1), ("💍", "LINH GIỚI", 2)]
    for icon, label, idx in eq_defs:
        eq = player.equipment[idx] if idx < len(player.equipment) else config.EquipmentSlot("Trống", label)
        x0e = int(ix0 + idx * (eq_w + eq_gap))
        box = [x0e, int(eq_y0), int(x0e + eq_w), int(eq_y0 + eq_h)]
        _draw_3d_equip_cell(canvas, box, icon, label, eq.name or "Trống", theme, SS)
    panel2_y0 = eq_y0 + eq_h + 18 * SS
    panel2_y1 = cy1 - 20 * SS
    panel2_h = panel2_y1 - panel2_y0
    panel2 = _rgba(grid_w, panel2_h)
    p2d = ImageDraw.Draw(panel2)
    p2d.rounded_rectangle([0, 0, grid_w - 1, panel2_h - 1], radius=12 * SS, fill=theme["box_bg"], outline=theme["box_border"], width=1 * SS)
    p2d.rounded_rectangle([3 * SS, 3 * SS, grid_w - 4 * SS, panel2_h - 4 * SS], radius=10 * SS, outline=(*theme["primary"], 90), width=1 * SS)
    canvas.alpha_composite(panel2, (ix0, panel2_y0))
    hdr_y = panel2_y0 + 13 * SS
    f_hdr = _font("bold", 14 * SS)
    hdr_txt = "✦ ĐẠO ĐỒ TOÀN CẢNH ✦"
    tw, _ = _twh(d, hdr_txt, f_hdr)
    _glow_text(canvas, (ix0 + grid_w / 2 - tw / 2, hdr_y), hdr_txt, f_hdr, fill=(*theme["primary_light"], 255), glow_color=theme["primary"], base_blur=2 * SS)
    row1_y = hdr_y + 30 * SS
    col_gap = 24 * SS
    col_w = (grid_w - col_gap) / 2
    f_p2lbl = _font("bold", 11 * SS)
    f_p2val = _font("bold", 12 * SS)
    def _kv_block(x, y, w, label, value, value_color=(235, 245, 255)):
        d.text((x, y), label, font=f_p2lbl, fill=(145, 160, 185, 255))
        d.text((x, y + 16 * SS), value, font=f_p2val, fill=(*value_color, 255))
    _kv_block(ix0 + 14 * SS, row1_y, col_w, "TÔNG MÔN • ĐỘNG PHỦ", player.dong_phu)
    _kv_block(ix0 + col_w + col_gap, row1_y, col_w, "PHÁP BẢO BẢN MỆNH", player.phap_bao_ban_menh)
    row2_y = row1_y + 44 * SS
    col3_w = (grid_w - col_gap * 2 - 28 * SS) / 3
    _kv_block(ix0 + 14 * SS, row2_y, col3_w, "LINH CĂN", player.linh_can, theme["secondary"])
    _kv_block(ix0 + 14 * SS + col3_w + col_gap, row2_y, col3_w, "THIÊN PHÚ", player.thien_phu, (255, 110, 110))
    _kv_block(ix0 + 14 * SS + (col3_w + col_gap) * 2, row2_y, col3_w, "LINH SỦNG", player.linh_sung, (110, 240, 160))
    row3_y = row2_y + 40 * SS
    f_small = _font("bold", 11 * SS)
    d.text((ix0 + 14 * SS, row3_y), f"Công Pháp: {player.cong_phap}", font=f_small, fill=(150, 165, 190, 255))
    row4_y = row3_y + 20 * SS
    d.text((ix0 + 14 * SS, row4_y), f"Hành Trình: {player.hanh_trinh}", font=f_small, fill=(150, 165, 190, 255))
    return canvas
def _composite_dynamic_elements(canvas: Image.Image, player: "config.PlayerConfig", t_cycle: float, SS: int, model_img=None):
    W, H = canvas.width, canvas.height
    theme = _get_dao_theme(player.dao)
    margin = 16 * SS
    cx0, cy0 = margin, margin
    cx1 = W - margin
    pad = 28 * SS
    ix0 = cx0 + pad
    ix1 = cx1 - pad
    f_title = _font("bold", 24 * SS)
    _, th_title = _twh(ImageDraw.Draw(canvas), "✦ NGỌC BÀI TU SĨ ✦", f_title)
    sub_y = cy0 + 22 * SS + th_title + 6 * SS
    f_sub = _font("bold", 12 * SS)
    _, th_sub = _twh(ImageDraw.Draw(canvas), "Tg", f_sub)
    block_y0 = sub_y + th_sub + 18 * SS
    frame_w = 200 * SS
    frame_h = 240 * SS
    frame_box = [ix0, block_y0, ix0 + frame_w, block_y0 + frame_h]
    x0, y0, x1, y1 = frame_box
    w, h = x1 - x0, y1 - y0
    bg_cx = x0 + w // 2
    bg_cy = y0 + int(h * 0.48)
    bg_radius = int(w * 0.44)
    rot_angle = t_cycle * 360.0
    _draw_rotating_bagua_array(canvas, bg_cx, bg_cy, bg_radius, rot_angle, theme["aura"], SS, draw_center=True)
    pulse = (math.sin(t_cycle * 2 * math.pi) + 1.0) * 0.5
    aura_alpha = int(40 + pulse * 50)
    aura = _rgba(w, h)
    ad = ImageDraw.Draw(aura)
    ad.ellipse([w * 0.10, h * 0.06, w * 0.90, h * 0.74], fill=(*theme["aura"], aura_alpha))
    aura = _blur(aura, 14 * SS)
    content = _rgba(w, h)
    content.alpha_composite(aura)
    if model_img is not None:
        pad_m = int(w * 0.05)
        max_w, max_h = w - pad_m * 2, h - pad_m * 2
        scale = min(max_w / model_img.width, max_h / model_img.height)
        nw = max(1, round(model_img.width * scale))
        nh = max(1, round(model_img.height * scale))
        model_scaled = model_img.resize((nw, nh), Image.LANCZOS)
        mx = (w - nw) // 2
        my = h - nh - int(h * 0.02)
        content.alpha_composite(model_scaled, (mx, my))
    fog = _rgba(w, h)
    fod = ImageDraw.Draw(fog)
    fod.ellipse([int(w * -0.1), int(h * 0.72), int(w * 1.1), int(h * 1.15)], fill=(12, 18, 32, 215))
    fog = _blur(fog, 10 * SS)
    content.alpha_composite(fog)
    clip_mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(clip_mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=12 * SS, fill=255)
    content_clipped = Image.composite(content, _rgba(w, h), clip_mask)
    canvas.alpha_composite(content_clipped, (x0, y0))
    fd = ImageDraw.Draw(canvas)
    fd.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=12 * SS, outline=theme["box_border"], width=2 * SS)
    fd.rounded_rectangle([x0 + 3 * SS, y0 + 3 * SS, x1 - 4 * SS, y1 - 4 * SS], radius=10 * SS, outline=(*theme["primary"], 120), width=1 * SS)
    badge_y0 = block_y0 + frame_h + 10 * SS
    badge_h = 36 * SS
    badge_w = frame_w
    badge = _rgba(badge_w, badge_h)
    bd = ImageDraw.Draw(badge)
    bd.rounded_rectangle([0, 0, badge_w - 1, badge_h - 1], radius=badge_h // 2, fill=theme["badge_fill"], outline=(*theme["badge_border"], 255), width=2 * SS)
    bd.rounded_rectangle([3 * SS, 3 * SS, badge_w - 4 * SS, badge_h - 4 * SS], radius=badge_h // 2, outline=(255, 240, 180, 120), width=1 * SS)
    bd.ellipse([6 * SS, badge_h // 2 - 3 * SS, 12 * SS, badge_h // 2 + 3 * SS], fill=(*theme["secondary"], 255))
    bd.ellipse([badge_w - 12 * SS, badge_h // 2 - 3 * SS, badge_w - 6 * SS, badge_h // 2 + 3 * SS], fill=(*theme["secondary"], 255))
    canvas.alpha_composite(badge, (ix0, badge_y0))
    f_badge = _font("bold", 13 * SS)
    badge_txt = f"⚔ LỰC CHIẾN {player.combat} ⚔"
    _glow_text(canvas, (ix0 + badge_w // 2, badge_y0 + badge_h // 2 - 8 * SS), badge_txt, f_badge, fill=(*theme["badge_text"], 255), glow_color=theme["primary"], base_blur=2.5 * SS, center=True)
    tm_r = 76 * SS
    tm_cx = ix1 - tm_r - 4 * SS
    tm_cy = block_y0 + tm_r + 4 * SS
    tm_rot = -t_cycle * 360.0
    _draw_3d_thien_menh(canvas, tm_cx, tm_cy, tm_r, tm_rot, theme, SS)
    spark_layer = _rgba(W, H)
    skd = ImageDraw.Draw(spark_layer)
    for p_idx in range(25):
        prng = random.Random(p_idx * 101)
        base_x = prng.randint(int(W * 0.1), int(W * 0.9))
        base_y = prng.randint(int(H * 0.2), int(H * 0.95))
        cur_y = (base_y - int(t_cycle * H * 0.35)) % int(H * 0.85) + int(H * 0.1)
        cur_x = base_x + int(math.sin(t_cycle * 2 * math.pi + p_idx) * 8 * SS)
        size = prng.choice([1, 2, 2]) * SS
        p_alpha = int((1.0 - abs(cur_y - H * 0.5) / (H * 0.5)) * 180)
        p_alpha = max(30, min(220, p_alpha))
        p_col = prng.choice([(*theme["primary"], p_alpha), (*theme["secondary"], p_alpha), (255, 255, 255, p_alpha)])
        skd.ellipse([cur_x - size, cur_y - size, cur_x + size, cur_y + size], fill=p_col)
    canvas.alpha_composite(spark_layer)
def render(player: "config.PlayerConfig", output_path: str = "output/ngocbai.png", supersample: int = 2) -> tuple[int, int]:
    SS = max(1, int(supersample))
    base = _render_static_base(player, SS=SS)
    model_img = None
    for fname in config.resolve_model_filename(player):
        p = os.path.join(ASSETS_DIR, "character", fname)
        if os.path.isfile(p):
            try:
                model_img = Image.open(p).convert("RGBA")
                break
            except Exception:
                model_img = None
    _composite_dynamic_elements(base, player, t_cycle=0.0, SS=SS, model_img=model_img)
    final_img = base.convert("RGB")
    if SS > 1:
        final_img = final_img.resize((NB_W, NB_H), Image.LANCZOS)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    for q in (92, 85, 78, 70):
        final_img.save(output_path, format="JPEG", quality=q, optimize=True)
        if os.path.getsize(output_path) <= 480 * 1024:
            break
    return NB_W, NB_H
def render_gif(
    player: "config.PlayerConfig",
    output_path: str = "output/ngocbai.gif",
    supersample: int = 1,
    n_frames: int = 10
) -> tuple[int, int]:
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    frames = []
    target_w = 800
    target_h = int(NB_H * (800 / NB_W))
    try:
        static_base = _render_static_base(player, SS=1)
        model_img = None
        for fname in config.resolve_model_filename(player):
            p = os.path.join(ASSETS_DIR, "character", fname)
            if os.path.isfile(p):
                try:
                    model_img = Image.open(p).convert("RGBA")
                    break
                except Exception:
                    model_img = None
        for f_idx in range(n_frames):
            t_cycle = f_idx / n_frames
            frame_canvas = static_base.copy()
            _composite_dynamic_elements(frame_canvas, player, t_cycle=t_cycle, SS=1, model_img=model_img)
            frame_rgb = frame_canvas.convert("RGB")
            if frame_rgb.size != (target_w, target_h):
                frame_rgb = frame_rgb.resize((target_w, target_h), Image.BILINEAR)
            quantized = frame_rgb.quantize(colors=160, method=Image.MEDIANCUT)
            frames.append(quantized)
        frames[0].save(
            output_path, format="GIF", save_all=True, append_images=frames[1:],
            duration=90, loop=0, optimize=True,
        )
        if os.path.exists(output_path) and os.path.getsize(output_path) > 2.5 * 1024 * 1024 and len(frames) > 5:
            frames_half = frames[::2]
            frames_half[0].save(
                output_path, format="GIF", save_all=True, append_images=frames_half[1:],
                duration=150, loop=0, optimize=True,
            )
    except Exception as e:
        print(f"[render_ngocbai] render_gif animation lỗi: {e}")
        static_img = _render_static_base(player, SS=1).convert("RGB")
        static_img.resize((target_w, target_h), Image.BILINEAR).save(output_path, format="GIF")
    return NB_W, NB_H