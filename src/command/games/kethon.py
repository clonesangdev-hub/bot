from app.core.index import *
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import os, json, time, math, threading, random
import requests
STORE_DIR = "data/config/kethon"
TMP_DIR = "data/assets/cache/kethon"
os.makedirs(STORE_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)
MARRIAGE_PATH = os.path.join(STORE_DIR, "marriages.json")
PENDING_PATH = os.path.join(STORE_DIR, "pending.json")
json_lock = threading.Lock()
PROPOSAL_TTL = 5 * 60
QUOTES = [
    "Hai trái tim nay đã thành một, nguyện kề vai sát cánh trọn đời.",
    "Từ nay chung một mái nhà, chung một lối đi.",
    "Yêu nhau mấy núi cũng trèo, mấy sông cũng lội.",
    "Nắm tay nhau đi hết thanh xuân này.",
]
STATUS_QUOTES = [
    "Vẫn còn yêu — tay nắm tay đi tiếp.",
    "Mỗi ngày bên nhau là một ngày hạnh phúc.",
    "Yêu thương không cần nói nhiều, chỉ cần ở bên nhau.",
]
def _load(path, default):
    with json_lock:
        if not os.path.exists(path):
            return dict(default) if isinstance(default, dict) else default
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.errorw(f"[KETHON] Lỗi đọc {path}: {e}")
            return dict(default) if isinstance(default, dict) else default
def _save(path, data):
    with json_lock:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.errorw(f"[KETHON] Lỗi lưu {path}: {e}")
def _get_name(self, uid, fallback=None):
    try:
        return self.userName(uid) or fallback or str(uid)
    except Exception:
        pass
    try:
        info = self.fetchUserInfo(uid)
        profile = (getattr(info, "changed_profiles", None) or {}).get(str(uid), {})
        if isinstance(profile, dict):
            return profile.get("displayName") or profile.get("zaloName") or fallback or str(uid)
    except Exception:
        pass
    return fallback or str(uid)
def _get_avatar(self, uid):
    try:
        info = self.fetchUserInfo(uid)
        profile = (getattr(info, "changed_profiles", None) or {}).get(str(uid), {})
        if isinstance(profile, dict) and profile.get("avatar"):
            return profile["avatar"]
    except Exception:
        pass
    return None
