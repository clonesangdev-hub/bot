import os
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageChops
FONT_DIR_CANDIDATES = [
    "assets/font/DotPha",
    "assets/font/Canva",
    "assets/font/TuTien",
]
_FONT_FILES = {
    "title":  "BricolageGrotesque-Bold.ttf",
    "bold":   "Outfit-Bold.ttf",
    "regular": "Outfit-Regular.ttf",
}
_DEJAVU_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_DEJAVU_REG  = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_CJK_BLACK   = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
_SYSTEM_FONT_FALLBACKS = {
    "bold": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSans-Bold.ttf",
        "/system/fonts/Roboto-Bold.ttf",
        "/system/fonts/NotoSans-Bold.ttf",
        "/system/fonts/DroidSans-Bold.ttf",
    ],
    "regular": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSans-Regular.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        "/system/fonts/NotoSans-Regular.ttf",
        "/system/fonts/DroidSans.ttf",
    ],
}
_FONT_CACHE = {}
_ANY_TTF_SCAN_DONE = False
_ANY_TTF_FOUND = None
def _find_font_path(kind):
    fname = _FONT_FILES.get(kind)
    if fname:
        for d in FONT_DIR_CANDIDATES:
            p = f"{d}/{fname}"
            if os.path.exists(p):
                return p
    return None
def _scan_any_ttf():
    global _ANY_TTF_SCAN_DONE, _ANY_TTF_FOUND
    if _ANY_TTF_SCAN_DONE:
        return _ANY_TTF_FOUND
    _ANY_TTF_SCAN_DONE = True
    roots = [
        "/usr/share/fonts", "/data/data/com.termux/files/usr/share/fonts",
        "/system/fonts", "/usr/local/share/fonts",
    ]
    import glob
    for root in roots:
        if not os.path.isdir(root):
            continue
        for ext in ("*.ttf", "*.otf", "*.ttc"):
            hits = glob.glob(f"{root}/**/{ext}", recursive=True)
            if hits:
                _ANY_TTF_FOUND = hits[0]
                return _ANY_TTF_FOUND
    return None
def _font(kind, size):
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    want_bold = kind in ("title", "bold")
    candidates = []
    custom = _find_font_path(kind)
    if custom:
        candidates.append(custom)
    candidates.extend(_SYSTEM_FONT_FALLBACKS["bold" if want_bold else "regular"])
    any_ttf = _scan_any_ttf()
    if any_ttf:
        candidates.append(any_ttf)
    f = None
    for path in candidates:
        try:
            f = ImageFont.truetype(path, size)
            break
        except Exception:
            continue
    if f is None:
        try:
            f = ImageFont.load_default(size=size)
        except Exception:
            f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f
