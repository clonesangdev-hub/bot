from io import BytesIO
from pathlib import Path
import os
import hashlib
import requests
from PIL import Image, ImageFont
from functions.services.artistcore.font.skelly import *
def next_emoji_unit(text, start=0):
    if start >= len(text):
        return None, start
    ch = text[start]
    cp = ord(ch)
    end = start + 1
    if 0x1F1E6 <= cp <= 0x1F1FF and end < len(text):
        cp2 = ord(text[end])
        if 0x1F1E6 <= cp2 <= 0x1F1FF:
            return text[start:end+1], end + 1
    while end < len(text):
        prev = ord(text[end - 1])
        cur = text[end]
        ccur = ord(cur)
        if prev == 0x200D:
            end += 1
            continue
        if 0xFE00 <= prev <= 0xFE0F:
            end += 1
            continue
        if 0x1F3FB <= ccur <= 0x1F3FF:
            end += 1
            continue
        break
    return text[start:end], end
def is_emoji_char(ch):
    if not ch or len(ch) != 1:
        return False
    return is_emoji_cp(ord(ch))
def is_emoji_cp(cp):
    if 0x1F000 <= cp <= 0x1FFFF: return True
    if 0x200D == cp: return True
    if 0xFE00 <= cp <= 0xFE0F: return True
    if 0x2600 <= cp <= 0x27BF: return True
    if 0x2300 <= cp <= 0x23FF: return True
    if 0x1F3FB <= cp <= 0x1F3FF: return True
    if cp in (0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139, 0x2194, 0x2195, 0x2196, 0x2197, 0x2198, 0x2199, 0x21A9, 0x21AA, 0x231A, 0x231B, 0x2328, 0x23CF, 0x24C2, 0x25AA, 0x25AB, 0x25B6, 0x25C0, 0x25FB, 0x25FC, 0x25FD, 0x25FE, 0x2600, 0x2601, 0x260E, 0x2611, 0x2614, 0x2615, 0x261D, 0x2620, 0x2622, 0x2623, 0x2626, 0x262A, 0x262E, 0x262F, 0x2638, 0x2639, 0x263A, 0x2640, 0x2642, 0x2648, 0x2653, 0x2660, 0x2663, 0x2665, 0x2666, 0x2668, 0x267B, 0x267F, 0x2692, 0x2693, 0x2694, 0x2696, 0x2697, 0x2699, 0x269B, 0x269C, 0x26A0, 0x26A1, 0x26AA, 0x26AB, 0x26B0, 0x26B1, 0x26BD, 0x26BE, 0x26C4, 0x26C5, 0x26C8, 0x26CE, 0x26CF, 0x26D1, 0x26D3, 0x26D4, 0x26E9, 0x26EA, 0x26F0, 0x26F5, 0x26F7, 0x26F9, 0x26FA, 0x26FD, 0x2702, 0x2705, 0x2708, 0x2709, 0x270A, 0x270B, 0x270C, 0x270D, 0x270F, 0x2712, 0x2714, 0x2716, 0x271D, 0x2721, 0x2728, 0x2733, 0x2734, 0x2744, 0x2747, 0x274C, 0x274E, 0x2753, 0x2754, 0x2755, 0x2757, 0x2763, 0x2764, 0x2795, 0x2796, 0x2797, 0x27A1, 0x27B0, 0x27BF, 0x2934, 0x2935, 0x2B05, 0x2B06, 0x2B07, 0x2B1B, 0x2B1C, 0x2B50, 0x2B55, 0x3030, 0x303D, 0x3297, 0x3299):
        return True
    return False
class FontLib:
    BASE_RAW = "https://raw.githubusercontent.com/haonguyenbzzz-web/resource-libs/main"
    CACHE_DIR = Path(os.getenv("XDG_CACHE_HOME") or (Path.home() / ".cache")) / "font-libs"
    LOCAL_FONT_DIR = Path(__file__).parent.parent.parent.parent.parent / "fonts"
    @staticmethod
    def GetPath(filename):
        FontLib.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha1(str(filename).encode("utf-8")).hexdigest()[:16]
        out = FontLib.CACHE_DIR / f"{key}-{Path(str(filename)).name}"
        if out.exists() and out.stat().st_size > 0:
            return out
        local = FontLib.LOCAL_FONT_DIR / filename
        if local.exists() and local.stat().st_size > 0:
            return local
        url = f"{FontLib.BASE_RAW}/{filename}"
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200 or not r.content:
            return None
        tmp = out.with_suffix(out.suffix + ".tmp")
        tmp.write_bytes(r.content)
        tmp.replace(out)
        return out
    @staticmethod
    def Load(filename, size):
        p = FontLib.GetPath(filename)
        if not p:
            return ImageFont.load_default()
        try:
            return ImageFont.truetype(str(p), int(size))
        except:
            return ImageFont.load_default()
