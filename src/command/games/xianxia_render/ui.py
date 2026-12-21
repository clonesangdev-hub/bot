import os
from PIL import Image, ImageDraw, ImageFilter, ImageChops
try:
    from .utils import (
        load_image_safe, with_alpha, rounded_rect_mask, linear_gradient, paste_center,
    )
    from .effect import outer_glow, drop_shadow, glow_text, text_simple
    from . import font as F
except ImportError:
    from utils import (
        load_image_safe, with_alpha, rounded_rect_mask, linear_gradient, paste_center,
    )
    from effect import outer_glow, drop_shadow, glow_text, text_simple
    import font as F
UI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "ui")
def _asset(name):
    return load_image_safe(os.path.join(UI_DIR, name))
def tint_image(img, color):
    if img is None:
        return None
    img = img.convert("RGBA")
    r, g, b, a = img.split()
    gray = Image.merge("RGB", (r, g, b)).convert("L")
    colored = Image.merge("RGB", tuple(gray.point(lambda p, c=c: int(p * c / 255)) for c in color))
    return Image.merge("RGBA", (*colored.split(), a))
def _fit_box(img, w, h):
    if img is None:
        return None
    return img.resize((int(w), int(h)), Image.LANCZOS)
def glass_panel(w, h, theme, radius=10, border=2, corner_len=16, bg_alpha=190, glow_border=True, accent=None):
    w, h = int(w), int(h)
    accent_color = accent if accent is not None else theme.primary
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = rounded_rect_mask((w, h), radius)
    fill = Image.new("RGBA", (w, h), with_alpha(theme.panel_bg, bg_alpha))
    layer.paste(fill, (0, 0), mask)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, outline=with_alpha(theme.panel_border, 90), width=1)
    bw = max(2, border)
    d.line([(0, corner_len), (0, 0), (corner_len, 0)], fill=with_alpha(accent_color, 255), width=bw)
    d.line([(w - corner_len, h), (w, h), (w, h - corner_len)], fill=with_alpha(accent_color, 255), width=bw)
    if glow_border:
        glow = outer_glow(layer, accent_color, blur_radius=6, alpha=110, spread=1.0)
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        out.alpha_composite(glow)
        out.alpha_composite(layer)
        return out
    return layer
def edge_marker(h, theme, point_right=True):
    w = int(h * 0.62)
    h = int(h)
    cut = w * 0.34
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if point_right:
        poly_main = [(0, 0), (w - cut, 0), (w, h / 2), (w - cut, h), (0, h)]
    else:
        poly_main = [(w, 0), (cut, 0), (0, h / 2), (cut, h), (w, h)]
    d.polygon(poly_main, fill=with_alpha(theme.primary, 255))
    glow = outer_glow(layer, theme.primary, blur_radius=13, alpha=255, spread=1.25)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    return out
def tag_shape(w, h, theme, cut=None, bg_alpha=200):
    w, h = int(w), int(h)
    cut = cut if cut is not None else int(h * 0.5)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    poly = [(cut, 0), (w - cut, 0), (w, h / 2), (w - cut, h), (cut, h), (0, h / 2)]
    d = ImageDraw.Draw(layer)
    d.polygon(poly, fill=with_alpha(theme.panel_bg, bg_alpha))
    d.line(poly + [poly[0]], fill=with_alpha(theme.primary, 255), width=3, joint="curve")
    glow = outer_glow(layer, theme.primary, blur_radius=10, alpha=140)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    return out
def build_top_bar(w, h, theme):
    asset = _asset("top.png")
    if asset:
        return tint_image(_fit_box(asset, w, h), theme.primary)
    return glass_panel(w, h, theme, radius=int(h * 0.5), corner_len=int(w * 0.02))
def build_bottom_bar(w, h, theme):
    asset = _asset("bottom.png")
    if asset:
        return tint_image(_fit_box(asset, w, h), theme.primary)
    return glass_panel(w, h, theme, radius=int(h * 0.12), corner_len=int(w * 0.02), glow_border=False)
def build_stat_box(w, h, theme, side="left"):
    asset = _asset(f"stat_{side}.png") or _asset("stat.png")
    if asset:
        return tint_image(_fit_box(asset, w, h), theme.primary)
    return glass_panel(w, h, theme, radius=8, corner_len=int(h * 0.35))
def build_equip_slot(w, h, theme, accent=None):
    asset = _asset("equip.png")
    if asset:
        return tint_image(_fit_box(asset, w, h), accent if accent is not None else theme.primary)
    return glass_panel(w, h, theme, radius=6, corner_len=int(h * 0.3), accent=accent)
def build_bar_track(w, h, theme, kind="hp"):
    asset = _asset(f"{kind}.png")
    if asset:
        return _fit_box(asset, w, h)
    layer = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    mask = rounded_rect_mask((int(w), int(h)), int(h / 2))
    fill = Image.new("RGBA", (int(w), int(h)), with_alpha((10, 10, 16), 210))
    layer.paste(fill, (0, 0), mask)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(h / 2), outline=with_alpha(theme.primary, 160), width=1)
    return layer
def build_nav_button(w, h, theme, active=False):
    asset = _asset("button.png")
    if asset:
        img = tint_image(_fit_box(asset, w, h), theme.primary if active else (120, 120, 130))
        return img
    layer = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    if active:
        d = ImageDraw.Draw(layer)
        r = min(w, h) / 2
        d.ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], outline=with_alpha(theme.primary, 220), width=2)
    return layer
