import os
import time
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from src.services.utils.jsonio import *
from api.util.Enum import ThreadType, PermissionLevel
from api.util.msg import Message, Mention
_BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
_FONT_CACHE = {}
_FONT_BOLD_PATHS = [
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf",
    "assets/fonts/BeVietnamPro-Bold.ttf",
    os.path.join(_BASE_DIR, "fonts", "BeVietnamPro-Bold.ttf"),
]
_FONT_EXTRABOLD_PATHS = [
    "data/assets/fonts/BeVietnamPro-ExtraBold.ttf",
    "fonts/BeVietnamPro-ExtraBold.ttf",
    "assets/fonts/BeVietnamPro-ExtraBold.ttf",
    os.path.join(_BASE_DIR, "fonts", "BeVietnamPro-ExtraBold.ttf"),
]
_FONT_SCAN_DIRS = ["/system/fonts/", "/usr/share/fonts/",
                   "/data/data/com.termux/files/usr/share/fonts/"]
_font_scan_cache = {}
_FONT_KNOWN_GOOD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/system/fonts/Roboto-Bold.ttf",
    "/system/fonts/NotoSans-Bold.ttf",
    "/system/fonts/DroidSans-Bold.ttf",
]
def _scan_system_font():
    if "bold" in _font_scan_cache:
        return _font_scan_cache["bold"]
    found = None
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base):
            for fn in files:
                low = fn.lower()
                if not low.endswith((".ttf", ".otf")):
                    continue
                if "bold" in low and "italic" not in low and "oblique" not in low:
                    found = os.path.join(root, fn)
                    break
            if found:
                break
        if found:
            break
    _font_scan_cache["bold"] = found
    return found