def _cjk_font(size):
    key = ("cjk", size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    try:
        f = ImageFont.truetype(_CJK_BLACK, size)
    except Exception:
        f = _font("bold", size)
    _FONT_CACHE[key] = f
    return f
def _text_wh(draw, txt, f):
    b = draw.textbbox((0, 0), txt, font=f)
    return b[2] - b[0], b[3] - b[1], b[1]
THEMES = {
    "chinh": {
        "label": "Chính Đạo", "dragon_name": "Thanh Long",
        "accent": (80, 200, 255), "accent2": (140, 220, 255),
        "bg_top": (8, 16, 34), "bg_mid": (10, 26, 48), "bg_bottom": (4, 8, 18),
        "dragon": (40, 120, 190), "dragon_glow": (120, 220, 255),
        "seal": "青",
    },
    "ma": {
        "label": "Ma Đạo", "dragon_name": "Ma Long",
        "accent": (255, 60, 60), "accent2": (255, 130, 90),
        "bg_top": (26, 6, 10), "bg_mid": (40, 8, 14), "bg_bottom": (10, 3, 5),
        "dragon": (140, 20, 25), "dragon_glow": (255, 60, 50),
        "seal": "魔",
    },
    "yeu": {
        "label": "Yêu Đạo", "dragon_name": "Yêu Long",
        "accent": (80, 230, 140), "accent2": (170, 255, 150),
        "bg_top": (6, 22, 16), "bg_mid": (8, 34, 22), "bg_bottom": (3, 10, 8),
        "dragon": (30, 120, 70), "dragon_glow": (120, 255, 160),
        "seal": "妖",
    },
    "phat": {
        "label": "Phật Đạo", "dragon_name": "Kim Long",
        "accent": (255, 205, 70), "accent2": (255, 230, 150),
        "bg_top": (28, 20, 6), "bg_mid": (40, 28, 8), "bg_bottom": (10, 7, 3),
        "dragon": (150, 110, 30), "dragon_glow": (255, 220, 110),
        "seal": "佛",
    },
    "quy": {
        "label": "Quỷ Đạo", "dragon_name": "Quỷ Long",
        "accent": (170, 90, 255), "accent2": (210, 150, 255),
        "bg_top": (18, 6, 30), "bg_mid": (26, 8, 44), "bg_bottom": (8, 3, 14),
        "dragon": (90, 30, 140), "dragon_glow": (190, 110, 255),
        "seal": "鬼",
    },
    "ta": {
        "label": "Tà Đạo", "dragon_name": "Hắc Long",
        "accent": (215, 220, 230), "accent2": (255, 255, 255),
        "bg_top": (14, 15, 18), "bg_mid": (20, 21, 25), "bg_bottom": (5, 5, 7),
        "dragon": (18, 18, 22), "dragon_glow": (225, 230, 240),
        "seal": "邪",
    },
}
DEFAULT_DAO = "chinh"
def _theme(dao):
    return THEMES.get(dao, THEMES[DEFAULT_DAO])
def _new_rgba(w, h, color=(0, 0, 0, 0)):
    return Image.new("RGBA", (w, h), color)
def _blur(layer, radius):
    return layer.filter(ImageFilter.GaussianBlur(radius))
def _screen(base, layer):
    base_rgb = base.convert("RGB")
    layer_rgb = Image.new("RGB", base.size, (0, 0, 0))
    layer_rgb.paste(layer.convert("RGB"), (0, 0), layer.split()[3])
    out = ImageChops.screen(base_rgb, layer_rgb)
    return out.convert("RGBA")
def _glow_text(base_img, xy, txt, f, fill, glow_color, blur=10, glow_alpha=235,
               center=True, stroke_width=0, stroke_fill=None):
    d0 = ImageDraw.Draw(base_img)
    x, y = xy
    w, h, top = _text_wh(d0, txt, f)
    if center:
        x = x - w / 2
    outer = _new_rgba(*base_img.size)
    ImageDraw.Draw(outer).text((x, y), txt, font=f, fill=(*glow_color, min(255, int(glow_alpha * 0.8))))
    outer = _blur(outer, blur * 2.3)
    comp = _screen(base_img, outer)
    base_img.paste(comp, (0, 0))
    mid = _new_rgba(*base_img.size)
    ImageDraw.Draw(mid).text((x, y), txt, font=f, fill=(*glow_color, min(255, glow_alpha)))
    mid = _blur(mid, max(1.0, blur * 0.5))
    comp = _screen(base_img, mid)
    base_img.paste(comp, (0, 0))
    d0 = ImageDraw.Draw(base_img)
    if stroke_width:
        d0.text((x, y), txt, font=f, fill=fill, stroke_width=stroke_width,
                 stroke_fill=stroke_fill or (0, 0, 0, 255))
    else:
        core = tuple(min(255, int(c * 1.1)) for c in fill[:3]) + (fill[3] if len(fill) > 3 else 255,)
        d0.text((x, y), txt, font=f, fill=core)
    return w, h
def _radial_bg(w, h, theme):
    top, mid, bot = theme["bg_top"], theme["bg_mid"], theme["bg_bottom"]
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.45:
            tt = t / 0.45
            c = tuple(int(top[i] + (mid[i] - top[i]) * tt) for i in range(3))
        else:
            tt = (t - 0.45) / 0.55
            c = tuple(int(mid[i] + (bot[i] - mid[i]) * tt) for i in range(3))
        ImageDraw.Draw(img).line([(0, y), (w, y)], fill=c)
    img = img.convert("RGBA")
    glow = _new_rgba(w, h)
    cx, cy = w / 2, h * 0.36
    ImageDraw.Draw(glow).ellipse([cx - w * 0.55, cy - w * 0.55, cx + w * 0.55, cy + w * 0.55],
                                  fill=(*theme["accent2"], 70))
    glow = _blur(glow, w * 0.09)
    img = _screen(img, glow)
    return img
def _nebula_swirl(w, h, theme, center):
    cx, cy = center
    layer = _new_rgba(w, h)
    d = ImageDraw.Draw(layer)
    rng = random.Random(7)
    base_r = w * 0.5
    for i in range(5):
        r = base_r * (0.55 + i * 0.16)
        a0 = rng.uniform(0, 360)
        span = rng.uniform(110, 200)
        bbox = [cx - r, cy - r, cx + r, cy + r]
        col = theme["accent"] if i % 2 == 0 else theme["accent2"]
        d.arc(bbox, a0, a0 + span, fill=(*col, 55), width=max(2, int(w * 0.006)))
    layer = _blur(layer, w * 0.018)
    return layer
def _stars(w, h, theme, count=140, seed=3):
    rng = random.Random(seed)
    layer = _new_rgba(w, h)
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.6, 2.2) * (w / 800)
        a = rng.randint(90, 220)
        col = theme["accent2"] if rng.random() < 0.35 else (255, 255, 255)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, a))
    glow = _blur(layer, w * 0.0025)
    return glow
