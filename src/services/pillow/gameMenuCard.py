from __future__ import annotations
import os
import random
from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw, ImageFont
def _resolve_font() -> tuple[str, str]:
    base = Path(__file__).resolve().parents[3] / "assets" / "font"
    candidates = [
        (base / "Goldman" / "Goldman-Bold.ttf", base / "Goldman" / "Goldman-Regular.ttf"),
        (base / "Opensans" / "static" / "OpenSans_Condensed-Bold.ttf",
         base / "Opensans" / "static" / "OpenSans_Condensed-Regular.ttf"),
    ]
    for bold, reg in candidates:
        if bold.exists() and reg.exists():
            return str(bold), str(reg)
    return (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
_FONT_BOLD_PATH, _FONT_REG_PATH = _resolve_font()
_font_cache: dict = {}
def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    path = _FONT_BOLD_PATH if bold else _FONT_REG_PATH
    key = (path, size)
    if key not in _font_cache:
        try:
            _font_cache[key] = ImageFont.truetype(path, size) if path else ImageFont.load_default()
        except Exception:
            _font_cache[key] = ImageFont.load_default()
    return _font_cache[key]
_BRIGHT_HUES = [60, 120, 180, 200]
def _random_bright_rgb() -> tuple[int, int, int]:
    hue = random.choice(_BRIGHT_HUES)
    sat = (random.randint(0, 4) + 95) / 100
    light = (random.randint(0, 4) + 80) / 100
    return _hsl_to_rgb(hue / 360, sat, light)
def _hsl_to_rgb(h: float, s: float, l: float) -> tuple[int, int, int]:
    if s == 0:
        v = int(l * 255)
        return v, v, v
    def hue2rgb(p, q, t):
        if t < 0: t += 1
        if t > 1: t -= 1
        if t < 1 / 6: return p + (q - p) * 6 * t
        if t < 1 / 2: return q
        if t < 2 / 3: return p + (q - p) * (2 / 3 - t) * 6
        return p
    q = l * (1 + s) if l < 0.5 else l + s - l * s
    p = 2 * l - q
    r = hue2rgb(p, q, h + 1 / 3)
    g = hue2rgb(p, q, h)
    b = hue2rgb(p, q, h - 1 / 3)
    return int(r * 255), int(g * 255), int(b * 255)
def _draw_gradient_text(canvas: Image.Image, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont,
                         canvas_width: int) -> int:
    x, y = xy
    draw = ImageDraw.Draw(canvas)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if tw <= 0:
        return 0
    mask = Image.new("L", (tw + 4, th + 8), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.text((-bbox[0] + 2, -bbox[1] + 2), text, font=font, fill=255)
    stops = [0.0, 0.25, 0.5, 0.75, 1.0]
    colors = [_random_bright_rgb() for _ in stops]
    grad_row = Image.new("RGB", (canvas_width, 1))
    gpx = grad_row.load()
    for px in range(canvas_width):
        t = px / max(canvas_width - 1, 1)
        for i in range(len(stops) - 1):
            if stops[i] <= t <= stops[i + 1]:
                local_t = (t - stops[i]) / max(stops[i + 1] - stops[i], 1e-6)
                c0, c1 = colors[i], colors[i + 1]
                gpx[px, 0] = tuple(int(c0[k] + (c1[k] - c0[k]) * local_t) for k in range(3))
                break
    grad_full = grad_row.resize((canvas_width, th + 8), Image.NEAREST)
    x0 = max(0, min(x - 2, canvas_width - (tw + 4)))
    grad_crop = grad_full.crop((x0, 0, x0 + (tw + 4), th + 8))
    canvas.paste(grad_crop, (x - 2, y - 2), mask)
    return tw
def _draw_white_text(canvas: Image.Image, xy: tuple[int, int], text: str, font: ImageFont.FreeTypeFont) -> int:
    draw = ImageDraw.Draw(canvas)
    draw.text(xy, text, font=font, fill=(255, 255, 255))
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]
def build_game_command_list(prefix: str = "!") -> list[dict]:
    return [
        {"icon": "🔖", "command": f"{prefix}login [tài khoản] [mật khẩu]", "description": "Ib cho bot để đăng nhập tài khoản game"},
        {"icon": "🔖", "command": f"{prefix}dangky [tài khoản] [mật khẩu]", "description": "Ib cho bot để đăng ký tài khoản game"},
        {"icon": "🔖", "command": f"{prefix}logout", "description": "Đăng xuất tài khoản game"},
        {"icon": "🔖", "command": f"{prefix}daily", "description": "Nhận phần thưởng hàng ngày"},
        {"icon": "🔖", "command": f"{prefix}mycard", "description": "Xem thông tin cá nhân"},
        {"icon": "🏆", "command": f"{prefix}rank", "description": "Xem top 10 người chơi giàu nhất"},
        {"icon": "🎲", "command": f"{prefix}nongtrai", "description": "Chơi trò chơi Nông Trại"},
        {"icon": "🎲", "command": f"{prefix}taixiu", "description": "Chơi trò chơi Tài Xỉu"},
        {"icon": "🎲", "command": f"{prefix}chanle", "description": "Chơi trò chơi Chẵn Lẻ"},
        {"icon": "🎲", "command": f"{prefix}baucua", "description": "Chơi trò chơi Bầu Cua"},
        {"icon": "🎲", "command": f"{prefix}keobuabao", "description": "Chơi trò chơi Kéo Búa Bao"},
        {"icon": "💰", "command": f"{prefix}bank [số tiền] [@người nhận]", "description": "Chuyển tiền cho người khác"},
    ]
def build_admin_command_list(prefix: str = "!") -> list[dict]:
    return [
        {"icon": "💰", "command": f"{prefix}buff [số tiền] [@người nhận]", "description": "Tặng tiền cho người chơi"},
        {"icon": "🔒", "command": f"{prefix}ban [@người chơi]", "description": "Khóa tài khoản người chơi"},
        {"icon": "🔓", "command": f"{prefix}unban [@người chơi]", "description": "Mở khóa tài khoản người chơi"},
    ]
SPACE = 36
LINE_H = 52
TITLE_SIZE = 28
LINE_SIZE = 28
def _measure_pass(items: list[dict], width: int, font: ImageFont.FreeTypeFont) -> int:
    tmp = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(tmp)
    y = 0
    for item in items:
        label = f"{item['icon']} {item['command']}"
        label_w = draw.textlength(label, font=font)
        value = f" -> {item['description']}"
        line_w = label_w + SPACE + draw.textlength(value, font=font)
        if line_w > width:
            y += LINE_H
        y += LINE_H
    return y
def create_game_menu_image(out_path: str, is_admin: bool = False, width: int = 760,
                            prefix: str = "!",
                            title: str = "📜 DANH SÁCH LỆNH TRÒ CHƠI 📜",
                            title_admin: str = "👑 Lệnh dành cho Admin 👑",
                            items: Optional[list[dict]] = None,
                            admin_items: Optional[list[dict]] = None) -> str:
    items = items if items is not None else build_game_command_list(prefix)
    admin_items = admin_items if admin_items is not None else build_admin_command_list(prefix)
    font_title = _font(TITLE_SIZE, bold=True)
    font_line = _font(LINE_SIZE, bold=True)
    y_temp = 60
    y_temp += _measure_pass(items, width, font_line)
    y_temp += 60
    if is_admin and admin_items:
        y_temp += _measure_pass(admin_items, width, font_line)
        y_temp += 60
    height = max(y_temp, 430)
    canvas = Image.new("RGB", (width, height))
    top, bot = (0x3B, 0x82, 0xF6), (0x11, 0x18, 0x27)
    try:
        import numpy as np
        yy = np.linspace(0, 1, height, dtype=np.float32)[:, None]
        row = np.array(top, dtype=np.float32) + (np.array(bot, dtype=np.float32) - np.array(top, dtype=np.float32)) * yy
        arr = np.repeat(row[:, None, :], width, axis=1).astype(np.uint8)
        canvas = Image.fromarray(arr, mode="RGB")
    except Exception:
        px = canvas.load()
        for row_y in range(height):
            t = row_y / max(height - 1, 1)
            col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            for col_x in range(width):
                px[col_x, row_y] = col
    y = 60
    _draw_gradient_text(canvas, (SPACE, y), title, font_title, width)
    y += 50
    def _draw_section(entries: list[dict], y: int) -> int:
        for item in entries:
            label = f"{item['icon']} {item['command']}"
            label_w = _draw_gradient_text(canvas, (SPACE, y), label, font_line, width)
            value = f" -> {item['description']}"
            value_w = ImageDraw.Draw(canvas).textlength(value, font=font_line)
            if label_w + SPACE + value_w > width:
                y += 52
                _draw_white_text(canvas, (SPACE + 20, y), value, font_line)
            else:
                _draw_white_text(canvas, (SPACE + int(label_w), y), value, font_line)
            y += 52
        return y
    y = _draw_section(items, y)
    if is_admin and admin_items:
        y += 30
        _draw_gradient_text(canvas, (SPACE, y), title_admin, font_title, width)
        y += 50
        y = _draw_section(admin_items, y)
    canvas.save(out_path, quality=95)
    return out_path