def draw_stat_content(canvas, cx, cy, w, h, label, value, theme):
    f_label = F.font_normal(int(h * 0.30))
    f_value = F.font_bold(int(h * 0.34))
    glow_text(canvas, (cx, cy - h * 0.17), label, f_label, with_alpha(theme.title_color, 235),
              glow_color=theme.glow, blur_radius=3, glow_alpha=110, stroke_width=1,
              shadow_alpha=0, center=True)
    d = ImageDraw.Draw(canvas)
    max_w = w * 0.92
    size = int(h * 0.34)
    while size > int(h * 0.16):
        f_value = F.font_bold(size)
        bbox = d.textbbox((0, 0), value, font=f_value)
        if bbox[2] - bbox[0] <= max_w:
            break
        size -= 2
    glow_text(canvas, (cx, cy + h * 0.20), value, f_value, with_alpha(theme.value_color, 255),
              glow_color=theme.glow, blur_radius=4, glow_alpha=150, stroke_width=1,
              shadow_alpha=0, center=True)
def draw_gem_icon(canvas, cx, cy, size, color):
    s = size
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    top_y, mid_y, bot_y = s * 0.16, s * 0.42, s * 0.90
    left_x, right_x = s * 0.06, s * 0.94
    body = [(s * 0.28, top_y), (s * 0.72, top_y), (right_x, mid_y), (s * 0.5, bot_y), (left_x, mid_y)]
    d.polygon(body, fill=with_alpha(color, 255), outline=with_alpha((255, 255, 255), 235))
    d.line([(s * 0.28, top_y), (s * 0.5, mid_y)], fill=with_alpha((255, 255, 255), 160), width=max(1, int(s * 0.03)))
    d.line([(s * 0.72, top_y), (s * 0.5, mid_y)], fill=with_alpha((255, 255, 255), 160), width=max(1, int(s * 0.03)))
    d.line([(s * 0.5, mid_y), (s * 0.5, bot_y)], fill=with_alpha((255, 255, 255), 110), width=max(1, int(s * 0.025)))
    d.line([(left_x, mid_y), (right_x, mid_y)], fill=with_alpha((255, 255, 255), 90), width=max(1, int(s * 0.02)))
    d.line([(s * 0.20, s * 0.30), (s * 0.20, s * 0.46)], fill=with_alpha((255, 255, 255), 220), width=max(1, int(s * 0.035)))
    d.line([(s * 0.12, s * 0.38), (s * 0.28, s * 0.38)], fill=with_alpha((255, 255, 255), 220), width=max(1, int(s * 0.035)))
    glow = outer_glow(layer, color, blur_radius=max(2, s * 0.14), alpha=200)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    paste_center(canvas, out, cx, cy)
def draw_energy_icon(canvas, cx, cy, size, color):
    s = size
    layer = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = s * 0.46
    d.ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r],
              fill=with_alpha(color, 235), outline=with_alpha((255, 255, 255), 230), width=max(1, int(s * 0.03)))
    bolt = [(s * 0.56, s * 0.16), (s * 0.34, s * 0.55), (s * 0.48, s * 0.55),
            (s * 0.42, s * 0.86), (s * 0.68, s * 0.44), (s * 0.53, s * 0.44)]
    d.polygon(bolt, fill=with_alpha((255, 255, 255), 255))
    glow = outer_glow(layer, color, blur_radius=max(2, s * 0.16), alpha=210)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    paste_center(canvas, out, cx, cy)
def draw_nav_icon(canvas, cx, cy, size, icon_key, color, width=3):
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    s = size
    col = with_alpha(color, 255)
    if icon_key == "user":
        d.ellipse([s * 0.36, s * 0.14, s * 0.64, s * 0.42], outline=col, width=width)
        d.arc([s * 0.18, s * 0.46, s * 0.82, s * 1.10], 200, 340, fill=col, width=width)
    elif icon_key == "sect":
        d.polygon([(s * 0.5, s * 0.10), (s * 0.90, s * 0.42), (s * 0.10, s * 0.42)], outline=col, width=width)
        d.rectangle([s * 0.24, s * 0.42, s * 0.76, s * 0.88], outline=col, width=width)
        d.line([(s * 0.5, s * 0.42), (s * 0.5, s * 0.60)], fill=col, width=width)
    elif icon_key == "compass":
        d.ellipse([s * 0.12, s * 0.12, s * 0.88, s * 0.88], outline=col, width=width)
        d.polygon([(s * 0.5, s * 0.26), (s * 0.60, s * 0.5), (s * 0.5, s * 0.74), (s * 0.40, s * 0.5)], outline=col, width=2)
    elif icon_key == "flask":
        d.line([(s * 0.40, s * 0.12), (s * 0.40, s * 0.42)], fill=col, width=width)
        d.line([(s * 0.60, s * 0.12), (s * 0.60, s * 0.42)], fill=col, width=width)
        d.line([(s * 0.34, s * 0.12), (s * 0.66, s * 0.12)], fill=col, width=width)
        d.polygon([(s * 0.40, s * 0.42), (s * 0.60, s * 0.42), (s * 0.84, s * 0.86), (s * 0.16, s * 0.86)],
                   outline=col, width=width)
    elif icon_key == "bag":
        d.rounded_rectangle([s * 0.18, s * 0.36, s * 0.82, s * 0.88], radius=int(s * 0.08), outline=col, width=width)
        d.arc([s * 0.32, s * 0.14, s * 0.68, s * 0.50], 180, 360, fill=col, width=width)
    else:
        r = s * 0.10
        d.ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r], fill=col)
    paste_center(canvas, layer, cx, cy)