def _get_font(paths, size):
    key = (tuple(paths), size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for p in paths:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    for p in _FONT_KNOWN_GOOD:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    sysfont = _scan_system_font()
    if sysfont:
        try:
            f = ImageFont.truetype(sysfont, size)
            _FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    try:
        f = ImageFont.load_default(size=size)
    except TypeError:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f
def F_BOLD(size):  return _get_font(_FONT_BOLD_PATHS, size)
def F_XBOLD(size): return _get_font(_FONT_EXTRABOLD_PATHS, size)
STYLE_SETTINGS_KEY = "styleHelp"
_DEFAULT_STYLE_0 = (
    "Gõ {prefix}menu để xem danh sách lệnh\n"
    "Gõ {prefix}help để xem hướng dẫn sử dụng bot"
)
def _style_data(self):
    settings = read_settings(self.uid)
    data = settings.get(STYLE_SETTINGS_KEY)
    if not isinstance(data, dict) or not isinstance(data.get("items"), dict) or not data.get("items"):
        data = {"active": 0, "items": {"0": _DEFAULT_STYLE_0}}
        settings[STYLE_SETTINGS_KEY] = data
        write_settings(self.uid, settings)
    data.setdefault("active", 0)
    return data
def _save_style_data(self, data):
    settings = read_settings(self.uid)
    settings[STYLE_SETTINGS_KEY] = data
    write_settings(self.uid, settings)
def get_active_style_text(self):
    data = _style_data(self)
    items = data.get("items", {})
    active = str(data.get("active", 0))
    return items.get(active) or items.get("0") or _DEFAULT_STYLE_0
COL_BG        = (10, 12, 19)
COL_CARD      = (16, 19, 30)
COL_CARD_HI   = (20, 18, 36)
COL_BORDER    = (37, 41, 58)
COL_BORDER_HI = (139, 92, 246)
COL_WHITE     = (240, 241, 246)
COL_BODY      = (198, 201, 214)
COL_GRAY      = (137, 142, 160)
COL_VIOLET    = (147, 112, 245)
COL_GREEN     = (34, 175, 121)
COL_GREEN_BG  = (19, 58, 46)
COL_CHIP_BG   = (26, 29, 44)
def _rounded_rect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
def _apply_grain(img, opacity=0.045):
    w, h = img.size
    noise = Image.frombytes("L", (w, h), os.urandom(w * h))
    noise = noise.point(lambda p: 128 + int((p - 128) * 0.55))
    alpha = Image.new("L", (w, h), int(255 * opacity))
    noise_rgba = Image.merge("RGBA", (noise, noise, noise, alpha))
    base = img.convert("RGBA")
    out = Image.alpha_composite(base, noise_rgba)
    return out.convert("RGB")
def _soft_blob(w, h, color, alpha=70):
    blob = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(blob)
    d.ellipse([0, 0, w, h], fill=color + (alpha,))
    blob = blob.filter(ImageFilter.GaussianBlur(max(w, h) // 5))
    return blob
def _wrap_lines(text, font, max_width, max_lines):
    import re as _re
    text = _re.sub(
        "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U0001F900-\U0001F9FF\u2B00-\u2BFF\uFE0F]+",
        "", text,
    )
    out_lines = []
    for para in text.split("\n"):
        if para == "":
            out_lines.append("")
            continue
        words = para.split(" ")
        cur = ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if font.getlength(trial) <= max_width or not cur:
                cur = trial
            else:
                out_lines.append(cur)
                cur = wd
        out_lines.append(cur)
    if len(out_lines) > max_lines:
        out_lines = out_lines[:max_lines]
        last = out_lines[-1]
        while font.getlength(last + "…") > max_width and len(last) > 1:
            last = last[:-1]
        out_lines[-1] = last.rstrip() + "…"
    return out_lines
def _draw_pill(draw, xy, text, font, fg, bg, pad_x=14, pad_y=7, outline=None):
    x, y = xy
    tw = font.getlength(text)
    th = font.size
    box = [x, y, x + tw + pad_x * 2, y + th + pad_y * 2]
    draw.rounded_rectangle(box, radius=(box[3] - box[1]) / 2, fill=bg, outline=outline,
                            width=2 if outline else 0)
    draw.text((x + pad_x, y + pad_y - 2), text, font=font, fill=fg)
    return box
def render_style_gallery(items, active, out_path):
    active = str(active)
    keys = sorted(items.keys(), key=lambda k: int(k))
    n = len(keys)
    cols = 3
    rows = max(1, (n + cols - 1) // cols)
    W = 1080
    PAD = 44
    GAP = 22
    CARD_W = (W - PAD * 2 - GAP * (cols - 1)) // cols
    CARD_H = 330
    HEADER_H = 168
    FOOTER_H = 92
    GRID_H = rows * CARD_H + (rows - 1) * GAP
    H = HEADER_H + GRID_H + FOOTER_H + PAD
    img = Image.new("RGB", (W, H), COL_BG)
    draw = ImageDraw.Draw(img)
    f_title   = F_XBOLD(50)
    f_sub     = F_BOLD(21)
    f_badge   = F_BOLD(20)
    f_card_pl = F_BOLD(18)
    f_body    = F_BOLD(21)
    f_footer  = F_BOLD(20)
    f_num     = F_XBOLD(22)
    draw.text((PAD, 34), "STYLE ", font=f_title, fill=COL_WHITE)
    w_style = f_title.getlength("STYLE ")
    draw.text((PAD + w_style, 34), "HELP", font=f_title, fill=COL_VIOLET)
    draw.text((PAD, 100), "Chọn phong cách giúp đỡ của bot khi gõ prefix",
               font=f_sub, fill=COL_GRAY)
    badge_text = f"ĐANG DÙNG STYLE {active}"
    bw = f_badge.getlength(badge_text) + 40
    bx = W - PAD - bw
    _draw_pill(draw, (bx, 40), badge_text, f_badge, (230, 255, 244), COL_GREEN_BG)
    draw.rounded_rectangle([bx, 40, bx + bw, 40 + f_badge.size + 14], radius=(f_badge.size + 14) / 2,
                            outline=COL_GREEN, width=2)
    body_pad_x = 26
    body_top_gap = 78
    body_max_w = CARD_W - body_pad_x * 2
    line_h = 30
    max_lines = (CARD_H - body_top_gap - 26) // line_h
    for i, k in enumerate(keys):
        r, c = divmod(i, cols)
        x0 = PAD + c * (CARD_W + GAP)
        y0 = HEADER_H + r * (CARD_H + GAP)
        x1, y1 = x0 + CARD_W, y0 + CARD_H
        is_active = (k == active)
        card_fill = COL_CARD_HI if is_active else COL_CARD
        card_border = COL_BORDER_HI if is_active else COL_BORDER
        draw.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=card_fill,
                                outline=card_border, width=3 if is_active else 2)
        _draw_pill(draw, (x0 + 22, y0 + 20), f"STYLE {k}", f_card_pl,
                   COL_GRAY, COL_CHIP_BG)
        if is_active:
            tag = "ĐANG DÙNG"
            tw = f_card_pl.getlength(tag) + 26
            _draw_pill(draw, (x1 - 22 - tw, y0 + 20), tag, f_card_pl,
                       COL_WHITE, COL_VIOLET)
        draw.line([x0 + 22, y0 + 66, x1 - 22, y0 + 66], fill=card_border, width=2)
        lines = _wrap_lines(items[k], f_body, body_max_w, max_lines)
        ty = y0 + body_top_gap
        for ln in lines:
            draw.text((x0 + body_pad_x, ty), ln, font=f_body, fill=COL_BODY)
            ty += line_h
        chip_c = COL_VIOLET if is_active else (58, 62, 82)
        chip_r = 22
        ccx, ccy = x0 + 30, y1
        draw.rounded_rectangle([ccx - chip_r, ccy - chip_r, ccx + chip_r, ccy + chip_r],
                                radius=8, fill=chip_c)
        ntxt = str(k)
        ntw = f_num.getlength(ntxt)
        draw.text((ccx - ntw / 2, ccy - chip_r + 8), ntxt, font=f_num, fill=COL_WHITE)
    footer_text = "Gõ: style help eq <số> để chọn phong cách"
    fw = f_footer.getlength(footer_text)
    draw.text(((W - fw) / 2, H - FOOTER_H + 18), footer_text, font=f_footer, fill=COL_GRAY)
    blob = _soft_blob(420, 260, COL_VIOLET, alpha=55)
    img_rgba = img.convert("RGBA")
    img_rgba.alpha_composite(blob, (W - 340, -140))
    img = img_rgba.convert("RGB")
    img = _apply_grain(img, opacity=0.045)
    img.save(out_path, "PNG")
    return out_path
_TITLE_SETTINGS_KEY = "titleStyle"
_TITLE_COLOR_MAP = {
    "blue": "c_1a73e8",
    "red":  "c_db342e",
    "org":  "c_f27806",
    "yel":  "c_f7b503",
}
_TITLE_DEFAULT_COLORS = {
    "SUCCESS": "c_15a85f",
    "WARNING": "c_f7b503",
    "ERROR":   "c_db342e",
    "INFO":    "c_1a73e8",
    "IGNORE":  "c_f27806",
}
_TITLE_KEY_ALIAS = {"FAILED": "ERROR"}
def _ts_load(uid):
    return read_settings(uid).get(_TITLE_SETTINGS_KEY, {})
def _ts_save(uid, ts):
    cfg = read_settings(uid)
    cfg[_TITLE_SETTINGS_KEY] = ts
    write_settings(uid, cfg)
_MIX_COLORS = [
    "c_db342e",
    "c_f27806",
    "c_f7b503",
    "c_15a85f",
    "c_1a73e8",
    "c_9370f5",
]
def _dem_utf16_local(s):
    return len(s.encode("utf-16-le")) // 2
def build_mix_styles(uid, text, start_cursor=0, size=None, bold=True, underline=False, strike=False, italic=False):
    if size is None:
        cfg  = read_settings(uid)
        size = cfg.get("titleFontSize", 12)
    parts = ["b"] if bold else []
    if underline:
        parts.append("u")
    if strike:
        parts.append("s")
    if italic:
        parts.append("i")
    parts.append(f"f_{size}")
    base_tag = ",".join(parts)
    styles = []
    cursor = start_cursor
    ci = 0
    for ch in text:
        ch_len = _dem_utf16_local(ch)
        if ch.strip():
            color = _MIX_COLORS[ci % len(_MIX_COLORS)]
            styles.append({"start": cursor, "len": ch_len, "st": f"{color},{base_tag}"})
            ci += 1
        cursor += ch_len
    return styles
def get_title_style(uid, title_key):
    orig_key = title_key
    title_key = _TITLE_KEY_ALIAS.get(title_key, title_key)
    ts = _ts_load(uid)
    default_color = _TITLE_DEFAULT_COLORS.get(title_key, "c_15a85f")
    text      = ts.get("set_all") or ts.get(f"set_{title_key}") or ts.get(f"set_{orig_key}") or orig_key
    color     = ts.get("color_all") or default_color
    underline = (
        ts.get("gc_all", False) or ts.get(f"gc_{title_key}", False)
        or ts.get("gcv_all", False) or ts.get(f"gcv_{title_key}", False)
    )
    strike  = ts.get("gcv_all", False) or ts.get(f"gcv_{title_key}", False)
    italic  = ts.get("italic_all", False)
    mix     = ts.get("mix", False)
    bold    = ts.get("bold_all", False) and not italic
    return {"text": text, "color": color, "underline": underline, "strike": strike,
            "italic": italic, "bold": bold, "mix": mix}
def build_title_tag(uid, title_key):
    cfg  = read_settings(uid)
    size = cfg.get("titleFontSize", 12)
    info = get_title_style(uid, title_key)
    parts = [info["color"]]
    if info["bold"]:
        parts.append("b")
    parts.append(f"f_{size}")
    if info["underline"]:
        parts.append("u")
    if info["strike"]:
        parts.append("s")
    if info["italic"]:
        parts.append("i")
    return ",".join(parts)
def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2
COLOR_VIOLET = "c_9370f5"
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_RED    = "c_db342e"
def _send_titled(self, threadId, type, title, body, color_hex=COLOR_VIOLET, userId=None):
    import json as _json
    ts_now = _ts_load(self.uid)
    _bold_all   = ts_now.get("bold_all", False)
    _gc_all     = ts_now.get("gc_all", False)
    _gcv_all    = ts_now.get("gcv_all", False)
    _italic_all = ts_now.get("italic_all", False)
    display_title = title
    title_styles  = None
    _default_parts = [color_hex]
    if _bold_all:
        _default_parts.append("b")
    _default_parts.append("f_16")
    if _gc_all or _gcv_all:
        _default_parts.append("u")
    if _gcv_all:
        _default_parts.append("s")
    if _italic_all:
        _default_parts.append("i")
    tag = ",".join(_default_parts)
    if title in _TITLE_DEFAULT_COLORS or title in _TITLE_KEY_ALIAS:
        try:
            info = get_title_style(self.uid, title)
            display_title = info["text"]
            if info.get("mix"):
                title_styles = build_mix_styles(
                    self.uid, display_title, start_cursor=0, size=16,
                    bold=info["bold"], underline=info["underline"], strike=info["strike"],
                    italic=info["italic"],
                )
            else:
                t_parts = [info["color"]]
                if info["bold"]:
                    t_parts.append("b")
                t_parts.append("f_16")
                if info["underline"]:
                    t_parts.append("u")
                if info["strike"]:
                    t_parts.append("s")
                if info["italic"]:
                    t_parts.append("i")
                tag = ",".join(t_parts)
        except Exception:
            pass
    prefix_tag = ""
    mention = None
    if userId:
        try:
            name = self.userName(userId)
            prefix_tag = f"@{name}\n"
            tag_len = _utf16_len(f"@{name}")
            try:
                mention = Mention(str(userId), tag_len, 0, False)
            except TypeError:
                mention = Mention(str(userId), length=tag_len, offset=0, auto_format=False)
        except Exception:
            prefix_tag = ""
            mention = None
    tag_len = _utf16_len(prefix_tag)
    full_text = f"{prefix_tag}{display_title}\n{body}" if body else f"{prefix_tag}{display_title}"
    if title_styles is not None:
        style_list = [{**s, "start": s["start"] + tag_len} for s in title_styles]
    else:
        style_list = [{"start": tag_len, "len": _utf16_len(display_title), "st": tag}]
    if body:
        body_parts = []
        if _bold_all:
            body_parts.append("b")
        if _gc_all or _gcv_all:
            body_parts.append("u")
        if _gcv_all:
            body_parts.append("s")
        if _italic_all:
            body_parts.append("i")
        if body_parts:
            body_parts.append("f_12")
            body_start = tag_len + _utf16_len(display_title + "\n")
            style_list.append({"start": body_start, "len": _utf16_len(body), "st": ",".join(body_parts)})
    try:
        msg = Message(text=full_text, mention=mention) if mention else Message(text=full_text)
        msg.style = _json.dumps({"styles": style_list, "ver": 0})
        return self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[style] _send_titled lỗi: {e}")
        try:
            return self.sendMessage(Message(text=full_text), threadId, type)
        except Exception:
            return None
def _reply(self, threadId, type, text):
    try:
        self.sendMessage(Message(text=text), threadId, type)
    except Exception as e:
        logger.error(f"[style] reply lỗi: {e}")
WRONG_CMD_COOLDOWN_SECONDS = 8
_WRONG_CMD_COOLDOWN = {}
def _send_wrong_cmd_tag(self, threadId, type, userId):
    key = (str(threadId), str(userId or ""))
    now = time.time()
    last = _WRONG_CMD_COOLDOWN.get(key, 0)
    if now - last < WRONG_CMD_COOLDOWN_SECONDS:
        return
    _WRONG_CMD_COOLDOWN[key] = now
    if not userId:
        return
    import json as _json
    try:
        name = self.userName(userId)
        tag = f"@{name}"
        tag_len = _utf16_len(tag)
        try:
            mention = Mention(str(userId), tag_len, 0, False)
        except TypeError:
            mention = Mention(str(userId), length=tag_len, offset=0, auto_format=False)
        msg = Message(text=tag, mention=mention)
        msg.style = _json.dumps({
            "styles": [{"start": 0, "len": tag_len, "st": f"{COLOR_YELLOW},b"}],
            "ver": 0,
        })
        self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[style] _send_wrong_cmd_tag lỗi: {e}")
def _extract_quoted_text(data):
    quote = getattr(data, "quote", None)
    if not quote:
        return None
    for attr in ("msg", "content", "text", "title", "message", "body"):
        v = quote.get(attr) if isinstance(quote, dict) else getattr(quote, attr, None)
        if v:
            return str(v).strip()
    return None
def _cmd_style_gallery(self, threadId, type, userId=None):
    ds = _style_data(self)
    items, active = ds["items"], ds["active"]
    prefix_sample = getattr(self, "prefix", "*") or "*"
    preview_items = {}
    for k, v in items.items():
        try:
            preview_items[k] = v.format(name="Bạn", prefix=prefix_sample)
        except Exception:
            preview_items[k] = v
    out_path = os.path.join("data", "cache", f"style_help_{threadId}_{int(time.time()*1000)}.png")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    render_style_gallery(preview_items, active, out_path)
    try:
        with Image.open(out_path) as im:
            w, h = im.size
        self.sendLocalImage(out_path, threadId, type, width=w, height=h)
    except Exception as e:
        logger.error(f"[style] gửi ảnh gallery lỗi: {e}")
        _send_titled(self, threadId, type, "FAILED", f"Lỗi gửi ảnh: {e}", COLOR_RED, userId=userId)
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass
def _cmd_style_eq(self, threadId, type, sub_args, userId=None):
    if len(sub_args) < 2 or not sub_args[1].isdigit():
        _send_wrong_cmd_tag(self, threadId, type, userId)
        return
    n = sub_args[1]
    ds = _style_data(self)
    if n not in ds["items"]:
        _send_titled(self, threadId, type, "WARNING",
                      f"Style {n} chưa tồn tại. Gõ `style help` để xem danh sách.", COLOR_YELLOW, userId=userId)
        return
    ds["active"] = int(n)
    _save_style_data(self, ds)
    _send_titled(self, threadId, type, "SUCCESS", f"Đã chuyển sang STYLE {n}.", COLOR_GREEN, userId=userId)
def _cmd_style_add(self, threadId, type, message, data, raw_text, userId=None):
    parts = raw_text.split(None, 3)
    inline_text = parts[3].strip() if len(parts) > 3 else ""
    content = inline_text or _extract_quoted_text(data)
    if not content:
        _send_titled(self, threadId, type, "WARNING",
                      "Reply vào tin nhắn muốn lưu rồi gõ `style help add`,\n"
                      "hoặc gõ thẳng: `style help add <nội dung>`.\n"
                      "Có thể dùng {name} (tên người gõ) và {prefix} (ký tự lệnh) trong nội dung.", COLOR_YELLOW, userId=userId)
        return
    ds = _style_data(self)
    existing = [int(k) for k in ds["items"].keys() if k.isdigit()]
    new_idx = (max(existing) + 1) if existing else 0
    ds["items"][str(new_idx)] = content
    _save_style_data(self, ds)
    _send_titled(self, threadId, type, "SUCCESS",
                  f"Đã lưu thành STYLE {new_idx}.\nGõ `style help eq {new_idx}` để dùng ngay, "
                  f"hoặc `style help` để xem lại thư viện.", COLOR_GREEN, userId=userId)
def _cmd_style_del(self, threadId, type, sub_args, userId=None):
    if len(sub_args) < 2 or not sub_args[1].isdigit():
        _send_wrong_cmd_tag(self, threadId, type, userId)
        return
    n = sub_args[1]
    ds = _style_data(self)
    if n not in ds["items"]:
        _send_titled(self, threadId, type, "WARNING", f"Style {n} không tồn tại.", COLOR_YELLOW, userId=userId)
        return
    if len(ds["items"]) <= 1:
        _send_titled(self, threadId, type, "WARNING",
                      "Không thể xoá — phải còn lại ít nhất 1 style.", COLOR_YELLOW, userId=userId)
        return
    del ds["items"][n]
    if str(ds["active"]) == n:
        remaining = sorted(int(k) for k in ds["items"].keys())
        ds["active"] = remaining[0]
    _save_style_data(self, ds)
    _send_titled(self, threadId, type, "SUCCESS", f"Đã xoá STYLE {n}.", COLOR_GREEN, userId=userId)
def _cmd_style_clean(self, threadId, type, userId=None):
    ds = {"active": 0, "items": {"0": _DEFAULT_STYLE_0}}
    _save_style_data(self, ds)
    _send_titled(self, threadId, type, "SUCCESS",
                 "Đã xoá toàn bộ style đã lưu, quay về STYLE mặc định gốc.",
                 COLOR_GREEN, userId=userId)
def _send_help_bold_cmds(self, threadId, type, title, lines, color_hex=COLOR_VIOLET, userId=None):
    import json as _json
    ts_now0 = _ts_load(self.uid)
    _default_parts0 = [color_hex]
    if ts_now0.get("bold_all", False):
        _default_parts0.append("b")
    _default_parts0.append("f_16")
    if ts_now0.get("gc_all", False) or ts_now0.get("gcv_all", False):
        _default_parts0.append("u")
    if ts_now0.get("gcv_all", False):
        _default_parts0.append("s")
    if ts_now0.get("italic_all", False):
        _default_parts0.append("i")
    tag = ",".join(_default_parts0)
    display_title = title
    if title in _TITLE_DEFAULT_COLORS or title in _TITLE_KEY_ALIAS:
        try:
            info = get_title_style(self.uid, title)
            display_title = info["text"]
            t_parts = [info["color"]]
            if info["bold"]:
                t_parts.append("b")
            t_parts.append("f_16")
            if info["underline"]:
                t_parts.append("u")
            if info["strike"]:
                t_parts.append("s")
            if info["italic"]:
                t_parts.append("i")
            tag = ",".join(t_parts)
        except Exception:
            pass
    ts_now      = _ts_load(self.uid)
    _bold_all   = ts_now.get("bold_all", False)
    _gc_all     = ts_now.get("gc_all", False)
    _gcv_all    = ts_now.get("gcv_all", False)
    _italic_all = ts_now.get("italic_all", False)
    cmd_parts = []
    if _bold_all:
        cmd_parts.append("b")
    if _gc_all or _gcv_all:
        cmd_parts.append("u")
    if _gcv_all:
        cmd_parts.append("s")
    if _italic_all:
        cmd_parts.append("i")
    cmd_parts.append("f_12")
    cmd_tag = ",".join(cmd_parts)
    body_parts = []
    for cmd, desc in lines:
        body_parts.append(cmd + (f" {desc}" if desc else ""))
    body = "\n".join(body_parts)
    full_text = f"{display_title}\n{body}" if body else display_title
    styles = [{"start": 0, "len": _utf16_len(display_title), "st": tag}]
    cursor = _utf16_len(display_title) + 1
    for cmd, desc in lines:
        styles.append({"start": cursor, "len": _utf16_len(cmd), "st": cmd_tag})
        cursor += _utf16_len(cmd)
        if desc:
            cursor += _utf16_len(f" {desc}")
        cursor += 1
    try:
        msg = Message(text=full_text)
        msg.style = _json.dumps({"styles": styles, "ver": 0})
        return self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f"[style] _send_help_bold_cmds lỗi: {e}")
        try:
            return self.sendMessage(Message(text=full_text), threadId, type)
        except Exception:
            return None
def _cmd_style_name(self, threadId, type, args, userId=None):
    if not args:
        p = self.prefix
        _send_help_bold_cmds(self, threadId, type, "SUCCESS", [
            (f"{p}style name <blue|red|org|yel>", "— đổi màu tất cả title"),
            (f"{p}style name off",                "— về màu mặc định"),
            (f"{p}style name set <tên|off>",       "— đổi / xoá chữ title tuỳ ý"),
            (f"{p}style name gc <-all|TITLE>",     "— gạch chân (title chỉ định hoặc -all cho toàn bộ)"),
            (f"{p}style name gcv <-all|TITLE>",    "— gạch ngang + gạch chân (title chỉ định hoặc -all)"),
            (f"{p}style name gcoff",                "— tắt toàn bộ gạch chân/ngang"),
            (f"{p}style name id <all|off>",         "— in đậm toàn bộ chữ bot / tắt"),
            (f"{p}style name italic <all|off>",     "— in nghiêng toàn bộ chữ bot / tắt"),
            (f"{p}style name mix <all|off>",        "— mỗi chữ 1 màu riêng (rainbow) trong title / tắt"),
            (f"{p}style name mix acp <on|off>",     "— mix màu cho TOÀN BỘ chữ bot (cả nội dung) / tắt"),
            (f"{p}style name clean",                 "— xoá hết tuỳ chỉnh, về mặc định"),
        ], COLOR_GREEN, userId=userId)
        return
    sub = args[0].lower()
    ts  = _ts_load(self.uid)
    if sub == "off":
        ts.pop("color_all", None)
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     "Đã tắt màu tuỳ chỉnh", COLOR_GREEN, userId=userId)
        return
    if sub == "set":
        if len(args) < 2:
            _send_wrong_cmd_tag(self, threadId, type, userId)
            return
        opt = args[1].lower()
        if opt == "off":
            ts.pop("set_all", None)
            for k in [k for k in ts if k.startswith("set_")]:
                ts.pop(k)
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã xoá tên tuỳ chỉnh", COLOR_GREEN, userId=userId)
            return
        new_name = " ".join(args[1:]).strip()
        ts["set_all"] = new_name
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     f"Đã đổi tất cả title thành: \"{new_name}\"", COLOR_GREEN, userId=userId)
        return
    if sub in ("setoff", "set_off"):
        ts.pop("set_all", None)
        for k in [k for k in ts if k.startswith("set_")]:
            ts.pop(k)
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     "Đã xoá tên tuỳ chỉnh", COLOR_GREEN, userId=userId)
        return
    if sub == "gc":
        opt = args[1].lower() if len(args) >= 2 else ""
        if opt in ("-all", "all"):
            ts["gc_all"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã bật gạch chân cho all",
                         COLOR_GREEN, userId=userId)
        elif opt and not opt.startswith("-"):
            target = opt.upper()
            ts[f"gc_{target}"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         f"Đã bật gạch chân cho {target}", COLOR_GREEN, userId=userId)
        else:
            ts["gc_SUCCESS"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã bật gạch chân cho SUCCESS", COLOR_GREEN, userId=userId)
        return
    if sub == "gcv":
        opt = args[1].lower() if len(args) >= 2 else ""
        if opt in ("-all", "all"):
            ts["gcv_all"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã bật gạch ngang + gạch chân cho all",
                         COLOR_GREEN, userId=userId)
        elif opt and not opt.startswith("-"):
            target = opt.upper()
            ts[f"gcv_{target}"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         f"Đã bật gạch ngang + gạch chân cho {target}", COLOR_GREEN, userId=userId)
        else:
            ts["gcv_SUCCESS"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã bật gạch ngang + gạch chân cho SUCCESS", COLOR_GREEN, userId=userId)
        return
    if sub in ("gcoff", "gc_off"):
        ts.pop("gc_all", None)
        ts.pop("gcv_all", None)
        for k in [k for k in ts if k.startswith("gc_") or k.startswith("gcv_")]:
            ts.pop(k)
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     "Đã tắt gạch chân/ngang cho all", COLOR_GREEN, userId=userId)
        return
    if sub == "id":
        opt = args[1].lower() if len(args) >= 2 else ""
        if opt == "all":
            ts["bold_all"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã bật in đậm cho all", COLOR_GREEN, userId=userId)
        elif opt == "off":
            ts.pop("bold_all", None)
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã tắt in đậm cho all", COLOR_GREEN, userId=userId)
        else:
            _send_wrong_cmd_tag(self, threadId, type, userId)
        return
    if sub in ("idoff", "id_off"):
        ts.pop("bold_all", None)
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     "Đã tắt in đậm cho all", COLOR_GREEN, userId=userId)
        return
    if sub == "italic":
        opt = args[1].lower() if len(args) >= 2 else ""
        if opt == "all":
            ts["italic_all"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã bật in nghiêng cho all", COLOR_GREEN, userId=userId)
        elif opt == "off":
            ts.pop("italic_all", None)
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã tắt in nghiêng cho all", COLOR_GREEN, userId=userId)
        else:
            _send_wrong_cmd_tag(self, threadId, type, userId)
        return
    if sub in ("italicoff", "italic_off"):
        ts.pop("italic_all", None)
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     "Đã tắt in nghiêng cho all", COLOR_GREEN, userId=userId)
        return
    if sub == "mix":
        opt = args[1].lower() if len(args) >= 2 else "all"
        if opt == "acp":
            opt2 = args[2].lower() if len(args) >= 3 else ""
            if opt2 == "on":
                ts["mix_all"] = True
                _ts_save(self.uid, ts)
                _send_titled(self, threadId, type, "SUCCESS",
                             "Đã bật mix màu cho all", COLOR_GREEN, userId=userId)
            elif opt2 == "off":
                ts.pop("mix_all", None)
                _ts_save(self.uid, ts)
                _send_titled(self, threadId, type, "SUCCESS",
                             "Đã tắt mix màu cho all", COLOR_GREEN, userId=userId)
            else:
                _send_wrong_cmd_tag(self, threadId, type, userId)
            return
        if opt == "all":
            ts["mix"] = True
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã bật mix màu cho title", COLOR_GREEN, userId=userId)
        elif opt == "off":
            ts.pop("mix", None)
            _ts_save(self.uid, ts)
            _send_titled(self, threadId, type, "SUCCESS",
                         "Đã tắt mix màu", COLOR_GREEN, userId=userId)
        else:
            _send_wrong_cmd_tag(self, threadId, type, userId)
        return
    if sub == "clean":
        _ts_save(self.uid, {})
        _send_titled(self, threadId, type, "SUCCESS",
                     "Đã xoá toàn bộ tuỳ chỉnh, về mặc định", COLOR_GREEN, userId=userId)
        return
    if sub in ("mixoff", "mix_off"):
        ts.pop("mix", None)
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     "Đã tắt mix màu", COLOR_GREEN, userId=userId)
        return
    if sub in _TITLE_COLOR_MAP:
        ts["color_all"] = _TITLE_COLOR_MAP[sub]
        _ts_save(self.uid, ts)
        _send_titled(self, threadId, type, "SUCCESS",
                     f"Đã đổi màu title thành: {sub.upper()} ({_TITLE_COLOR_MAP[sub]})\n"
                     f"Dùng \"style name off\" để tắt và về màu mặc định.", COLOR_GREEN, userId=userId)
        return
    _send_wrong_cmd_tag(self, threadId, type, userId)
