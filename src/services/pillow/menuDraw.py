from __future__ import annotations
import math
import os
import textwrap
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Optional, Dict, Tuple
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
GRID_COLS = 4
MAX_ROWS_PER_PAGE = 3
MAX_PER_PAGE = GRID_COLS * MAX_ROWS_PER_PAGE
SUPERSAMPLE = 1
_LOW_MEM = bool(os.environ.get("RENDER") or os.environ.get("LOW_MEM_MODE") == "1")
try:
    _MENU_SCALE = float(os.environ.get("MENU_SCALE", "0.5"))
except Exception:
    _MENU_SCALE = 0.5
_MENU_SCALE = max(0.35, min(1.0, _MENU_SCALE))
_FONT_CACHE: Dict = {}
_FONT_FILE_CACHE: Dict[str, Optional[str]] = {}
_MASK_CACHE: "OrderedDict[tuple, Image.Image]" = OrderedDict()
_BORDER_CACHE: "OrderedDict[tuple, Image.Image]" = OrderedDict()
_SHADOW_CACHE: "OrderedDict[tuple, Image.Image]" = OrderedDict()
_BG_CANVAS_CACHE: "OrderedDict[tuple, tuple[Image.Image, Image.Image]]" = OrderedDict()
_MASK_CACHE_MAX = 32
_BORDER_CACHE_MAX = 32
_SHADOW_CACHE_MAX = 32
_BG_CACHE_MAX = 8
_WARNED_FALLBACK = False


def _lru_get(cache: OrderedDict, key: tuple):
    val = cache.get(key)
    if val is not None:
        cache.move_to_end(key)
    return val


def _lru_set(cache: OrderedDict, key: tuple, value, max_len: int) -> None:
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > max_len:
        cache.popitem(last=False)