_FONT_BOLD = [
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf",
    "fonts/Montserrat-Bold.ttf",
    "fonts/Roboto-Bold.ttf",
    "assets/fonts/BeVietnamPro-Bold.ttf",
]
_FONT_MEDIUM = [
    "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "modules/cache/font/BeVietnamPro-Regular.ttf",
    "fonts/BeVietnamPro-Regular.ttf",
    "fonts/Montserrat-Regular.ttf",
    "fonts/Roboto-Regular.ttf",
    "assets/fonts/BeVietnamPro-Regular.ttf",
]
_FONT_ITALIC = [
    "assets/font/Sarabun/Sarabun-Italic.ttf",
    "assets/font/Sarabun/Sarabun-MediumItalic.ttf",
    "data/assets/fonts/BeVietnamPro-Italic.ttf",
    "fonts/BeVietnamPro-Italic.ttf",
    "fonts/Montserrat-Italic.ttf",
]
_FONT_SIGNATURE = [
    "data/assets/fonts/GreatVibes-Regular.ttf",
    "data/assets/fonts/DancingScript-Bold.ttf",
    "data/assets/fonts/DancingScript-Regular.ttf",
    "data/assets/fonts/Pacifico-Regular.ttf",
    "modules/cache/font/GreatVibes-Regular.ttf",
    "modules/cache/font/DancingScript-Regular.ttf",
    "fonts/GreatVibes-Regular.ttf",
    "fonts/DancingScript-Bold.ttf",
    "fonts/DancingScript-Regular.ttf",
    "fonts/Pacifico-Regular.ttf",
    "fonts/Allura-Regular.ttf",
    "fonts/Satisfy-Regular.ttf",
    "assets/fonts/GreatVibes-Regular.ttf",
    "assets/font/Signature/Signature.ttf",
    "assets/font/Signature/GreatVibes-Regular.ttf",
]
_FONT_SCAN_DIRS = [
    "/system/fonts/",
    "/usr/share/fonts/",
    "/data/data/com.termux/files/usr/share/fonts/",
]
_font_scan_cache = {}
def _scan_system_font(kind):
    if kind in _font_scan_cache:
        return _font_scan_cache[kind]
    result, best_partial, best_latin, fallback_any = None, None, None, None
    cjk_hints = ("cjk", "japanese", "chinese", "korean", "noto sans cjk", "droid sans fallback")
    script_hints = ("script", "cursive", "hand", "brush", "signature", "dancing",
                     "pacifico", "allura", "satisfy", "yesteryear", "caveat",
                     "sacramento", "greatvibes", "great vibes", "vibes")
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        try:
            for root, _dirs, files in os.walk(base):
                for fn in files:
                    low = fn.lower()
                    if not low.endswith((".ttf", ".otf")):
                        continue
                    full = os.path.join(root, fn)
                    has_bold, has_italic = "bold" in low, ("italic" in low or "oblique" in low)
                    is_cjk = any(h in low for h in cjk_hints)
                    is_script = any(h in low for h in script_hints)
                    if kind == "script" and is_script:
                        result = full
                        break
                    if kind == "bold" and has_bold and not has_italic and not is_script:
                        result = full
                        break
                    if kind == "italic" and has_italic and not has_bold and not is_script:
                        result = full
                        break
                    if kind == "medium" and "regular" in low and not is_cjk and not is_script:
                        result = full
                        break
                    if kind == "bold" and has_bold and best_partial is None:
                        best_partial = full
                    if kind == "italic" and has_italic and best_partial is None:
                        best_partial = full
                    if kind == "script" and is_script and best_partial is None:
                        best_partial = full
                    if not is_cjk and best_latin is None:
                        best_latin = full
                    if fallback_any is None:
                        fallback_any = full
                if result:
                    break
        except Exception:
            continue
        if result:
            break
    if kind == "script":
        chosen = result or best_partial or fallback_any
    else:
        chosen = result or best_partial or best_latin or fallback_any
    _font_scan_cache[kind] = chosen
    return chosen
_font_cache = {}
def get_font(candidates, size):
    key = (tuple(candidates), size)
    if key in _font_cache:
        return _font_cache[key]
    for p in candidates:
        try:
            if os.path.exists(p):
                f = ImageFont.truetype(p, size)
                _font_cache[key] = f
                return f
        except Exception:
            continue
    joined = " ".join(candidates).lower()
    script_markers = ("script", "vibes", "pacifico", "allura", "satisfy", "signature", "cursive")
    if any(m in joined for m in script_markers):
        kind = "script"
    elif "italic" in joined:
        kind = "italic"
    elif "bold" in joined:
        kind = "bold"
    else:
        kind = "medium"
    sys_path = _scan_system_font(kind)
    if sys_path:
        try:
            f = ImageFont.truetype(sys_path, size)
            _font_cache[key] = f
            return f
        except Exception:
            pass
    f = ImageFont.load_default()
    _font_cache[key] = f
    return f
def _draw_heart(draw, cx, cy, size, fill):
    r = size * 0.28
    draw.ellipse([cx - r * 2, cy - r * 1.1, cx, cy + r * 0.9], fill=fill)
    draw.ellipse([cx, cy - r * 1.1, cx + r * 2, cy + r * 0.9], fill=fill)
    draw.polygon([(cx - r * 2, cy + r * 0.15), (cx + r * 2, cy + r * 0.15), (cx, cy + r * 2.4)], fill=fill)