def styleCommand(self, message, data, userId, threadId, type):
    try:
        text = getattr(message, "text", None)
        if text is None:
            text = str(message)
        args = text.split()[1:]
        if not args:
            _send_titled(self, threadId, type, "SUCCESS",
                          "Cú pháp:\n"
                          "• style help          — xem thư viện style\n"
                          "• style help eq <số>  — chọn style\n"
                          "• style help add      — lưu style mới (+ reply)\n"
                          "• style help del <số> — xoá style\n"
                          "• style help clean    — xoá hết, về mặc định gốc\n"
                          "• style name ...      — tuỳ chỉnh màu/tên/gạch chân/mix title\n"
                          "  (gõ `style name` để xem đầy đủ: gc, gcv, id, mix, mix acp, clean...)",
                          COLOR_GREEN, userId=userId)
            return
        section = args[0].lower()
        if section == "name":
            _cmd_style_name(self, threadId, type, args[1:], userId=userId)
            return
        if section != "help":
            _send_wrong_cmd_tag(self, threadId, type, userId)
            return
        sub_args = args[1:]
        if not sub_args:
            _cmd_style_gallery(self, threadId, type, userId=userId)
            return
        action = sub_args[0].lower()
        if action == "eq":
            _cmd_style_eq(self, threadId, type, sub_args, userId=userId)
        elif action == "add":
            _cmd_style_add(self, threadId, type, message, data, text, userId=userId)
        elif action == "del":
            _cmd_style_del(self, threadId, type, sub_args, userId=userId)
        elif action == "clean":
            _cmd_style_clean(self, threadId, type, userId=userId)
        else:
            _send_wrong_cmd_tag(self, threadId, type, userId)
    except Exception as e:
        logger.error(f"[style] styleCommand lỗi: {e}")
        _send_titled(self, threadId, type, "FAILED", f"Lỗi: {e}", COLOR_RED, userId=userId)
dependencies = {
    "name": "style",
    "alias": ["styles"],
    "permission": 4,
    "cooldown": 2,
    "description": "Quản lý style help + tuỳ chỉnh màu/tên/gạch chân title (style help / name / eq / add / del)",
    "main": styleCommand,
}