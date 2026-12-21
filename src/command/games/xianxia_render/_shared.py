from __future__ import annotations
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
try:
    from . import config
except ImportError:
    import config
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
COLOR_TEXT_SLATE = (160, 175, 195)
_FONT_CACHE: dict = {}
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
def _font(kind: str, size: int):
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
def _twh(draw: ImageDraw.ImageDraw, txt: str, f) -> tuple:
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
    xy: tuple,
    txt: str,
    f,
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