class FaLib:
    CSS_URL = "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css"
    TTF_URL = "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/fonts/fontawesome-webfont.ttf"
    _map = None
    _ttfPath = None
    @staticmethod
    def _cachePath(name):
        FontLib.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha1(name.encode("utf-8")).hexdigest()[:16]
        return FontLib.CACHE_DIR / f"{key}-{name}"
    @staticmethod
    def _getBytes(url, outName, timeout=15):
        out = FaLib._cachePath(outName)
        if out.exists() and out.stat().st_size > 0:
            return out.read_bytes()
        r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200 or not r.content:
            return None
        tmp = out.with_suffix(out.suffix + ".tmp")
        tmp.write_bytes(r.content)
        tmp.replace(out)
        return r.content
    @staticmethod
    def _ensure():
        if FaLib._map is not None and FaLib._ttfPath is not None:
            return
        css = FaLib._getBytes(FaLib.CSS_URL, "fa4-font-awesome.min.css")
        if not css:
            FaLib._map = {}
        else:
            import re
            s = css.decode("utf-8", "ignore")
            m = {}
            for cls, code in re.findall(r"\.fa-([a-z0-9-]+):before\{content:\"\\([0-9a-f]{4})\"\}", s):
                m[cls] = chr(int(code, 16))
            FaLib._map = m
        ttf = FaLib._getBytes(FaLib.TTF_URL, "fa4-fontawesome-webfont.ttf")
        if ttf:
            FaLib._ttfPath = str(FaLib._cachePath("fa4-fontawesome-webfont.ttf"))
        else:
            FaLib._ttfPath = None
    @staticmethod
    def Font(size):
        FaLib._ensure()
        if not FaLib._ttfPath:
            return ImageFont.load_default()
        try:
            return ImageFont.truetype(FaLib._ttfPath, int(size))
        except:
            return ImageFont.load_default()
    @staticmethod
    def Glyph(name):
        FaLib._ensure()
        s = str(name or "").strip().lower()
        if s.startswith("fa "):
            s = s[3:].strip()
        if s.startswith("fa-"):
            s = s[3:]
        if s.startswith("fa_"):
            s = s[3:]
        return (FaLib._map or {}).get(s, "")
