import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1620
MODEL_DIR = "assets/dragonball/model"
AURA_DIR = "assets/dragonball/aura"
FONT_DIR = "assets/font"
_FONT_CACHE = {}
def _font(size, kind="body_bold"):
    key = (size, kind)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = {
        "title":      [f"{FONT_DIR}/Goldman/Goldman-Bold.ttf", f"{FONT_DIR}/Sarabun/Sarabun-ExtraBold.ttf"],
        "hud_label":  [f"{FONT_DIR}/michroma.ttf", f"{FONT_DIR}/Sarabun/Sarabun-SemiBold.ttf"],
        "body_bold":  [f"{FONT_DIR}/Sarabun/Sarabun-Bold.ttf"],
        "body":       [f"{FONT_DIR}/Sarabun/Sarabun-Regular.ttf"],
        "body_extrabold": [f"{FONT_DIR}/Sarabun/Sarabun-ExtraBold.ttf"],
    }.get(kind, [f"{FONT_DIR}/Sarabun/Sarabun-Bold.ttf"])
    fallback = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if "bold" in kind or kind in ("title", "hud_label") else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates + fallback:
        if os.path.exists(path):
            try:
                f = ImageFont.truetype(path, size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f
def _tw(d, text, font):
    return d.textlength(text, font=font)
def _text_center(d, cx, y, text, font, fill, glow=None, glow_rad=6):
    tw = _tw(d, text, font)
    x = cx - tw / 2
    if glow:
        _glow_text(d, x, y, text, font, glow, glow_rad)
    d.text((x, y), text, font=font, fill=fill)
    return tw
def _glow_text(d, x, y, text, font, color, radius=6):
    for dx, dy in ((-radius, 0), (radius, 0), (0, -radius), (0, radius),
                   (-radius, -radius), (radius, radius), (-radius, radius), (radius, -radius)):
        d.text((x + dx * 0.35, y + dy * 0.35), text, font=font, fill=color)
def _fit_text(d, text, font, max_w):
    if _tw(d, text, font) <= max_w:
        return text
    ell = "…"
    out = ""
    for ch in text:
        if _tw(d, out + ch + ell, font) <= max_w:
            out += ch
        else:
            break
    return out + ell
def _make_background(accent_rgb):
    img = Image.new("RGB", (W, H), (8, 6, 14))
    d = ImageDraw.Draw(img)
    top = (14, 10, 24)
    bot = (5, 4, 10)
    for y in range(H):
        t = y / H
        d.line((0, y, W, y), fill=(
            int(top[0] * (1 - t) + bot[0] * t),
            int(top[1] * (1 - t) + bot[1] * t),
            int(top[2] * (1 - t) + bot[2] * t),
        ))
    rng = random.Random(42)
    star_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(star_layer)
    for _ in range(220):
        x, y = rng.randint(0, W), rng.randint(0, H)
        r = rng.choice([1, 1, 1, 2])
        a = rng.randint(40, 160)
        sd.ellipse((x, y, x + r, y + r), fill=(255, 255, 255, a))
    img.paste(Image.alpha_composite(img.convert("RGBA"), star_layer).convert("RGB"), (0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = W // 2, int(H * 0.56)
    for i, rad in enumerate((520, 400, 280)):
        alpha = 26 - i * 6
        gd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad),
                    fill=(accent_rgb[0], accent_rgb[1], accent_rgb[2], max(alpha, 6)))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    return img
def _panel(img, box, accent_rgb, fill=(10, 12, 20, 175), radius=14, bracket=18):
    x0, y0, x1, y1 = box
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=(*accent_rgb, 130), width=2)
    d.line((x0, y0 + bracket, x0, y0), fill=(*accent_rgb, 255), width=4)
    d.line((x0, y0, x0 + bracket, y0), fill=(*accent_rgb, 255), width=4)
    d.line((x1 - bracket, y1, x1, y1), fill=(*accent_rgb, 255), width=4)
    d.line((x1, y1 - bracket, x1, y1), fill=(*accent_rgb, 255), width=4)
    img.alpha_composite(overlay)