def _draw_heart_outline(draw, cx, cy, size, color, width=2):
    r = size * 0.28
    draw.ellipse([cx - r * 2, cy - r * 1.1, cx, cy + r * 0.9], outline=color, width=width)
    draw.ellipse([cx, cy - r * 1.1, cx + r * 2, cy + r * 0.9], outline=color, width=width)
    draw.line([(cx - r * 2 + 2, cy + r * 0.15), (cx, cy + r * 2.4)], fill=color, width=width)
    draw.line([(cx + r * 2 - 2, cy + r * 0.15), (cx, cy + r * 2.4)], fill=color, width=width)
def _draw_badge_octagon(draw, cx, cy, r, fill, text_color=(255, 255, 255)):
    pts = [(cx + r * math.cos(math.pi / 8 + i * math.pi / 4),
            cy + r * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
    draw.polygon(pts, fill=fill, outline=(255, 255, 255), width=3)
    _draw_heart(draw, cx, cy - 4, 22, text_color)
    f = get_font(_FONT_BOLD, 15)
    for txt, dy in (("JUST", -r + 20), ("MARRIED", r - 32)):
        tw = draw.textlength(txt, font=f)
        draw.text((cx - tw / 2, cy + dy), txt, font=f, fill=text_color)
def _fetch_avatar(url, size):
    img = None
    if url:
        try:
            resp = requests.get(url, timeout=8)
            img = Image.open(BytesIO(resp.content)).convert("RGB").resize((size, size), Image.LANCZOS)
        except Exception:
            img = None
    if img is None:
        img = Image.new("RGB", (size, size), (205, 205, 215))
        d = ImageDraw.Draw(img)
        d.ellipse([size * 0.28, size * 0.16, size * 0.72, size * 0.6], fill=(235, 235, 240))
        d.ellipse([size * 0.12, size * 0.55, size * 0.88, size * 1.15], fill=(235, 235, 240))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size, size], fill=255)
    out = Image.new("RGBA", (size, size))
    out.paste(img, (0, 0), mask)
    return out
def _paste_avatar_with_ring(base_rgba, avatar_url, cx, cy, radius, ring_color, ring_w=6):
    size = radius * 2
    av = _fetch_avatar(avatar_url, size - ring_w * 2)
    ring_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(ring_layer).ellipse([0, 0, size - 1, size - 1], outline=ring_color, width=ring_w)
    base_rgba.paste(av, (cx - radius + ring_w, cy - radius + ring_w), av)
    base_rgba.alpha_composite(ring_layer, (cx - radius, cy - radius))
def _wrap_centered(draw, text, cx, y, max_width, font, color, line_gap=6):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if not cur or draw.textlength(test, font=font) <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    bbox = draw.textbbox((0, 0), "Ag", font=font)
    lh = bbox[3] - bbox[1]
    for i, line in enumerate(lines):
        lw = draw.textlength(line, font=font)
        draw.text((cx - lw / 2, y + i * (lh + line_gap)), line, font=font, fill=color)
    return len(lines) * (lh + line_gap)
