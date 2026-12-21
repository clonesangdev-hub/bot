import os
import time
import math
import random
import datetime
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops
from app.core.index import *
TMP_DIR = "data/weather/tmp"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_DIR_CANDIDATES = [
    os.path.join(BASE_DIR, "Weather"),
    os.path.join(BASE_DIR, "weather"),
    os.path.join(BASE_DIR, "Weather", "icons"),
]
ICON_DIR = next((p for p in ICON_DIR_CANDIDATES if os.path.isdir(p)), None)
ICON_FILE_MAP = {
    "clear":   "01_sun_clear.png",
    "partly":  "03_partly_cloudy_day.png",
    "cloudy":  "05_cloudy.png",
    "fog":     "22_fog.png",
    "rain":    "06_rain.png",
    "snow":    "10_snow.png",
    "storm":   "14_thunder_rain.png",
}
_ICON_PNG_CACHE = {}
def _load_icon_png(key, size):
    if not ICON_DIR:
        return None
    fname = ICON_FILE_MAP.get(key)
    if not fname:
        return None
    cache_key = (fname, size)
    if cache_key in _ICON_PNG_CACHE:
        return _ICON_PNG_CACHE[cache_key]
    fpath = os.path.join(ICON_DIR, fname)
    if not os.path.isfile(fpath):
        _ICON_PNG_CACHE[cache_key] = None
        return None
    try:
        img = Image.open(fpath).convert("RGBA")
        img = img.resize((size, size), Image.LANCZOS)
    except Exception:
        img = None
    _ICON_PNG_CACHE[cache_key] = img
    return img
def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
_FONT_NAMED_CANDIDATES_BOLD = [
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf",
    "fonts/Montserrat-Bold.ttf",
    "fonts/Roboto-Bold.ttf",
    "fonts/arial.ttf",
    "assets/fonts/BeVietnamPro-Bold.ttf",
]
_FONT_NAMED_CANDIDATES_REGULAR = [
    "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "modules/cache/font/BeVietnamPro-Regular.ttf",
    "fonts/BeVietnamPro-Regular.ttf",
    "fonts/Montserrat-Regular.ttf",
    "fonts/Roboto-Regular.ttf",
    "fonts/arial.ttf",
    "assets/fonts/BeVietnamPro-Regular.ttf",
]
_FONT_SCAN_DIRS = [
    "/system/fonts/",
    "/usr/share/fonts/",
    "/data/data/com.termux/files/usr/share/fonts/",
]
def _scan_system_font(bold=True):
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        found_any = None
        try:
            for root, _dirs, files in os.walk(base):
                for fn in files:
                    if not fn.lower().endswith((".ttf", ".otf")):
                        continue
                    full = os.path.join(root, fn)
                    if bold and "bold" in fn.lower():
                        return full
                    if found_any is None:
                        found_any = full
        except Exception:
            continue
        if found_any:
            return found_any
    return None
_font_cache = {}
def get_font(size, bold=True):
    key = (int(size), bool(bold))
    if key in _font_cache:
        return _font_cache[key]
    named = _FONT_NAMED_CANDIDATES_BOLD if bold else _FONT_NAMED_CANDIDATES_REGULAR
    other = _FONT_NAMED_CANDIDATES_REGULAR if bold else _FONT_NAMED_CANDIDATES_BOLD
    font = None
    for p in named + other:
        try:
            if os.path.exists(p):
                font = ImageFont.truetype(p, size)
                break
        except Exception:
            continue
    if font is None:
        sys_path = _scan_system_font(bold=bold)
        if sys_path:
            try:
                font = ImageFont.truetype(sys_path, size)
            except Exception:
                font = None
    if font is None:
        font = ImageFont.load_default()
    _font_cache[key] = font
    return font
def _fit_font(draw, text, max_width, start_size, min_size=16, bold=True):
    size = start_size
    font = get_font(size, bold)
    while size > min_size and draw.textlength(text, font=font) > max_width:
        size -= 2
        font = get_font(size, bold)
    return font
def _text_center(draw, cx, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)
    return w
