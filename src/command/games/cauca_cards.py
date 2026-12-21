import os
import time
from PIL import Image, ImageDraw, ImageFont
VERSION_TAG = "2026-07-19-v8-tank-fix-name-pagination"
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
START_BG_FILE = "start_card_bg.jpg"
STOP_BG_FILE = "stop_card_bg.jpg"
TANK_BG_FILE = "tank_card_bg.jpg"
LEGENDARY_BG_FILE = "legendary_card_bg.jpg"
LEGENDARY_CARD_SIZE = (800, 800)
BOSS_BG_FILE = "boss_card_bg.jpg"
BOSS_CARD_SIZE = (800, 800)
CARD_SIZE = (800, 800)
TANK_FALLBACK_SIZE = (720, 1485)
FALLBACK_COLOR = (23, 84, 122)
def _list_sibling_images():
    try:
        return sorted(
            os.path.join(_MODULE_DIR, n) for n in os.listdir(_MODULE_DIR)
            if n.lower().endswith(_IMG_EXT)
        )
    except Exception:
        return []
_FONT_CACHE = {}
def _font(size, bold=True):
    cache_key = (int(size), bool(bold))
    cached = _FONT_CACHE.get(cache_key)
    if cached is not None:
        return cached
    candidates = []
    try:
        local_fonts = sorted(
            n for n in os.listdir(_MODULE_DIR) if n.lower().endswith((".ttf", ".otf"))
        )
    except Exception:
        local_fonts = []
    matched_local = [n for n in local_fonts if bold == ("bold" in n.lower())]
    other_local = [n for n in local_fonts if n not in matched_local]
    for n in matched_local + other_local:
        candidates.append(os.path.join(_MODULE_DIR, n))
    sys_names = (
        ["DejaVuSans-Bold.ttf", "Roboto-Bold.ttf", "NotoSans-Bold.ttf", "arialbd.ttf", "Arial-Bold.ttf"]
        if bold else
        ["DejaVuSans.ttf", "Roboto-Regular.ttf", "NotoSans-Regular.ttf", "arial.ttf", "Arial.ttf"]
    )
    sys_dirs = [
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/roboto",
        "/usr/share/fonts/truetype/roboto/unhinted",
        "/usr/share/fonts/truetype/noto",
        "/usr/share/fonts/TTF",
        "/usr/local/share/fonts",
        "/system/fonts",
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu",
    ]
    for d in sys_dirs:
        for n in sys_names:
            candidates.append(os.path.join(d, n))
    candidates.extend(sys_names)
    for path in candidates:
        try:
            f = ImageFont.truetype(path, size)
            _FONT_CACHE[cache_key] = f
            return f
        except Exception:
            continue
    try:
        f = ImageFont.load_default(size=size)
    except Exception:
        f = ImageFont.load_default()
    _FONT_CACHE[cache_key] = f
    return f
def _diag_image(size, missing_filename):
    im = Image.new("RGB", size, FALLBACK_COLOR)
    draw = ImageDraw.Draw(im)
    w, h = size
    f_big = _font(int(w * 0.045), bold=True)
    f_small = _font(int(w * 0.028), bold=False)
    lines = [
        "⚠️ KHÔNG TÌM THẤY ẢNH NỀN",
        f"Thiếu file: {missing_filename}",
        "",
        f"Cần bỏ vào: {_MODULE_DIR}",
        "",
        "Đã restart lại bot SAU KHI",
        "bỏ ảnh vào chưa? (bắt buộc)",
    ]
    y = h * 0.30
    for i, line in enumerate(lines):
        font = f_big if i == 0 else f_small
        draw.text((w * 0.06, y), line, font=font, fill=(255, 235, 150) if i == 0 else (220, 230, 240))
        y += (h * 0.055) if i == 0 else (h * 0.042)
    return im
def _open_first(pool):
    for path in pool:
        if not path:
            continue
        try:
            return Image.open(path).convert("RGB")
        except Exception:
            pass
            continue
    return None
def _open_avatar_local(path):
    if not path:
        return None
    try:
        return Image.open(path).convert("RGBA")
    except Exception:
        pass
        return None
def _circle_avatar(img, diameter, fallback_letter="?", fallback_color=(90, 110, 150)):
    size = (diameter, diameter)
    if img is None:
        circle = Image.new("RGBA", size, (0, 0, 0, 0))
        d = ImageDraw.Draw(circle)
        d.ellipse((0, 0, diameter, diameter), fill=fallback_color + (255,))
        f = _font(int(diameter * 0.45), bold=True)
        d.text((diameter / 2, diameter / 2), fallback_letter, font=f, fill=(255, 255, 255), anchor="mm")
        return circle
    w, h = img.size
    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    img = img.crop((left, top, left + side, top + side)).resize(size, Image.LANCZOS)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter, diameter), fill=255)
    circle = Image.new("RGBA", size, (0, 0, 0, 0))
    circle.paste(img, (0, 0), mask)
    return circle