def _dragon_layer(w, h, theme, center, opacity=0.24):
    layer = _new_rgba(w, h)
    d = ImageDraw.Draw(layer)
    body_col = theme["dragon"]
    glow_col = theme["dragon_glow"]
    cx, cy = center
    rng = random.Random(42)
    n_seg = 46
    amp = w * 0.30
    length = h * 0.92
    y0 = cy - h * 0.46
    pts = []
    for i in range(n_seg):
        t = i / (n_seg - 1)
        yy = y0 + length * t
        xx = cx + amp * math.sin(t * math.pi * 1.7 + 0.5) * (1 - t * 0.25)
        pts.append((xx, yy, t))
    for i in range(len(pts) - 1):
        x1, y1, t1 = pts[i]
        x2, y2, t2 = pts[i + 1]
        seg_w = (1 - t1) ** 0.6 * w * 0.085 + w * 0.012
        d.line([(x1, y1), (x2, y2)], fill=(*body_col, 255), width=int(seg_w))
        d.ellipse([x1 - seg_w / 2, y1 - seg_w / 2, x1 + seg_w / 2, y1 + seg_w / 2], fill=(*body_col, 255))
    tx, ty, _ = pts[-1]
    d.polygon([(tx, ty), (tx - w * 0.03, ty - h * 0.05), (tx + w * 0.03, ty - h * 0.05)], fill=(*body_col, 255))
    for i in range(2, len(pts) - 2, 2):
        x1, y1, t1 = pts[i]
        px, py, _ = pts[i - 1]
        ang = math.atan2(y1 - py, x1 - px) + math.pi / 2
        seg_w = (1 - t1) ** 0.6 * w * 0.085 + w * 0.012
        sp = seg_w * 0.9
        d.polygon([
            (x1, y1),
            (x1 + math.cos(ang) * sp, y1 + math.sin(ang) * sp),
            (x1 + math.cos(ang - 0.5) * sp * 0.4, y1 - h * 0.012 + math.sin(ang - 0.5) * sp * 0.4),
        ], fill=(*body_col, 255))
    hx, hy, _ = pts[0]
    head_r = w * 0.075
    d.ellipse([hx - head_r * 1.3, hy - head_r * 0.85, hx + head_r * 0.5, hy + head_r * 0.85], fill=(*body_col, 255))
    d.polygon([(hx - head_r * 1.3, hy - head_r * 0.3), (hx - head_r * 2.1, hy - head_r * 0.1),
               (hx - head_r * 1.3, hy + head_r * 0.35)], fill=(*body_col, 255))
    d.line([(hx - head_r * 0.4, hy - head_r * 0.7), (hx - head_r * 0.1, hy - head_r * 1.7)],
           fill=(*body_col, 255), width=max(2, int(w * 0.006)))
    d.line([(hx + head_r * 0.2, hy - head_r * 0.6), (hx + head_r * 0.55, hy - head_r * 1.5)],
           fill=(*body_col, 255), width=max(2, int(w * 0.006)))
    eye_xy = (hx - head_r * 0.55, hy - head_r * 0.1)
    d.ellipse([eye_xy[0] - 5, eye_xy[1] - 5, eye_xy[0] + 5, eye_xy[1] + 5], fill=(*glow_col, 255))
    layer = _blur(layer, w * 0.006)
    eye_glow = _new_rgba(w, h)
    ImageDraw.Draw(eye_glow).ellipse(
        [eye_xy[0] - 14, eye_xy[1] - 14, eye_xy[0] + 14, eye_xy[1] + 14], fill=(*glow_col, 255))
    eye_glow = _blur(eye_glow, 10)
    layer = _screen(layer, eye_glow)
    alpha = layer.split()[3].point(lambda a: int(a * opacity))
    layer.putalpha(alpha)
    return layer