GEOCODE_URL  = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WMO_MAP = {
    0:  ("Trời quang",        "clear"),
    1:  ("Ít mây",            "partly"),
    2:  ("Mây rải rác",       "partly"),
    3:  ("Nhiều mây",         "cloudy"),
    45: ("Sương mù",          "fog"),
    48: ("Sương mù đóng băng", "fog"),
    51: ("Mưa phùn nhẹ",      "drizzle"),
    53: ("Mưa phùn",          "drizzle"),
    55: ("Mưa phùn dày",      "drizzle"),
    56: ("Mưa phùn đóng băng", "drizzle"),
    57: ("Mưa phùn đóng băng", "drizzle"),
    61: ("Mưa nhỏ",           "rain"),
    63: ("Mưa vừa",           "rain"),
    65: ("Mưa to",            "rain"),
    66: ("Mưa đóng băng",     "rain"),
    67: ("Mưa đóng băng nặng", "rain"),
    71: ("Tuyết nhẹ",         "snow"),
    73: ("Tuyết vừa",         "snow"),
    75: ("Tuyết dày",         "snow"),
    77: ("Hạt tuyết",         "snow"),
    80: ("Mưa rào nhẹ",       "rain"),
    81: ("Mưa rào vừa",       "rain"),
    82: ("Mưa rào mạnh",      "rain"),
    85: ("Mưa tuyết rào nhẹ", "snow"),
    86: ("Mưa tuyết rào dày", "snow"),
    95: ("Dông",              "storm"),
    96: ("Dông kèm mưa đá",   "storm"),
    99: ("Dông kèm mưa đá to", "storm"),
}
_COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
def wmo_label(code):
    return WMO_MAP.get(int(code), ("Không rõ", "cloudy"))
def compass_dir(deg):
    idx = int((float(deg) / 22.5) + 0.5) % 16
    return _COMPASS[idx]
def geocode_province(name):
    def _search(params):
        try:
            r = requests.get(GEOCODE_URL, params=params, timeout=8)
            r.raise_for_status()
            return r.json().get("results") or []
        except Exception:
            return []
    results = _search({"name": name, "count": 8, "language": "vi", "country": "VN"})
    if not results:
        results = _search({"name": name, "count": 8, "language": "vi"})
    if not results:
        return None
    vn = [r for r in results if "vietnam" in str(r.get("country", "")).lower()
          or "việt nam" in str(r.get("country", "")).lower()]
    best = (vn or results)[0]
    display = best.get("name", name)
    admin1 = best.get("admin1")
    if admin1 and admin1 != display:
        display = f"{display}"
    return best["latitude"], best["longitude"], display
def _hourly_value_at(hourly, key, target_time):
    times = hourly.get("time") or []
    vals = hourly.get(key) or []
    if not times or not vals:
        return None
    if target_time in times:
        idx = times.index(target_time)
    else:
        idx = 0
    if idx < len(vals):
        return vals[idx]
    return None
def fetch_weather(lat, lon):
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "weather_code,wind_speed_10m,wind_direction_10m,surface_pressure",
        "hourly": "visibility,uv_index,precipitation_probability",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": "Asia/Bangkok",
        "forecast_days": 7,
        "wind_speed_unit": "kmh",
    }
    try:
        r = requests.get(FORECAST_URL, params=params, timeout=10)
        r.raise_for_status()
        js = r.json()
    except Exception:
        return None
    cur = js.get("current") or {}
    hourly = js.get("hourly") or {}
    cur_time = cur.get("time")
    visibility_m = _hourly_value_at(hourly, "visibility", cur_time)
    uv_index = _hourly_value_at(hourly, "uv_index", cur_time)
    precip_prob = _hourly_value_at(hourly, "precipitation_probability", cur_time)
    current = {
        "temp":      cur.get("temperature_2m"),
        "feels":     cur.get("apparent_temperature"),
        "humidity":  cur.get("relative_humidity_2m"),
        "wind_kmh":  cur.get("wind_speed_10m"),
        "wind_dir":  cur.get("wind_direction_10m"),
        "code":      cur.get("weather_code", 0),
        "visibility_km": (visibility_m / 1000.0) if visibility_m is not None else None,
        "uv":        uv_index,
        "pressure":  cur.get("surface_pressure"),
        "precip_prob": precip_prob,
    }
    daily_raw = js.get("daily") or {}
    days = []
    for i in range(min(7, len(daily_raw.get("time", [])))):
        days.append({
            "code":     daily_raw["weather_code"][i],
            "temp_max": daily_raw["temperature_2m_max"][i],
            "temp_min": daily_raw["temperature_2m_min"][i],
            "precip_prob": (daily_raw.get("precipitation_probability_max") or [None] * 7)[i],
            "date": daily_raw["time"][i],
        })
    return {"current": current, "daily": days}
def _add_glow(img, center, radius, color, alpha=120):
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = center
    gd.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
               fill=(color[0], color[1], color[2], alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(radius / 2.2))
    img.alpha_composite(glow)