TOP_RANK_COLORS = {1: (255, 209, 71), 2: (200, 210, 220), 3: (205, 140, 90)}
TOP_RANK_DEFAULT = (60, 90, 130)
def render_top_card(data, out_path):
    rows = data.get("rows", [])
    W = 760
    ROW_H = 96
    TOP_PAD = 150
    BOTTOM_PAD = 30
    H = TOP_PAD + ROW_H * max(1, len(rows)) + BOTTOM_PAD
    im = Image.new("RGB", (W, H), (14, 34, 58))
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, W, H), fill=(12, 30, 52))
    draw.rectangle((0, 0, 90, 46), fill=(0, 0, 0))
    f_hd = _font(24, bold=True)
    draw.text((45, 23), "HD", font=f_hd, fill=(255, 255, 255), anchor="mm")
    f_title = _font(40, bold=True)
    draw.text((W / 2, 95), data.get("header_title", "BẢNG XẾP HẠNG"), font=f_title, fill=(255, 214, 64), anchor="mm")
    f_name = _font(26, bold=True)
    f_value = _font(24, bold=True)
    f_rank = _font(24, bold=True)
    y = TOP_PAD
    for i, r in enumerate(rows):
        rank = r.get("rank", i + 1)
        row_bg = (18, 46, 74) if i % 2 == 0 else (15, 40, 66)
        draw.rounded_rectangle((16, y + 4, W - 16, y + ROW_H - 4), radius=12, fill=row_bg)
        badge_d = 42
        badge_cx, badge_cy = 16 + 20 + badge_d / 2, y + ROW_H / 2
        badge_color = TOP_RANK_COLORS.get(rank, TOP_RANK_DEFAULT)
        draw.ellipse((badge_cx - badge_d / 2, badge_cy - badge_d / 2, badge_cx + badge_d / 2, badge_cy + badge_d / 2), fill=badge_color)
        draw.text((badge_cx, badge_cy), str(rank), font=f_rank, fill=(20, 20, 20) if rank in TOP_RANK_COLORS else (255, 255, 255), anchor="mm")
        name = r.get("name", "???")
        avt_d = 64
        avt_img = _open_avatar_local(r.get("avatar_path"))
        avt = _circle_avatar(avt_img, avt_d, fallback_letter=(name[:1] or "?").upper())
        avt_x = int(badge_cx + badge_d / 2 + 14)
        avt_y = int(y + (ROW_H - avt_d) / 2)
        im.paste(avt, (avt_x, avt_y), avt)
        name_x = avt_x + avt_d + 16
        max_name_chars = 20
        if len(name) > max_name_chars:
            name = name[:max_name_chars - 1] + "…"
        draw.text((name_x, y + ROW_H * 0.36), name, font=f_name, fill=(255, 255, 255), anchor="lm")
        value_txt = r.get("value", "")
        draw.text((W - 24, y + ROW_H * 0.36), value_txt, font=f_value, fill=(90, 235, 150), anchor="rm")
        y += ROW_H
    im.save(out_path, quality=92)
    return im.size
def render_action_card(data, out_path):
    kind = data.get("kind", "start")
    exact_file = START_BG_FILE if kind == "start" else STOP_BG_FILE
    map_id = data.get("map_id")
    pool = []
    if map_id:
        for ext in _IMG_EXT:
            pool.append(os.path.join(_MODULE_DIR, f"bg_{kind}_{map_id}{ext}"))
        if kind == "start":
            for ext in _IMG_EXT:
                pool.append(os.path.join(_MODULE_DIR, f"bg_{map_id}{ext}"))
    pool.append(os.path.join(_MODULE_DIR, exact_file))
    pool += _list_sibling_images()
    im = _open_first(pool)
    if im is not None:
        w, h = im.size
        side = min(w, h)
        left, top = (w - side) // 2, (h - side) // 2
        im = im.crop((left, top, left + side, top + side)).resize(CARD_SIZE, Image.LANCZOS)
    else:
                im = _diag_image(CARD_SIZE, exact_file)
    im.save(out_path, quality=92)
    return im.size
def render_start_card(data, out_path):
    data = dict(data or {})
    data["kind"] = "start"
    return render_action_card(data, out_path)