def draw_certificate(name_a, name_b, avatar_a, avatar_b, married_date_str,
                      cert_no, witness_name, quote, out_path):
    W, H = 1080, 1180
    BG = (247, 237, 210)
    GOLD = (176, 132, 42)
    GOLD_DARK = (150, 108, 30)
    MAROON = (110, 40, 30)
    BROWN = (92, 58, 24)
    RED = (176, 42, 42)
    ORANGE_GOLD = (196, 138, 28)
    PAD = 40
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([PAD, PAD, W - PAD, H - PAD], outline=GOLD, width=6)
    draw.rectangle([PAD + 14, PAD + 14, W - PAD - 14, H - PAD - 14], outline=GOLD, width=2)
    heart_r = 26
    for hx, hy in ((PAD + 40, PAD + 40), (W - PAD - 40, PAD + 40),
                   (PAD + 40, H - PAD - 40), (W - PAD - 40, H - PAD - 40)):
        _draw_heart(draw, hx, hy, heart_r, RED)
    f_tiny = get_font(_FONT_BOLD, 22)
    f_title1 = get_font(_FONT_BOLD, 50)
    f_title2 = get_font(_FONT_BOLD, 64)
    f_sub = get_font(_FONT_BOLD, 26)
    f_name = get_font(_FONT_BOLD, 32)
    f_quote = get_font(_FONT_BOLD, 25)
    f_official = get_font(_FONT_BOLD, 32)
    f_date = get_font(_FONT_BOLD, 30)
    f_date_note = get_font(_FONT_BOLD, 19)
    f_label = get_font(_FONT_BOLD, 19)
    f_sig_cap = get_font(_FONT_MEDIUM, 17)
    f_footer = get_font(_FONT_BOLD, 19)
    cx = W // 2
    y = PAD + 42
    t = "OUR LOVE STORY"
    tw = draw.textlength(t, font=f_tiny)
    draw.text((cx - tw / 2, y), t, font=f_tiny, fill=GOLD_DARK)
    y += 48
    t1 = "GIẤY CHỨNG NHẬN"
    tw1 = draw.textlength(t1, font=f_title1)
    draw.text((cx - tw1 / 2, y), t1, font=f_title1, fill=MAROON)
    y += 62
    t2 = "KẾT  HÔN"
    tw2 = draw.textlength(t2, font=f_title2)
    draw.text((cx - tw2 / 2, y), t2, font=f_title2, fill=ORANGE_GOLD)
    y += 76
    t3 = "— Marriage Certificate —"
    tw3 = draw.textlength(t3, font=f_sub)
    draw.text((cx - tw3 / 2, y), t3, font=f_sub, fill=BROWN)
    _draw_badge_octagon(draw, W - PAD - 105, PAD + 105, 78, MAROON)
    avatar_y = y + 130
    radius = 88
    left_cx = cx - 210
    right_cx = cx + 210
    img_rgba = img.convert("RGBA")
    _paste_avatar_with_ring(img_rgba, avatar_a, left_cx, avatar_y, radius, GOLD)
    _paste_avatar_with_ring(img_rgba, avatar_b, right_cx, avatar_y, radius, GOLD)
    img = img_rgba.convert("RGB")
    draw = ImageDraw.Draw(img)
    _draw_heart(draw, cx, avatar_y, 36, RED)
    name_y = avatar_y + radius + 26
    used_h1 = _wrap_centered(draw, name_a, left_cx, name_y, 230, f_name, MAROON)
    used_h2 = _wrap_centered(draw, name_b, right_cx, name_y, 230, f_name, MAROON)
    y2 = name_y + max(used_h1, used_h2) + 28
    quote_h = _wrap_centered(draw, f'"{quote}"', cx, y2, W - PAD * 2 - 100, f_quote, BROWN, line_gap=8)
    y2 += quote_h + 24
    official = "CHÍNH THỨC LÀ VỢ CHỒNG"
    ow = draw.textlength(official, font=f_official)
    _draw_heart(draw, cx - ow / 2 - 36, y2 + 16, 22, RED)
    draw.text((cx - ow / 2, y2), official, font=f_official, fill=ORANGE_GOLD)
    _draw_heart(draw, cx + ow / 2 + 36, y2 + 16, 22, RED)
    y2 += 58
    date_txt = f"Ngày {_format_full_vn_date(married_date_str)}"
    dw = draw.textlength(date_txt, font=f_date)
    draw.text((cx - dw / 2, y2), date_txt, font=f_date, fill=MAROON)
    y2 += 38
    note = "(ngày hai bên chính thức ràng buộc)"
    nw = draw.textlength(note, font=f_date_note)
    draw.text((cx - nw / 2, y2), note, font=f_date_note, fill=(140, 110, 80))
    y2 += 50
    box_w = (W - PAD * 2 - 40 - 20 * 2) // 2
    box_h = 160
    box_y0, box_y1 = y2, y2 + box_h
    left_x0, left_x1 = PAD + 20, PAD + 20 + box_w
    right_x1 = W - PAD - 20
    right_x0 = right_x1 - box_w
    draw.rounded_rectangle([left_x0, box_y0, left_x1, box_y1], radius=10, outline=GOLD, width=2, fill=(255, 253, 246))
    draw.rounded_rectangle([right_x0, box_y0, right_x1, box_y1], radius=10, outline=GOLD, width=2, fill=(255, 253, 246))
    def _sig_box(x0, x1, label, full_name):
        lx = (x0 + x1) // 2
        lbl_w = draw.textlength(label, font=f_label)
        draw.text((lx - lbl_w / 2, box_y0 + 16), label, font=f_label, fill=GOLD_DARK)
        sw, _sig_h = _draw_signature(img, lx, box_y0 + 46, full_name, 40, MAROON, x1 - x0 - 30)
        draw.line([(lx - sw / 2 - 8, box_y0 + 108), (lx + sw / 2 + 8, box_y0 + 108)], fill=GOLD, width=1)
        cap = f"({full_name})"
        cw = draw.textlength(cap, font=f_sig_cap)
        draw.text((lx - cw / 2, box_y0 + 120), cap, font=f_sig_cap, fill=(120, 100, 80))
    _sig_box(left_x0, left_x1, "VỢ / CHỒNG (A)", name_a)
    _sig_box(right_x0, right_x1, "VỢ / CHỒNG (B)", name_b)
    footer_y = box_y1 + 24
    _draw_heart(draw, PAD + 34, footer_y + 12, 18, RED)
    left_footer = f"Người chứng kiến: {witness_name}"
    draw.text((PAD + 56, footer_y), left_footer, font=f_footer, fill=BROWN)
    right_footer = f"Số: {cert_no}"
    rw = draw.textlength(right_footer, font=f_footer)
    draw.text((W - PAD - 30 - rw, footer_y), right_footer, font=f_footer, fill=BROWN)
    _draw_heart(draw, W - PAD - 34, footer_y + 12, 18, RED)
    img.save(out_path, "JPEG", quality=94)
    return W, H
