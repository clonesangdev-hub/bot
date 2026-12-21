import os, tempfile, re, ast
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from app.core.index import *
from app.core.compat import *
from src.services.pillow.menuListData import GAME_ITEMS, build
_EMO = re.compile(
    "[\U00010000-\U0010ffff\U0001F300-\U0001F9FF"
    "\u2600-\u26FF\u2700-\u27BF\uFE00-\uFE0F\u200d]+",
    flags=re.UNICODE
)
def _c(t): return _EMO.sub("", str(t or "")).strip()
PREFIX      = "_"
TITLE       = "DANH SACH LENH GAME"
TITLE_ADM   = "Lenh danh cho Admin"
FONT_SZ_TTL = 40
FONT_SZ_ADM = 32
FONT_SZ_ROW = 28
PADDING      = 40
BOX_SPACING  = 30
ROW_HEIGHT   = 88
TITLE_HEIGHT = 80
SECTION_GAP  = 20
BOX_H        = 70
BOX_RADIUS   = 12
MIN_BOX_W    = 400
PAGE_SIZE    = 12
def _resolve_command_text(message, data):
    try:
        content = getattr(data, "content", None)
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, dict):
            for k in ("text", "title"):
                v = content.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
    except Exception:
        pass
    return (getattr(message, "text", "") or "").strip()
def _find_games_dir():
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        if os.path.basename(d).lower() == "games":
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    for rel in ("src/commands/games", "src/command/games"):
        if os.path.isdir(rel):
            return os.path.abspath(rel)
    return None
def _extract_dependencies_dict(py_path):
    try:
        with open(py_path, "r", encoding="utf-8") as f:
            src = f.read()
        tree = ast.parse(src, filename=py_path)
    except Exception:
        return None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if "dependencies" in targets:
                try:
                    val = ast.literal_eval(node.value)
                    return val if isinstance(val, dict) else None
                except Exception:
                    out = {}
                    if isinstance(node.value, ast.Dict):
                        for k_node, v_node in zip(node.value.keys, node.value.values):
                            try:
                                k = ast.literal_eval(k_node)
                            except Exception:
                                continue
                            if k in ("name", "description", "alias", "permission"):
                                try:
                                    out[k] = ast.literal_eval(v_node)
                                except Exception:
                                    pass
                    return out or None
    return None
def _scan_game_commands(prefix):
    games_dir = _find_games_dir()
    items = []
    if not games_dir or not os.path.isdir(games_dir):
        return items
    self_abspath = os.path.abspath(__file__)
    for root, _dirs, files in os.walk(games_dir):
        for fn in sorted(files):
            if not fn.endswith(".py") or fn.startswith("_"):
                continue
            full = os.path.join(root, fn)
            if os.path.abspath(full) == self_abspath:
                continue
            deps = _extract_dependencies_dict(full)
            if not deps:
                continue
            name = deps.get("name")
            if not name:
                continue
            desc = deps.get("description") or ""
            items.append({"icon": "", "cmd": f"{prefix}{name}", "desc": desc})
    return items