def _light_rays(w, h, theme, center, n=28, seed=11):
    rng = random.Random(seed)
    layer = _new_rgba(w, h)
    d = ImageDraw.Draw(layer)
    cx, cy = center
    max_len = w * 0.62
    for i in range(n):
        ang = (2 * math.pi / n) * i + rng.uniform(-0.05, 0.05)
        length = max_len * rng.uniform(0.55, 1.0)
        width_ang = rng.uniform(0.012, 0.026)
        a1, a2 = ang - width_ang, ang + width_ang
        p0 = (cx, cy)
        p1 = (cx + math.cos(a1) * length, cy + math.sin(a1) * length)
        p2 = (cx + math.cos(a2) * length, cy + math.sin(a2) * length)
        alpha = rng.randint(30, 70)
        d.polygon([p0, p1, p2], fill=(*theme["accent2"], alpha))
    layer = _blur(layer, w * 0.01)
    return layer
def _placeholder_avatar(size):
    im = Image.new("RGBA", (size, size), (222, 226, 232, 255))
    d = ImageDraw.Draw(im)
    head_r = size * 0.17
    cx, cy = size / 2, size * 0.40
    d.ellipse([cx - head_r, cy - head_r, cx + head_r, cy + head_r], fill=(250, 251, 252, 255))
    body_w, body_h = size * 0.5, size * 0.42
    d.ellipse([cx - body_w / 2, size * 0.62, cx + body_w / 2, size * 0.62 + body_h], fill=(250, 251, 252, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size, size], fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out
def _avatar_circle(avatar_path, size):
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size, size], fill=255)
    av = None
    if avatar_path and os.path.exists(avatar_path):
        try:
            av = Image.open(avatar_path).convert("RGB")
            av = ImageOps.fit(av, (size, size), Image.LANCZOS).convert("RGBA")
        except Exception:
            av = None
    if av is None:
        return _placeholder_avatar(size)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(av, (0, 0), mask)
    return out
def _magic_circle(w, h, theme, center, radius):
    layer = _new_rgba(w, h)
    d = ImageDraw.Draw(layer)
    col = theme["accent"]
    cx, cy = center
    r1, r2 = radius * 1.10, radius * 1.22
    lw = max(2, int(w * 0.0035))
    d.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], outline=(*col, 220), width=lw)
    d.arc([cx - r2, cy - r2, cx + r2, cy + r2], 0, 360, fill=(*col, 130), width=1)
    n_tick = 36
    for i in range(n_tick):
        ang = (2 * math.pi / n_tick) * i
        inner = r2
        outer = r2 + (radius * 0.09 if i % 3 == 0 else radius * 0.045)
        x1, y1 = cx + math.cos(ang) * inner, cy + math.sin(ang) * inner
        x2, y2 = cx + math.cos(ang) * outer, cy + math.sin(ang) * outer
        d.line([(x1, y1), (x2, y2)], fill=(*col, 200 if i % 3 == 0 else 120), width=lw)
    for i in range(4):
        ang = (math.pi / 2) * i - math.pi / 2
        nx, ny = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
        s = radius * 0.045
        d.polygon([(nx, ny - s), (nx + s, ny), (nx, ny + s), (nx - s, ny)], fill=(*col, 255))
    layer_blur = _blur(layer, 2.2)
    return layer_blur