def _fast_blur(img: Image.Image, radius: float) -> Image.Image:
    if radius <= 0.1:
        return img
    if radius >= 6:
        scale = min(4, max(2, int(radius // 5)))
        w, h = img.size
        sw, sh = max(1, w // scale), max(1, h // scale)
        small = img.resize((sw, sh), Image.BILINEAR)
        small = small.filter(ImageFilter.GaussianBlur(radius=max(0.5, radius / scale)))
        return small.resize((w, h), Image.BILINEAR)
    return img.filter(ImageFilter.GaussianBlur(radius=radius))
def _project_root() -> str:
    here = os.path.abspath(os.path.dirname(__file__))
    cur = here
    for _ in range(8):
        if os.path.exists(os.path.join(cur, "main.py")) or os.path.exists(os.path.join(cur, "start.sh")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    guess = os.path.abspath(os.path.join(here, "..", "..", ".."))
    return guess if os.path.isdir(guess) else os.getcwd()
_PROJECT_ROOT = _project_root()
_BUNDLED_FONT_DIRS = [
    os.path.join(_PROJECT_ROOT, "data", "assets", "fonts"),
    os.path.join(_PROJECT_ROOT, "assets", "font"),
    os.path.join(_PROJECT_ROOT, "assets", "font", "cache"),
    os.path.join(_PROJECT_ROOT, "modules", "cache", "font"),
    os.path.join(_PROJECT_ROOT, "src", "command", "chat_bot", "cache", "font"),
]
_SYSTEM_FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/google-fonts",
    "/data/data/com.termux/files/usr/share/fonts/truetype",
    "/system/fonts",
    "/usr/share/fonts/truetype",
]
_BG_IMAGE_FILENAMES = [
    "menu_bg.jpg", "menu_bg.jpeg", "menu_bg.png",
    "background.jpg", "background.jpeg", "background.png",
    "bg.jpg", "bg.jpeg", "bg.png",
]
_BG_IMAGE_CACHE: Dict[str, Optional[str]] = {}
def _cover_image_to_size(photo: Image.Image, w: int, h: int, resample=Image.BILINEAR) -> Image.Image:
    ow, oh = photo.size
    scale = max(w / max(ow, 1), h / max(oh, 1))
    new_w, new_h = max(1, round(ow * scale)), max(1, round(oh * scale))
    resized = photo.resize((new_w, new_h), resample)
    left = (new_w - w) // 2
    top = (new_h - h) // 2
    return resized.crop((left, top, left + w, top + h))
def _find_local_bg_image_path() -> Optional[str]:
    try:
        from src.services.pillow.globalBg import get_global_bg_path
        gbg = get_global_bg_path()
        if gbg:
            return gbg
    except Exception:
        pass
    here = os.path.abspath(os.path.dirname(__file__))
    for name in _BG_IMAGE_FILENAMES:
        p = os.path.join(here, name)
        if os.path.exists(p):
            return p
    return None
def _find_font_file(*name_fragments: str, dirs: Optional[list] = None) -> Optional[str]:
    cache_key = "|".join(name_fragments) + "::" + "|".join(dirs or [])
    if cache_key in _FONT_FILE_CACHE:
        return _FONT_FILE_CACHE[cache_key]
    result = None
    for base_dir in (dirs or []):
        if not os.path.isdir(base_dir):
            continue
        try:
            for fname in os.listdir(base_dir):
                if not fname.lower().endswith((".ttf", ".otf")):
                    continue
                low = fname.lower()
                if any(frag.lower() in low for frag in name_fragments):
                    result = os.path.join(base_dir, fname)
                    break
        except Exception:
            continue
        if result:
            break
    _FONT_FILE_CACHE[cache_key] = result
    return result
def _font(path: Optional[str], size: int) -> ImageFont.FreeTypeFont:
    global _WARNED_FALLBACK
    cache_key = (path, size)
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]
    if path and os.path.exists(path):
        try:
            font = ImageFont.truetype(path, size)
            _FONT_CACHE[cache_key] = font
            return font
        except Exception:
            pass
    if not _WARNED_FALLBACK:
        _WARNED_FALLBACK = True
        print(f"⚠️  [menuDraw] Không load được font '{path}'. "
              f"Chữ tiếng Việt có thể mất dấu. Kiểm tra lại file font trong "
              f"{_BUNDLED_FONT_DIRS[0]}")
    font = ImageFont.load_default()
    _FONT_CACHE[cache_key] = font
    return font
try:
    from functions.services.artistcore.font.fontLibs import FontLib
    _FONTLIB_OK = True
    if os.getenv("FONT_DEBUG", "") not in ("", "0", "false", "False"):
        print("[menuDraw][DEBUG] import FontLib OK — từ "
              "functions.services.artistcore.font.fontLibs")
except Exception as e:
    FontLib = None
    _FONTLIB_OK = False
    if os.getenv("FONT_DEBUG", "") not in ("", "0", "false", "False"):
        print(f"[menuDraw][DEBUG] IMPORT FontLib THẤT BẠI: {type(e).__name__}: {e} — "
              f"kiểm tra lại đường dẫn functions/services/artistcore/font/fontLibs.py "
              f"và functions/services/artistcore/font/skelly.py có tồn tại đúng chỗ chưa "
              f"(và các thư mục __init__.py rỗng theo docstring info.py). "
              f"Đây là nguyên nhân PHỔ BIẾN NHẤT khiến font Darley-Sans không bao giờ "
              f"load được trên Termux nếu thư mục bị thiếu/đặt sai chỗ.")
def _darley_path(size_hint: int = 64) -> Optional[str]:
    if not _FONTLIB_OK:
        return None
    try:
        p = FontLib.GetPath("Darley-sans.otf")
        if p:
            return str(p)
    except Exception:
        pass
    return None
_DARLEY_PATH = _darley_path()
_ASCII_FONT_CACHE: Dict[int, "ImageFont.FreeTypeFont"] = {}
def _ascii_font(size: int) -> "ImageFont.FreeTypeFont":
    if size in _ASCII_FONT_CACHE:
        return _ASCII_FONT_CACHE[size]
    size = int(size)
    _dbg_on = os.getenv("FONT_DEBUG", "") not in ("", "0", "false", "False")
    font = None
    if _FONTLIB_OK:
        try:
            candidate = FontLib.Load("Darley-sans.otf", size)
            if isinstance(candidate, ImageFont.FreeTypeFont) and getattr(candidate, "size", None) == size:
                font = candidate
                if _dbg_on:
                    fpath = getattr(candidate, "path", None)
                    print(f"[menuDraw][DEBUG] _ascii_font({size}) -> THÀNH CÔNG, "
                          f"dùng Darley-Sans thật (path={fpath})")
            else:
                print(f"[menuDraw] FontLib.Load('Darley-sans.otf', {size}) âm thầm "
                      f"fallback về bitmap default (size trả về={getattr(candidate, 'size', None)}, "
                      f"khác {size} yêu cầu) -> tải font Darley-Sans thất bại, dùng Be Vietnam Pro thay thế.")
        except Exception as e:
            print(f"[menuDraw] FontLib.Load('Darley-sans.otf', {size}) lỗi: {e}")
            font = None
    elif _dbg_on:
        print(f"[menuDraw][DEBUG] _ascii_font({size}) -> _FONTLIB_OK=False "
              f"(import FontLib đã thất bại từ đầu, xem log phía trên) -> "
              f"dùng thẳng FONT_ASCII_BOLD (Be Vietnam Pro), KHÔNG thử Darley-Sans")
    if font is None:
        if _dbg_on:
            print(f"[menuDraw][DEBUG] _ascii_font({size}) -> FALLBACK, dùng "
                  f"FONT_ASCII_BOLD={FONT_ASCII_BOLD}")
        font = _font(FONT_ASCII_BOLD, size)
    _ASCII_FONT_CACHE[size] = font
    return font
_VI_BOLD_PATH = (
    _find_font_file("bevietnampro-bold", "bevietnam-bold", dirs=_BUNDLED_FONT_DIRS)
    or _find_font_file("dejavusans-bold", dirs=_SYSTEM_FONT_DIRS)
)
_VI_MEDIUM_PATH = (
    _find_font_file("bevietnampro-medium", "bevietnam-medium", dirs=_BUNDLED_FONT_DIRS)
)
_VI_REG_PATH = (
    _find_font_file("bevietnampro-regular", "bevietnam-regular", dirs=_BUNDLED_FONT_DIRS)
    or _VI_MEDIUM_PATH
    or _find_font_file("dejavusans", dirs=_SYSTEM_FONT_DIRS)
)
FONT_BOLD = _VI_BOLD_PATH
FONT_SEMI = FONT_BOLD
FONT_REG = _VI_REG_PATH or FONT_BOLD
FONT_LIGHT = FONT_REG
FONT_ASCII_BOLD = _DARLEY_PATH or FONT_BOLD
FONT_ASCII_REG = _DARLEY_PATH or FONT_REG
FONT_BADGE = FONT_ASCII_REG or FONT_ASCII_BOLD
@dataclass(frozen=True)
class Blob:
    dx: float
    dy: float
    r: float
    color: tuple
@dataclass(frozen=True)
class MenuTheme:
    name: str
    gradient_stops: tuple
    blobs: tuple
    title_color: tuple = (255, 255, 255, 255)
    subtitle_color: tuple = (255, 255, 255, 168)
    card_tint: tuple = (0, 0, 0, 8)
    card_tint_top: tuple = (255, 255, 255, 5)
    card_border: tuple = (255, 255, 255, 55)
    name_color: tuple = (255, 255, 255, 255)
    desc_color: tuple = (255, 255, 255, 168)
    footer_color: tuple = (255, 255, 255, 130)
    shadow_alpha: int = 30
    shadow_blur: int = 22
THEMES: list[MenuTheme] = [
    MenuTheme(
        name="purple_black",
        gradient_stops=(
            (0.00, (16, 13, 26)),
            (0.38, (30, 22, 46)),
            (0.68, (46, 32, 68)),
            (1.00, (70, 46, 96)),
        ),
        blobs=(
            Blob(0.16, 0.08, 0.26, (70, 60, 130)),
            Blob(0.86, 0.18, 0.24, (120, 70, 150)),
            Blob(0.55, 0.95, 0.30, (90, 55, 110)),
        ),
        card_tint=(0, 0, 0, 9),
        card_tint_top=(255, 255, 255, 6),
        card_border=(255, 255, 255, 58),
        shadow_alpha=50,
        shadow_blur=30,
    ),
    MenuTheme(
        name="purple_pink",
        gradient_stops=(
            (0.00, (54, 34, 84)),
            (0.45, (100, 46, 118)),
            (0.78, (152, 62, 122)),
            (1.00, (188, 96, 124)),
        ),
        blobs=(
            Blob(0.12, 0.12, 0.28, (190, 90, 200)),
            Blob(0.90, 0.24, 0.30, (240, 120, 150)),
            Blob(0.50, 0.95, 0.32, (245, 160, 145)),
        ),
    ),
    MenuTheme(
        name="teal_cyan",
        gradient_stops=(
            (0.00, (24, 56, 68)),
            (0.45, (26, 84, 98)),
            (0.78, (34, 118, 126)),
            (1.00, (78, 168, 168)),
        ),
        blobs=(
            Blob(0.12, 0.10, 0.28, (40, 170, 190)),
            Blob(0.88, 0.22, 0.28, (60, 210, 200)),
            Blob(0.52, 0.95, 0.32, (120, 220, 205)),
        ),
    ),
    MenuTheme(
        name="orange_pink",
        gradient_stops=(
            (0.00, (74, 38, 52)),
            (0.42, (134, 54, 64)),
            (0.75, (190, 86, 78)),
            (1.00, (216, 132, 112)),
        ),
        blobs=(
            Blob(0.14, 0.10, 0.30, (255, 130, 90)),
            Blob(0.88, 0.20, 0.26, (255, 100, 130)),
            Blob(0.52, 0.94, 0.34, (250, 180, 130)),
        ),
    ),
    MenuTheme(
        name="grey_blue",
        gradient_stops=(
            (0.00, (44, 46, 56)),
            (0.45, (56, 64, 86)),
            (0.78, (66, 92, 126)),
            (1.00, (98, 132, 164)),
        ),
        blobs=(
            Blob(0.12, 0.10, 0.28, (90, 120, 170)),
            Blob(0.88, 0.22, 0.28, (110, 150, 190)),
            Blob(0.52, 0.95, 0.32, (140, 180, 210)),
        ),
    ),
    MenuTheme(
        name="black_red",
        gradient_stops=(
            (0.00, (38, 30, 36)),
            (0.45, (76, 34, 42)),
            (0.78, (130, 44, 48)),
            (1.00, (172, 74, 64)),
        ),
        blobs=(
            Blob(0.14, 0.10, 0.30, (200, 60, 60)),
            Blob(0.88, 0.20, 0.26, (150, 40, 60)),
            Blob(0.52, 0.94, 0.34, (220, 110, 90)),
        ),
    ),
]
def theme_for_page(page: int) -> MenuTheme:
    return THEMES[(page - 1) % len(THEMES)]
import colorsys as _colorsys
def _deepen(color: tuple, sat_mult: float = 1.06, val_mult: float = 0.97) -> tuple:
    r, g, b = (c / 255.0 for c in color)
    h, s, v = _colorsys.rgb_to_hsv(r, g, b)
    s = min(1.0, s * sat_mult)
    v = max(0.0, v * val_mult)
    r2, g2, b2 = _colorsys.hsv_to_rgb(h, s, v)
    return (int(round(r2 * 255)), int(round(g2 * 255)), int(round(b2 * 255)))
def _deepen_theme(theme: "MenuTheme") -> "MenuTheme":
    import dataclasses
    new_stops = tuple((t, _deepen(c)) for t, c in theme.gradient_stops)
    new_blobs = tuple(dataclasses.replace(b, color=_deepen(b.color, sat_mult=1.05, val_mult=0.97)) for b in theme.blobs)
    return dataclasses.replace(theme, gradient_stops=new_stops, blobs=new_blobs)
THEMES = [_deepen_theme(t) for t in THEMES]
BADGE_BY_LEVEL = {
    0: ("USER", (125, 211, 252, 255)),
    1: ("ADMIN", (251, 146, 60, 255)),
    2: ("OWNER", (248, 113, 113, 255)),
    3: ("VIP", (192, 132, 252, 255)),
    4: ("DEV", (74, 222, 128, 255)),
    5: ("SUPER", (244, 114, 182, 255)),
}
BADGE_HIGH = ("HIGH", (248, 113, 113, 255))
def badge_for_item(item: dict) -> tuple:
    explicit = item.get("badge")
    if explicit:
        label = str(explicit).upper()
        for lvl, (lbl, color) in BADGE_BY_LEVEL.items():
            if lbl == label:
                return lbl, color
        if label == "HIGH":
            return BADGE_HIGH
        return label, (255, 255, 255, 255)
    level = int(item.get("permission", 0) or 0)
    if level <= 0:
        return BADGE_BY_LEVEL[0]
    if level >= 2:
        return BADGE_HIGH
    return BADGE_BY_LEVEL.get(level, BADGE_HIGH)
def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t
def _lerp_color(c1: tuple, c2: tuple, t: float) -> tuple:
    return tuple(int(round(_lerp(c1[i], c2[i], t))) for i in range(3))
def _vertical_gradient(size: tuple[int, int], stops: tuple) -> Image.Image:
    w, h = size
    grad = Image.new("RGB", (1, h), (0, 0, 0))
    px = grad.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1 or i == len(stops) - 2:
                local_t = 0 if t1 == t0 else (t - t0) / (t1 - t0)
                local_t = min(max(local_t, 0.0), 1.0)
                px[0, y] = _lerp_color(c0, c1, local_t)
                break
    return grad.resize((w, h))
def _radial_blob(radius: int, color: tuple, blur: int) -> Image.Image:
    pad = int(blur * 2.2) + 4
    d = radius * 2 + pad * 2
    im = Image.new("RGBA", (d, d), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse((pad, pad, pad + radius * 2, pad + radius * 2), fill=color)
    im = im.filter(ImageFilter.GaussianBlur(blur))
    return im, pad
def _rounded_mask(size: tuple[int, int], radius: int, aa: int = 2) -> Image.Image:
    w, h = size
    key = (w, h, int(radius), int(aa))
    cached = _lru_get(_MASK_CACHE, key)
    if cached is not None:
        return cached
    aa_eff = max(1, int(aa))
    big = Image.new("L", (max(1, w * aa_eff), max(1, h * aa_eff)), 0)
    dr = ImageDraw.Draw(big)
    dr.rounded_rectangle((0, 0, w * aa_eff - 1, h * aa_eff - 1), radius=radius * aa_eff, fill=255)
    mask = big if aa_eff == 1 else big.resize((w, h), Image.BILINEAR)
    _lru_set(_MASK_CACHE, key, mask, _MASK_CACHE_MAX)
    return mask
def _smooth_rounded_border(size: tuple[int, int], radius: int, outline_color: tuple,
                            width: int, aa: int = 2) -> Image.Image:
    w, h = size
    col_key = tuple(int(c) for c in outline_color)
    key = (w, h, int(radius), col_key, int(width), int(aa))
    cached = _lru_get(_BORDER_CACHE, key)
    if cached is not None:
        return cached
    aa_eff = max(1, int(aa))
    bw, bh = max(1, w * aa_eff), max(1, h * aa_eff)
    big = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    big_width = max(1, int(round(width * aa_eff)))
    ImageDraw.Draw(big).rounded_rectangle(
        (big_width / 2, big_width / 2, bw - 1 - big_width / 2, bh - 1 - big_width / 2),
        radius=max(0, radius * aa_eff - big_width // 2), outline=outline_color, width=big_width,
    )
    img = big if aa_eff == 1 else big.resize((w, h), Image.BILINEAR)
    _lru_set(_BORDER_CACHE, key, img, _BORDER_CACHE_MAX)
    return img
def _asym_rounded_mask(size: tuple[int, int], r_sharp_corner: int, r_round: int) -> Image.Image:
    w, h = size
    mask = Image.new("L", (w, h), 255)
    dr = ImageDraw.Draw(mask)
    def _cut_corner(cx0, cy0, cx1, cy1, r, start, end):
        if r <= 0:
            return
        dr.rectangle((cx0, cy0, cx1, cy1), fill=0)
        if start == 180:
            bbox = (cx0, cy0, cx0 + 2 * r, cy0 + 2 * r)
        elif start == 270:
            bbox = (cx1 - 2 * r, cy0, cx1, cy0 + 2 * r)
        elif start == 0:
            bbox = (cx1 - 2 * r, cy1 - 2 * r, cx1, cy1)
        else:
            bbox = (cx0, cy1 - 2 * r, cx0 + 2 * r, cy1)
        dr.pieslice(bbox, start=start, end=end, fill=255)
    r = r_sharp_corner
    if r > 0:
        _cut_corner(0, 0, r, r, r, 180, 270)
    r = r_round
    _cut_corner(w - r, 0, w, r, r, 270, 360)
    r = r_sharp_corner
    if r > 0:
        _cut_corner(w - r, h - r, w, h, r, 0, 90)
    r = r_round
    _cut_corner(0, h - r, r, h, r, 90, 180)
    return mask
def _asym_rounded_border(size: tuple[int, int], r_sharp_corner: int,
                          r_round: int, width: int) -> Image.Image:
    w, h = size
    outer = _asym_rounded_mask((w, h), r_sharp_corner, r_round)
    inner_size = (max(w - width * 2, 1), max(h - width * 2, 1))
    inner = _asym_rounded_mask(inner_size, max(r_sharp_corner - width, 0),
                                max(r_round - width, 0))
    inner_full = Image.new("L", (w, h), 0)
    inner_full.paste(inner, (width, width))
    ring = ImageChops.subtract(outer, inner_full)
    return ring
def _rounded_rect_alpha(size: tuple[int, int], radius: int, fill: tuple) -> Image.Image:
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=fill)
    return im
def _text_wrap(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    if not text:
        return []
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if font.getlength(trial) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines
@dataclass
class MenuConfig:
    width: int = 3360
    row_card_h: int = 354
    col_gap: int = 42
    row_gap: int = 58
    margin_x: int = 58
    header_top_pad: int = 86
    header_h: int = 252
    footer_h: int = 72
    bottom_margin: int = 53
    card_radius: int = 48
    card_pad: int = 50
    title_size: int = 170
    subtitle_size: int = 56
    name_size: int = 86
    desc_size: int = 42
    badge_size: int = 40
    blur_bg_for_glass: int = 3


def _scaled_menu_config(scale: float) -> MenuConfig:
    base = MenuConfig()
    if abs(scale - 1.0) < 1e-3:
        return base
    kwargs = {}
    for k, v in base.__dict__.items():
        if k == "blur_bg_for_glass":
            kwargs[k] = max(2, int(round(v)))
        elif isinstance(v, int):
            kwargs[k] = max(1, int(round(v * scale)))
        else:
            kwargs[k] = v
    return MenuConfig(**kwargs)


class MenuRenderer:
    def __init__(self, theme: MenuTheme, config: Optional[MenuConfig] = None,
                 custom_bg_path: Optional[str] = None):
        self.theme = theme
        self.cfg = config or _scaled_menu_config(_MENU_SCALE)
        self.ss = SUPERSAMPLE
        self.scale = _MENU_SCALE if config is None else (self.cfg.width / 3360.0)
        self.custom_bg_path = custom_bg_path
    def compute_size(self, n_items: int) -> tuple[int, int]:
        cfg = self.cfg
        rows = max(1, math.ceil(n_items / GRID_COLS))
        rows = min(rows, MAX_ROWS_PER_PAGE)
        grid_h = rows * cfg.row_card_h + (rows - 1) * cfg.row_gap
        height = cfg.header_top_pad + cfg.header_h + grid_h + cfg.bottom_margin
        return cfg.width, height
    def _build_bg_and_blurred(self, size: tuple[int, int], blur_r: float) -> tuple[Image.Image, Image.Image]:
        w, h = size
        theme = self.theme
        bg_path = self.custom_bg_path or _find_local_bg_image_path()
        bg_mtime = 0.0
        if bg_path and os.path.exists(bg_path):
            try:
                bg_mtime = os.path.getmtime(bg_path)
            except OSError:
                bg_mtime = 0.0
        else:
            bg_path = ""
        cache_key = (theme.name, w, h, bg_path, bg_mtime, int(round(blur_r)))
        cached = _lru_get(_BG_CANVAS_CACHE, cache_key)
        if cached is not None:
            return cached[0].copy(), cached[1]
        canvas = None
        if bg_path:
            try:
                with Image.open(bg_path) as raw:
                    photo = raw.convert("RGB")
                photo = _cover_image_to_size(photo, w, h, resample=Image.BILINEAR)
                bw, bh = max(64, w // 2), max(64, h // 2)
                small = photo.resize((bw, bh), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius=2.0))
                photo = small.resize((w, h), Image.BILINEAR)
                sw, sh = max(48, w // 4), max(48, h // 4)
                yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
                X = xx / max(sw - 1, 1)
                Y = yy / max(sh - 1, 1)
                cx0, cy0 = 0.5, 0.42
                dist_v = ((X - cx0) * 1.05) ** 2 + ((Y - cy0) * 1.15) ** 2
                vign_s = np.clip(dist_v * 0.30 + 0.34, 0.0, 0.65).astype(np.float32)
                vign_rgb = np.clip((1.0 - vign_s) * 255.0, 0, 255).astype(np.uint8)
                vign_img = Image.fromarray(vign_rgb, mode="L").resize((w, h), Image.BILINEAR).convert("RGB")
                dark_rgb = Image.new("RGB", (w, h), (6, 6, 12))
                inv_mask = ImageOps.invert(vign_img.convert("L"))
                photo.paste(dark_rgb, (0, 0), inv_mask)
                canvas = photo.convert("RGBA")
            except Exception:
                canvas = None
        if canvas is None:
            sw, sh = max(64, w // 4), max(64, h // 4)
            yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
            X = xx / max(sw - 1, 1)
            Y = yy / max(sh - 1, 1)
            t = np.clip(X, 0.0, 1.0)
            stops = theme.gradient_stops
            out = np.zeros((sh, sw, 3), dtype=np.float32)
            for i in range(len(stops) - 1):
                t0, c0 = stops[i]
                t1, c1 = stops[i + 1]
                c0 = np.array(c0, dtype=np.float32)
                c1 = np.array(c1, dtype=np.float32)
                seg = (t >= t0) & (t <= t1 if i == len(stops) - 2 else t < t1)
                local_t = np.clip((t[seg] - t0) / max(t1 - t0, 1e-6), 0.0, 1.0)
                local_t = local_t * local_t * (3 - 2 * local_t)
                out[seg] = c0[None, :] + (c1 - c0)[None, :] * local_t[:, None]
            for blob in theme.blobs:
                cx, cy = blob.dx * sw, blob.dy * sh
                r = blob.r * sw
                dist2 = ((xx - cx) / max(r, 1e-3)) ** 2 + ((yy - cy) / max(r, 1e-3)) ** 2
                falloff = np.exp(-dist2 * 1.15).astype(np.float32)
                strength = 0.34
                color = np.array(blob.color, dtype=np.float32)
                add = falloff[:, :, None] * strength
                out = out + (color[None, None, :] - out) * add
            cx0, cy0 = 0.5, 0.42
            dist_v = ((X - cx0) * 1.05) ** 2 + ((Y - cy0) * 1.15) ** 2
            vign = np.clip(dist_v * 0.30, 0.0, 0.30).astype(np.float32)
            dark = np.array((8, 7, 18), dtype=np.float32)
            out = out + (dark[None, None, :] - out) * vign[:, :, None]
            out = np.clip(out, 0, 255).astype(np.uint8)
            small_rgb = Image.fromarray(out, mode="RGB")
            canvas = small_rgb.resize((w, h), Image.BILINEAR).convert("RGBA")
        bw, bh = max(64, w // 2), max(64, h // 2)
        blur_small = canvas.convert("RGB").resize((bw, bh), Image.BILINEAR).filter(
            ImageFilter.GaussianBlur(radius=max(1.0, float(blur_r) / 2.0))
        )
        blurred_bg = blur_small.resize((w, h), Image.BILINEAR).convert("RGBA")
        _lru_set(_BG_CANVAS_CACHE, cache_key, (canvas, blurred_bg), _BG_CACHE_MAX)
        return canvas.copy(), blurred_bg
    def draw_background(self, size: tuple[int, int]) -> Image.Image:
        canvas, _ = self._build_bg_and_blurred(size, self.cfg.blur_bg_for_glass)
        return canvas
    def draw_header(self, canvas: Image.Image, title: str, subtitle: str, top_y: int) -> int:
        w = canvas.width
        draw = ImageDraw.Draw(canvas)
        title_font = _ascii_font(self.cfg.title_size)
        sub_font = _ascii_font(self.cfg.subtitle_size)
        title = title.upper()
        tw = draw.textlength(title, font=title_font)
        size = self.cfg.title_size
        min_title = max(20, int(round(40 * self.scale)))
        step = max(2, int(round(4 * self.scale)))
        while tw > w * 0.86 and size > min_title:
            size -= step
            title_font = _ascii_font(size)
            tw = draw.textlength(title, font=title_font)
        tx = (w - tw) / 2
        off_x = max(1, int(round(2 * self.scale)))
        off_y = max(2, int(round(4 * self.scale)))
        draw.text((tx + off_x, top_y + off_y), title, font=title_font, fill=(0, 0, 0, 60))
        draw.text((tx, top_y), title, font=title_font, fill=self.theme.title_color,
                   stroke_width=max(1, int(round(2 * self.ss * self.scale))), stroke_fill=self.theme.title_color)
        sub_y = top_y + size + max(8, int(round(18 * self.scale)))
        sw = draw.textlength(subtitle, font=sub_font)
        draw.text(((w - sw) / 2, sub_y), subtitle, font=sub_font, fill=self.theme.subtitle_color)
        return sub_y + self.cfg.subtitle_size + max(18, int(round(40 * self.scale)))
    def draw_page_badge(self, canvas: Image.Image, blurred_bg: Image.Image, page: int, top_y: int) -> None:
        w = canvas.width
        cfg = self.cfg
        font_size = int(cfg.title_size * 0.88)
        font = _ascii_font(font_size)
        text = f"{page:02d}"
        draw = ImageDraw.Draw(canvas)
        tw = draw.textlength(text, font=font)
        pad_x = int(font_size * 0.42)
        pad_y = int(font_size * 0.28)
        box_h = font_size + pad_y * 2
        box_w = max(box_h, int(tw) + pad_x * 2)
        x1 = w - cfg.margin_x
        x0 = x1 - box_w
        y0 = max(10, int(top_y * 0.14))
        r_round = box_h // 2
        bmask = _rounded_mask((box_w, box_h), r_round)
        region = blurred_bg.crop((x0, y0, x0 + box_w, y0 + box_h)).convert("RGBA")
        canvas.paste(region, (x0, y0), bmask)
        ring_w = max(1, int(round(2 * self.ss * self.scale)))
        border_img = _smooth_rounded_border((box_w, box_h), r_round, (255, 255, 255, 90), ring_w)
        canvas.alpha_composite(border_img, (x0, y0))
        tx = x0 + (box_w - tw) / 2
        ty = y0 + pad_y - max(1, int(round(1 * self.ss * self.scale)))
        draw.text((tx + 1, ty + 2), text, font=font, fill=(0, 0, 0, 40))
        draw.text((tx, ty), text, font=font, fill=(215, 215, 210, 195),
                   stroke_width=max(1, int(round(3 * self.ss * self.scale))), stroke_fill=(215, 215, 210, 195))
    def draw_card(
        self,
        canvas: Image.Image,
        blurred_bg: Image.Image,
        box: tuple[int, int, int, int],
        name: str,
        description: str,
        badge: tuple,
    ) -> None:
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        cfg = self.cfg
        r_round = cfg.card_radius
        blur_rad = max(2, int(round(self.theme.shadow_blur * self.ss * self.scale)))
        shadow_key = (w, h, r_round, int(self.theme.shadow_alpha), blur_rad)
        shadow = _lru_get(_SHADOW_CACHE, shadow_key)
        if shadow is None:
            shadow_mask = _rounded_mask((w, h), r_round)
            shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            shadow.paste((0, 0, 0, self.theme.shadow_alpha), (0, 0), shadow_mask)
            shadow = _fast_blur(shadow, blur_rad)
            _lru_set(_SHADOW_CACHE, shadow_key, shadow, _SHADOW_CACHE_MAX)
        canvas.alpha_composite(shadow, (x0, y0 + max(3, int(round(9 * self.ss * self.scale)))))
        glass = blurred_bg.crop((x0, y0, x1, y1)).convert("RGBA")
        tint_rgba = self.theme.card_tint_top
        tgrad = Image.new("RGBA", (w, h), tint_rgba)
        card_rgba = Image.alpha_composite(glass, tgrad)
        mask = _rounded_mask((w, h), r_round)
        canvas.paste(card_rgba, (x0, y0), mask)
        border_w = max(1, int(round(2 * self.ss * self.scale)))
        border = _smooth_rounded_border((w, h), r_round, self.theme.card_border, border_w)
        canvas.alpha_composite(border, (x0, y0))
        draw = ImageDraw.Draw(canvas)
        pad = cfg.card_pad
        name_font = _ascii_font(cfg.name_size)
        desc_font = _ascii_font(cfg.desc_size)
        draw.text((x0 + pad, y0 + pad), name, font=name_font, fill=self.theme.name_color,
                   stroke_width=max(1, int(round(1.4 * self.ss * self.scale))), stroke_fill=self.theme.name_color)
        desc_max_w = w - pad * 2
        lines = _text_wrap(description, desc_font, desc_max_w)[:3]
        ly = y0 + pad + cfg.name_size + max(6, int(round(16 * self.scale)))
        line_gap = int(cfg.desc_size * 1.55)
        for line in lines:
            draw.text((x0 + pad, ly), line, font=desc_font, fill=self.theme.desc_color)
            ly += line_gap
        label, color = badge
        badge_font = _ascii_font(cfg.badge_size)
        bw = draw.textlength(label, font=badge_font)
        bpad_x, bpad_y = int(cfg.badge_size * 0.62), int(cfg.badge_size * 0.30)
        bx1 = x0 + w - int(cfg.card_pad * 0.7)
        bx0 = bx1 - int(bw) - bpad_x * 2
        by1 = y0 + h - int(cfg.card_pad * 0.7)
        by0 = by1 - cfg.badge_size - bpad_y * 2
        bbw, bbh = bx1 - bx0, by1 - by0
        brad = bbh // 2
        glass_badge = blurred_bg.crop((bx0, by0, bx1, by1)).convert("RGBA")
        pill_mask = _rounded_mask((bbw, bbh), brad, aa=1)
        canvas.paste(glass_badge, (bx0, by0), pill_mask)
        border_layer = _smooth_rounded_border((bbw, bbh), brad, (*color[:3], 190),
                                               max(1, int(round(1.5 * self.ss * self.scale))))
        canvas.alpha_composite(border_layer, (bx0, by0))
        draw = ImageDraw.Draw(canvas)
        draw.text((bx0 + bpad_x, by0 + bpad_y - max(0, int(round(1 * self.ss * self.scale)))), label, font=badge_font, fill=color)
    def draw_footer(self, canvas: Image.Image, prefix: str, page: int, total_page: int, y: int) -> None:
        w = canvas.width
        draw = ImageDraw.Draw(canvas)
        font = _ascii_font(max(12, int(round(26 * self.scale))))
        text = f"Gõ {prefix}help <lệnh> để xem chi tiết   •   Trang {page}/{total_page}"
        tw = draw.textlength(text, font=font)
        draw.text(((w - tw) / 2, y), text, font=font, fill=self.theme.footer_color)
    def render(
        self,
        items: list[dict],
        title: str,
        subtitle: str,
        prefix: str,
        page: int,
        total_page: int,
    ) -> Image.Image:
        cfg = self.cfg
        base_w, base_h = self.compute_size(len(items))
        ss = self.ss
        W, H = base_w * ss, base_h * ss
        scfg = cfg if ss == 1 else MenuConfig(**{**cfg.__dict__, **{
            k: v * ss if isinstance(v, int) else v for k, v in cfg.__dict__.items()
        }})
        self.cfg = scfg
        canvas, blurred_bg = self._build_bg_and_blurred((W, H), scfg.blur_bg_for_glass)
        cursor_y = scfg.header_top_pad
        header_start_y = cursor_y
        cursor_y = self.draw_header(canvas, title, subtitle, cursor_y)
        self.draw_page_badge(canvas, blurred_bg, page, header_start_y)
        n = len(items)
        cols = GRID_COLS
        grid_x0 = scfg.margin_x
        grid_w = W - scfg.margin_x * 2
        card_w = (grid_w - (cols - 1) * scfg.col_gap) // cols
        for idx, item in enumerate(items):
            r, c = divmod(idx, cols)
            x0 = grid_x0 + c * (card_w + scfg.col_gap)
            y0 = cursor_y + r * (scfg.row_card_h + scfg.row_gap)
            x1 = x0 + card_w
            y1 = y0 + scfg.row_card_h
            name = f"{prefix}{item['name']}"
            desc = item.get("description", "")
            badge = badge_for_item(item)
            self.draw_card(canvas, blurred_bg, (int(x0), int(y0), int(x1), int(y1)), name, desc, badge)
        self.cfg = cfg
        final = canvas.convert("RGB")
        if final.size != (base_w, base_h):
            final = final.resize((base_w, base_h), Image.BILINEAR)
        return final
def draw_menu(
    items: list[dict],
    out_path: str,
    page: int = 1,
    total_page: int = 1,
    prefix: str = ".",
    user_level: int = 0,
    bot_name: str = "BOT",
    bg_url: Optional[str] = None,
    bg_image_path: Optional[str] = None,
) -> tuple[int, int]:
    theme = theme_for_page(page)
    renderer = MenuRenderer(theme, custom_bg_path=bg_image_path)
    title = bot_name or "BOT"
    subtitle = "Danh sách lệnh"
    img = renderer.render(
        items=items,
        title=title,
        subtitle=subtitle,
        prefix=prefix,
        page=page,
        total_page=total_page,
    )
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    ext = os.path.splitext(out_path)[1].lower()
    if ext in (".jpg", ".jpeg"):
        img.save(out_path, quality=88)
    else:
        img.save(out_path)
    return img.width, img.height
def draw_menu_list(
    items: list[dict],
    out_path: str,
    page: int = 1,
    total_page: int = 1,
    prefix: str = ".",
    user_level: int = 0,
    bot_name: str = "BOT",
    bg_url: Optional[str] = None,
    bg_image_path: Optional[str] = None,
) -> tuple[int, int]:
    return draw_menu(items, out_path, page, total_page, prefix, user_level, bot_name, bg_url, bg_image_path)
font = _font
if __name__ == "__main__":
    sample_items = [
        {"name": "data", "description": "Kiểm tra dữ liệu", "permission": 0},
        {"name": "getlink", "description": "Lấy link ảnh/video/file/voice từ tin nhắn được reply", "permission": 0},
        {"name": "grant", "description": "Quản lý quản trị", "permission": 2},
        {"name": "help", "description": "Xem danh sách lệnh", "permission": 0},
        {"name": "hz", "description": "Ai biết dì", "permission": 2},
        {"name": "info", "description": "Thông tin người dùng", "permission": 0},
        {"name": "intrs", "description": "Bật tắt tương tác nhóm", "permission": 2},
        {"name": "join", "description": "Tham gia nhóm", "permission": 2},
        {"name": "multibot", "description": "Quản lý nhiều tài khoản", "permission": 2},
        {"name": "mute", "description": "Khâu mồm 1 ai đó", "permission": 2},
        {"name": "ping", "description": "Kiểm tra bot", "permission": 0},
        {"name": "restart", "description": "Khởi động lại bot", "permission": 2},
    ]
    for p in (1, 2, 3):
        w, h = draw_menu(sample_items, f"/home/claude/pillow_test/menu_page{p}.png",
                          page=p, total_page=3, prefix=".", bot_name="TUANMINH")
        print(f"page {p}: {w}x{h}")