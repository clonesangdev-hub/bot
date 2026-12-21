import math
import random
import re
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance
try:
    from .utils import with_alpha, rounded_rect_mask
except ImportError:
    from utils import with_alpha, rounded_rect_mask
def blur(img, radius):
    if img is None or radius <= 0:
        return img
    return img.filter(ImageFilter.GaussianBlur(radius))
def outer_glow(img_rgba, color, blur_radius=18, alpha=200, spread=1.0):
    if img_rgba is None:
        return None
    alpha_ch = img_rgba.split()[3]
    if spread != 1.0:
        w, h = img_rgba.size
        big = alpha_ch.resize((max(1, int(w * spread)), max(1, int(h * spread))))
        alpha_ch = big.resize((w, h))
    solid = Image.new("RGBA", img_rgba.size, with_alpha(color, 255))
    glow_layer = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
    glow_layer.paste(solid, (0, 0), alpha_ch)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(blur_radius))
    r, g, b, a = glow_layer.split()
    a = a.point(lambda p: min(255, int(p * (alpha / 255.0))))
    return Image.merge("RGBA", (r, g, b, a))
def drop_shadow(img_rgba, offset=(0, 8), blur_radius=14, color=(0, 0, 0), opacity=160):
    if img_rgba is None:
        return None
    alpha_ch = img_rgba.split()[3]
    shadow = Image.new("RGBA", img_rgba.size, with_alpha(color, opacity))
    shadow_layer = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
    shadow_layer.paste(shadow, (0, 0), alpha_ch)
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(blur_radius))
    canvas = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
    canvas.alpha_composite(shadow_layer, offset)
    return canvas
def bloom(img_rgba, threshold=200, blur_radius=20, intensity=0.6):
    if img_rgba is None:
        return img_rgba
    gray = img_rgba.convert("L")
    mask = gray.point(lambda p: 255 if p >= threshold else 0)
    bright = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
    bright.paste(img_rgba, (0, 0), mask)
    bright = bright.filter(ImageFilter.GaussianBlur(blur_radius))
    return blend_screen(img_rgba, bright, intensity)
def _blend_rgba(base, top, mode_func, opacity=1.0):
    base = base.convert("RGBA")
    top = top.convert("RGBA").resize(base.size)
    br, bg, bb, ba = base.split()
    tr, tg, tb, ta = top.split()
    rr = mode_func(br, tr)
    rg = mode_func(bg, tg)
    rb = mode_func(bb, tb)
    blended = Image.merge("RGBA", (rr, rg, rb, ba))
    if opacity >= 0.999:
        out = Image.alpha_composite(base, Image.merge("RGBA", (rr, rg, rb, ta)))
    else:
        ta2 = ta.point(lambda p: int(p * opacity))
        out = Image.alpha_composite(base, Image.merge("RGBA", (rr, rg, rb, ta2)))
    return out
def blend_screen(base, top, opacity=1.0):
    return _blend_rgba(base, top, ImageChops.screen, opacity)
def blend_multiply(base, top, opacity=1.0):
    return _blend_rgba(base, top, ImageChops.multiply, opacity)
def blend_color_dodge(base, top, opacity=1.0):
    def dodge(b, t):
        return ImageChops.screen(b, t)
    return _blend_rgba(base, top, dodge, opacity)
def blend_soft_light(base, top, opacity=1.0):
    def soft(b, t):
        return ImageChops.soft_light(b, t)
    return _blend_rgba(base, top, soft, opacity)
def alpha_blend(base, overlay, xy=(0, 0)):
    base = base.convert("RGBA")
    base.alpha_composite(overlay.convert("RGBA"), xy)
    return base
_UNSUPPORTED_GLYPH_RE = re.compile(
    "["
    "\U0001F000-\U0001FFFF"
    "\u2600-\u27BF"
    "\u2190-\u21FF"
    "\u2300-\u23FF"
    "\u2B00-\u2BFF"
    "\uFE0F"
    "]"
)
def sanitize_text(text):
    text = _UNSUPPORTED_GLYPH_RE.sub("", str(text))
    return re.sub(r"[ \t]{2,}", " ", text).strip()