def _avatar_block(w, h, theme, center, avatar_path, size):
    out = _new_rgba(w, h)
    cx, cy = center
    r = size / 2
    halo = _new_rgba(w, h)
    ImageDraw.Draw(halo).ellipse([cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.5],
                                  fill=(*theme["accent2"], 130))
    halo = _blur(halo, r * 0.35)
    out.alpha_composite(halo)
    out.alpha_composite(_magic_circle(w, h, theme, center, r))
    ring = _new_rgba(w, h)
    ImageDraw.Draw(ring).ellipse([cx - r - 5, cy - r - 5, cx + r + 5, cy + r + 5],
                                  outline=(*theme["accent"], 255), width=max(3, int(w * 0.006)))
    ring_glow = _blur(ring, 6)
    out.alpha_composite(ring_glow)
    out.alpha_composite(ring)
    av = _avatar_circle(avatar_path, size)
    out.alpha_composite(av, (int(cx - r), int(cy - r)))
    return out
def _corner_brackets(draw, box, color, length, width, alpha=255):
    x0, y0, x1, y1 = box
    segs = [
        [(x0, y0 + length), (x0, y0), (x0 + length, y0)],
        [(x1 - length, y0), (x1, y0), (x1, y0 + length)],
        [(x0, y1 - length), (x0, y1), (x0 + length, y1)],
        [(x1 - length, y1), (x1, y1), (x1, y1 - length)],
    ]
    for seg in segs:
        draw.line(seg, fill=(*color, alpha), width=width, joint="curve")
def _glass_box(base_img, box, theme, radius=26):
    w, h = base_img.size
    x0, y0, x1, y1 = box
    region = base_img.crop((int(x0), int(y0), int(x1), int(y1))).convert("RGB")
    region = region.filter(ImageFilter.GaussianBlur(14))
    mask = Image.new("L", region.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, region.size[0], region.size[1]], radius=radius, fill=255)
    tint = Image.new("RGB", region.size, (6, 6, 12))
    glass = Image.blend(region, tint, 0.72).convert("RGBA")
    glass.putalpha(mask.point(lambda a: int(a * 0.86)))
    base_img.alpha_composite(glass, (int(x0), int(y0)))
    glow = _new_rgba(w, h)
    ImageDraw.Draw(glow).rounded_rectangle(box, radius=radius, outline=(*theme["accent"], 255),
                                            width=max(3, int(w * 0.005)))
    glow_blur = _blur(glow, 9)
    base_img.paste(_screen(base_img, glow_blur), (0, 0))
    draw = ImageDraw.Draw(base_img)
    draw.rounded_rectangle(box, radius=radius, outline=(*theme["accent"], 230), width=max(2, int(w * 0.0025)))
    _corner_brackets(draw, box, theme["accent"], length=int(w * 0.03), width=max(2, int(w * 0.004)))
def _seal_stamp(base_img, xy, theme, size=54):
    stamp = _new_rgba(size, size)
    d = ImageDraw.Draw(stamp)
    d.rounded_rectangle([2, 2, size - 2, size - 2], radius=8, outline=(*theme["accent"], 200), width=2)
    f = _cjk_font(int(size * 0.56))
    txt = theme["seal"]
    tw, th, top = _text_wh(d, txt, f)
    d.text((size / 2 - tw / 2, size / 2 - th / 2 - top / 2), txt, font=f, fill=(*theme["accent"], 210))
    stamp = stamp.rotate(-8, expand=True, resample=Image.BICUBIC)
    base_img.alpha_composite(stamp, (int(xy[0]), int(xy[1])))