BG_STOPS = [
    (0.0, (0x05, 0x2E, 0x2A)),
    (0.5, (0x02, 0x22, 0x1E)),
    (1.0, (0x00, 0x00, 0x00)),
]
CMD_FILL = (59, 130, 246, int(0.15 * 255))
CMD_BORD = (59, 130, 246, int(0.30 * 255))
DESC_FILL = (34, 197, 94, int(0.15 * 255))
DESC_BORD = (34, 197, 94, int(0.30 * 255))
TITLE_C1 = (0x60, 0xA5, 0xFA)
TITLE_C2 = (0xA7, 0x8B, 0xFA)
CMD_C1 = (0x60, 0xA5, 0xFA)
CMD_C2 = (0x3B, 0x82, 0xF6)
ADM_C1 = (0xF5, 0x9E, 0x0B)
ADM_C2 = (0xEF, 0x44, 0x44)
DESC_COL = (0xE2, 0xE8, 0xF0)
CACHE = Path(tempfile.gettempdir()) / "game_help_menu"
_FONT_NAMED_CANDIDATES_BOLD = [
    "assets/font/Tahoma/Tahoma-Bold.ttf",
    "assets/font/Tahoma-Bold.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Tahoma_Bold.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/tahomabd.ttf",
    "/system/fonts/Tahoma-Bold.ttf",
    "assets/font/BeVietnamPro/BeVietnamPro-Bold.ttf",
    "assets/font/Be Vietnam Pro/BeVietnamPro-Bold.ttf",
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf",
    "fonts/Roboto-Bold.ttf",
    "assets/fonts/BeVietnamPro-Bold.ttf",
    "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Bold.ttf",
]
_FONT_NAMED_CANDIDATES_REGULAR = [
    "assets/font/Tahoma/Tahoma.ttf",
    "assets/font/Tahoma.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Tahoma.ttf",
    "/system/fonts/Tahoma.ttf",
    "assets/font/BeVietnamPro/BeVietnamPro-Regular.ttf",
    "assets/font/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
    "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "modules/cache/font/BeVietnamPro-Regular.ttf",
    "fonts/BeVietnamPro-Regular.ttf",
    "fonts/Roboto-Regular.ttf",
    "assets/fonts/BeVietnamPro-Regular.ttf",
    "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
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
_FC = {}
def _font(sz, bold=True):
    key = (int(sz), bool(bold))
    if key in _FC: return _FC[key]
    named = _FONT_NAMED_CANDIDATES_BOLD if bold else _FONT_NAMED_CANDIDATES_REGULAR
    other = _FONT_NAMED_CANDIDATES_REGULAR if bold else _FONT_NAMED_CANDIDATES_BOLD
    font = None
    for p in named + other:
        try:
            if os.path.exists(p):
                font = ImageFont.truetype(p, sz)
                break
        except Exception:
            continue
    if font is None:
        sys_path = _scan_system_font(bold=bold)
        if sys_path:
            try:
                font = ImageFont.truetype(sys_path, sz)
            except Exception:
                font = None
    if font is None:
        font = ImageFont.load_default()
    _FC[key] = font
    return font
def _mw(d, t, sz, bold=True):
    return d.textlength(t, font=_font(sz, bold=bold))
def _utf16_len(t):
    return len(t.encode("utf-16-le")) // 2
def _make_bg(W, H):
    ys = np.linspace(0, 1, H, dtype=np.float32)
    stops_pos = np.array([s[0] for s in BG_STOPS], dtype=np.float32)
    stops_col = np.array([s[1] for s in BG_STOPS], dtype=np.float32)
    arr = np.empty((H, 3), dtype=np.float32)
    for ch in range(3):
        arr[:, ch] = np.interp(ys, stops_pos, stops_col[:, ch])
    arr = np.broadcast_to(arr[:, None, :], (H, W, 3))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
def _gtext(img, x, y, txt, sz, c1, c2, bold=True, anchor="la"):
    if not txt: return 0
    font = _font(sz, bold=bold)
    full_mask = Image.new("L", img.size, 0)
    fd = ImageDraw.Draw(full_mask)
    fd.text((x, y), txt, font=font, fill=255, anchor=anchor)
    bbox = fd.textbbox((x, y), txt, font=font, anchor=anchor)
    if bbox is None:
        return 0
    bx0, by0, bx1, by1 = bbox
    bx0, by0 = max(0, int(bx0)), max(0, int(by0))
    bx1, by1 = min(img.width, int(bx1) + 1), min(img.height, int(by1) + 1)
    if bx1 <= bx0 or by1 <= by0:
        return 0
    crop_mask = full_mask.crop((bx0, by0, bx1, by1))
    tw, th = crop_mask.size
    xs = np.linspace(0, 1, tw, dtype=np.float32)
    c1a, c2a = np.array(c1, dtype=np.float32), np.array(c2, dtype=np.float32)
    row = c1a[None, :] + (c2a - c1a)[None, :] * xs[:, None]
    grad_arr = np.broadcast_to(row[None, :, :], (th, tw, 3))
    rgba = Image.fromarray(np.clip(grad_arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    rgba.putalpha(crop_mask)
    img.alpha_composite(rgba, (bx0, by0))
    return bx1 - bx0
def _box(img, x, y, bw, bh, fill, border, r=BOX_RADIUS):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(
        (x, y, x + bw, y + bh), radius=r, fill=fill, outline=border, width=1
    )
    img.alpha_composite(ov)
def _calc(all_items):
    dummy = Image.new("RGB", (10, 10)); d = ImageDraw.Draw(dummy)
    max_command_w = 0.0
    max_desc_w = 0.0
    max_total_w = 0.0
    total_commands = len(all_items)
    for it in all_items:
        cmd_text = _c(it.get("cmd", ""))
        desc_text = _c(it.get("desc", ""))
        cw = _mw(d, cmd_text, FONT_SZ_ROW, bold=True)
        dw = _mw(d, desc_text, FONT_SZ_ROW, bold=True)
        max_command_w = max(max_command_w, cw)
        max_desc_w = max(max_desc_w, dw)
        max_total_w = max(max_total_w, cw + dw)
    command_box_w = max(MIN_BOX_W, max_command_w + 60)
    desc_box_w = max(MIN_BOX_W, max_desc_w + 60)
    total_width_final = PADDING * 2 + max_total_w + BOX_SPACING + 120
    total_height = (
        TITLE_HEIGHT
        + total_commands * ROW_HEIGHT
        + PADDING * 2
    )
    W = max(1, int(total_width_final))
    H = max(700, int(total_height))
    return W, H, command_box_w, desc_box_w
def _calc_h(items, admin_items):
    total_commands = len(items) + len(admin_items or [])
    h = TITLE_HEIGHT + total_commands * ROW_HEIGHT + PADDING * 2
    if admin_items:
        h += SECTION_GAP + TITLE_HEIGHT
    return max(700, h)
def _draw_command_section(img, draw, commands, start_y, W, section_title=None):
    cur_y = start_y
    if section_title:
        _gtext(img, PADDING, start_y, section_title, FONT_SZ_ADM, ADM_C1, ADM_C2, bold=True, anchor="ls")
        cur_y += 50
    total_available_w = W - PADDING * 2 - BOX_SPACING
    for it in commands:
        cmd_text = _c(it.get("cmd", ""))
        desc_text = _c(it.get("desc", ""))
        row_y = cur_y
        cmd_w = _mw(draw, cmd_text, FONT_SZ_ROW, bold=True)
        desc_w = _mw(draw, desc_text, FONT_SZ_ROW, bold=True)
        cmd_actual_w = cmd_w + 40
        desc_actual_w = desc_w + 40
        total_used_w = cmd_actual_w + desc_actual_w
        remaining_space = max(0.0, total_available_w - total_used_w)
        extra_per_box = remaining_space / 2
        final_cmd_w = cmd_actual_w + extra_per_box
        final_desc_w = desc_actual_w + extra_per_box
        cmd_box_x = PADDING
        cmd_box_y = row_y - 28
        _box(img, cmd_box_x, cmd_box_y, final_cmd_w, BOX_H, CMD_FILL, CMD_BORD)
        _gtext(img, cmd_box_x + 20, row_y + 15, cmd_text, FONT_SZ_ROW, CMD_C1, CMD_C2, bold=True, anchor="ls")
        desc_box_x = cmd_box_x + final_cmd_w + BOX_SPACING
        desc_box_y = row_y - 28
        _box(img, desc_box_x, desc_box_y, final_desc_w, BOX_H, DESC_FILL, DESC_BORD)
        dfont = _font(FONT_SZ_ROW, bold=True)
        max_desc_w_px = final_desc_w - 40
        words = desc_text.split(" ")
        line = ""
        line_y = row_y + 15
        lines = []
        for i, wd in enumerate(words):
            test_line = (line + wd + " ")
            test_w = draw.textlength(test_line, font=dfont)
            if test_w > max_desc_w_px and i > 0:
                lines.append(line)
                line = wd + " "
            else:
                line = test_line
        lines.append(line)
        for ln in lines:
            ln_stripped = ln.rstrip()
            draw.text((desc_box_x + final_desc_w - 20, line_y), ln_stripped,
                      font=dfont, fill=DESC_COL, anchor="rs")
            line_y += 30
        cur_y += ROW_HEIGHT
    return cur_y
def render_game_menu(items, out_path, admin_items=None):
    all_items = items + (admin_items or [])
    W, _, _, _ = _calc(all_items)
    H = _calc_h(items, admin_items)
    img = _make_bg(W, H)
    draw = ImageDraw.Draw(img)
    cur_y_title = PADDING + 20
    tt = _c(TITLE)
    _gtext(img, W / 2, cur_y_title, tt, FONT_SZ_TTL, TITLE_C1, TITLE_C2, bold=True, anchor="ms")
    line_y = cur_y_title + 15
    draw.line([(W / 2 - 150, line_y), (W / 2 + 150, line_y)], fill=TITLE_C1, width=3)
    cur_y = cur_y_title + 80
    cur_y = _draw_command_section(img, draw, items, cur_y, W, section_title=None)
    if admin_items:
        cur_y += SECTION_GAP
        cur_y = _draw_command_section(img, draw, admin_items, cur_y, W, section_title=_c(TITLE_ADM))
    final_h = min(H, int(cur_y + PADDING))
    img = img.crop((0, 0, W, max(final_h, 1)))
    img.convert("RGB").save(out_path, "PNG", optimize=True)
    return W, img.height
def handle_game(this, message, data, userId, threadId, type):
    all_items = _scan_game_commands(PREFIX) or build(GAME_ITEMS, PREFIX)
    admin_items = build([
        {"icon": "", "cmd": "{p}money buff", "desc": "Tang tien cho nguoi choi"},
        {"icon": "", "cmd": "{p}ban",         "desc": "Khoa tai khoan nguoi choi"},
        {"icon": "", "cmd": "{p}unban",       "desc": "Mo khoa tai khoan nguoi choi"},
    ], PREFIX)
    total_items = len(all_items)
    num_pages = max(1, -(-total_items // PAGE_SIZE))
    raw = _resolve_command_text(message, data)
    parts = raw.split()
    page = 1
    for p in parts[1:]:
        if p.lstrip("-").isdigit():
            page = int(p)
            break
    page = max(1, min(page, num_pages))
    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE
    page_items = all_items[start:end]
    page_admin_items = admin_items if page == 1 else None
    CACHE.mkdir(exist_ok=True)
    out = str(CACHE / f"game_menu_p{page}.png")
    try:
        img_w, img_h = render_game_menu(page_items, out, page_admin_items)
        name = getattr(message, "dName", None) or "ban"
        header = "🌞 DANH SÁCH LỆNH GAME🌞 - "
        tag = f"@{name}"
        if num_pages > 1:
            page_suffix = f"\nPage {page}/{num_pages} — gõ \"{PREFIX}game <số trang>\" để xem tiếp"
        else:
            page_suffix = ""
        caption = f"{header}{tag}{page_suffix}"
        mention = Mention(userId, length=_utf16_len(tag), offset=_utf16_len(header))
        this.sendLocalImage(out, threadId, type,
            message=Message(text=caption, mention=mention),
            width=img_w, height=img_h)
    except Exception as e:
        this.sendMFailed(f"Loi render: {e}", userId, threadId, type, data=data)
dependencies = {
    "name":        "game",
    "permission":  0,
    "cooldown":    5,
    "description": "Xem danh sach lenh game (them so trang neu nhieu lenh, vd 'game 2')",
    "alias":       ["gamemenu", "games"],
    "main":        handle_game,
}