def draw_marriage_status(name_a, name_b, avatar_a, avatar_b, married_date_str,
                          days_together, quote, out_path):
    W, H = 1000, 580
    top = (66, 24, 66)
    bottom = (198, 70, 118)
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    for yy in range(H):
        t = yy / H
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        draw.line([(0, yy), (W, yy)], fill=(r, g, b))
    rnd = random.Random(hash((name_a, name_b)) & 0xFFFF)
    deco_color = (225, 150, 180)
    for _ in range(16):
        hx, hy = rnd.randint(30, W - 30), rnd.randint(30, H - 30)
        hs = rnd.randint(12, 22)
        _draw_heart_outline(draw, hx, hy, hs, deco_color, width=2)
    img_rgba = img.convert("RGBA")
    border_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(border_layer).rounded_rectangle([12, 12, W - 12, H - 12], radius=26,
                                                     outline=(255, 255, 255, 110), width=2)
    img_rgba.alpha_composite(border_layer)
    img = img_rgba.convert("RGB")
    draw = ImageDraw.Draw(img)
    f_title = get_font(_FONT_BOLD, 34)
    f_name = get_font(_FONT_BOLD, 26)
    f_daynum = get_font(_FONT_BOLD, 30)
    f_dayword = get_font(_FONT_BOLD, 15)
    f_panel_label = get_font(_FONT_BOLD, 22)
    f_panel_days = get_font(_FONT_BOLD, 27)
    f_quote = get_font(_FONT_BOLD, 19)
    cx = W // 2
    title = "TÌNH TRẠNG HÔN NHÂN"
    tw = draw.textlength(title, font=f_title)
    _draw_heart(draw, cx - tw / 2 - 34, 54, 16, (255, 255, 255))
    draw.text((cx - tw / 2, 38), title, font=f_title, fill=(255, 255, 255))
    _draw_heart(draw, cx + tw / 2 + 34, 54, 16, (255, 255, 255))
    avatar_y = 175
    radius = 70
    left_cx, right_cx = cx - 230, cx + 230
    img_rgba = img.convert("RGBA")
    _paste_avatar_with_ring(img_rgba, avatar_a, left_cx, avatar_y, radius, (255, 255, 255))
    _paste_avatar_with_ring(img_rgba, avatar_b, right_cx, avatar_y, radius, (255, 255, 255))
    img = img_rgba.convert("RGB")
    draw = ImageDraw.Draw(img)
    _draw_heart(draw, cx, avatar_y, 80, (232, 112, 132))
    dn = str(days_together)
    dnw = draw.textlength(dn, font=f_daynum)
    draw.text((cx - dnw / 2, avatar_y - 28), dn, font=f_daynum, fill=(115, 20, 32))
    dwt = "NGÀY"
    dww = draw.textlength(dwt, font=f_dayword)
    draw.text((cx - dww / 2, avatar_y + 4), dwt, font=f_dayword, fill=(115, 20, 32))
    name_y = avatar_y + radius + 20
    naw = draw.textlength(name_a, font=f_name)
    draw.text((left_cx - naw / 2, name_y), name_a, font=f_name, fill=(255, 255, 255))
    nbw = draw.textlength(name_b, font=f_name)
    draw.text((right_cx - nbw / 2, name_y), name_b, font=f_name, fill=(255, 255, 255))
    panel_y0, panel_y1 = name_y + 58, H - 34
    img_rgba = img.convert("RGBA")
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(panel).rounded_rectangle([40, panel_y0, W - 40, panel_y1], radius=20, fill=(255, 255, 255, 40))
    img_rgba.alpha_composite(panel)
    img = img_rgba.convert("RGB")
    draw = ImageDraw.Draw(img)
    line1 = f"Ngày cưới: {married_date_str}"
    l1w = draw.textlength(line1, font=f_panel_label)
    draw.text((cx - l1w / 2, panel_y0 + 16), line1, font=f_panel_label, fill=(255, 255, 255))
    line2 = f"Đã chung sống {days_together} ngày"
    l2w = draw.textlength(line2, font=f_panel_days)
    draw.text((cx - l2w / 2, panel_y0 + 54), line2, font=f_panel_days, fill=(255, 224, 130))
    line3 = f'"{quote}"'
    l3w = draw.textlength(line3, font=f_quote)
    draw.text((cx - l3w / 2, panel_y0 + 98), line3, font=f_quote, fill=(255, 255, 255))
    img.save(out_path, "JPEG", quality=94)
    return W, H
