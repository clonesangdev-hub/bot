import os
import glob
from PIL import ImageFont
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "font")
_DOTPHA_FONT_DIR_CANDIDATES = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "font", "DotPha"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "font", "Canva"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "font", "TuTien"),
    "assets/font/DotPha",
    "assets/font/Canva",
    "assets/font/TuTien",
]
_DOTPHA_FONT_FILES = {
    "title": "BricolageGrotesque-Bold.ttf",
    "bold": "Outfit-Bold.ttf",
    "normal": "Outfit-Regular.ttf",
}
def _dotpha_font_path(kind):
    fname = _DOTPHA_FONT_FILES.get(kind)
    if not fname:
        return None
    for d in _DOTPHA_FONT_DIR_CANDIDATES:
        p = os.path.join(d, fname)
        if os.path.exists(p):
            return p
    return None
_FALLBACK_BOLD = [
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/system/fonts/Roboto-Bold.ttf",
    "/system/fonts/NotoSans-Bold.ttf",
]
_FALLBACK_REGULAR = [
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/data/data/com.termux/files/usr/share/fonts/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/system/fonts/Roboto-Regular.ttf",
    "/system/fonts/NotoSans-Regular.ttf",
]
_GLOB_PATTERNS = [
    "/data/data/com.termux/files/usr/share/fonts/**/*ejaVu*ans*old*.ttf",
    "/data/data/com.termux/files/usr/share/fonts/**/*oto*old*.ttf",
    "/usr/share/fonts/**/*ejaVu*ans*old*.ttf",
    "/usr/share/fonts/**/*oto*old*.ttf",
    "/system/fonts/*old*.ttf",
]
_CACHE = {}
def _first_existing(paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    for pattern in _GLOB_PATTERNS:
        matches = glob.glob(pattern, recursive=True)
        if matches:
            return matches[0]
    return None
def _load(path, size):
    key = (path, size)
    if key in _CACHE:
        return _CACHE[key]
    font = ImageFont.truetype(path, size)
    _CACHE[key] = font
    return font
def _get(filename, size, fallback_list, dotpha_kind=None):
    candidates = []
    if dotpha_kind:
        dp = _dotpha_font_path(dotpha_kind)
        if dp:
            candidates.append(dp)
    candidates.append(os.path.join(FONT_DIR, filename))
    path = _first_existing(candidates) or _first_existing(fallback_list)
    if path is None:
        print(f"[WARN] Không tìm thấy font TrueType nào (đã thử dotpha + assets/font/{filename} + "
              f"toàn bộ fallback) -> dùng bitmap font mặc định, dấu tiếng Việt SẼ MẤT/lỗi. "
              f"Bỏ 1 file .ttf hỗ trợ tiếng Việt (vd DejaVuSans*.ttf, NotoSans*.ttf) vào "
              f"'{FONT_DIR}' để khắc phục triệt để.")
        return ImageFont.load_default()
    try:
        return _load(path, size)
    except Exception as e:
        print(f"[WARN] Lỗi nạp font '{path}': {e} -> dùng fallback")
        fb = _first_existing(fallback_list)
        if fb:
            return _load(fb, size)
        return ImageFont.load_default()
def font_title(size):
    return _get("title.ttf", size, _FALLBACK_BOLD, dotpha_kind="title")
def font_bold(size):
    return _get("title.ttf", size, _FALLBACK_BOLD, dotpha_kind="title")
def font_normal(size):
    return _get("normal.ttf", size, _FALLBACK_REGULAR, dotpha_kind="normal")