def _cloud_mask(w, h):
    raw = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(raw)
    d.ellipse([0,        h * 0.34, w * 0.60, h * 0.98], fill=255)
    d.ellipse([w * 0.24, h * 0.00, w * 0.70, h * 0.72], fill=255)
    d.ellipse([w * 0.48, h * 0.18, w * 1.00, h * 0.92], fill=255)
    d.ellipse([w * 0.06, h * 0.16, w * 0.46, h * 0.86], fill=255)
    d.ellipse([w * 0.66, h * 0.40, w * 0.98, h * 0.98], fill=255)
    blur_r = max(2.0, w * 0.02)
    blurred = raw.filter(ImageFilter.GaussianBlur(blur_r))
    mask = blurred.point(lambda p: 255 if p > 100 else 0)
    mask = mask.filter(ImageFilter.GaussianBlur(1.4))
    return mask
def _draw_cloud(canvas, x0, y0, w, h, light=(232, 235, 244), dark=(148, 154, 176), shadow=True):
    mask = _cloud_mask(w, h)
    grad = Image.new("RGB", (w, h))
    gd = ImageDraw.Draw(grad)
    for yy in range(h):
        t = yy / max(1, h - 1)
        r = int(light[0] + (dark[0] - light[0]) * t)
        g = int(light[1] + (dark[1] - light[1]) * t)
        b = int(light[2] + (dark[2] - light[2]) * t)
        gd.line([(0, yy), (w, yy)], fill=(r, g, b))
    cloud = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cloud.paste(grad, (0, 0), mask)
    hi = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    hd.ellipse([w * 0.08, h * 0.00, w * 0.56, h * 0.46], fill=(255, 255, 255, 130))
    hi = hi.filter(ImageFilter.GaussianBlur(max(3, w * 0.045)))
    hi.putalpha(Image.composite(hi.split()[-1], Image.new("L", hi.size, 0), mask))
    cloud.alpha_composite(hi)
    if shadow:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 70), (x0 + 5, y0 + 10), mask)
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        canvas.alpha_composite(sh)
    canvas.alpha_composite(cloud, (x0, y0))
    return mask
def _draw_drop(canvas, cx, top_y, size, color):
    r = size / 2
    bulb_cy = top_y + size - r
    d = ImageDraw.Draw(canvas)
    d.polygon([(cx, top_y), (cx - r * 0.95, bulb_cy), (cx + r * 0.95, bulb_cy)], fill=color)
    d.ellipse([cx - r, bulb_cy - r, cx + r, bulb_cy + r], fill=color)
    hr = r * 0.32
    d.ellipse([cx - r * 0.38 - hr, bulb_cy - r * 0.38 - hr,
               cx - r * 0.38 + hr, bulb_cy - r * 0.38 + hr],
              fill=tuple(min(255, c + 75) for c in color))