def _draw_signature(draw_target_img, cx, top_y, text, size, color, max_w):
    sig_font = get_font(_FONT_SIGNATURE, size)
    tmp_draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    sw = tmp_draw.textlength(text, font=sig_font)
    while sw > max_w and size > 16:
        size -= 2
        sig_font = get_font(_FONT_SIGNATURE, size)
        sw = tmp_draw.textlength(text, font=sig_font)
    pad = int(size * 0.9)
    bbox = tmp_draw.textbbox((0, 0), text, font=sig_font)
    layer_w = int(sw + pad * 2)
    layer_h = int((bbox[3] - bbox[1]) + pad * 2)
    layer = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((pad, pad - bbox[1]), text, font=sig_font, fill=color)
    shear = 0.24
    new_w = layer_w + int(layer_h * shear)
    sheared = layer.transform(
        (new_w, layer_h), Image.AFFINE,
        (1, -shear, layer_h * shear if shear > 0 else 0, 0, 1, 0),
        resample=Image.BICUBIC,
    )
    paste_x = int(cx - new_w / 2)
    draw_target_img.paste(sheared, (paste_x, int(top_y)), sheared)
    return sw, layer_h
def _gen_cert_no():
    return "-".join(f"{random.randint(0, 9999):04d}" for _ in range(4))
def _format_full_vn_date(date_str):
    try:
        d, m, y = date_str.split("/")
        return f"{int(d)} tháng {int(m)} năm {int(y)}"
    except Exception:
        return date_str
def _is_married(marriages, uid):
    return str(uid) in marriages