class ColorEmoji:
    _font = None
    _glyph_cache = {}
    _flag_cache = {}
    _DOWNLOAD_URLS = [
        "https://github.com/googlefonts/noto-emoji/raw/main/fonts/NotoColorEmoji.ttf",
    ]
    @staticmethod
    def GetFont(size=64):
        if ColorEmoji._font is not None:
            return ColorEmoji._font
        import platform as _pf
        sys_paths = []
        if _pf.system() == "Windows":
            sys_paths.append(Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts" / "seguiemj.ttf")
        elif _pf.system() == "Darwin":
            sys_paths.append(Path("/System/Library/Fonts/Apple Color Emoji.ttc"))
        else:
            sys_paths.append(Path("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"))
            sys_paths.append(Path("/usr/share/fonts/noto/NotoColorEmoji.ttf"))
            sys_paths.append(Path("/usr/share/fonts/google-noto/NotoColorEmoji.ttf"))
        for p in sys_paths:
            if p.exists():
                try:
                    ColorEmoji._font = ImageFont.truetype(str(p), int(size))
                    return ColorEmoji._font
                except:
                    pass
        try:
            import subprocess as _sp
            r = _sp.run(["fc-match", "-v", "emoji"], capture_output=True, text=True, timeout=3)
            for ln in (r.stdout or "").split("\n"):
                if "file:" in ln:
                    fp = ln.split('"')[1] if '"' in ln else ln.split(":")[1].strip()
                    p = Path(fp)
                    if p.exists():
                        ColorEmoji._font = ImageFont.truetype(str(p), int(size))
                        return ColorEmoji._font
        except:
            pass
        for url in ColorEmoji._DOWNLOAD_URLS:
            try:
                fname = "NotoColorEmoji.ttf"
                out = FontLib.CACHE_DIR / fname
                if not (out.exists() and out.stat().st_size > 0):
                    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
                    if r.status_code == 200 and r.content:
                        tmp = out.with_suffix(out.suffix + ".tmp")
                        tmp.write_bytes(r.content)
                        tmp.replace(out)
                if out.exists() and out.stat().st_size > 0:
                    ColorEmoji._font = ImageFont.truetype(str(out), int(size))
                    return ColorEmoji._font
            except:
                continue
        try:
            p = FontLib.GetPath("emoji.ttf")
            if p:
                ColorEmoji._font = ImageFont.truetype(str(p), int(size))
        except:
            pass
        return ColorEmoji._font
    @staticmethod
    def _ri_to_code(text):
        if len(text) < 2:
            return None
        c0, c1 = ord(text[0]), ord(text[1])
        if 0x1F1E6 <= c0 <= 0x1F1FF and 0x1F1E6 <= c1 <= 0x1F1FF:
            code = chr(ord('A') + c0 - 0x1F1E6) + chr(ord('A') + c1 - 0x1F1E6)
            return code
        return None
    @staticmethod
    def _flag_draw(img, text, x, y, font_size):
        w = font_size
        h = int(font_size * 0.75)
        code = ColorEmoji._ri_to_code(text)
        if not code:
            return 0
        cached = ColorEmoji._flag_cache.get(code)
        if cached is not None:
            flag_img = cached
        else:
            flag_img = None
            for url in [
                f"https://flagcdn.com/{w}x{h}/{code.lower()}.png",
                f"https://cdn.staticaly.com/gh/lipis/flag-icons/main/flags/4x3/{code.lower()}.svg",
            ]:
                try:
                    r = requests.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
                    if r.status_code == 200 and r.content and len(r.content) > 100:
                        flag_img = Image.open(BytesIO(r.content)).convert("RGBA")
                        flag_img = flag_img.resize((w, h), Image.LANCZOS)
                        ColorEmoji._flag_cache[code] = flag_img
                        break
                except:
                    continue
        if flag_img is None:
            import PIL.ImageDraw as _ID
            flag_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            fd = _ID.Draw(flag_img)
            _bg_colors = {
                "VN": (218, 37, 29),
                "US": (60, 80, 180),
                "FR": (40, 80, 200),
                "GB": (30, 70, 180),
                "DE": (50, 50, 50),
                "JP": (255, 255, 255),
                "KR": (255, 255, 255),
                "CN": (220, 50, 50),
                "RU": (40, 80, 200),
                "IT": (40, 180, 80),
                "ES": (200, 50, 50),
                "AU": (40, 80, 200),
                "CA": (255, 255, 255),
                "BR": (40, 180, 80),
                "IN": (255, 180, 50),
                "SG": (255, 255, 255),
                "MY": (40, 80, 200),
                "TH": (40, 80, 200),
                "PH": (255, 255, 255),
                "ID": (255, 255, 255),
            }
            bg = _bg_colors.get(code, (100, 120, 150))
            fd.rounded_rectangle((0, 0, w-1, h-1), radius=6, fill=(*bg, 230))
            _tc = (50, 50, 50) if sum(bg[:3]) > 500 else (255, 255, 255)
            try:
                _fnt = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", max(12, h // 2))
            except:
                try:
                    _fnt = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", max(12, h // 2))
                except:
                    _fnt = ImageFont.load_default()
            _tw = fd.textlength(code, font=_fnt)
            fd.text(((w - _tw) // 2, (h - _fnt.size) // 2 - 1), code, font=_fnt, fill=(*_tc, 240))
            ColorEmoji._flag_cache[code] = flag_img
        img.alpha_composite(flag_img, (int(x), int(y)))
        return w
    @staticmethod
    def GetGlyph(text, font_size):
        if not text:
            return None
        font = ColorEmoji.GetFont(font_size)
        if font is None:
            return None
        key = (text, font_size)
        cached = ColorEmoji._glyph_cache.get(key)
        if cached is not None:
            return cached
        try:
            result = font.getmask2(text, mode="RGBA")
            if result is None:
                return None
            core, offset = result
            w, h = core.size
            if w <= 0 or h <= 0:
                return None
            import numpy as np
            arr = np.asarray(core, dtype=np.uint8).reshape((h, w, 4))
            glyph = (Image.fromarray(arr, "RGBA"), offset)
            ColorEmoji._glyph_cache[key] = glyph
            return glyph
        except:
            return None
    @staticmethod
    def Draw(img, draw, text, x, y, font_size):
        ix, iy = int(x), int(y)
        if len(text) >= 2 and ColorEmoji._ri_to_code(text):
            return ColorEmoji._flag_draw(img, text, ix, iy, font_size)
        glyph = ColorEmoji.GetGlyph(text, font_size)
        if glyph is None:
            return 0
        gimg, goff = glyph
        gw, gh = gimg.size
        paste_x = int(ix + goff[0])
        paste_y = int(iy + goff[1] + font_size // 5)
        img.alpha_composite(gimg, (paste_x, paste_y))
        return gw