def _stat_box(img, box, label, value, accent_rgb, value_color=(255, 255, 255)):
    _panel(img, box, accent_rgb)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    f_label = _font(20, "hud_label")
    f_val = _font(30, "body_extrabold")
    label_up = label.upper()
    lw = _tw(d, label_up, f_label)
    d.text((cx - lw / 2, y0 + 16), label_up, font=f_label, fill=(*accent_rgb, 235))
    value = _fit_text(d, str(value), f_val, (x1 - x0) - 24)
    vw = _tw(d, value, f_val)
    d.text((cx - vw / 2, y1 - 44), value, font=f_val, fill=value_color)
def _pill(img, box, emoji_text, label, accent_rgb):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=(y1 - y0) / 2, fill=(12, 13, 22, 190), outline=(*accent_rgb, 160), width=2)
    f = _font(26, "body_extrabold")
    text = f"{emoji_text}  {label}"
    tw = _tw(d, text, f)
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    d.text((cx - tw / 2, cy - 16), text, font=f, fill=(235, 235, 245))
def _hp_bar(img, box, cur_label, cur, mx, color):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=(y1 - y0) / 2, fill=(20, 12, 12, 200), outline=(*color, 200), width=2)
    pct = 1.0 if mx <= 0 else max(0.0, min(1.0, cur / mx))
    fill_w = (x1 - x0 - 6) * pct
    if fill_w > 4:
        d.rounded_rectangle((x0 + 3, y0 + 3, x0 + 3 + fill_w, y1 - 3), radius=(y1 - y0 - 6) / 2,
                             fill=(*color, 235))
    f = _font(24, "body_extrabold")
    text = f"{cur_label}: {cur} / {mx}"
    tw = _tw(d, text, f)
    cx = (x0 + x1) / 2
    d.text((cx - tw / 2, (y0 + y1) / 2 - 15), text, font=f, fill=(255, 255, 255))
def _exp_bar(img, box, exp, exp_need, accent_rgb):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=(y1 - y0) / 2, fill=(12, 14, 20, 200), outline=(*accent_rgb, 180), width=2)
    pct = 0 if exp_need <= 0 else max(0.0, min(1.0, exp / exp_need))
    fill_w = (x1 - x0 - 6) * pct
    if fill_w > 4:
        d.rounded_rectangle((x0 + 3, y0 + 3, x0 + 3 + fill_w, y1 - 3), radius=(y1 - y0 - 6) / 2,
                             fill=(*accent_rgb, 220))
    f = _font(22, "body_bold")
    text = f"Kinh Nghiệm: {exp} / {exp_need}  ({int(pct * 100)}%)"
    tw = _tw(d, text, f)
    cx = (x0 + x1) / 2
    d.text((cx - tw / 2, (y0 + y1) / 2 - 14), text, font=f, fill=(235, 235, 245))
def _equip_box(img, box, label, value, accent_rgb, empty):
    _panel(img, box, accent_rgb, radius=12, bracket=14)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    f_val = _font(24, "body_bold")
    f_label = _font(18, "hud_label")
    val_col = (150, 155, 165) if empty else (255, 255, 255)
    value = _fit_text(d, value, f_val, (x1 - x0) - 20)
    vw = _tw(d, value, f_val)
    d.text((cx - vw / 2, y0 + 14), value, font=f_val, fill=val_col)
    lab = label.upper()
    lw = _tw(d, lab, f_label)
    d.text((cx - lw / 2, y1 - 32), lab, font=f_label, fill=(*accent_rgb, 210))
def _load_model_image(race_key, form_key, uid):
    candidates = [os.path.join(MODEL_DIR, f"{uid}.png")]
    if form_key:
        candidates.append(os.path.join(MODEL_DIR, f"{race_key}_{form_key}.png"))
    candidates.append(os.path.join(MODEL_DIR, f"{race_key}.png"))
    candidates.append(os.path.join(MODEL_DIR, "default.png"))
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            try:
                return Image.open(candidate).convert("RGBA")
            except Exception:
                pass
    return None
def _load_aura_image(race_key):
    path = os.path.join(AURA_DIR, f"{race_key}.png")
    if os.path.exists(path):
        try:
            return Image.open(path).convert("RGBA")
        except Exception:
            pass
    return None