def glow_text(base_img, xy, text, font, fill, glow_color, blur_radius=8,
              glow_alpha=200, stroke_color=(0, 0, 0), stroke_width=2,
              shadow_offset=(0, 3), shadow_alpha=140, center=True, anchor=None):
    text = sanitize_text(text)
    draw_probe = ImageDraw.Draw(base_img)
    bbox = draw_probe.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if center:
        x = xy[0] - tw / 2 - bbox[0]
        y = xy[1] - th / 2 - bbox[1]
    elif anchor:
        h_anchor = anchor[0] if len(anchor) > 0 else "l"
        v_anchor = anchor[1] if len(anchor) > 1 else "a"
        if h_anchor == "m":
            x = xy[0] - tw / 2 - bbox[0]
        elif h_anchor == "r":
            x = xy[0] - tw - bbox[0]
        else:
            x = xy[0] - bbox[0]
        if v_anchor == "m":
            y = xy[1] - th / 2 - bbox[1]
        elif v_anchor in ("s", "b", "d"):
            y = xy[1] - th - bbox[1]
        else:
            y = xy[1] - bbox[1]
    else:
        x, y = xy
    pad = blur_radius * 4 + 20
    layer_w = int(tw + pad * 2) + 4
    layer_h = int(th + pad * 2) + 4
    layer = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    lx, ly = pad - bbox[0], pad - bbox[1]
    if shadow_alpha > 0:
        ld.text((lx + shadow_offset[0], ly + shadow_offset[1]), text, font=font,
                 fill=with_alpha((0, 0, 0), shadow_alpha))
    glow_layer = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.text((lx, ly), text, font=font, fill=with_alpha(glow_color, 255))
    outer = glow_layer.filter(ImageFilter.GaussianBlur(blur_radius * 2.2))
    r, g, b, a = outer.split()
    a = a.point(lambda p: min(255, int(p * (glow_alpha * 0.75 / 255.0))))
    layer = Image.alpha_composite(layer, Image.merge("RGBA", (r, g, b, a)))
    inner = glow_layer.filter(ImageFilter.GaussianBlur(max(1.0, blur_radius * 0.6)))
    r, g, b, a = inner.split()
    a = a.point(lambda p: min(255, int(p * (glow_alpha / 255.0))))
    layer = Image.alpha_composite(layer, Image.merge("RGBA", (r, g, b, a)))
    ld2 = ImageDraw.Draw(layer)
    ld2.text((lx, ly), text, font=font, fill=fill,
              stroke_width=stroke_width, stroke_fill=with_alpha(stroke_color, 255))
    paste_x = int(round(x + bbox[0] - pad))
    paste_y = int(round(y + bbox[1] - pad))
    base_img.alpha_composite(layer, (paste_x, paste_y))
    return (tw, th)
def text_simple(base_img, xy, text, font, fill, center=False, anchor=None):
    text = sanitize_text(text)
    d = ImageDraw.Draw(base_img)
    if center:
        d.text(xy, text, font=font, fill=fill, anchor="mm")
    elif anchor:
        d.text(xy, text, font=font, fill=fill, anchor=anchor)
    else:
        d.text(xy, text, font=font, fill=fill)
def link_line(size, points, color, width=2, glow_blur=6, glow_alpha=160,
              node_r_start=3, node_r_end=5):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    line_col = with_alpha(color, 235)
    d.line(points, fill=line_col, width=width, joint="curve")
    x0, y0 = points[0]
    d.ellipse([x0 - node_r_start, y0 - node_r_start, x0 + node_r_start, y0 + node_r_start],
              fill=with_alpha(color, 255))
    x1, y1 = points[-1]
    d.ellipse([x1 - node_r_end, y1 - node_r_end, x1 + node_r_end, y1 + node_r_end],
              fill=with_alpha(color, 255))
    glow = layer.filter(ImageFilter.GaussianBlur(glow_blur))
    r, g, b, a = glow.split()
    a = a.point(lambda p: min(255, int(p * (glow_alpha / 255.0))))
    glow = Image.merge("RGBA", (r, g, b, a))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(layer)
    return out
def radial_light(size, center, color, radius, max_alpha=160):
    w, h = size
    layer = Image.new("L", size, 0)
    d = ImageDraw.Draw(layer)
    d.ellipse([center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius], fill=255)
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.5))
    solid = Image.new("RGBA", size, with_alpha(color, 255))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    layer = layer.point(lambda p: min(max_alpha, p))
    out.paste(solid, (0, 0), layer)
    return out
def vignette(size, strength=0.55, color=(0, 0, 0)):
    w, h = size
    layer = Image.new("L", size, 0)
    d = ImageDraw.Draw(layer)
    pad = int(min(w, h) * 0.18)
    d.rectangle([0, 0, w, h], fill=int(255 * strength))
    d.rounded_rectangle([-pad, -pad, w + pad, h + pad], radius=int(min(w, h) * 0.25), fill=0)
    layer = layer.filter(ImageFilter.GaussianBlur(pad * 0.6))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", size, with_alpha(color, 255)), (0, 0), layer)
    return out
def particles(size, color, count=60, seed=42, area=None, min_r=1, max_r=3, glow_blur=2):
    rng = random.Random(seed)
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = area if area else (0, 0, size[0], size[1])
    for _ in range(count):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        r = rng.uniform(min_r, max_r)
        a = rng.randint(90, 220)
        d.ellipse([x - r, y - r, x + r, y + r], fill=with_alpha(color, a))
    return layer.filter(ImageFilter.GaussianBlur(glow_blur))
def gradient_overlay_on_mask(size, mask, color_from, color_to, vertical=True):
    try:
        from .utils import linear_gradient
    except ImportError:
        from utils import linear_gradient
    grad = linear_gradient(size, color_from, color_to, vertical=vertical)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out