def _draw_snowflake(canvas, cx, cy, size, color):
    d = ImageDraw.Draw(canvas)
    r = size / 2
    for ang in range(0, 180, 60):
        rad = math.radians(ang)
        dx, dy = math.cos(rad) * r, math.sin(rad) * r
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=color, width=max(2, int(size * 0.14)))
def _draw_sun(canvas, cx, cy, r, color=(255, 196, 90), glow_color=(255, 196, 90)):
    _add_glow(canvas, (cx, cy), int(r * 2.4), glow_color, alpha=110)
    d = ImageDraw.Draw(canvas)
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        x1, y1 = cx + math.cos(rad) * r * 1.35, cy + math.sin(rad) * r * 1.35
        x2, y2 = cx + math.cos(rad) * r * 1.75, cy + math.sin(rad) * r * 1.75
        d.line([(x1, y1), (x2, y2)], fill=color, width=max(3, int(r * 0.14)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
def _draw_bolt(canvas, cx, top_y, size, color=(255, 210, 70)):
    d = ImageDraw.Draw(canvas)
    w = size * 0.5
    pts = [
        (cx + w * 0.15, top_y), (cx - w * 0.35, top_y + size * 0.55),
        (cx - w * 0.02, top_y + size * 0.55), (cx - w * 0.25, top_y + size),
        (cx + w * 0.35, top_y + size * 0.40), (cx + w * 0.05, top_y + size * 0.40),
    ]
    d.polygon(pts, fill=color)
def render_weather_icon(key, size):
    png = _load_icon_png(key, size)
    if png is not None:
        return png
    return _render_weather_icon_builtin(key, size)
def _render_weather_icon_builtin(key, size):
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cw, ch = int(size * 0.72), int(size * 0.46)
    cx0, cy0 = int(size * 0.14), int(size * 0.30)
    cloud_cx = cx0 + cw / 2
    if key == "clear":
        _draw_sun(canvas, size // 2, size // 2, int(size * 0.26))
    elif key == "partly":
        _draw_sun(canvas, int(size * 0.66), int(size * 0.32), int(size * 0.18))
        _draw_cloud(canvas, cx0, int(size * 0.40), cw, ch)
    elif key == "cloudy":
        _draw_cloud(canvas, int(size * 0.06), int(size * 0.26), int(size * 0.88), int(size * 0.5),
                    light=(200, 204, 214), dark=(140, 146, 164))
    elif key == "fog":
        _draw_cloud(canvas, cx0, int(size * 0.20), cw, int(ch * 0.8),
                    light=(210, 213, 222), dark=(160, 165, 180))
        d = ImageDraw.Draw(canvas)
        for i, yy in enumerate([0.62, 0.74, 0.86]):
            y = int(size * yy)
            xw = size * (0.62 - i * 0.08)
            d.line([(size / 2 - xw / 2, y), (size / 2 + xw / 2, y)],
                   fill=(190, 195, 208, 200), width=max(4, int(size * 0.035)))
    elif key == "drizzle":
        _draw_cloud(canvas, cx0, cy0, cw, ch)
        base_y = cy0 + ch - int(size * 0.03)
        for fx, dy, sc in [(-0.20, 0, 1.0), (0.05, 10, 0.85), (0.28, 2, 0.95)]:
            _draw_drop(canvas, cloud_cx + fx * cw * 1.3, base_y + dy, int(size * 0.12 * sc), (120, 170, 235, 255))
    elif key == "rain":
        _draw_cloud(canvas, cx0, cy0, cw, ch)
        base_y = cy0 + ch - int(size * 0.03)
        drops = [
            (-0.34, -6, 1.15), (-0.16, 18, 0.85), (0.02, -2, 1.05),
            (0.20, 22, 0.80), (0.36, 4, 1.10), (-0.26, 36, 0.75),
            (0.10, 40, 0.90),
        ]
        for fx, dy, sc in drops:
            _draw_drop(canvas, cloud_cx + fx * cw * 1.3, base_y + dy, int(size * 0.13 * sc), (86, 150, 235, 255))
    elif key == "snow":
        _draw_cloud(canvas, cx0, cy0, cw, ch, light=(215, 219, 228), dark=(165, 170, 186))
        base_y = cy0 + ch + int(size * 0.03)
        for fx, dy in [(-0.28, 0), (0, 12), (0.28, 0)]:
            _draw_snowflake(canvas, cloud_cx + fx * cw * 1.3, base_y + dy, int(size * 0.13), (225, 230, 240, 255))
    elif key == "storm":
        _draw_cloud(canvas, cx0, cy0, cw, ch, light=(150, 156, 176), dark=(96, 100, 120))
        _draw_bolt(canvas, cloud_cx, cy0 + ch - int(size * 0.06), int(size * 0.30))
        base_y = cy0 + ch - int(size * 0.02)
        for fx, sc in [(-0.32, 1.0), (0.32, 0.85)]:
            _draw_drop(canvas, cloud_cx + fx * cw * 1.3, base_y + int(size * 0.14), int(size * 0.11 * sc), (86, 150, 235, 255))
    else:
        _draw_cloud(canvas, cx0, cy0, cw, ch)
    return canvas
THEMES = {
    "dark": {
        "bg_top": (58, 74, 138), "bg_bottom": (9, 13, 26),
        "panel": (90, 110, 175, 55), "panel_border": (255, 255, 255, 30),
        "box": (108, 130, 195, 92), "box_border": (255, 255, 255, 55),
        "card": (70, 88, 145, 46), "card_border": (255, 255, 255, 30),
        "accent": (247, 197, 72), "text": (236, 240, 250), "muted": (163, 174, 205),
        "cloud_light": (222, 226, 236), "cloud_dark": (150, 156, 176),
    },
    "hong": {
        "bg_top": (140, 60, 110), "bg_bottom": (22, 11, 20),
        "panel": (255, 210, 230, 16), "panel_border": (255, 190, 220, 30),
        "box": (255, 200, 224, 40), "box_border": (255, 220, 236, 55),
        "card": (140, 90, 120, 46), "card_border": (255, 210, 230, 30),
        "accent": (255, 152, 194), "text": (250, 238, 245), "muted": (196, 160, 182),
        "cloud_light": (232, 220, 230), "cloud_dark": (170, 150, 168),
    },
    "xanh": {
        "bg_top": (60, 140, 175), "bg_bottom": (6, 16, 25),
        "panel": (190, 230, 255, 14), "panel_border": (170, 220, 255, 28),
        "box": (190, 230, 255, 40), "box_border": (210, 236, 255, 55),
        "card": (90, 130, 160, 46), "card_border": (190, 230, 255, 30),
        "accent": (120, 210, 255), "text": (232, 246, 250), "muted": (140, 176, 194),
        "cloud_light": (215, 232, 240), "cloud_dark": (140, 168, 184),
    },
    "cam": {
        "bg_top": (168, 100, 45), "bg_bottom": (24, 14, 6),
        "panel": (255, 214, 170, 16), "panel_border": (255, 196, 140, 30),
        "box": (255, 210, 168, 40), "box_border": (255, 222, 190, 55),
        "card": (140, 95, 60, 46), "card_border": (255, 214, 170, 30),
        "accent": (255, 174, 96), "text": (250, 240, 230), "muted": (196, 170, 146),
        "cloud_light": (232, 222, 210), "cloud_dark": (176, 156, 138),
    },
}
THEME_ALIASES = {
    "dark": "dark", "toi": "dark", "mau": "dark",
    "hong": "hong", "pink": "hong", "hongnhe": "hong",
    "xanh": "xanh", "sky": "xanh", "blue": "xanh", "troi": "xanh", "xanhtroi": "xanh",
    "cam": "cam", "orange": "cam", "camnhe": "cam",
    "random": None, "ngaunhien": None, "rd": None,
}
def resolve_theme(word):
    if word in THEME_ALIASES:
        return THEME_ALIASES[word] or "RANDOM"
    return "INVALID"
def _strip_accents(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
def _bg_gradient(w, h, top, bottom):
    img = Image.new("RGB", (1, h), color=0)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        img.putpixel((0, y), (r, g, b))
    return img.resize((w, h))
def _bg_gradient_diagonal(w, h, color_dark_bl, color_light_tr):
    diag = int(math.hypot(w, h) * 1.6)
    base = Image.linear_gradient("L").rotate(330, expand=True, resample=Image.BICUBIC)
    base = base.resize((diag, diag))
    left = (base.width - w) // 2
    top = (base.height - h) // 2
    base = base.crop((left, top, left + w, top + h))
    base = ImageOps.invert(base)
    channels = []
    for i in range(3):
        lo, hi = color_dark_bl[i], color_light_tr[i]
        lut = [int(lo + (hi - lo) * (v / 255.0)) for v in range(256)]
        channels.append(base.point(lut))
    return Image.merge("RGB", channels)
def _add_corner_glow(img, center, radius, color, alpha=90):
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = center
    gd.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
               fill=(color[0], color[1], color[2], alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(radius / 1.6))
    img.alpha_composite(glow)
def _panel_shadow(img, box, radius, blur=18, offset=(0, 8), alpha=90):
    x0, y0, x1, y1 = box
    ox, oy = offset
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([x0 + ox, y0 + oy, x1 + ox, y1 + oy], radius=radius,
                          fill=(0, 0, 0, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(sh)
def _panel(canvas, box, radius, fill_rgba, border_rgba, border_w=2):
    x0, y0, x1, y1 = box
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(box, radius=radius, fill=fill_rgba, outline=border_rgba, width=border_w)
    canvas.alpha_composite(layer)
def _panel_cut_corner(canvas, box, radius, cut, fill_rgba, border_rgba=None, border_w=2):
    x0, y0, x1, y1 = box
    def build_mask(bx0, by0, bx1, by1, r, c):
        m = Image.new("L", canvas.size, 0)
        if bx1 - bx0 < 2 or by1 - by0 < 2:
            return m
        d = ImageDraw.Draw(m)
        r = max(0, min(r, (bx1 - bx0) / 2, (by1 - by0) / 2))
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=r, fill=255)
        if c > 0:
            d.polygon([(bx0, by0), (bx0 + c, by0), (bx0, by0 + c)], fill=0)
        return m
    outer = build_mask(x0, y0, x1, y1, radius, cut)
    fa = fill_rgba[3] if len(fill_rgba) > 3 else 255
    alpha_mask = outer.point(lambda p: int(p * (fa / 255.0)))
    colored = Image.new("RGBA", canvas.size, (fill_rgba[0], fill_rgba[1], fill_rgba[2], 0))
    colored.putalpha(alpha_mask)
    canvas.alpha_composite(colored)
    if border_rgba and border_w > 0:
        inner = build_mask(x0 + border_w, y0 + border_w, x1 - border_w, y1 - border_w,
                            max(0, radius - border_w), max(0, cut - border_w * 1.4))
        ring = ImageChops.subtract(outer, inner)
        ba = border_rgba[3] if len(border_rgba) > 3 else 255
        alpha_ring = ring.point(lambda p: int(p * (ba / 255.0)))
        colored_b = Image.new("RGBA", canvas.size, (border_rgba[0], border_rgba[1], border_rgba[2], 0))
        colored_b.putalpha(alpha_ring)
        canvas.alpha_composite(colored_b)
    return outer
def _panel_shadow_cut(img, box, radius, cut, blur=20, offset=(0, 8), alpha=100):
    x0, y0, x1, y1 = box
    ox, oy = offset
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([x0 + ox, y0 + oy, x1 + ox, y1 + oy], radius=radius, fill=(0, 0, 0, alpha))
    if cut > 0:
        sd.polygon([(x0 + ox, y0 + oy), (x0 + ox + cut, y0 + oy), (x0 + ox, y0 + oy + cut)], fill=(0, 0, 0, 0))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(sh)
def format_temp(v):
    if v is None:
        return "--"
    return str(round(v))
_VN_WEEKDAYS = ["Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Chủ nhật"]
def day_label(i, date_str):
    if i == 0:
        return "Hôm nay"
    try:
        d = datetime.date.fromisoformat(date_str)
        return _VN_WEEKDAYS[d.weekday()]
    except Exception:
        return f"Ngày {i + 1}"
def render_weather_card(province_display, weather_data, theme_key, out_path):
    th = THEMES[theme_key]
    W, H = 1180, 1000
    PAD = 48
    img = _bg_gradient_diagonal(W, H, th["bg_bottom"], th["bg_top"]).convert("RGBA")
    _add_corner_glow(img, (int(W * 0.03), int(H * 0.02)), int(W * 0.58),
                      (190, 210, 255), alpha=95)
    _add_corner_glow(img, (int(W * 0.03), int(H * 0.02)), int(W * 0.30),
                      (225, 235, 255), alpha=90)
    draw = ImageDraw.Draw(img)
    label_font = get_font(22, bold=False)
    draw.text((PAD, PAD), "THỜI TIẾT HIỆN TẠI", font=label_font, fill=th["muted"])
    city_text = f"{province_display.upper()}, VIỆT NAM"
    city_font = _fit_font(draw, city_text, W - 2 * PAD - 280, 56, min_size=32, bold=True)
    draw.text((PAD, PAD + 34), city_text, font=city_font, fill=th["text"])
    updated_text = f"CẬP NHẬT: {time.strftime('%H:%M')} • {time.strftime('%d/%m/%Y')}"
    badge_font = get_font(19, bold=True)
    bw = draw.textlength(updated_text, font=badge_font)
    badge_pad_x, badge_h = 18, 40
    bx1 = W - PAD
    bx0 = bx1 - (bw + badge_pad_x * 2)
    by0 = PAD
    by1 = by0 + badge_h
    _panel(img, [bx0, by0, bx1, by1], radius=badge_h / 2,
           fill_rgba=(0, 0, 0, 70), border_rgba=(255, 255, 255, 35), border_w=1)
    draw.text((bx0 + badge_pad_x, by0 + (badge_h - 19) / 2 - 2), updated_text,
              font=badge_font, fill=th["text"])
    panel_y0 = PAD + 130
    panel_h = 372
    panel_box = [PAD, panel_y0, W - PAD, panel_y0 + panel_h]
    panel_cut = 64
    _panel_shadow_cut(img, panel_box, radius=34, cut=panel_cut)
    _panel_cut_corner(img, panel_box, radius=34, cut=panel_cut,
                       fill_rgba=th["panel"], border_rgba=th["panel_border"], border_w=2)
    _add_corner_glow(img, (int(PAD + 60), int(panel_y0 + 40)), int(panel_h * 0.9),
                      (255, 255, 255), alpha=45)
    cur = weather_data["current"]
    label_vi, icon_key = wmo_label(cur["code"])
    icon_size = 190
    icon_x, icon_y = PAD + 34, panel_y0 + 24 + icon_size // 2 - icon_size // 2 + 10
    _add_glow(img, (icon_x + icon_size // 2, icon_y + icon_size // 2),
              int(icon_size * 0.9), (255, 226, 170), alpha=95)
    icon_img = render_weather_icon(icon_key, icon_size)
    img.alpha_composite(icon_img, (icon_x, icon_y))
    temp_x = icon_x + icon_size + 24
    temp_font = get_font(92, bold=True)
    temp_text = format_temp(cur["temp"])
    draw.text((temp_x, panel_y0 + 40), temp_text, font=temp_font, fill=th["text"])
    tw = draw.textlength(temp_text, font=temp_font)
    deg_font = get_font(32, bold=True)
    draw.text((temp_x + tw + 6, panel_y0 + 44), "°C", font=deg_font, fill=th["text"])
    desc_font = get_font(28, bold=True)
    draw.text((temp_x, panel_y0 + 148), label_vi, font=desc_font, fill=th["text"])
    feels_font = get_font(21, bold=False)
    feels_text = f"Cảm giác như {format_temp(cur['feels'])}°C" if cur["feels"] is not None else "Cảm giác như --°C"
    draw.text((temp_x, panel_y0 + 188), feels_text, font=feels_font, fill=th["muted"])
    days_all = weather_data["daily"]
    divider_y = panel_y0 + panel_h - 56
    draw.line([(PAD + 34, divider_y), (temp_x + 300, divider_y)], fill=(255, 255, 255, 40), width=1)
    today_range_font = get_font(24, bold=True)
    today_lbl_font = get_font(18, bold=False)
    draw.text((PAD + 34, divider_y + 14), "NHIỆT ĐỘ HÔM NAY", font=today_lbl_font, fill=th["muted"])
    if days_all:
        rng_text = f"{format_temp(days_all[0]['temp_min'])}° - {format_temp(days_all[0]['temp_max'])}°"
        rw0 = draw.textlength(rng_text, font=today_range_font)
        draw.text((temp_x + 300 - rw0, divider_y + 10), rng_text, font=today_range_font, fill=th["accent"])
    grid_x0 = W // 2 + 90
    grid_w = (W - PAD) - grid_x0
    box_gap = 16
    box_w = (grid_w - box_gap) / 2
    box_h = 84
    grid_y0 = panel_y0 + 26
    wind_dir = compass_dir(cur["wind_dir"]) if cur["wind_dir"] is not None else ""
    wind_text = f"{format_temp(cur['wind_kmh'])} km/h" + (f" ({wind_dir})" if wind_dir else "")
    vis_text = f"{cur['visibility_km']:.0f} km" if cur["visibility_km"] is not None else "-- km"
    uv_text = f"{round(cur['uv'])}" if cur["uv"] is not None else "--"
    hum_text = f"{format_temp(cur['humidity'])}%" if cur["humidity"] is not None else "--%"
    press_text = f"{format_temp(cur.get('pressure'))} hPa" if cur.get("pressure") is not None else "-- hPa"
    rain_text = f"{format_temp(cur.get('precip_prob'))}%" if cur.get("precip_prob") is not None else "--%"
    stat_boxes = [
        ("Độ ẩm", hum_text), ("Sức gió", wind_text),
        ("Tầm nhìn", vis_text), ("Chỉ số UV", uv_text),
        ("Áp suất", press_text), ("Tỷ lệ mưa", rain_text),
    ]
    stat_label_font = get_font(18, bold=False)
    stat_value_font = get_font(25, bold=True)
    for i, (lbl, val) in enumerate(stat_boxes):
        col, row = i % 2, i // 2
        bx0 = grid_x0 + col * (box_w + box_gap)
        by0 = grid_y0 + row * (box_h + box_gap)
        stat_box = [bx0, by0, bx0 + box_w, by0 + box_h]
        _panel_shadow(img, stat_box, radius=20, blur=14, offset=(0, 7), alpha=110)
        _panel(img, stat_box, radius=20,
               fill_rgba=th["box"], border_rgba=th["box_border"], border_w=1)
        draw.text((bx0 + 18, by0 + 13), lbl, font=stat_label_font, fill=th["muted"])
        val_font = _fit_font(draw, val, box_w - 36, stat_value_font.size, min_size=16, bold=True)
        draw.text((bx0 + 18, by0 + 38), val, font=val_font, fill=th["accent"])
    fc_label_y = panel_y0 + panel_h + 34
    draw.text((PAD, fc_label_y), "DỰ BÁO 7 NGÀY TỚI", font=label_font, fill=th["muted"])
    cards_y0 = fc_label_y + 40
    cards_h = H - PAD - cards_y0
    card_gap = 14
    n_days = 7
    card_w = (W - 2 * PAD - (n_days - 1) * card_gap) / n_days
    days = weather_data["daily"]
    day_name_font = get_font(18, bold=True)
    range_font = get_font(19, bold=True)
    day_desc_font = get_font(15, bold=False)
    pct_font = get_font(14, bold=True)
    day_icon_size = 78
    for i in range(n_days):
        cx0 = PAD + i * (card_w + card_gap)
        cbox = [cx0, cards_y0, cx0 + card_w, cards_y0 + cards_h]
        is_today = (i == 0)
        _panel_shadow(img, cbox, radius=24, blur=12, offset=(0, 5), alpha=70)
        _panel(img, cbox, radius=24, fill_rgba=th["card"],
               border_rgba=(th["accent"] if is_today else th["card_border"]),
               border_w=2 if is_today else 1)
        if i < len(days):
            d = days[i]
            d_lbl, d_icon = wmo_label(d["code"])
            lbl_txt = day_label(i, d.get("date", ""))
            name_color = th["accent"] if is_today else th["text"]
            name_max_w = card_w - 24
            if d.get("precip_prob") is not None:
                pct_text = f"{round(d['precip_prob'])}%"
                pw = draw.textlength(pct_text, font=pct_font)
                pb_pad = 8
                pb_x1 = cx0 + card_w - 16
                pb_x0 = pb_x1 - pw - pb_pad * 2
                pb_y0 = cards_y0 + 16
                pb_y1 = pb_y0 + 24
                _panel(img, [pb_x0, pb_y0, pb_x1, pb_y1], radius=12,
                       fill_rgba=(0, 0, 0, 70), border_rgba=(255, 255, 255, 30), border_w=1)
                draw.text((pb_x0 + pb_pad, pb_y0 + 4), pct_text, font=pct_font, fill=th["accent"])
                name_max_w = pb_x0 - (cx0 + 16) - 6
            name_fit = _fit_font(draw, lbl_txt, name_max_w, 18, min_size=13, bold=True)
            draw.text((cx0 + 16, cards_y0 + 16), lbl_txt, font=name_fit, fill=name_color)
            icon_img2 = render_weather_icon(d_icon, day_icon_size)
            img.alpha_composite(icon_img2, (int(cx0 + card_w / 2 - day_icon_size / 2), cards_y0 + 54))
            range_text = f"{format_temp(d['temp_min'])}° - {format_temp(d['temp_max'])}°"
            rw = draw.textlength(range_text, font=range_font)
            draw.text((cx0 + card_w / 2 - rw / 2, cards_y0 + cards_h - 56), range_text,
                       font=range_font, fill=th["text"])
            dw = draw.textlength(d_lbl, font=day_desc_font)
            dw = min(dw, card_w - 12)
            desc_fit = _fit_font(draw, d_lbl, card_w - 12, 15, min_size=12, bold=False)
            dw = draw.textlength(d_lbl, font=desc_fit)
            draw.text((cx0 + card_w / 2 - dw / 2, cards_y0 + cards_h - 28), d_lbl,
                       font=desc_fit, fill=th["muted"])
    img.convert("RGB").save(out_path, quality=92)
    return W, H
def weatherCommand(self, message, data, userId, threadId, type):
    prefix = getattr(self, "prefix", ".")
    cmd_name = "weather"
    text = (getattr(message, "text", "") or "").strip()
    cmd_token = f"{prefix}{cmd_name}"
    args_raw = text[len(cmd_token):].strip() if text.lower().startswith(cmd_token.lower()) else text
    if not args_raw:
        guide = (
            f"TRA THỜI TIẾT THEO TỈNH/THÀNH\n\n"
            f"Cú pháp: {prefix}{cmd_name} <tên tỉnh> [theme]\n"
            f"Theme: (mặc định) | hong | xanh | cam | random"
        )
        self.replyMessageStyle(guide, data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    parts = args_raw.rsplit(" ", 1)
    theme_key = "dark"
    province_query = args_raw
    if len(parts) == 2:
        maybe_theme = _strip_accents(parts[1].lower())
        resolved = resolve_theme(maybe_theme)
        if resolved == "RANDOM":
            theme_key = random.choice(list(THEMES.keys()))
            province_query = parts[0]
        elif resolved != "INVALID":
            theme_key = resolved
            province_query = parts[0]
    province_query = province_query.strip()
    if not province_query:
        self.sendError(f"Thiếu tên tỉnh/thành.\nCú pháp: {prefix}{cmd_name} <tên tỉnh> [theme]", threadId, type, data)
        return
    geo = geocode_province(province_query)
    if geo is None:
        self.sendError(
            f"Không tìm thấy tỉnh/thành \"{province_query}\".\n"
            "Kiểm tra lại chính tả hoặc thử tên khác.",
            threadId, type, data,
        )
        return
    lat, lon, display_name = geo
    weather_data = fetch_weather(lat, lon)
    if weather_data is None:
        self.sendError("Không lấy được dữ liệu thời tiết lúc này, thử lại sau.", threadId, type, data)
        return
    ensure_dir(TMP_DIR)
    out_path = os.path.join(TMP_DIR, f"weather_{int(time.time() * 1000)}.jpg")
    img_w, img_h = render_weather_card(display_name, weather_data, theme_key, out_path)
    self.sendLocalImage(imagePath=out_path, message=Message(text=""), threadId=threadId, type=type,
                         width=img_w, height=img_h)
    try:
        os.remove(out_path)
    except OSError:
        pass
dependencies = {
    "name":        "weather",
    "permission":  0,
    "cooldown":    5,
    "description": "Tra thời tiết hiện tại + dự báo 3 ngày theo tỉnh/thành (ảnh card, 4 tông màu)",
    "alias":       ["thoitiet", "ttiet"],
    "main":        weatherCommand,
}