def _placeholder_model(accent_rgb, target_h):
    w, h = int(target_h * 0.66), target_h
    ph = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, w, h), radius=30, outline=(*accent_rgb, 140), width=3)
    f = _font(22, "body_bold")
    lines = ["Chưa có ảnh model", "Đặt PNG nhân vật vào:", f"{MODEL_DIR}/<tộc>_<form>.png", f"hoặc {MODEL_DIR}/<tộc>.png"]
    ty = h // 2 - 50
    for line in lines:
        tw = _tw(d, line, f)
        d.text((w / 2 - tw / 2, ty), line, font=f, fill=(*accent_rgb, 220))
        ty += 34
    return ph
def build_info_card(
    out_path,
    uid,
    race_key,
    form_key,
    name,
    race_name,
    race_tier_label,
    accent_hex,
    form_name,
    form_mult,
    power,
    power_raw,
    level,
    exp,
    exp_need,
    ki,
    ki_max,
    zeni,
    zenkai_pct,
    masters_count,
    arena_floor,
    bosses_defeated,
    equip_giap,
    equip_mu,
):
    accent_rgb = tuple(int(accent_hex[i:i + 2], 16) for i in (0, 2, 4))
    base = _make_background(accent_rgb).convert("RGBA")
    d = ImageDraw.Draw(base)
    pad = 46
    pill_h = 64
    _pill(base, (pad, pad, pad + 300, pad + pill_h), "💰", f"{zeni} Zeni", accent_rgb)
    _pill(base, (pad + 320, pad, pad + 620, pad + pill_h), "⚡", f"{ki}/{ki_max} KI", (110, 210, 255))
    master_txt = f"Sư Phụ: {masters_count}" if masters_count else "Sư Phụ: Chưa có"
    d2 = ImageDraw.Draw(base)
    f_small = _font(24, "body_bold")
    tw = _tw(d2, master_txt, f_small)
    d2.text((W - pad - tw, pad + 20), master_txt, font=f_small, fill=(*accent_rgb, 235))
    y = pad + pill_h + 34
    banner_box = (W / 2 - 320, y, W / 2 + 320, y + 78)
    _panel(base, banner_box, accent_rgb, fill=(18, 8, 8, 190), radius=10, bracket=0)
    f_power_label = _font(26, "hud_label")
    f_power_val = _font(34, "body_extrabold")
    label_txt = "SỨC MẠNH"
    val_txt = str(power)
    full_w = _tw(d2, label_txt + "  ", f_power_label) + _tw(d2, val_txt, f_power_val)
    sx = W / 2 - full_w / 2
    cy = (banner_box[1] + banner_box[3]) / 2
    d2.text((sx, cy - 16), label_txt + "  ", font=f_power_label, fill=(*accent_rgb, 235))
    sx += _tw(d2, label_txt + "  ", f_power_label)
    d2.text((sx, cy - 19), val_txt, font=f_power_val, fill=(255, 214, 90))
    y = banner_box[3] + 30
    f_name = _font(64, "title")
    name = _fit_text(d2, str(name), f_name, W - 160)
    _text_center(d2, W / 2, y, name, f_name, (255, 255, 255), glow=(*accent_rgb, 255), glow_rad=3)
    y += 88
    sub_box = (W / 2 - 380, y, W / 2 + 380, y + 62)
    _panel(base, sub_box, accent_rgb, fill=(16, 10, 10, 170), radius=30, bracket=0)
    form_txt = f"{form_name} (x{form_mult})" if form_name else "Chưa Biến Hình"
    sub_txt = f"{race_name}  •  {form_txt}"
    f_sub = _font(28, "body_extrabold")
    _text_center(d2, W / 2, sub_box[1] + 14, sub_txt, f_sub, (255, 235, 235))
    y = sub_box[3] + 26
    stats_top = y
    model_h = 760
    box_w, box_h, gap = 300, 130, 24
    left_x = pad
    ly = stats_top
    _stat_box(base, (left_x, ly, left_x + box_w, ly + box_h), "Chủng Tộc", race_name, accent_rgb)
    ly += box_h + gap
    _stat_box(base, (left_x, ly, left_x + box_w, ly + box_h), "Độ Hiếm", race_tier_label, accent_rgb,
              value_color=(*accent_rgb,))
    ly += box_h + gap
    _stat_box(base, (left_x, ly, left_x + box_w, ly + box_h), "Cấp Độ", f"Lv.{level}", accent_rgb)
    ly += box_h + gap
    _stat_box(base, (left_x, ly, left_x + box_w, ly + box_h), "Zenkai Boost",
              f"+{zenkai_pct}%" if zenkai_pct else "0%", accent_rgb)
    right_x = W - pad - box_w
    ry = stats_top
    _stat_box(base, (right_x, ry, right_x + box_w, ry + box_h), "Sức Công Phá", power, accent_rgb,
              value_color=(255, 214, 90))
    ry += box_h + gap
    _stat_box(base, (right_x, ry, right_x + box_w, ry + box_h), "Tầng Đấu Trường", f"Tầng {arena_floor}", accent_rgb)
    ry += box_h + gap
    _stat_box(base, (right_x, ry, right_x + box_w, ry + box_h), "Boss Đã Hạ", f"{bosses_defeated}", accent_rgb)
    ry += box_h + gap
    _stat_box(base, (right_x, ry, right_x + box_w, ry + box_h), "EXP Cần", f"{max(exp_need - exp, 0)}", accent_rgb)
    aura = _load_aura_image(race_key)
    model = _load_model_image(race_key, form_key, uid)
    cx = W / 2
    center_y = stats_top + (4 * box_h + 3 * gap) / 2
    ring_r = 300
    ring_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring_layer)
    rd.ellipse((cx - ring_r, center_y - ring_r, cx + ring_r, center_y + ring_r),
               outline=(*accent_rgb, 130), width=2)
    rd.ellipse((cx - ring_r + 22, center_y - ring_r + 22, cx + ring_r - 22, center_y + ring_r - 22),
               outline=(*accent_rgb, 70), width=1)
    for ang in range(0, 360, 30):
        rad = math.radians(ang)
        x1p = cx + math.cos(rad) * (ring_r - 4)
        y1p = center_y + math.sin(rad) * (ring_r - 4)
        x2p = cx + math.cos(rad) * (ring_r + 14)
        y2p = center_y + math.sin(rad) * (ring_r + 14)
        rd.line((x1p, y1p, x2p, y2p), fill=(*accent_rgb, 160), width=2)
    base.alpha_composite(ring_layer)
    if aura:
        ah = int(model_h * 1.15)
        aw = int(aura.width * ah / aura.height)
        aura_r = aura.resize((aw, ah))
        base.alpha_composite(aura_r, (int(cx - aw / 2), int(center_y - ah / 2)))
    if model:
        mh = model_h
        mw = int(model.width * mh / model.height)
        model_r = model.resize((mw, mh))
        base.alpha_composite(model_r, (int(cx - mw / 2), int(center_y - mh * 0.56)))
    else:
        ph = _placeholder_model(accent_rgb, model_h)
        base.alpha_composite(ph, (int(cx - ph.width / 2), int(center_y - ph.height * 0.5)))
    y = stats_top + 4 * box_h + 3 * gap + 30
    eq_w = (W - pad * 2 - 2 * 20) / 3
    eq_h = 90
    ex = pad
    _equip_box(base, (ex, y, ex + eq_w, y + eq_h), "Vũ Khí", "Chưa Có", accent_rgb, True)
    ex += eq_w + 20
    _equip_box(base, (ex, y, ex + eq_w, y + eq_h), "Giáp", equip_giap or "Chưa Có", accent_rgb, not equip_giap)
    ex += eq_w + 20
    _equip_box(base, (ex, y, ex + eq_w, y + eq_h), "Mũ", equip_mu or "Chưa Có", accent_rgb, not equip_mu)
    y += eq_h + 26
    hp_max = int(power_raw * 6)
    _hp_bar(base, (pad, y, W - pad, y + 56), "Sinh Lực (HP)", hp_max, hp_max, (255, 70, 70))
    y += 56 + 18
    _exp_bar(base, (pad, y, W - pad, y + 50), exp, exp_need, accent_rgb)
    y += 50 + 20
    f_foot = _font(20, "body")
    foot = "Dragon Ball Legend — Hồ Sơ Chiến Binh"
    tw = _tw(d2, foot, f_foot)
    d2.text((W / 2 - tw / 2, H - pad - 24), foot, font=f_foot, fill=(120, 120, 135))
    out_h = int(y + 60)
    final = base.crop((0, 0, W, min(out_h, H))).convert("RGB")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    final.save(out_path, quality=93)
    return final.width, final.height