def draw_dotpha_card(data, out_path, avatar_path=None, W=800, H=1050, supersample=2, quality=95):
    theme = _theme(data.get("dao", DEFAULT_DAO))
    SS = max(1, int(supersample))
    w, h = W * SS, H * SS
    center = (w / 2, h * 0.355)
    avatar_size = int(w * 0.34)
    img = _radial_bg(w, h, theme)
    img = _screen(img, _nebula_swirl(w, h, theme, center))
    dragon = _dragon_layer(w, h, theme, center, opacity=random.Random(1).uniform(0.15, 0.30))
    img.alpha_composite(dragon)
    img = _screen(img, _light_rays(w, h, theme, center))
    img = _screen(img, _stars(w, h, theme, count=int(150 * (w / 800))))
    img = img.convert("RGBA")
    f_title = _font("title", int(h * 0.052))
    _glow_text(img, (w / 2, h * 0.028), "ĐỘT PHÁ THÀNH CÔNG", f_title,
               fill=(*theme["accent2"], 255), glow_color=theme["accent"],
               blur=int(h * 0.009), glow_alpha=235, center=True)
    avatar_layer = _avatar_block(w, h, theme, center, avatar_path, avatar_size)
    img.alpha_composite(avatar_layer)
    f_name = _font("bold", int(h * 0.034))
    name_y = center[1] + avatar_size / 2 + h * 0.045
    _glow_text(img, (w / 2, name_y), data.get("name", "Đạo hữu"), f_name,
               fill=(255, 255, 255, 255), glow_color=(255, 255, 255),
               blur=int(h * 0.006), glow_alpha=120, center=True,
               stroke_width=max(2, int(h * 0.0025)), stroke_fill=(20, 20, 26, 255))
    draw = ImageDraw.Draw(img)
    box_w = w * 0.82
    box_x0 = (w - box_w) / 2
    box_y0 = name_y + h * 0.075
    lines_h = h * 0.30
    box = [box_x0, box_y0, box_x0 + box_w, box_y0 + lines_h]
    _glass_box(img, box, theme, radius=int(w * 0.03))
    f_sub  = _font("regular", int(h * 0.023))
    f_tag  = _font("bold", int(h * 0.030))
    f_real = _font("bold", int(h * 0.036))
    cy = box_y0 + lines_h * 0.20
    sub_txt = "Chúc mừng đạo hữu danh vang thiên hạ"
    sw, sh, _ = _text_wh(draw, sub_txt, f_sub)
    draw.text((w / 2 - sw / 2, cy), sub_txt, font=f_sub, fill=(215, 218, 226, 255))
    cy += sh + h * 0.045
    _glow_text(img, (w / 2, cy), "CẢNH GIỚI MỚI", f_tag,
               fill=(*theme["accent2"], 255), glow_color=theme["accent"],
               blur=int(h * 0.006), glow_alpha=230, center=True)
    _, tag_h, _ = _text_wh(draw, "CẢNH GIỚI MỚI", f_tag)
    cy += tag_h + h * 0.05
    new_realm = data.get("new_realm", "")
    _glow_text(img, (w / 2, cy), new_realm, f_real,
               fill=(*theme["accent2"], 255), glow_color=theme["accent"],
               blur=int(h * 0.008), glow_alpha=255, center=True)
    _seal_stamp(img, (box[2] - w * 0.075, box[3] - w * 0.075), theme, size=int(w * 0.062))
    bright = ImageOps.grayscale(img.convert("RGB")).point(lambda p: 255 if p > 190 else 0)
    bloom_src = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bloom_rgb = img.convert("RGB")
    bloom_src.paste(bloom_rgb, (0, 0), bright)
    bloom = _blur(bloom_src, w * 0.01)
    img = _screen(img, bloom)
    final = img.convert("RGB").resize((W, H), Image.LANCZOS)
    final.save(out_path, quality=quality)
    return W, H
if __name__ == "__main__":
    import sys
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    demo = {
        "name": "Khởi Nguyên Đế Hoàng",
        "old_realm": "Văn Khúc Tinh Quân - Cảnh 9",
        "new_realm": "Hạo Nhiên Đại Thánh - Cảnh 4",
    }
    for dao in THEMES:
        demo2 = dict(demo, dao=dao)
        path = os.path.join(outdir, f"demo_{dao}.png")
        draw_dotpha_card(demo2, path, avatar_path=None)
        print("saved", path)