NAME_LINE_Y      = 0.118
NAME_LINE_X      = 0.535
NAME_MAX_X       = 0.935
NAME_BASE_SIZE_FRAC = 0.034
NAME_MIN_SIZE_FRAC  = 0.020
PANEL1_VALUE1_Y  = 0.654
PANEL1_VALUE2_Y  = 0.708
PANEL_LEFT_X     = 0.083
PANEL2_HEADER_Y  = 0.778
PANEL2_CAP_RIGHT_X = 0.917
PANEL2_LIST_TOP_Y  = 0.822
PANEL2_LIST_BOTTOM_Y = 0.965
PANEL2_LINE_H_FRAC   = 0.030
PANEL2_PAGE_TAG_Y    = 0.975
CREATURE_NAME_SIZE_FRAC = 0.0205
CREATURE_ID_SIZE_FRAC   = 0.014
def _fit_text(draw, text, max_width, base_size_px, min_size_px, bold=True):
    size = int(base_size_px)
    f = _font(size, bold=bold)
    while size > min_size_px and draw.textlength(text, font=f) > max_width:
        size -= 1
        f = _font(size, bold=bold)
    if draw.textlength(text, font=f) > max_width:
        t = text
        while len(t) > 1 and draw.textlength(t + "…", font=f) > max_width:
            t = t[:-1]
        text = t + "…"
    return f, text
def _legendary_gradient(size):
    w, h = size
    im = Image.new("RGB", size, (10, 8, 20))
    draw = ImageDraw.Draw(im)
    top, bottom = (18, 12, 38), (95, 62, 10)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return im
def render_legendary_card(data, out_path):
    fish_id = data.get("fish_id", "")
    pool = []
    for ext in _IMG_EXT:
        if fish_id:
            pool.append(os.path.join(_MODULE_DIR, f"legendary_{fish_id}{ext}"))
    pool.append(os.path.join(_MODULE_DIR, LEGENDARY_BG_FILE))
    pool += _list_sibling_images()
    im = _open_first(pool)
    if im is None:
        im = _legendary_gradient(LEGENDARY_CARD_SIZE)
    else:
        w, h = im.size
        side = min(w, h)
        left, top = (w - side) // 2, (h - side) // 2
        im = im.crop((left, top, left + side, top + side)).resize(LEGENDARY_CARD_SIZE, Image.LANCZOS)
    im.save(out_path, quality=92)
    return im.size
def render_boss_card(data, out_path):
    tier_id = data.get("tier_id", "")
    pool = []
    for ext in _IMG_EXT:
        if tier_id:
            pool.append(os.path.join(_MODULE_DIR, f"boss_{tier_id}{ext}"))
    pool.append(os.path.join(_MODULE_DIR, BOSS_BG_FILE))
    pool += _list_sibling_images()
    im = _open_first(pool)
    if im is None:
        im = _legendary_gradient(BOSS_CARD_SIZE)
    else:
        w, h = im.size
        side = min(w, h)
        left, top = (w - side) // 2, (h - side) // 2
        im = im.crop((left, top, left + side, top + side)).resize(BOSS_CARD_SIZE, Image.LANCZOS)
    W, H = im.size
    im = im.convert("RGBA")
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    hp = max(0, int(data.get("hp", 0)))
    hp_max = max(1, int(data.get("hp_max", 1)))
    ratio = max(0.0, min(1.0, hp / hp_max))
    bar_margin = int(W * 0.06)
    bar_top = int(H * 0.075)
    bar_w = W - bar_margin * 2
    bar_h = int(H * 0.05)
    draw.rounded_rectangle(
        [bar_margin - 4, bar_top - 4, bar_margin + bar_w + 4, bar_top + bar_h + 4],
        radius=bar_h // 2 + 4, fill=(0, 0, 0, 150),
    )
    draw.rounded_rectangle(
        [bar_margin, bar_top, bar_margin + bar_w, bar_top + bar_h],
        radius=bar_h // 2, fill=(55, 20, 20, 235),
    )
    fill_w = int(bar_w * ratio)
    if fill_w > 0:
        if ratio > 0.5:
            bar_color = (60, 200, 90, 255)
        elif ratio > 0.2:
            bar_color = (235, 180, 40, 255)
        else:
            bar_color = (215, 45, 45, 255)
        draw.rounded_rectangle(
            [bar_margin, bar_top, bar_margin + max(fill_w, bar_h), bar_top + bar_h],
            radius=bar_h // 2, fill=bar_color,
        )
    f_name = _font(int(H * 0.038), bold=True)
    f_hp = _font(int(H * 0.024), bold=True)
    name_txt = data.get("name", "Thủy Quái")
    draw.text((W * 0.5, bar_top - int(H * 0.022)), name_txt, font=f_name, fill=(255, 235, 150), anchor="mb")
    hp_txt = f"{hp:,} / {hp_max:,} HP".replace(",", ".")
    draw.text((W * 0.5, bar_top + bar_h / 2), hp_txt, font=f_hp, fill=(255, 255, 255), anchor="mm")
    if data.get("defeated"):
        f_big = _font(int(H * 0.065), bold=True)
        draw.rounded_rectangle(
            [W * 0.08, H * 0.46, W * 0.92, H * 0.56], radius=14, fill=(0, 0, 0, 160),
        )
        draw.text((W * 0.5, H * 0.51), "ĐÃ BỊ ĐÁNH BẠI", font=f_big, fill=(255, 90, 90), anchor="mm")
    im = Image.alpha_composite(im, overlay).convert("RGB")
    im.save(out_path, quality=92)
    return im.size