def _send_image(self, data, threadId, type, out_path):
    try:
        self.sendLocalImage(imagePath=out_path, message=Message(text=""), threadId=threadId, type=type)
    finally:
        try:
            os.remove(out_path)
        except OSError:
            pass
def kethonCommand(self, message, data, userId, threadId, type):
    try:
        text = message.text if hasattr(message, "text") else str(message)
        parts = text.strip().split()
        cmd0 = parts[0].lstrip("!/.,").lower() if parts else ""
        args = parts[1:]
        uid = str(userId)
        marriages = _load(MARRIAGE_PATH, {})
        pending = _load(PENDING_PATH, {})
        my_name = _get_name(self, uid)
        if cmd0 == "lihon":
            if not _is_married(marriages, uid):
                self.replyMessageStyle("💔 Bạn hiện chưa kết hôn với ai cả.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            partner_id = marriages[uid]["partner"]
            partner_name = marriages[uid].get("partner_name", partner_id)
            marriages.pop(uid, None)
            marriages.pop(partner_id, None)
            _save(MARRIAGE_PATH, marriages)
            self.replyMessageStyle(f"💔 {my_name} và {partner_name} đã chính thức ly hôn.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if cmd0 != "kethon":
            return
        sub = args[0].lower() if args else ""
        if sub in ("dongy", "dong_y", "đồng ý", "yes", "ok"):
            req = pending.get(uid)
            if not req or req["expires_at"] < time.time():
                pending.pop(uid, None)
                _save(PENDING_PATH, pending)
                self.replyMessageStyle("💤 Bạn không có lời cầu hôn nào đang chờ (hoặc đã hết hạn).", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            proposer_id = req["from"]
            if _is_married(marriages, uid) or _is_married(marriages, proposer_id):
                pending.pop(uid, None)
                _save(PENDING_PATH, pending)
                self.replyMessageStyle("❌ Một trong hai người đã kết hôn với người khác rồi.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            proposer_name = req.get("from_name") or _get_name(self, proposer_id)
            married_date = time.strftime("%d/%m/%Y")
            cert_no = _gen_cert_no()
            witness_name = _get_name(self, userId)
            now_ts = time.time()
            rec_common = {"married_at": now_ts, "date_str": married_date, "cert_no": cert_no, "witness": witness_name}
            marriages[proposer_id] = {**rec_common, "partner": uid, "partner_name": my_name}
            marriages[uid] = {**rec_common, "partner": proposer_id, "partner_name": proposer_name}
            pending.pop(uid, None)
            _save(MARRIAGE_PATH, marriages)
            _save(PENDING_PATH, pending)
            out_path = os.path.join(TMP_DIR, f"cert_{uid}_{int(now_ts)}.jpg")
            draw_certificate(proposer_name, my_name, _get_avatar(self, proposer_id), _get_avatar(self, uid),
                              married_date, cert_no, witness_name, random.choice(QUOTES), out_path)
            _send_image(self, data, threadId, type, out_path)
            self.replyMessageStyle(f"💍 Chúc mừng! {proposer_name} và {my_name} đã chính thức nên duyên vợ chồng!", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            return
        if sub in ("tuchoi", "từ chối", "no", "huy", "cancel"):
            if uid in pending:
                pending.pop(uid, None)
                _save(PENDING_PATH, pending)
                self.replyMessageStyle("💔 Bạn đã từ chối lời cầu hôn.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
            else:
                self.replyMessageStyle("💤 Bạn không có lời cầu hôn nào đang chờ.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if sub in ("check", ""):
            mentions = []
            try:
                mentions = extractUids(data)
            except Exception:
                pass
            target = str(mentions[0]) if mentions else uid
            if not _is_married(marriages, target):
                if target == uid:
                    self.replyMessageStyle((
                            f"❌ Bạn đang độc thân. Gõ '{getattr(self, 'prefix', '!')}kethon @ai_đó' để cầu hôn nha.\n"
                            "✅✅✅"
                        ), data, threadId, type, color="r", title="ERROR", userId=userId)
                else:
                    target_name = _get_name(self, target)
                    self.replyMessageStyle(f"💔 {target_name} hiện đang độc thân.", data, threadId, type, color="r", title="ERROR", userId=userId)
                return
            rec = marriages[target]
            partner_id = rec["partner"]
            days = max(0, int((time.time() - rec["married_at"]) / 86400))
            out_path = os.path.join(TMP_DIR, f"status_{target}_{int(time.time())}.jpg")
            name_target = _get_name(self, target) if target != uid else my_name
            name_partner = rec.get("partner_name") or _get_name(self, partner_id)
            draw_marriage_status(name_target, name_partner, _get_avatar(self, target), _get_avatar(self, partner_id),
                                  rec.get("date_str", "?"), days, random.choice(STATUS_QUOTES), out_path)
            _send_image(self, data, threadId, type, out_path)
            return
        if sub in ("giay", "gcn", "cert", "chungnhan"):
            if not _is_married(marriages, uid):
                self.replyMessageStyle("💌 Bạn chưa kết hôn với ai.\n"
                                 f"👉 Cầu hôn: {getattr(self, 'prefix', '!')}kethon @tag", data, threadId, type, color="yl", title="WARNING", userId=userId)
                return
            rec = marriages[uid]
            partner_id = rec["partner"]
            partner_name = rec.get("partner_name") or _get_name(self, partner_id)
            out_path = os.path.join(TMP_DIR, f"cert_view_{uid}_{int(time.time())}.jpg")
            draw_certificate(my_name, partner_name, _get_avatar(self, uid), _get_avatar(self, partner_id),
                              rec.get("date_str", "?"), rec.get("cert_no", "----"), rec.get("witness", "Bot"),
                              random.choice(QUOTES), out_path)
            _send_image(self, data, threadId, type, out_path)
            return
        mentions = []
        try:
            mentions = extractUids(data)
        except Exception:
            pass
        if not mentions:
            self.replyMessageStyle(f"👉 Cú pháp: {getattr(self, 'prefix', '!')}kethon @tag", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        target_id = str(mentions[0])
        if target_id == uid:
            self.replyMessageStyle("❌ Bạn không thể cầu hôn chính mình!", data, threadId, type, color="r", title="ERROR", userId=userId)
            return
        if _is_married(marriages, uid):
            self.replyMessageStyle(f"❌ Bạn đã kết hôn rồi, hãy {getattr(self, 'prefix', '!')}lihon trước nếu muốn cầu hôn người khác.", data, threadId, type, color="r", title="ERROR", userId=userId)
            return
        if _is_married(marriages, target_id):
            self.replyMessageStyle("❌ Người này đã kết hôn với người khác rồi.", data, threadId, type, color="r", title="ERROR", userId=userId)
            return
        target_name = _get_name(self, target_id)
        pending[target_id] = {
            "from": uid, "from_name": my_name,
            "expires_at": time.time() + PROPOSAL_TTL,
        }
        _save(PENDING_PATH, pending)
        self.replyMessageStyle((
                f"💍 {my_name} muốn kết hôn với {target_name}\n\n"
                f"👉 {target_name} gõ {getattr(self, 'prefix', '!')}kethon dongy trong 5 phút để chấp nhận.\n"
                f"👉 Gõ {getattr(self, 'prefix', '!')}kethon tuchoi để từ chối.\n"
                f"(Không phản hồi = lời cầu hôn tự huỷ)"
            ), data, threadId, type, color="yl", title="WARNING", userId=userId)
    except Exception as e:
        logger.errorw(f"[KETHON] Lỗi lệnh kethon: {e}")
        self.replyMessageStyle(f"❌ Lỗi lệnh kethon: {e}", data, threadId, type, color="r", title="ERROR", userId=userId)
dependencies = {
    "name":        "kethon",
    "permission":  0,
    "cooldown":    3,
    "description": "Cầu hôn / xem giấy chứng nhận / tình trạng hôn nhân / ly hôn — độc lập, không cần }social",
    "alias":       ["kethon", "lihon"],
    "main":        kethonCommand,
}