def render_tank_card(data, out_path):
    pool = [os.path.join(_MODULE_DIR, TANK_BG_FILE)] + _list_sibling_images()
    im = _open_first(pool)
    is_diag = im is None
    if im is None:
                im = _diag_image(TANK_FALLBACK_SIZE, TANK_BG_FILE)
    W, H = im.size
    draw = ImageDraw.Draw(im)
    if not is_diag:
        f_val   = _font(int(H * 0.028), bold=True)
        f_cap   = _font(int(H * 0.023), bold=False)
        f_item  = _font(int(H * CREATURE_NAME_SIZE_FRAC), bold=False)
        f_item_id = _font(int(H * CREATURE_ID_SIZE_FRAC), bold=False)
        f_empty = _font(int(H * 0.023), bold=False)
        f_page  = _font(int(H * 0.019), bold=True)
        owner_name = data.get("owner_name") or "Đạo hữu"
        name_max_width = W * (NAME_MAX_X - NAME_LINE_X)
        f_name, owner_txt = _fit_text(
            draw, owner_name, name_max_width,
            H * NAME_BASE_SIZE_FRAC, H * NAME_MIN_SIZE_FRAC, bold=True,
        )
        draw.text((W * NAME_LINE_X, H * NAME_LINE_Y), owner_txt,
                   font=f_name, fill=(255, 233, 150), anchor="lm")
        fc_rate = data.get("fishcoin_rate", 0)
        tv_rate = data.get("tuvi_rate", 0)
        rate_txt = f"{fc_rate:,} FishCoin/h  ·  {tv_rate:,} TuVi/h".replace(",", ".")
        draw.text((W * PANEL_LEFT_X, H * PANEL1_VALUE1_Y), rate_txt, font=f_val, fill=(255, 214, 90), anchor="lm")
        afk_fc = data.get("afk_fishcoin", 0)
        afk_tv = data.get("afk_tuvi", 0)
        afk_txt = f"{afk_fc:,} FishCoin  ·  {afk_tv:,} TuVi".replace(",", ".")
        draw.text((W * PANEL_LEFT_X, H * PANEL1_VALUE2_Y), afk_txt, font=f_val, fill=(190, 150, 255), anchor="lm")
        cap_used = data.get("capacity_used", 0)
        cap_max  = data.get("capacity_max", 10)
        is_full = cap_used >= cap_max
        cap_txt = f"Sức chứa: {cap_used}/{cap_max}" + ("  ⚠ ĐẦY" if is_full else "")
        cap_color = (255, 110, 90) if is_full else (120, 235, 170)
        draw.text((W * PANEL2_CAP_RIGHT_X, H * PANEL2_HEADER_Y), cap_txt, font=f_cap, fill=cap_color, anchor="rm")
        creatures = data.get("creatures") or []
        top_y = H * PANEL2_LIST_TOP_Y
        bottom_y = H * PANEL2_LIST_BOTTOM_Y
        line_h = H * PANEL2_LINE_H_FRAC
        max_lines_per_page = max(1, int((bottom_y - top_y) / line_h))
        if not creatures:
            empty_txt = "Bể đang trống. Hãy thả cá hiếm vào!"
            draw.text((W * 0.5, (top_y + bottom_y) / 2), empty_txt, font=f_empty, fill=(150, 155, 165), anchor="mm")
        else:
            total_pages = max(1, -(-len(creatures) // max_lines_per_page))
            page = min(max(1, int(data.get("page", 1) or 1)), total_pages)
            start_idx = (page - 1) * max_lines_per_page
            shown = creatures[start_idx:start_idx + max_lines_per_page]
            cy = top_y
            for c in shown:
                name_txt = f"•  {c.get('name', '???')}"
                draw.text((W * (PANEL_LEFT_X + 0.02), cy), name_txt, font=f_item, fill=(225, 225, 235), anchor="lm")
                cid = c.get("id")
                if cid:
                    name_w = draw.textlength(name_txt, font=f_item)
                    draw.text((W * (PANEL_LEFT_X + 0.02) + name_w, cy), f" [{cid}]",
                               font=f_item_id, fill=(140, 150, 165), anchor="lm")
                cy += line_h
            if total_pages > 1:
                draw.text((W * PANEL2_CAP_RIGHT_X, H * PANEL2_PAGE_TAG_Y), f"Trang {page}/{total_pages}",
                           font=f_page, fill=(160, 170, 185), anchor="rm")
    im.save(out_path, quality=92)
    return im.size